"""Recover the complete bounded artifact from saved HF Job logs, without inference."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import zlib


def recover(value):
    if isinstance(value, dict):
        value = value.get("structuredContent", value)
        value = value.get("logs", value)
        value = value["lines"]
    if not isinstance(value, list) or not all(isinstance(line, str) for line in value):
        raise ValueError("Expected saved job log lines")
    chunks = []
    for line in value:
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict) and parsed.get("kind") == "native_canary_artifact":
            chunks.append(parsed)
    if not chunks:
        raise ValueError("No native artifact: inspect the bounded bootstrap failure receipt")
    first = chunks[0]
    total, digest = first["total"], first["sha256"]
    if type(total) is not int or not 1 <= total <= 24 or len(chunks) != total:
        raise ValueError("Missing or duplicate artifact chunks")
    if sorted(row["index"] for row in chunks) != list(range(total)):
        raise ValueError("Missing or duplicate artifact indices")
    if any(row["total"] != total or row["sha256"] != digest or row["encoding"] != "zlib+base64" for row in chunks):
        raise ValueError("Mixed artifact chunks")
    encoded = "".join(row["data"] for row in sorted(chunks, key=lambda row: row["index"]))
    if len(encoded) > 60000:
        raise ValueError("Artifact exceeds the encoded limit")
    decoder = zlib.decompressobj()
    raw = decoder.decompress(base64.b64decode(encoded, validate=True), 1000001)
    if len(raw) > 1000000 or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError("Invalid or oversized compressed artifact")
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Artifact integrity mismatch")
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise ValueError("Artifact must be an object")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    raw = recover(json.loads(args.logs.read_text()))
    with args.output.open("xb") as stream:
        stream.write(raw)


if __name__ == "__main__":
    main()
