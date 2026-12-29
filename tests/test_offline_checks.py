"""Regression checks for source conflict detection and historical evidence."""
from pathlib import Path
import json
import subprocess

import pytest

from tools.check import source_errors
from tools import check


def test_source_guards_preserve_archives_and_find_orphan_diff3_markers(tmp_path: Path):
    def git(*args: str) -> str:
        return subprocess.check_output(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
             *args], cwd=tmp_path, text=True,
        ).strip()

    git("init", "-q")
    evidence = tmp_path / "conductor/tracks/example/evidence/run-1/receipt.json"
    evidence.parent.mkdir(parents=True)
    evidence.write_text('{"status":"failed"}\n', encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "fictional evidence fixture")
    base = git("rev-parse", "HEAD")

    new_evidence = evidence.parent.parent / "run-2/receipt.json"
    new_evidence.parent.mkdir()
    new_evidence.write_text('{"status":"passed"}\n', encoding="utf-8")
    assert source_errors(tmp_path, base) == []

    evidence.write_text('{"status":"passed"}\n', encoding="utf-8")
    assert any("archived evidence changed" in error for error in source_errors(tmp_path, base))
    git("restore", str(evidence.relative_to(tmp_path)))
    evidence.unlink()
    assert any("archived evidence changed" in error for error in source_errors(tmp_path, base))
    git("restore", str(evidence.relative_to(tmp_path)))

    note = tmp_path / "new-note.md"
    note.write_text("A new note\n" + "|" * 7 + " stale-base\n", encoding="utf-8")
    assert source_errors(tmp_path, base) == ["new-note.md:2: unresolved merge marker"]


@pytest.mark.parametrize("changed", ["record", "removed_record", "invalidation", "date", "removed_file"])
def test_registry_history_can_grow_but_cannot_be_rewritten(tmp_path: Path, changed: str):
    def git(*args: str) -> str:
        return subprocess.check_output(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
             *args], cwd=tmp_path, text=True,
        ).strip()

    git("init", "-q")
    path = tmp_path / "catalog/qualifications.json"
    path.parent.mkdir()
    # Minimal historical objects exercise the diff guard; contract validity has
    # separate tests using full authored qualification records.
    registry = {
        "as_of": "2026-12-29", "records": [{"record_id": "old", "status": "failed"}],
        "invalidations": [{"record_id": "old", "reason": "Authored old reason"}],
    }
    path.write_text(json.dumps(registry), encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "fictional registry fixture")
    base = git("rev-parse", "HEAD")

    registry["as_of"] = "2026-12-30"
    registry["records"].append({"record_id": "new", "status": "passed"})
    registry["invalidations"].append({"record_id": "new", "reason": "Authored new reason"})
    path.write_text(json.dumps(registry), encoding="utf-8")
    assert source_errors(tmp_path, base) == []

    if changed == "record":
        registry["records"][0]["status"] = "passed"
    elif changed == "removed_record":
        del registry["records"][0]
    elif changed == "invalidation":
        registry["invalidations"][0]["reason"] = "Rewritten"
    elif changed == "date":
        registry["as_of"] = "2026-12-28"
    path.write_text(json.dumps(registry), encoding="utf-8")
    if changed == "removed_file":
        path.unlink()
    assert source_errors(tmp_path, base)


def _intake_gate_fixture(tmp_path, monkeypatch):
    catalogue = tmp_path / "catalog/evaluations"
    catalogue.mkdir(parents=True)
    names = ["repository-standards-d03-20261229.json",
             "repository-standards-d03-received-20261229.json",
             "repository-standards-d03-wave-new.json"]
    for name in names:
        (catalogue / name).write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(check, "ROOT", tmp_path)
    monkeypatch.setattr(check, "source_errors", lambda *_: [])
    monkeypatch.setattr(check.sys, "argv", ["check.py"])
    return catalogue, names


def test_offline_gate_validates_new_catalogued_intake(tmp_path, monkeypatch):
    _, names = _intake_gate_fixture(tmp_path, monkeypatch)
    commands = []
    def run(command, **_):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0)
    monkeypatch.setattr(check.subprocess, "run", run)
    assert check.main() == 0
    actual = [command[command.index("--intake") + 1]
              for command in commands if "--intake" in command]
    assert actual == ["catalog/evaluations/" + name for name in sorted(names)]
    assert all("--summary" in command for command in commands if "--intake" in command)


@pytest.mark.parametrize("missing", ["repository-standards-d03-20261229.json",
                                     "repository-standards-d03-received-20261229.json"])
def test_offline_gate_cannot_drop_preexisting_intake(tmp_path, monkeypatch, missing):
    catalogue, _ = _intake_gate_fixture(tmp_path, monkeypatch)
    (catalogue / missing).unlink()
    def unexpected_run(*_, **__):
        pytest.fail("missing required intake must stop before validation subprocesses")
    monkeypatch.setattr(check.subprocess, "run", unexpected_run)
    assert check.main() == 1


def test_offline_gate_stops_on_invalid_new_intake(tmp_path, monkeypatch):
    _, names = _intake_gate_fixture(tmp_path, monkeypatch)
    commands = []
    def run(command, **_):
        commands.append(command)
        status = 2 if "catalog/evaluations/" + names[-1] in command else 0
        return subprocess.CompletedProcess(command, status)
    monkeypatch.setattr(check.subprocess, "run", run)
    assert check.main() == 2
    assert not any("pytest" in command or "mypy" in command for command in commands)
