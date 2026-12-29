"""Package original device evidence offline; never execute or qualify a model."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

from models_lang_decisions.contract import canonical_bytes, decode_object
from .device_inventory import load_inventory
from .paired_decoder_receipt import validate_and_summarize

RETURN_MANIFEST = "return-manifest.json"
MAX_FILE_BYTES = 16 * 1024 ** 2
MAX_TOTAL_BYTES = 128 * 1024 ** 2
MAX_FILES = 4096


def _need(value, reason):
    if not value:
        raise ValueError(reason)


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _name(value):
    _need(isinstance(value, str) and value and "\\" not in value and ":" not in value,
          "return_path_invalid")
    path = PurePosixPath(value)
    _need(not path.is_absolute() and all(part not in ("", ".", "..") for part in value.split("/"))
          and path.as_posix() == value and path.parts[0].casefold() != RETURN_MANIFEST,
          "return_path_invalid")
    for part in path.parts:
        _need(not any(ord(char) < 32 or char in '<>"|?*' for char in part)
              and not part.endswith((".", " "))
              and re.fullmatch(r"(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", part, re.I) is None,
              "return_path_not_portable")
    return value


def _identity(name, raw):
    return {"path": name, "bytes": len(raw), "sha256": _digest(raw)}


def _hardware_matches(inventory, receipt, inventory_digest):
    hardware = receipt["hardware"]
    _need(hardware["device_observation_sha256"] == inventory_digest, "return_inventory_byte_binding")
    if inventory["os"]["name"] != "unknown":
        _need(hardware["os"] == inventory["os"]["name"], "return_hardware_os")
    for observation, key in ((inventory["os"]["version"], "os_version"),
                             (inventory["cpu"]["architecture"], "architecture"),
                             (inventory["memory"]["os_visible_total_bytes"], "memory_bytes")):
        if observation["status"] == "observed":
            _need(hardware[key] == observation["value"], "return_hardware_" + key)


def _prepare(root, inventory_name, paired_names, manifest_name, local_load_name=None):
    root = Path(root).resolve(strict=True)
    _need(root.is_dir(), "return_input_directory")
    _need(not (paired_names and local_load_name), "return_separate_collection_profiles_required")
    _need(bool(paired_names or local_load_name) == (manifest_name is not None), "return_manifest_receipt_pair_required")
    inventory_name = _name(inventory_name)
    paired_names = [_name(name) for name in paired_names]
    local_load_name = None if local_load_name is None else _name(local_load_name)
    selected = [inventory_name, *paired_names] + ([] if local_load_name is None else [local_load_name])
    selected += [] if manifest_name is None else [_name(manifest_name)]
    _need(len({name.casefold() for name in selected}) == len(selected), "return_duplicate_input")
    files, aliases = {}, {}
    total = 0

    def read(name):
        nonlocal total
        name = _name(name)
        parts = PurePosixPath(name).parts
        for index in range(1, len(parts) + 1):
            prefix = "/".join(parts[:index])
            _need(aliases.get(prefix.casefold(), prefix) == prefix, "return_path_alias")
            aliases[prefix.casefold()] = prefix
        if name in files:
            return files[name]
        _need(len(files) < MAX_FILES, "return_file_count_limit")
        path = root
        for part in PurePosixPath(name).parts:
            path = path / part
            _need(not path.is_symlink(), "return_symlink")
        _need(path.is_file() and path.resolve().is_relative_to(root), "return_file_unavailable")
        with path.open("rb") as stream:
            before = os.fstat(stream.fileno())
            _need(stat.S_ISREG(before.st_mode) and before.st_size <= MAX_FILE_BYTES, "return_file_size_limit")
            raw = stream.read(MAX_FILE_BYTES + 1)
            after = os.fstat(stream.fileno())
        _need(len(raw) <= MAX_FILE_BYTES and len(raw) == before.st_size
              and (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
              == (after.st_size, after.st_mtime_ns, after.st_ctime_ns), "return_file_changed")
        total += len(raw)
        _need(total <= MAX_TOTAL_BYTES, "return_total_size_limit")
        aliases[name.casefold()] = name
        files[name] = raw
        return raw

    original_inventory = read(inventory_name)
    inventory, inventory_digest = load_inventory(root / inventory_name)
    _need(inventory_digest == _digest(original_inventory), "return_inventory_changed")
    manifest = None
    member_hashes = set()
    members = set()
    if manifest_name is not None:
        raw_manifest = read(manifest_name)
        manifest = decode_object(raw_manifest, MAX_FILE_BYTES)
        _need(manifest.get("admission") == "none"
              and isinstance(manifest.get("evidence_kind"), str)
              and manifest["evidence_kind"].startswith("observed_")
              and manifest.get("native_qualification", False) is False,
              "return_original_manifest_required")
        entries = manifest.get("files")
        _need(isinstance(entries, list) and 0 < len(entries) <= MAX_FILES, "return_manifest_files")
        for entry in entries:
            _need(isinstance(entry, dict)
                  and set(entry) in ({"path", "bytes", "sha256"}, {"path", "bytes", "sha256", "stable_bytes"})
                  and entry.get("stable_bytes", True) is True
                  and type(entry["bytes"]) is int and 0 <= entry["bytes"] <= MAX_FILE_BYTES
                  and isinstance(entry["sha256"], str) and re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]),
                  "return_manifest_member")
            name = _name((PurePosixPath(manifest_name).parent / _name(entry["path"])).as_posix())
            _need(name.casefold() not in members and name not in (*paired_names, local_load_name, manifest_name),
                  "return_duplicate_manifest_member")
            members.add(name.casefold())
            raw = read(name)
            _need(len(raw) == entry["bytes"] and _digest(raw) == entry["sha256"], "return_original_bytes_differ")
            member_hashes.add(entry["sha256"])
        _need(inventory_name.casefold() in members, "return_manifest_inventory_missing")

    paired, receipt_hashes = [], set()
    for name in paired_names:
        raw = read(name)
        receipt = decode_object(raw, MAX_FILE_BYTES)
        summary = validate_and_summarize(receipt)
        _need(receipt["evidence_kind"] == "observed", "return_observed_receipt_required")
        _need(_digest(raw) not in receipt_hashes, "return_duplicate_receipt")
        receipt_hashes.add(_digest(raw))
        _hardware_matches(inventory, receipt, inventory_digest)
        provenance = receipt["provenance"]
        _need(provenance["evidence_manifest_sha256"] == _digest(files[manifest_name]), "return_manifest_byte_binding")
        _need(provenance["rights_review_sha256"] in member_hashes, "return_rights_bytes_missing")
        for row in receipt["observations"]:
            for arm in ("baseline", "accelerated"):
                reference = row[arm]["receipt_sha256"]
                _need(reference is None or reference in member_hashes, "return_observation_bytes_missing")
        paired.append({**_identity(name, raw), "summary": summary})

    result = {
        "profile": "device-evidence-return", "schema_version": 1,
        "status": "review_only" if paired or local_load_name else "inventory_only", "admission": "none",
        "execution_authorized": False, "qualification_admitted": False,
        "measurements_authenticated": False, "rights_authenticated": False,
        "inventory": {"path": inventory_name, "input_sha256": inventory_digest,
                      "canonical_sha256": _digest(canonical_bytes(inventory)),
                      "device_id": inventory["device_id"], "collection_status": inventory["collection_status"]},
        "evidence_manifest": None if manifest_name is None else _identity(manifest_name, files[manifest_name]),
        "paired_receipts": paired,
        "files": [_identity(name, raw) for name, raw in sorted(files.items())],
        "limitations": [
            "Original file bytes and declared manifest references verified; measurements and execution not authenticated.",
            "Canonical inventory-object digest is descriptive and never substitutes for the original file-byte binding.",
            "Model assets, runtime build, composite identities, rights and scientific conclusions require external review.",
            "No local native collector, execution condition, task qualification or deployment approval is supplied.",
        ],
    }
    if local_load_name is not None:
        from . import paired_decoder_local_load as local
        parent = PurePosixPath(manifest_name).parent
        _need(PurePosixPath(local_load_name).parent == parent
              and PurePosixPath(inventory_name) == parent / "device-inventory.json",
              "return_local_load_layout")
        originals = {PurePosixPath(name).relative_to(parent).as_posix(): raw
                     for name, raw in files.items() if name.casefold() in members}
        raw = read(local_load_name)
        receipt = decode_object(raw, MAX_FILE_BYTES)
        expected = local.return_receipt(originals, files[manifest_name])
        _need(canonical_bytes(receipt) == canonical_bytes(expected), "return_local_load_receipt_changed")
        _need(expected["inventory_sha256"] == inventory_digest, "return_inventory_byte_binding")
        result["local_load_receipt"] = {**_identity(local_load_name, raw), "summary": expected}
        result["files"] = [_identity(name, raw) for name, raw in sorted(files.items())]
        result["limitations"][-1] = "Local load readiness is review-only; no completion, task qualification or deployment approval."
    return result, files


def create_bundle(root, inventory_name, paired_names, manifest_name, output, *, local_load_name=None):
    """Copy only declared original evidence into a new directory; manifest last."""
    result, files = _prepare(root, inventory_name, paired_names, manifest_name, local_load_name)
    output = Path(output)
    output.mkdir(exist_ok=False)
    for name, raw in files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
    with (output / RETURN_MANIFEST).open("xb") as stream:
        stream.write(canonical_bytes(result) + b"\n")
    return result


def validate_bundle(root):
    """Recheck a returned bundle without changing any original or derived bytes."""
    root = Path(root).resolve(strict=True)
    path = root / RETURN_MANIFEST
    _need(path.is_file() and not path.is_symlink(), "return_manifest_unavailable")
    with path.open("rb") as stream:
        value = decode_object(stream.read(MAX_FILE_BYTES + 1), MAX_FILE_BYTES)
    try:
        manifest_name = value["evidence_manifest"]["path"] if value["evidence_manifest"] is not None else None
        result, files = _prepare(root, value["inventory"]["path"],
                                 [row["path"] for row in value["paired_receipts"]], manifest_name,
                                 value["local_load_receipt"]["path"] if "local_load_receipt" in value else None)
    except (KeyError, TypeError) as error:
        raise ValueError("return_manifest_shape") from error
    _need(canonical_bytes(value) == canonical_bytes(result), "return_manifest_changed")
    present = set()
    for item in root.rglob("*"):
        _need(not item.is_symlink(), "return_symlink")
        if item.is_file():
            present.add(item.relative_to(root).as_posix())
    _need(present == set(files) | {RETURN_MANIFEST}, "return_unlisted_files")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create")
    create.add_argument("--root", required=True, type=Path)
    create.add_argument("--inventory", required=True)
    create.add_argument("--paired", action="append", default=[])
    create.add_argument("--local-load", help="original separately activated local load-only receipt")
    create.add_argument("--evidence-manifest")
    create.add_argument("--output", required=True, type=Path)
    commands.add_parser("validate").add_argument("root", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "create":
            result = create_bundle(args.root, args.inventory, args.paired, args.evidence_manifest, args.output,
                                   local_load_name=args.local_load)
            root = args.output
        else:
            result = validate_bundle(args.root)
            root = args.root
        print(json.dumps({**result, "return_manifest_sha256": _digest((root / RETURN_MANIFEST).read_bytes())},
                         sort_keys=True, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as error:
        reason = str(error) if isinstance(error, ValueError) else "return_file_unavailable_or_invalid"
        print(json.dumps({"status": "rejected", "reason": reason, "admission": "none"}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
