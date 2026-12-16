"""Write concrete HF Job arguments for review; never submit jobs."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "conductor/tracks/local-model-qualification_20261108/evidence/pinned-native-canaries-20261216"


def build(candidate, source_commit):
    if candidate not in {"elephant", "nemotron", "mammoth"} or not re.fullmatch(r"[0-9a-f]{40}", source_commit):
        raise ValueError("Use a known candidate and an immutable Git commit")
    config_path = ROOT / "jobs" / candidate / "job-config.json"
    spec = json.loads(config_path.read_text())
    mapping = {"native_job.py": "jobs/native_job.py", "canary_core.py": "canary_core.py",
               "protocol.json": "jobs/protocol.json", "requirements.lock": f"jobs/{candidate}/requirements.lock"}
    if spec["family"] == "base_qev":
        mapping.update({row["path"]: "elephant/" + row["path"] for row in spec["source_files"]
                        if row["path"].startswith("qev/")})
    files = []
    for row in spec["source_files"]:
        relative = mapping[row["path"]]
        data = (ROOT / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError("Reviewed job source changed: " + relative)
        files.append({"local_path": row["path"], "repository_path": PREFIX + "/" + relative,
                      "sha256": row["sha256"], "bytes": len(data)})
    data = config_path.read_bytes()
    files.append({"local_path": "job-config.json", "repository_path": PREFIX + f"/jobs/{candidate}/job-config.json",
                  "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)})
    bootstrap = (ROOT / "jobs/bootstrap.py").read_text()
    bootstrap = bootstrap.replace('SOURCE_COMMIT = "REPLACED_BY_PAYLOAD_GENERATOR"', "SOURCE_COMMIT = " + repr(source_commit), 1)
    bootstrap = bootstrap.replace("FILES = []", "FILES = " + repr(files), 1)
    bootstrap = bootstrap.replace('CANDIDATE = "REPLACED_BY_PAYLOAD_GENERATOR"', "CANDIDATE = " + repr(candidate), 1)
    compile(bootstrap, "frozen-bootstrap", "exec")
    return {"namespace": "edithatogo", "arch": "amd64", "image": spec["runtime_image"],
            "flavor": "a100-large", "timeout": 1800, "schedulingTimeoutSeconds": 300,
            "forwardHfToken": False, "waitSeconds": 0,
            "labels": {"purpose": "native-decision-canary", "candidate": candidate, "experiment": "a100-20261216-v1"},
            "command": ["python", "-c", bootstrap]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    for candidate in ["elephant", "nemotron", "mammoth"]:
        path = ROOT / "jobs" / candidate / "hf-job-payload.json"
        with path.open("x") as stream:
            json.dump(build(candidate, args.source_commit), stream, indent=2)
            stream.write("\n")
        print(candidate, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
