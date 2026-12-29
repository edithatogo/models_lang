"""Reconstruct paired-decoder log exports offline; transport verification only."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat

MAX_LOG_BYTES = 64 * 1024 * 1024
MAX_RECORD_BYTES = 64 * 1024
MAX_RECORDS = 8192
MAX_FILES = 4096
MAX_JSON_FILE_BYTES = 1024 * 1024
MAX_JSON_TOTAL_BYTES = 4 * 1024 * 1024
MAX_DIAGNOSTIC_FILE_BYTES = 4 * 1024 * 1024
MAX_DIAGNOSTIC_TOTAL_BYTES = 16 * 1024 * 1024
MAX_EXCERPT_TOTAL_BYTES = 16 * 1024 * 1024
CHUNK_BYTES = 24576
FILE_KIND = "paired_load_evidence_file"
SUMMARY_KIND = "paired_load_log_export"
BASE_KEYS = {"evidence_kind", "path", "size_bytes", "sha256"}
CHUNK_KEYS = {"chunk_index", "chunk_count", "raw_base64"}
TIMESTAMP = re.compile(rb"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z ")
RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL"} | {
    prefix + str(index) for prefix in ("COM", "LPT") for index in range(1, 10)
}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _constant(value):
    raise ValueError("non-finite JSON constant")


def _integer(value, maximum=2**63 - 1):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError("bounded nonnegative integer required")
    return value


def _boolean(value):
    if type(value) is not bool:
        raise ValueError("Boolean export flag required")
    return value


def _path(value):
    if (not isinstance(value, str) or not value or len(value) > 512
            or "\\" in value or value.startswith("/") or value.endswith("/")
            or any(not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", part)
                   or part in (".", "..") or part.endswith(".")
                   or part.split(".")[0].upper() in RESERVED_NAMES
                   for part in value.split("/"))):
        raise ValueError("safe canonical portable relative path required")
    path = PurePosixPath(value)
    if str(path) != value or path.suffix not in (".json", ".log"):
        raise ValueError("unsupported or noncanonical evidence path")
    return value


def decode_export(raw: bytes) -> dict:
    """Validate declarations and return original full bytes; never score contents."""
    if not isinstance(raw, bytes) or len(raw) > MAX_LOG_BYTES:
        raise ValueError("bounded original job-log bytes required")
    records, pieces, prefixes = {}, {}, {}
    total_json = total_diagnostic = total_excerpt = count = 0
    export_summary = None
    for line in raw.splitlines():
        payload = TIMESTAMP.sub(b"", line, count=1)
        if not any(marker in payload for marker in
                   (b'"paired_load_evidence_file"', b'"paired_load_log_export"')):
            continue
        if len(payload) > MAX_RECORD_BYTES:
            raise ValueError("export record exceeds bound")
        row = json.loads(payload, object_pairs_hook=_object, parse_constant=_constant)
        if not isinstance(row, dict) or row.get("evidence_kind") not in (FILE_KIND, SUMMARY_KIND):
            continue
        count += 1
        if count > MAX_RECORDS or export_summary is not None:
            raise ValueError("duplicate/nonterminal summary or record bound exceeded")
        if row["evidence_kind"] == SUMMARY_KIND:
            export_summary = row
            continue
        if not BASE_KEYS.issubset(row):
            raise ValueError("incomplete file declaration")
        path = _path(row["path"])
        size = _integer(row["size_bytes"])
        if not isinstance(row["sha256"], str) or re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is None:
            raise ValueError("lowercase SHA-256 declaration required")
        components = path.split("/")
        for i in range(1, len(components) + 1):
            prefix = "/".join(components[:i])
            previous = prefixes.setdefault(prefix.casefold(), prefix)
            if previous != prefix:
                raise ValueError("case-aliased evidence path")
        extra = set(row) - BASE_KEYS
        if extra == CHUNK_KEYS:
            maximum = MAX_JSON_FILE_BYTES if path.endswith(".json") else MAX_DIAGNOSTIC_FILE_BYTES
            _integer(size, maximum)
            chunks = _integer(row["chunk_count"])
            index = _integer(row["chunk_index"])
            if chunks != max(1, (size + CHUNK_BYTES - 1) // CHUNK_BYTES) or index >= chunks:
                raise ValueError("chunk schedule differs from declared original size")
            encoded = row["raw_base64"]
            if not isinstance(encoded, str):
                raise ValueError("base64 text required")
            try:
                part = base64.b64decode(encoded, validate=True)
            except (ValueError, TypeError) as error:
                raise ValueError("invalid base64 chunk") from error
            if (base64.b64encode(part).decode("ascii") != encoded
                    or len(part) != min(CHUNK_BYTES, max(0, size - index * CHUNK_BYTES))):
                raise ValueError("noncanonical or wrong-size chunk")
            declaration = {key: row[key] for key in BASE_KEYS | {"chunk_count"}}
            if path in records:
                if (records[path]["representation"] != "full_bytes"
                        or records[path]["declaration"] != declaration):
                    raise ValueError("conflicting file declaration")
            else:
                records[path] = {"representation": "full_bytes", "declaration": declaration}
                pieces[path] = {}
                if path.endswith(".json"):
                    total_json += size
                else:
                    total_diagnostic += size
            if index in pieces[path]:
                raise ValueError("duplicate chunk")
            pieces[path][index] = part
        else:
            if path in records:
                raise ValueError("duplicate or mixed file representation")
            if extra == {"diagnostic_excerpt_utf8", "excerpt_truncated"} and path.endswith(".log"):
                text = row["diagnostic_excerpt_utf8"]
                truncated = _boolean(row["excerpt_truncated"])
                if (not isinstance(text, str) or truncated != (size > 8192)
                        or len(text.encode("utf-8")) > 3 * min(8192, size)):
                    raise ValueError("invalid bounded diagnostic excerpt")
                total_excerpt += len(text.encode("utf-8"))
                representation = "utf8_excerpt"
            elif (extra in ({"omitted_due_to_export_bound"}, {"omitted_due_to_unstable_bytes"})
                  and row[next(iter(extra))] is True
                  and (extra != {"omitted_due_to_unstable_bytes"} or path.endswith(".log"))):
                representation = "omitted"
            else:
                raise ValueError("unsupported file export shape")
            records[path] = {"representation": representation, "declaration": row}
        if (len(records) > MAX_FILES or total_json > MAX_JSON_TOTAL_BYTES
                or total_diagnostic > MAX_DIAGNOSTIC_TOTAL_BYTES
                or total_excerpt > MAX_EXCERPT_TOTAL_BYTES):
            raise ValueError("aggregate export bound exceeded")
    if export_summary is None:
        raise ValueError("terminal export summary required")
    for path in records:
        if any(str(parent) in records for parent in PurePosixPath(path).parents if str(parent) != "."):
            raise ValueError("file/directory path collision")
    files = {}
    for path, chunks in pieces.items():
        declaration = records[path]["declaration"]
        if set(chunks) != set(range(declaration["chunk_count"])):
            raise ValueError("missing chunk")
        content = b"".join(chunks[i] for i in range(declaration["chunk_count"]))
        if (len(content) != declaration["size_bytes"]
                or hashlib.sha256(content).hexdigest() != declaration["sha256"]):
            raise ValueError("reconstructed original byte identity differs")
        files[path] = content
    required = {"evidence_kind", "json_bytes", "all_json_exported", "artifact_uploads", "weight_bytes_exported"}
    diagnostic_keys = {"diagnostic_bytes", "all_diagnostics_exported", "all_evidence_exported"}
    if set(export_summary) not in (required, required | diagnostic_keys):
        raise ValueError("unsupported summary shape")
    if (_integer(export_summary["json_bytes"]) != total_json
            or _integer(export_summary["artifact_uploads"]) != 0
            or _integer(export_summary["weight_bytes_exported"]) != 0):
        raise ValueError("summary byte accounting or zero-export assertions differ")
    json_complete = _boolean(export_summary["all_json_exported"])
    if json_complete and any(
            path.endswith(".json") and row["representation"] != "full_bytes"
            for path, row in records.items()):
        raise ValueError("complete JSON claim contradicts omission")
    exact = diagnostic_keys.issubset(export_summary)
    if exact:
        diagnostic_complete = _boolean(export_summary["all_diagnostics_exported"])
        if (_integer(export_summary["diagnostic_bytes"]) != total_diagnostic
                or _boolean(export_summary["all_evidence_exported"]) != (json_complete and diagnostic_complete)
                or any(row["representation"] == "utf8_excerpt" for row in records.values())
                or (diagnostic_complete and any(
                    path.endswith(".log") and row["representation"] != "full_bytes"
                    for path, row in records.items()))):
            raise ValueError("exact diagnostic summary contradicts received bytes")
    elif total_diagnostic or any(path.endswith(".log") and row["representation"] == "full_bytes"
                                 for path, row in records.items()):
        raise ValueError("raw diagnostic chunks require exact-mode summary")
    return {"files": files, "records": list(records.values()), "summary": export_summary,
            "exact_diagnostics": exact}


def _read_log(path: Path) -> bytes:
    initial = path.lstat()
    if not stat.S_ISREG(initial.st_mode) or initial.st_size > MAX_LOG_BYTES:
        raise ValueError("bounded regular original log required")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(MAX_LOG_BYTES + 1)
        closed = os.fstat(stream.fileno())
    current = path.lstat()
    def identity(item):
        return item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns
    if (identity(initial) != identity(opened) or identity(opened) != identity(closed)
            or identity(closed) != identity(current) or len(raw) != opened.st_size):
        raise ValueError("original log changed during intake")
    return raw


def receive(log_path: Path, output: Path) -> dict:
    """Create a new receipt directory only after all transport checks pass."""
    raw = _read_log(log_path)
    decoded = decode_export(raw)
    if output.name in ("", ".", "..") or output.exists() or output.is_symlink():
        raise ValueError("new output directory required; never overwrite")
    output = output.parent.resolve(strict=True) / output.name
    summary = decoded["summary"]
    exact_complete = bool(decoded["exact_diagnostics"] and summary["all_diagnostics_exported"]
                          and any(path.endswith(".log") for path in decoded["files"]))
    partial = not summary["all_json_exported"] or (
        decoded["exact_diagnostics"] and not summary["all_evidence_exported"])
    result = {
        "schema_version": 1, "evidence_kind": "paired_job_log_reconstruction",
        "receiving_status": ("empty_export" if not decoded["records"] else
                             "partial_export" if partial else "verified_export_records"),
        "source_log": {"original_filename": log_path.name, "stored_path": "original-job.log",
                       "size_bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
        "receiver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "export_summary": summary, "records": decoded["records"],
        "files": [{"path": "evidence/" + path, "size_bytes": len(content),
                   "sha256": hashlib.sha256(content).hexdigest()}
                  for path, content in decoded["files"].items()],
        "all_declared_json_bytes_received": summary["all_json_exported"],
        "full_original_diagnostics_received": exact_complete,
        "native_qualification": False, "task_qualification": False,
        "deployment_authorized": False, "admission": "none",
        "scope": "Transport identity only; authenticity, resources and scientific outcomes require separate review.",
    }
    output.mkdir(mode=0o700)
    (output / "evidence").mkdir()
    with (output / "original-job.log").open("xb") as stream:
        stream.write(raw)
    for path, content in decoded["files"].items():
        target = output / "evidence" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.resolve().is_relative_to(output / "evidence"):
            raise ValueError("output containment differs")
        with target.open("xb") as stream:
            stream.write(content)
    with (output / "reconstruction.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        receipt = receive(args.log, args.output)
    except (OSError, ValueError) as error:
        parser.exit(2, type(error).__name__ + ": " + str(error) + "\n")
    print(json.dumps({"output": str(args.output), "status": receipt["receiving_status"],
                      "files": len(receipt["files"]), "admission": "none"}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
