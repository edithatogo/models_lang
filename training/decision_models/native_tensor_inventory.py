"""Validate a sharded BF16 inventory without reading tensor payloads.

The caller must first verify the complete pinned asset hashes. This module
checks metadata consistency, not tensor values, model identity or admission.

Format: https://github.com/safetensors/safetensors/blob/41ff5790488a9db395a50b2a35d8125afff5038f/README.md#format
Index: https://huggingface.co/docs/transformers/main/en/big_models#shard-metadata
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct


MAX_HEADER_BYTES = 8 * 1024 * 1024
MAX_INDEX_BYTES = 8 * 1024 * 1024


class InventoryError(ValueError):
    """The files do not establish the exact expected BF16 inventory."""


def _filename(value: object, suffix: str) -> str:
    if (not isinstance(value, str)
            or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value) is None
            or not value.endswith(suffix)):
        raise InventoryError("unsafe or unexpected asset filename")
    return value


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise InventoryError("duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise InventoryError("non-finite JSON value")


def _json_object(raw: bytes) -> dict:
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                           parse_constant=_reject_constant)
    except (UnicodeError, ValueError, RecursionError) as error:
        raise InventoryError("invalid or duplicate-key JSON") from error
    if not isinstance(value, dict):
        raise InventoryError("expected a JSON object")
    return value


@contextmanager
def _open_regular(path: Path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise InventoryError("asset must be a regular file, not a symlink")
    # Unbuffered reads cannot prefetch any tensor payload after the header.
    with path.open("rb", buffering=0) as handle:
        opened = os.fstat(handle.fileno())
        if (not stat.S_ISREG(opened.st_mode)
                or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)):
            raise InventoryError("asset changed while opening")
        yield handle, opened.st_size


def _read_index(path: Path) -> dict:
    with _open_regular(path) as (handle, size):
        if not 2 <= size <= MAX_INDEX_BYTES:
            raise InventoryError("index size exceeds the bounded JSON budget")
        raw = handle.read(size)
        if len(raw) != size:
            raise InventoryError("truncated index")
    return _json_object(raw)


def _shape(value: object) -> list[int]:
    if (not isinstance(value, list)
            or any(type(dimension) is not int or dimension < 0
                   for dimension in value)):
        raise InventoryError("shape must contain nonnegative integers")
    return list(value)


def _expected_inventory(expected: dict[str, dict]) -> dict[str, dict]:
    if not isinstance(expected, dict) or not expected:
        raise InventoryError("expected tensor inventory must be nonempty")
    result = {}
    for name, entry in expected.items():
        if (not isinstance(name, str) or not name or name == "__metadata__"
                or not isinstance(entry, dict) or set(entry) != {"shape", "dtype"}
                or entry["dtype"] != "BF16"):
            raise InventoryError("expected inventory must specify exact BF16 tensors")
        shape = _shape(entry["shape"])
        result[name] = {"shape": shape, "dtype": "BF16",
                        "bytes": 2 * math.prod(shape)}
    return result


def _read_shard(path: Path, expected: dict[str, dict]) -> tuple[dict, dict]:
    with _open_regular(path) as (handle, file_size):
        prefix = handle.read(8)
        if len(prefix) != 8:
            raise InventoryError("truncated safetensors length prefix")
        header_size = struct.unpack("<Q", prefix)[0]
        if not 2 <= header_size <= MAX_HEADER_BYTES:
            raise InventoryError("safetensors header exceeds the bounded budget")
        if 8 + header_size > file_size:
            raise InventoryError("truncated safetensors header")
        raw = handle.read(header_size)
        if len(raw) != header_size or not raw.startswith(b"{"):
            raise InventoryError("invalid safetensors header")
    header = _json_object(raw)
    metadata = header.pop("__metadata__", {})
    if (not isinstance(metadata, dict)
            or any(not isinstance(key, str) or not isinstance(value, str)
                   for key, value in metadata.items())):
        raise InventoryError("safetensors metadata must map strings to strings")

    data_size = file_size - 8 - header_size
    tensors = {}
    intervals = []
    for name, entry in header.items():
        if name not in expected:
            raise InventoryError("unexpected tensor key")
        if (not isinstance(entry, dict)
                or set(entry) != {"dtype", "shape", "data_offsets"}):
            raise InventoryError("invalid tensor header schema")
        shape = _shape(entry["shape"])
        if entry["dtype"] != "BF16" or shape != expected[name]["shape"]:
            raise InventoryError("tensor shape or BF16 dtype differs from expected")
        offsets = entry["data_offsets"]
        if (not isinstance(offsets, list) or len(offsets) != 2
                or any(type(offset) is not int for offset in offsets)):
            raise InventoryError("data offsets must be two integers")
        begin, end = offsets
        if not 0 <= begin <= end <= data_size:
            raise InventoryError("tensor data offsets exceed file bounds")
        size = expected[name]["bytes"]
        if end - begin != size:
            raise InventoryError("tensor shape and byte length disagree")
        tensors[name] = {"shape": shape, "dtype": "BF16", "shard": path.name,
                         "data_offsets": [begin, end], "bytes": size}
        intervals.append((begin, end, name))

    cursor = 0
    for begin, end, _ in sorted(intervals):
        if begin != cursor:
            raise InventoryError("tensor data must be contiguous without overlap")
        cursor = end
    if cursor != data_size:
        raise InventoryError("tensor data does not cover the entire byte buffer")
    return tensors, {"file_bytes": file_size, "header_bytes": header_size,
                     "data_bytes": data_size, "tensor_count": len(tensors)}


def inspect_sharded_inventory(
    directory: Path,
    expected: dict[str, dict],
    *,
    index_filename: str = "model.safetensors.index.json",
    allowed_shards: list[str] | None = None,
) -> dict:
    """Return sorted, digest-bound metadata for the exact expected BF16 tensors.

    All index/shard paths must be flat regular files in directory. An explicit
    shard allowlist must match both the index and the directory's .safetensors
    files. None derives the allowlist from the index, retaining those checks.
    The 8 MiB caps bound the index and each header; payloads are never read.
    """
    expected = _expected_inventory(expected)
    root = Path(directory).resolve(strict=True)
    if not root.is_dir():
        raise InventoryError("inventory directory must be a directory")
    index_name = _filename(index_filename, ".json")
    index = _read_index(root / index_name)
    if set(index) - {"metadata", "weight_map"}:
        raise InventoryError("unexpected index fields")
    weight_map = index.get("weight_map")
    if not isinstance(weight_map, dict) or set(weight_map) != set(expected):
        raise InventoryError("index tensor keys differ from expected inventory")
    indexed_shards = {_filename(name, ".safetensors")
                      for name in weight_map.values()}
    if allowed_shards is None:
        allowed = indexed_shards
    else:
        if not isinstance(allowed_shards, list):
            raise InventoryError("shard allowlist must be a list")
        names = [_filename(name, ".safetensors") for name in allowed_shards]
        if len(names) != len(set(names)):
            raise InventoryError("duplicate shard allowlist entry")
        allowed = set(names)
        if allowed != indexed_shards:
            raise InventoryError("index shard inventory differs from allowlist")
    actual_files = {path.name for path in root.iterdir()
                    if path.name.endswith(".safetensors")}
    if actual_files != allowed:
        raise InventoryError("directory shard inventory differs from index")

    tensors = {}
    shards = {}
    for name in sorted(allowed):
        entries, summary = _read_shard(root / name, expected)
        if set(entries) & set(tensors):
            raise InventoryError("duplicate tensor across shards")
        tensors.update(entries)
        shards[name] = summary
    if set(tensors) != set(expected):
        raise InventoryError("shard tensor keys differ from expected inventory")
    if any(entry["shard"] != weight_map[name]
           for name, entry in tensors.items()):
        raise InventoryError("tensor shard differs from index weight_map")
    total = sum(entry["bytes"] for entry in tensors.values())
    metadata = index.get("metadata", {})
    if not isinstance(metadata, dict):
        raise InventoryError("index metadata must be an object")
    if "total_size" in metadata:
        declared = metadata["total_size"]
        if type(declared) is not int or declared != total:
            raise InventoryError("index total_size differs from tensor bytes")
    tensors = dict(sorted(tensors.items()))
    canonical = json.dumps(tensors, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"), allow_nan=False).encode("utf-8")
    return {"tensors": tensors, "tensor_count": len(tensors),
            "total_tensor_bytes": total,
            "inventory_sha256": hashlib.sha256(canonical).hexdigest(),
            "shards": shards}
