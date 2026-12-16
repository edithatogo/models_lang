"""Bounded, synthetic-only canary bookkeeping; standard library only."""

import hashlib
import json
from pathlib import Path
import sqlite3
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def digest_file(path, git_blob=False):
    path = Path(path)
    digest = hashlib.sha1() if git_blob else hashlib.sha256()
    if git_blob:
        digest.update(b"blob " + str(path.stat().st_size).encode() + b"\0")
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_asset(path, entry, remote):
    """Check actual bytes against immutable Git metadata and, for LFS, its SHA-256."""
    path = Path(path)
    if path.stat().st_size != entry["bytes"]:
        raise ValueError("asset size mismatch: " + entry["path"])
    if remote.blob_id != entry["git_blob"]:
        raise ValueError("publisher Git identity mismatch: " + entry["path"])
    actual = digest_file(path)
    lfs = getattr(remote, "lfs", None)
    if entry["lfs"]:
        expected = lfs.get("sha256") if isinstance(lfs, dict) else getattr(lfs, "sha256", None)
        if not isinstance(expected, str) or len(expected) != 64 or actual != expected:
            raise ValueError("LFS asset SHA-256 mismatch: " + entry["path"])
        verified_as = "lfs_sha256"
    else:
        expected = entry["git_blob"]
        if digest_file(path, git_blob=True) != expected:
            raise ValueError("Git asset byte mismatch: " + entry["path"])
        verified_as = "git_blob_sha1"
    return {"path": entry["path"], "bytes": path.stat().st_size,
            "sha256": actual, "publisher_git_blob": entry["git_blob"],
            "verified_as": verified_as, "publisher_content_digest": expected}


def memory_observation():
    values = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, _, val = line.partition(":")
        if key in ("MemTotal", "MemAvailable"):
            values[key] = int(val.split()[0]) * 1024
    available = values.get("MemAvailable", 0)
    for limit_path, current_path in (
        ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory.current"),
        ("/sys/fs/cgroup/memory/memory.limit_in_bytes", "/sys/fs/cgroup/memory/memory.usage_in_bytes"),
    ):
        try:
            limit = Path(limit_path).read_text().strip()
            if limit != "max":
                limit, current = int(limit), int(Path(current_path).read_text().strip())
                if limit < (1 << 60):
                    values.update(cgroup_limit_bytes=limit, cgroup_current_bytes=current)
                    available = min(available, max(0, limit - current))
                    break
        except (OSError, ValueError):
            pass
    values["available_within_limit_bytes"] = available
    return values


def open_journal(path):
    db = sqlite3.connect(path, timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS calls (id TEXT PRIMARY KEY, receipt TEXT NOT NULL)")
    return db


def reserve_call(path, call_id, schedule, protocol_sha256):
    """Reserve once, in frozen order. Crashes and errors consume their slot."""
    allowed = [row["call_id"] for row in schedule]
    if call_id not in allowed or len(allowed) != 4 or len(set(allowed)) != 4:
        raise ValueError("Only the four frozen call IDs are allowed")
    with open_journal(path) as db:
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute("SELECT receipt FROM calls WHERE id=?", (call_id,)).fetchone()
        if prior:
            prior = json.loads(prior[0])
            if prior["protocol_sha256"] != protocol_sha256:
                raise ValueError("Journal belongs to a different frozen protocol")
            return False, prior
        used = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0]
        if used >= 4 or allowed[used] != call_id:
            raise ValueError("Four-call budget or frozen order would be exceeded")
        row = schedule[used]
        receipt = {**row, "protocol_sha256": protocol_sha256,
                   "status": "reserved", "reserved_at_utc": utc_now()}
        db.execute("INSERT INTO calls VALUES (?, ?)", (call_id, json_bytes(receipt).decode()))
        return True, receipt


def finish_call(path, receipt):
    with open_journal(path) as db:
        changed = db.execute("UPDATE calls SET receipt=? WHERE id=?",
                             (json_bytes(receipt).decode(), receipt["call_id"])).rowcount
        if changed != 1:
            raise RuntimeError("A completed call must have one prior reservation")


def read_calls(path):
    with open_journal(path) as db:
        return [json.loads(row[0]) for row in db.execute("SELECT receipt FROM calls ORDER BY id")]
