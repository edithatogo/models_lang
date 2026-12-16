"""Reviewed finite bootstrap embedded in each approval-required HF Job payload.

The generated payload replaces SOURCE_COMMIT, FILES and CANDIDATE literals.
No network call occurs on import. Every execution requires an external approval.
"""

import hashlib
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.request import Request, urlopen

SOURCE_COMMIT = "REPLACED_BY_PAYLOAD_GENERATOR"
FILES = []
CANDIDATE = "REPLACED_BY_PAYLOAD_GENERATOR"
BASE = "https://raw.githubusercontent.com/edithatogo/models_lang/"
INTERNAL_SECONDS = 1680


def _deadline(_signal, _frame):
    raise TimeoutError("Bootstrap-wide 28-minute deadline reached")


def checkpoint_artifact(root, stage, error):
    """Recover completed responses after forced termination without another call."""
    checkpoint = root / "native-canary-checkpoint.json"
    if not checkpoint.exists():
        return []
    if checkpoint.stat().st_size > 1000000:
        raise ValueError("Checkpoint exceeds the decoded byte limit")
    record = json.loads(checkpoint.read_bytes())
    record["status"] = "interrupted"
    record["checkpoint_recovered_at_utc"] = datetime.now(timezone.utc).isoformat()
    record["interruption"] = {"stage": stage, "error": error, "checkpoint_recovered": True}
    for row in record["records"]:
        if row["status"] == "in_progress":
            row["status"] = "unknown_after_interruption"
            row["error"] = {"type": "Interrupted", "message": "Native outcome not observed; no retry."}
    sys.path.insert(0, str(root))
    from native_job import artifact_lines
    return artifact_lines(record)


def main():
    started = time.monotonic()
    deadline_epoch = time.time() + INTERNAL_SECONDS
    root = Path("/tmp/native-decision-canary-job")
    log = root / "setup-and-runtime.log"
    stage = "source_verification"
    artifact = []
    process = None
    error = None
    signal.signal(signal.SIGALRM, _deadline)
    signal.alarm(INTERNAL_SECONDS)
    try:
        if len(SOURCE_COMMIT) != 40 or not FILES or CANDIDATE not in {"elephant", "nemotron", "mammoth"}:
            raise ValueError("A concrete reviewed payload is required")
        root.mkdir(exist_ok=False)
        os.environ.update(CANARY_SOURCE_REVISION=SOURCE_COMMIT,
                          CANARY_DEADLINE_EPOCH=str(deadline_epoch),
                          HF_HUB_DISABLE_IMPLICIT_TOKEN="1", HF_HUB_DISABLE_PROGRESS_BARS="1",
                          TQDM_DISABLE="1", TRANSFORMERS_VERBOSITY="error",
                          PIP_DISABLE_PIP_VERSION_CHECK="1", PYTHONUNBUFFERED="1")
        for item in FILES:
            target = root / item["local_path"]
            if not target.resolve().is_relative_to(root.resolve()):
                raise ValueError("Source path escapes isolated job directory")
            url = BASE + SOURCE_COMMIT + "/" + item["repository_path"]
            with urlopen(Request(url, headers={"User-Agent": "pinned-native-canary"}), timeout=30) as response:
                data = response.read(2000001)
            if len(data) > 2000000 or len(data) != item["bytes"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
                raise ValueError("Immutable source mismatch: " + item["local_path"])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        remaining = lambda: max(1, int(INTERNAL_SECONDS - (time.monotonic() - started) - 8))
        stage = "hash_locked_wheel_install"
        with log.open("ab") as stream:
            process = subprocess.Popen([sys.executable, "-m", "pip", "install", "--quiet",
                "--disable-pip-version-check", "--no-cache-dir", "--no-deps", "--only-binary=:all:",
                "--require-hashes", "-r", str(root / "requirements.lock")],
                cwd=root, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            code = process.wait(timeout=min(600, remaining()))
            if code:
                raise RuntimeError("Pinned wheel installation failed with exit " + str(code))
            process = None
            stage = "dependency_consistency_check"
            process = subprocess.Popen([sys.executable, "-m", "pip", "check"], cwd=root,
                stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            code = process.wait(timeout=min(90, remaining()))
            if code:
                raise RuntimeError("Installed dependency consistency check failed with exit " + str(code))
            process = None
            stage = "native_canary"
            process = subprocess.Popen([sys.executable, str(root / "native_job.py")], cwd=root,
                stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            code = process.wait(timeout=remaining())
            process = None
            if code:
                raise RuntimeError("Native job returned exit " + str(code))
            stage = "complete"
    except Exception as exc:
        error = {"type": type(exc).__name__, "message": str(exc)[:1200]}
    finally:
        signal.alarm(0)
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)
        tail = ""
        if log.exists():
            with log.open("rb") as stream:
                stream.seek(max(0, log.stat().st_size - 2400))
                tail = stream.read().decode("utf-8", errors="replace")[-1200:]
            with log.open("r", errors="replace") as stream:
                for line in stream:
                    if line.startswith('{"kind":"native_canary_artifact"'):
                        if len(line.encode()) > 3900:
                            raise ValueError("Artifact line exceeds retrieval bound")
                        artifact.append(line.rstrip("\n"))
                        if sum(len(row.encode()) + 1 for row in artifact) > 60000:
                            raise ValueError("Artifact exceeds retrieval bound")
        if artifact:
            try:
                chunks = [json.loads(line) for line in artifact]
                complete = (len(chunks) == chunks[0]["total"] and
                    sorted(row["index"] for row in chunks) == list(range(len(chunks))) and
                    all(row["total"] == len(chunks) and row["sha256"] == chunks[0]["sha256"] for row in chunks))
            except (ValueError, KeyError, TypeError):
                complete = False
            if not complete:
                artifact = []
                error = error or {"type": "IncompleteArtifact", "message": "Recovering the last atomic checkpoint."}
        checkpoint_recovered = False
        if not artifact:
            error = error or {"type": "MissingArtifact", "message": "No complete native log artifact was retained."}
            try:
                artifact = checkpoint_artifact(root, stage, error)
                checkpoint_recovered = bool(artifact)
            except Exception as exc:
                error = {"type": type(exc).__name__, "message": str(exc)[:1200]}
        receipt = {"kind": "native_canary_bootstrap", "candidate": CANDIDATE,
            "source_commit": SOURCE_COMMIT, "stage": stage, "error": error,
            "elapsed_seconds": round(time.monotonic() - started, 3),
            "native_artifact_present": bool(artifact),
            "checkpoint_recovered": checkpoint_recovered,
            "inference_status": "read_native_artifact" if artifact else "unknown_if_native_stage_entered",
            "diagnostic_tail": tail if error else None, "paid_authorization": "external_operator_required"}
        line = json.dumps(receipt, separators=(",", ":"))
        while len(line.encode()) > 3500:
            receipt["diagnostic_tail"] = (receipt["diagnostic_tail"] or "")[-400:]
            if receipt["error"]:
                receipt["error"]["message"] = receipt["error"]["message"][:200]
            line = json.dumps(receipt, separators=(",", ":"))
        print(line, flush=True)
        for line in artifact:
            print(line, flush=True)
    return 1 if error or not artifact else 0


if __name__ == "__main__":
    raise SystemExit(main())
