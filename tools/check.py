"""Run source guards, active offline tests and strict package typing."""
from __future__ import annotations

import argparse
from datetime import date
import json
import os
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
CONFLICT = re.compile(r"^(?:<{7}(?: .*)?|\|{7}(?: .*)?|>{7}(?: .*)?|={7})$")
EVIDENCE = ":(glob)conductor/tracks/**/evidence/**"


def source_errors(root: Path, base_ref: str | None = None) -> list[str]:
    """Check tracked/new text and preserve existing archived evidence bytes."""
    names = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
    ).decode().split("\0")
    errors = []
    for name in sorted(set(names) - {""}):
        path = root / name
        if not path.is_file() or path.is_symlink():
            continue
        raw = path.read_bytes()
        if b"\0" in raw:
            continue
        try:
            lines = raw.decode("utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        errors.extend(
            f"{name}:{number}: unresolved merge marker"
            for number, line in enumerate(lines, 1) if CONFLICT.fullmatch(line)
        )
    if base_ref is not None:
        if not re.fullmatch(r"[0-9a-f]{40}", base_ref):
            raise ValueError("--base-ref must be a complete 40-character commit SHA")
        changed = subprocess.check_output(
            ["git", "diff", "--name-only", "-z", "--no-renames", "--diff-filter=MDT",
             base_ref, "--", EVIDENCE], cwd=root,
        ).decode().split("\0")
        errors.extend(
            f"{name}: archived evidence changed; add a new version instead"
            for name in changed if name
        )
        registry_name = "catalog/qualifications.json"
        prior_path = subprocess.check_output(
            ["git", "ls-tree", "--name-only", base_ref, "--", registry_name], cwd=root,
        ).decode().strip()
        if prior_path:
            if not (root / registry_name).is_file():
                errors.append(f"{registry_name}: existing registry removed")
            else:
                before = json.loads(subprocess.check_output(
                    ["git", "show", f"{base_ref}:{registry_name}"], cwd=root,
                ))
                after = json.loads((root / registry_name).read_bytes())
                try:
                    current = {record["record_id"]: record for record in after["records"]}
                    for record in before["records"]:
                        if current.get(record["record_id"]) != record:
                            errors.append(f"{registry_name}: historical record changed or removed: "
                                          + str(record["record_id"]))
                    if any(item not in after["invalidations"] for item in before["invalidations"]):
                        errors.append(f"{registry_name}: historical invalidation changed or removed")
                    if date.fromisoformat(after["as_of"]) < date.fromisoformat(before["as_of"]):
                        errors.append(f"{registry_name}: snapshot date moved backwards")
                except (KeyError, TypeError, ValueError) as error:
                    raise ValueError(f"{registry_name}: malformed history") from error
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", help="base commit SHA for archive immutability check")
    parser.add_argument("--source-only", action="store_true", help="run source guards only")
    args = parser.parse_args()
    try:
        errors = source_errors(ROOT, args.base_ref)
    except (ValueError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        return 1
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Source guards passed.", flush=True)
    if args.source_only:
        return 0
    intakes = sorted((ROOT / "catalog/evaluations").glob("*.json"))
    required_intakes = {"repository-standards-d03-20261229.json",
                        "repository-standards-d03-received-20261229.json"}
    missing_intakes = required_intakes - {path.name for path in intakes}
    if missing_intakes:
        print("Required consumer intakes missing: " + ", ".join(sorted(missing_intakes)),
              file=sys.stderr)
        return 1
    environment = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join((str(ROOT), str(ROOT / "src"))),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "0",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "HF_HUB_OFFLINE": "1",
        "HF_HUB_DISABLE_IMPLICIT_TOKEN": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "CUDA_VISIBLE_DEVICES": "",
    }
    commands = [
        ["-m", "models_lang_decisions.qualification", "validate", "--root", "."],
        ["-m", "models_lang_decisions.qualification", "dashboard", "--root", ".",
         "--output", "docs/qualification-status.md", "--check"],
        *[["-m", "models_lang_decisions.consumer_evaluation", "--root", ".",
           "--intake", path.relative_to(ROOT).as_posix(), "--summary"] for path in intakes],
        ["-m", "models_lang_decisions.dataset", "validate", "--root", ".",
         "--manifest", "catalog/datasets/d03-development-20261229/manifest.json"],
        ["-m", "models_lang_decisions.dataset", "validate", "--root", ".",
         "--manifest", "catalog/datasets/d03-multicandidate-development-20261229/manifest.json"],
        ["-m", "models_lang_decisions.dataset", "validate", "--root", ".",
         "--manifest", "catalog/datasets/maintenance-prompt-qualification-20261230/manifest.json"],
        ["-m", "models_lang_decisions.dataset", "validate", "--root", ".",
         "--manifest", "catalog/datasets/maintenance-prompt-qualification-20261230/adjudicated-manifest-v1.1.0.json"],
        ["-m", "pytest", "-q", "tests", "training/tests"],
        ["-m", "mypy", "--strict", "src/models_lang_decisions"],
    ]
    for command in commands:
        print("+", " ".join([sys.executable, *command]), flush=True)
        result = subprocess.run([sys.executable, *command], cwd=ROOT, env=environment)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
