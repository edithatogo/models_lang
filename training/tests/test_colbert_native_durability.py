"""Offline controller checks; never import a model runtime or acquire assets."""
import json
import importlib
import hashlib
import io
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest


ROOT = Path(__file__).resolve().parents[2]


def api(name):
    function = getattr(importlib.import_module("training.mem0.colbert_native_durability"), name, None)
    assert callable(function), f"missing controller behavior: {name}"
    return function


def invoke(*arguments, root=ROOT):
    return subprocess.run(
        [sys.executable, "-B", "-m", "training.mem0.colbert_native_durability", *arguments],
        cwd=root, capture_output=True, text=True, timeout=10,
    )


def git_at(root, *arguments):
    return subprocess.check_output(["git", "-c", "commit.gpgsign=false", "-C", str(root), *arguments], text=True).strip()


def authored_checkout(root, *, unresolved=True, include_tests=False):
    """Actual local Git history, inert pins and no claimed human receiving."""
    module = importlib.import_module("training.mem0.colbert_native_durability")
    root.mkdir(parents=True, exist_ok=True)
    names = list(module.SOURCE_PATHS)
    if include_tests:
        names.append("training/tests/test_colbert_native_durability.py")
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / name).read_bytes())
    condition_path = root / module.CONDITION_PATH
    condition = json.loads(condition_path.read_bytes())
    condition.update(execution_enabled=False, activation=None)
    condition_path.write_text(json.dumps(condition))
    path = root / module.SOURCES_PATH
    source = json.loads(path.read_bytes())
    for asset in source["model"]["assets"]:
        if asset["sha256"] is None:
            asset["sha256"] = hashlib.sha256(("inert non-payload pin:" + asset["path"]).encode()).hexdigest()
    wheels = []
    for package in ("pip", "pylate", "torch", "fast-plaid", "sentence-transformers", "transformers", "numpy"):
        version = "1.0+cpu" if package == "torch" else "1.0"
        filename = package.replace("-", "_") + "-" + version + "-py3-none-any.whl"
        wheels.append({"package": package, "version": version, "filename": filename, "bytes": 1,
                       "sha256": "a" * 64, "url": "https://files.pythonhosted.org/packages/" + filename})
    source["runtime"].update(status="frozen", wheels=wheels, missing=[])
    if unresolved:
        source["model"]["assets"][0]["sha256"] = None
        source["runtime"].update(status="unresolved", wheels=[], missing=["explicit_inert_missing_closure"])
    path.write_text(json.dumps(source))
    git_at(root, "init", "-q")
    git_at(root, "config", "user.name", "Inert fixture")
    git_at(root, "config", "user.email", "fixture@example.invalid")
    git_at(root, "add", ".")
    git_at(root, "commit", "-qm", "Authored held source fixture; no actual receiving")
    return root


def activate_authored_checkout(root):
    module = importlib.import_module("training.mem0.colbert_native_durability")
    source, tree = git_at(root, "rev-parse", "HEAD"), git_at(root, "rev-parse", "HEAD^{tree}")
    path = root / module.CONDITION_PATH
    condition = json.loads(path.read_bytes())
    condition.update(execution_enabled=True, activation={"received_source_revision": source,
        "received_source_tree": tree, "files": {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                                               for name in module.SOURCE_PATHS}})
    path.write_text(json.dumps(condition))
    git_at(root, "add", ".")
    git_at(root, "commit", "-qm", "Authored activation fixture; no execution or approval")
    return condition


@pytest.fixture
def held_checkout(tmp_path):
    return authored_checkout(tmp_path / "held-source")


def test_plan_keeps_native_execution_held_and_preserves_frozen_workload(held_checkout):
    result = invoke("plan", root=held_checkout)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["execution_enabled"] is False
    assert report["native_execution"] is False
    assert report["documents"] == 5
    assert report["queries"] == 10
    assert report["phases"] == ["seed", "reopen", "replace", "delete_one",
                                 "interrupt_update", "recover", "delete_all"]
    assert report["planned_searches"] == 60
    assert report["task_qualified"] is False
    assert "source_not_activated" in report["blockers"]


def test_held_execute_creates_no_work_directory(tmp_path, held_checkout):
    work = tmp_path / "native-evidence"
    result = invoke("execute", "--work", str(work), root=held_checkout)
    assert result.returncode != 0
    assert "execution is held" in result.stderr
    assert not work.exists()


@pytest.mark.parametrize("change", ["memory", "spend", "phases", "flag_type", "scope"])
def test_condition_refuses_broader_or_ambiguous_execution(change, tmp_path):
    path = ROOT / "training/mem0/colbert_native_condition.json"
    value = json.loads(path.read_bytes())
    if change == "memory":
        value["limits"]["memory_max_bytes"] *= 2
    elif change == "spend":
        value["maximum_spend_usd"] = 1
    elif change == "phases":
        value["phases"].pop()
    elif change == "flag_type":
        value["execution_enabled"] = "false"
    else:
        value["scope"] = "production"
    changed = tmp_path / "condition.json"
    changed.write_text(json.dumps(value))
    with pytest.raises(ValueError):
        api("read_condition")(changed)


def test_fixture_requires_all_original_bytes(tmp_path):
    documents, queries = api("fixtures")(ROOT)
    assert len(documents) == 5 and len(queries) == 10
    assert {q["positive_id"] for q in queries} == {d["id"] for d in documents}
    for name in ("sidecar_documents.jsonl", "retrieval_triplets.jsonl"):
        relative = Path("training/mem0/datasets/bootstrap") / name
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / relative).read_bytes())
    (tmp_path / relative).write_bytes((tmp_path / relative).read_bytes() + b"\n")
    with pytest.raises(ValueError, match="fixture"):
        api("fixtures")(tmp_path)


def test_source_lock_keeps_missing_hashes_and_cpu_closure_unresolved(held_checkout):
    value = json.loads((held_checkout / "training/mem0/colbert_native_sources.json").read_bytes())
    blockers = api("source_blockers")(value)
    assert "cpu_runtime_lock_unresolved" in blockers
    assert "model_asset_sha256_unresolved" in blockers
    with pytest.raises(ValueError, match="unresolved"):
        api("require_sources")(value)


@pytest.mark.parametrize("change", ["duplicate", "foreign", "nonfinite", "stale_text", "wrong_metadata"])
def test_native_search_receipt_rejects_invalid_or_stale_results(change):
    documents = [{"id": "one", "text": "current text", "metadata": {"source": "fixture"}}]
    rows = [{"id": "one", "score": 0.125, "text": "current text", "metadata": {"source": "fixture"}}]
    if change == "duplicate":
        rows *= 2
    elif change == "foreign":
        rows[0]["id"] = "orphan"
    elif change == "nonfinite":
        rows[0]["score"] = math.nan
    elif change == "stale_text":
        rows[0]["text"] = "old text"
    else:
        rows[0]["metadata"] = {}
    with pytest.raises(ValueError):
        api("validate_results")(rows, documents)


def test_result_validation_has_no_rank_quality_requirement():
    docs = [{"id": "one", "text": "current", "metadata": {}}]
    assert api("validate_results")([{"id": "one", "score": -7.0, "text": "current", "metadata": {}}], docs) is None
    assert api("validate_results")([], []) is None


def test_evidence_writer_never_replaces_an_original(tmp_path):
    output = tmp_path / "receipt.json"
    api("write_original")(output, {"status": "failed"})
    before = output.read_bytes()
    with pytest.raises(FileExistsError):
        api("write_original")(output, {"status": "passed"})
    assert output.read_bytes() == before
    with pytest.raises(ValueError):
        api("write_original")(tmp_path / "invalid.json", {"score": math.inf})
    assert not (tmp_path / "invalid.json").exists()


def test_interrupted_finalization_retains_every_phase_and_search_slot(tmp_path):
    phase = tmp_path / "seed"
    phase.mkdir()
    (phase / "started.json").write_text('{"phase":"seed"}')
    (phase / "query-00.request.json").write_text('{"query_id":"timezone-query-1"}')
    report = api("summarize")(tmp_path)
    assert report["status"] == "failed"
    assert len(report["phases"]) == 7
    assert report["phases"][0]["status"] == "interrupted"
    assert report["phases"][1]["status"] == "not_attempted"
    assert report["planned_searches"] == 60
    assert report["observed_searches"] == 0
    assert report["interrupted_searches"] == 1
    assert report["unattempted_searches"] == 59
    assert report["task_qualified"] is False


@pytest.fixture
def inert_sidecar(tmp_path, monkeypatch):
    """Real sidecar transactions; only the external model/index engine is inert."""
    sys.path.insert(0, str(ROOT / "training/mem0"))
    import lfm2_colbert_sidecar as sidecar

    class Model:
        tokenizer = SimpleNamespace(pad_token="pad")

        def encode(self, texts, **kwargs):
            return texts

    class Index:
        def __init__(self, index_folder, index_name, override):
            self.path = Path(index_folder) / index_name / "inert-index.json"
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if override or not self.path.exists():
                self.path.write_text("{}")

        def add_documents(self, documents_ids, documents_embeddings):
            values = json.loads(self.path.read_bytes())
            values.update(zip(documents_ids, documents_embeddings, strict=True))
            self.path.write_text(json.dumps(values))

    class Retriever:
        def __init__(self, index):
            self.index = index

        def retrieve(self, queries_embeddings, k):
            identities = sorted(json.loads(self.index.path.read_bytes()))
            return [[{"id": value, "score": float(i)} for i, value in enumerate(identities[:k])]]

    monkeypatch.setitem(sys.modules, "pylate", SimpleNamespace(
        models=SimpleNamespace(ColBERT=lambda **kwargs: Model()),
        indexes=SimpleNamespace(PLAID=Index), retrieve=SimpleNamespace(ColBERT=Retriever)))
    config = sidecar.SidecarConfig(model_revision="9d727d7964d3e4fd093a0f01c7287ae814264e31",
                                  metadata_path=tmp_path / "state/documents.jsonl",
                                  index_folder=tmp_path / "state/index", batch_size=1)
    return sidecar, config


def test_fixed_scenario_checks_native_state_and_recovers_only_committed_documents(inert_sidecar, tmp_path, monkeypatch):
    sidecar, config = inert_sidecar
    module = importlib.import_module("training.mem0.colbert_native_durability")
    function = api("exercise_phase")
    documents, queries = api("fixtures")(ROOT)
    evidence = tmp_path / "evidence"
    for phase in ("seed", "reopen", "replace", "delete_one"):
        adapter = sidecar.PylateColbertAdapter(config)
        try:
            function(phase, adapter, documents, queries, evidence / phase)
        finally:
            adapter.close()
    assert len(json.loads((config.index_folder / config.index_name / "inert-index.json").read_bytes())) == 4

    def interrupted():
        raise SystemExit(23)

    monkeypatch.setattr(module, "wait_for_interruption", interrupted)
    adapter = sidecar.PylateColbertAdapter(config)
    try:
        with pytest.raises(SystemExit):
            function("interrupt_update", adapter, documents, queries, evidence / "interrupt_update")
        assert adapter.count() == 4
        assert len(json.loads((config.index_folder / config.index_name / "inert-index.json").read_bytes())) == 5
        assert (config.index_folder / ".sidecar-dirty").is_file()
        receipt = json.loads((evidence / "interrupt_update/native-add-returned.json").read_bytes())
        assert receipt["metadata_commit_started"] is False
        assert receipt["native_index_add_returned"] is True
    finally:
        adapter.close()

    for phase in ("recover", "delete_all"):
        adapter = sidecar.PylateColbertAdapter(config)
        try:
            function(phase, adapter, documents, queries, evidence / phase)
        finally:
            adapter.close()
    assert config.metadata_path.read_bytes() == b""
    assert not (config.index_folder / ".sidecar-dirty").exists()
    assert len(list(evidence.glob("*/query-*.response.json"))) == 60
    assert json.loads((evidence / "recover/finished.json").read_bytes())["ordinary_search_rejected"] is True
    assert json.loads((evidence / "delete_all/query-00.response.json").read_bytes())["rows"] == []


def test_reopen_compares_original_order_and_scores_without_quality_labels(tmp_path):
    left = [{"id": "a", "score": 0.25}, {"id": "b", "score": -2.0}]
    api("verify_reopen")(left, [dict(row) for row in left])
    with pytest.raises(ValueError, match="reopen"):
        api("verify_reopen")(left, list(reversed(left)))
    changed = [dict(row) for row in left]
    changed[0]["score"] = 0.5
    with pytest.raises(ValueError, match="reopen"):
        api("verify_reopen")(left, changed)


def github_values():
    event = {"repository": {"full_name": "edithatogo/models_lang", "id": 1255096671,
                             "private": False, "visibility": "public"}, "inputs": {"execute_native": "true"}}
    env = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch",
           "GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_REPOSITORY_ID": "1255096671",
           "GITHUB_REF": "refs/heads/main", "GITHUB_RUN_ATTEMPT": "1", "GITHUB_RUN_ID": "1234",
           "GITHUB_SHA": "a" * 40, "RUNNER_ENVIRONMENT": "github-hosted", "COLBERT_RUNNER_LABEL": "ubuntu-24.04",
           "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/.github/workflows/colbert-native-durability.yml@refs/heads/main"}
    return event, env


@pytest.mark.parametrize("change", ["none", "private", "branch", "rerun", "input_string", "runner", "sha"])
def test_native_context_requires_exact_public_main_manual_first_attempt(change):
    event, env = github_values()
    if change == "private":
        event["repository"]["private"] = True
    elif change == "branch":
        env["GITHUB_REF"] = "refs/heads/proposal"
    elif change == "rerun":
        env["GITHUB_RUN_ATTEMPT"] = "2"
    elif change == "input_string":
        event["inputs"]["execute_native"] = "false"
    elif change == "runner":
        env["RUNNER_ENVIRONMENT"] = "self-hosted"
    elif change == "sha":
        env["GITHUB_SHA"] = "b" * 40
    if change == "none":
        result = api("github_context")(event, env, "a" * 40)
        assert result["source_revision"] == "a" * 40
        assert result["maximum_spend_usd"] == 0
    else:
        with pytest.raises(ValueError):
            api("github_context")(event, env, "a" * 40)


def test_source_activation_uses_real_git_ancestor_tree_and_unchanged_collector(tmp_path):
    module = importlib.import_module("training.mem0.colbert_native_durability")
    verify = api("verify_activation")
    paths = module.SOURCE_PATHS
    for required in ("training/mem0/lfm2_colbert_sidecar.py", "training/mem0/colbert_native_durability.py",
                     "training/decision_models/probe_public_cpu.py", "training/mem0/colbert_native_sources.json"):
        assert required in paths
    authored_checkout(tmp_path, unresolved=False)
    source = git_at(tmp_path, "rev-parse", "HEAD")
    value = activate_authored_checkout(tmp_path)
    assert verify(value, tmp_path)["received_source_revision"] == source
    helper = tmp_path / "training/mem0/lfm2_colbert_sidecar.py"
    helper.write_bytes(helper.read_bytes() + b"\n# changed helper\n")
    with pytest.raises(ValueError, match="source"):
        verify(value, tmp_path)
    git_at(tmp_path, "checkout", "--", "training/mem0/lfm2_colbert_sidecar.py")
    value["activation"]["received_source_tree"] = "0" * 40
    with pytest.raises(ValueError):
        verify(value, tmp_path)


@pytest.mark.parametrize("data,expected_size,expected_digest", [
    (b"abc", 3, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
    (b"abcd", 3, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
    (b"ab", 3, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
    (b"abc", 3, "0" * 64),
])
def test_verified_asset_stream_has_exact_bound_and_digest(data, expected_size, expected_digest, tmp_path):
    target = tmp_path / "asset.bin"
    expectation = {"bytes": expected_size, "sha256": expected_digest}
    if data == b"abc" and expected_digest.startswith("ba78"):
        api("copy_verified")(io.BytesIO(data), target, expectation, time.monotonic() + 2)
        assert target.read_bytes() == b"abc"
    else:
        with pytest.raises(ValueError):
            api("copy_verified")(io.BytesIO(data), target, expectation, time.monotonic() + 2)
        assert not target.exists()


def test_expired_acquisition_never_writes_destination(tmp_path):
    target = tmp_path / "asset.bin"
    with pytest.raises(TimeoutError):
        api("copy_verified")(io.BytesIO(b"abc"), target, {"bytes": 3, "sha256": "0" * 64}, time.monotonic() - 1)
    assert not target.exists()


def test_service_launch_is_fixed_cpu_isolated_and_bounded(tmp_path):
    command = api("service_command")("colbert-1234-1.service", tmp_path, ROOT, Path(sys.executable), 1001)
    properties = {item.split("=", 2)[1]: item.split("=", 2)[2]
                  for item in command if item.startswith("--property=")}
    assert properties["PrivateNetwork"] == "yes"
    assert properties["MemoryMax"] == "6442450944"
    assert properties["MemorySwapMax"] == "0"
    assert properties["CPUQuota"] == "300%"
    assert properties["KillMode"] == "control-group"
    assert properties["ReadWritePaths"] == str(tmp_path)
    assert command[-4:] == ["worker", "--work", str(tmp_path), "--native"]


@pytest.mark.parametrize("change", ["empty", "duplicate", "cuda", "redirect", "no_hash"])
def test_declaring_runtime_frozen_cannot_remove_missing_or_non_cpu_lock_gate(change):
    value = json.loads((ROOT / "training/mem0/colbert_native_sources.json").read_bytes())
    for asset in value["model"]["assets"]:
        if asset["sha256"] is None:
            asset["sha256"] = "a" * 64  # Inert validation input, never downloaded.
    packages = ("pylate", "torch", "fast-plaid", "sentence-transformers", "transformers", "numpy", "pip")
    wheels = [{"package": name, "version": "1.0+cpu" if name == "torch" else "1.0",
               "filename": name.replace("-", "_") + "-1.0-py3-none-any.whl", "bytes": 1,
               "sha256": "b" * 64, "url": ""}
              for name in packages]
    wheels[1]["filename"] = "torch-1.0+cpu-py3-none-any.whl"
    for row in wheels:
        row["url"] = "https://files.pythonhosted.org/packages/" + row["filename"]
    if change == "empty":
        wheels = []
    elif change == "duplicate":
        wheels.append(wheels[0])
    elif change == "cuda":
        wheels[1]["version"] = "1.0+cu128"
        wheels[1]["filename"] = "torch-1.0+cu128-py3-none-any.whl"
        wheels[1]["url"] = "https://files.pythonhosted.org/packages/" + wheels[1]["filename"]
    elif change == "redirect":
        wheels[0]["url"] = "https://example.invalid/not-reviewed.whl"
    elif change == "no_hash":
        wheels[0]["sha256"] = None
    value["runtime"].update(status="frozen", wheels=wheels, missing=[])
    with pytest.raises(ValueError):
        api("require_sources")(value)


def inert_phase_command(directory, phase, behavior):
    code = (
        "import json,os,pathlib,time\n"
        f"p=pathlib.Path({str(directory)!r}); p.mkdir(parents=True)\n"
        f"phase={phase!r}\n"
        "(p/'started.json').write_text(json.dumps({'phase':phase,'pid':os.getpid()}))\n"
    )
    if behavior == "complete":
        code += "(p/'finished.json').write_text(json.dumps({'phase':phase,'status':'completed'}))\n"
    elif behavior in ("interrupt", "wrong_pid"):
        marker_pid = "os.getpid()" if behavior == "interrupt" else "1"
        code += ("(p/'native-add-returned.json').write_text(json.dumps({"
                 f"'phase':phase,'pid':{marker_pid},'native_index_add_returned':True,"
                 "'metadata_commit_started':False,'committed_document_count':4,"
                 "'uncommitted_document_id':'timezone-fact-1', 'metadata_sha256':'" + "a" * 64 + "'}))\n")
        code += "time.sleep(30)\n"
    else:
        code += "time.sleep(30)\n"
    return [sys.executable, "-c", code]


def test_real_inert_process_completes_and_cleanup_is_observed(tmp_path):
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    phase = "seed"
    result = api("supervise_phase")(inert_phase_command(evidence / phase, phase, "complete"),
                                    evidence, phase, time.monotonic() + 3)
    assert result["exit_code"] == 0
    assert result["process_group_empty"] is True


@pytest.mark.parametrize("behavior", ["interrupt", "wrong_pid", "timeout"])
def test_real_inert_interruption_requires_owned_after_add_witness(tmp_path, behavior):
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    phase = "interrupt_update"
    result = api("supervise_phase")(inert_phase_command(evidence / phase, phase, behavior),
                                    evidence, phase, time.monotonic() + (3 if behavior == "interrupt" else 0.3))
    assert result["process_group_empty"] is True
    assert result["exit_code"] != 0
    receipt = json.loads((evidence / phase / "finished.json").read_bytes())
    assert receipt["status"] == ("interrupted_as_planned" if behavior == "interrupt" else "failed")


@pytest.mark.parametrize("change", ["none", "peak_missing", "oom", "swap", "no_alive", "cleanup_unknown"])
def test_terminal_acceptance_requires_alive_kernel_peak_and_confirmed_cleanup(change):
    terminal = {"memory_peak_bytes": 1000, "memory_current_bytes": 500, "memory_max_bytes": 6442450944,
                "swap_current_bytes": 0, "swap_max_bytes": 0, "memory_events": {"oom": 0, "oom_kill": 0},
                "alive_worker_observed": True, "hierarchy_accounting_complete": True,
                "cpu_max": "300000 100000", "pids_max": 128, "pids_current": 1}
    cleanup = {"confirmed": True}
    if change == "peak_missing":
        terminal["memory_peak_bytes"] = None
    elif change == "oom":
        terminal["memory_events"]["oom"] = 1
    elif change == "swap":
        terminal["swap_current_bytes"] = 1
    elif change == "no_alive":
        terminal["alive_worker_observed"] = False
    elif change == "cleanup_unknown":
        cleanup["confirmed"] = False
    if change == "none":
        api("validate_terminal")(terminal, cleanup)
    else:
        with pytest.raises(ValueError):
            api("validate_terminal")(terminal, cleanup)


@pytest.mark.parametrize("command", ["prepare", "worker", "phase"])
def test_internal_native_entry_cannot_bypass_held_source(command, tmp_path, held_checkout):
    result = subprocess.run([sys.executable, "-m", "training.mem0.colbert_native_durability", command,
                             "--work", str(tmp_path / "must-not-exist"), "--native", *(
                                 ["--phase", "seed"] if command == "phase" else [])],
                            cwd=held_checkout, capture_output=True, text=True, timeout=5)
    assert result.returncode == 2
    assert "held" in result.stderr.lower()
    assert not (tmp_path / "must-not-exist").exists()


def test_preparation_service_uses_same_kernel_caps_and_native_disables_network(tmp_path):
    command = api("service_command")("colbert-1234-1-prepare.service", tmp_path, ROOT,
                                      Path(sys.executable), 1001, stage="prepare")
    assert "--property=PrivateNetwork=no" in command
    assert "--property=MemoryMax=6442450944" in command
    assert "--property=MemorySwapMax=0" in command
    assert command[-4:] == ["prepare", "--work", str(tmp_path), "--native"]


def test_acquired_assets_require_all_bytes_and_no_additional_code(tmp_path):
    asset = tmp_path / "config.json"
    asset.write_bytes(b"{}\n")
    assets = [{"path": "config.json", "bytes": 3, "sha256": hashlib.sha256(asset.read_bytes()).hexdigest()}]
    assert api("verify_assets")(tmp_path, assets)[0]["sha256"] == assets[0]["sha256"]
    (tmp_path / "unexpected.py").write_text("raise Exception('unexpected source')\n")
    with pytest.raises(ValueError):
        api("verify_assets")(tmp_path, assets)
    (tmp_path / "unexpected.py").unlink()
    asset.write_bytes(b"[]\n")
    with pytest.raises(ValueError):
        api("verify_assets")(tmp_path, assets)


def test_runtime_distribution_witness_requires_exact_lock_and_python():
    runtime = {"wheels": [{"package": "torch", "version": "2.8.0+cpu"},
                           {"package": "pylate", "version": "1.6.0"}]}
    actual = {"python": "3.12.16", "machine": "x86_64", "system": "Linux",
              "packages": {"torch": "2.8.0+cpu", "pylate": "1.6.0"}}
    api("validate_runtime")(runtime, actual)
    actual["packages"]["torch"] = "2.8.0+cu128"
    with pytest.raises(ValueError):
        api("validate_runtime")(runtime, actual)


def test_original_archive_manifest_never_contains_weight_or_unbounded_files(tmp_path):
    (tmp_path / "response.json").write_bytes(b"{}\n")
    api("seal_evidence")(tmp_path)
    value = json.loads((tmp_path / "manifest.json").read_bytes())
    assert value["original_files"] == [{"path": "response.json", "bytes": 3,
                                        "sha256": hashlib.sha256(b"{}\n").hexdigest()}]
    assert value["contains_model_weights"] is False
    with pytest.raises(FileExistsError):
        api("seal_evidence")(tmp_path)


def unit_values(work, *, ended=False):
    unit = "colbert-1234-1.service"
    return {"Description": "colbert-native-durability:" + str(work), "User": "1001",
            "ControlGroup": "" if ended else "/system.slice/" + unit, "InvocationID": "a" * 32,
            "MemoryMax": "6442450944", "MemorySwapMax": "0", "TasksMax": "128",
            "KillMode": "control-group", "PrivateNetwork": "yes", "PrivateDevices": "yes",
            "NoNewPrivileges": "yes", "ProtectSystem": "strict", "MainPID": "0" if ended else "12345",
            "ExecStart": "argv[]=/usr/bin/env -i python -B -m training.mem0.colbert_native_durability worker --work " + str(work) + " --native ;",
            "LoadState": "loaded", "ActiveState": "active", "SubState": "exited" if ended else "running"}


def test_not_found_systemd_show_exit_one_is_read_without_launching(monkeypatch):
    module = importlib.import_module("training.mem0.colbert_native_durability")
    def absent(*_args):
        raise subprocess.CalledProcessError(1, ["systemctl", "show"], output=b"LoadState=not-found\nMainPID=0\n")
    monkeypatch.setattr(module, "systemctl", absent)
    assert api("unit_properties")("colbert-1234-1.service")["LoadState"] == "not-found"


def test_cleanup_can_identify_exited_owned_unit_after_cgroup_is_removed(tmp_path):
    values = unit_values(tmp_path, ended=True)
    api("verify_unit_identity")(values, "colbert-1234-1.service", tmp_path, 1001, "worker", "a" * 32, allow_exited=True)
    with pytest.raises(ValueError):
        api("verify_unit_identity")(values, "colbert-1234-1.service", tmp_path, 1001, "worker", "a" * 32)


@pytest.mark.parametrize("field,value", [("InvocationID", "b" * 32), ("User", "0"),
                                         ("PrivateNetwork", "no"), ("KillMode", "process"),
                                         ("MemoryMax", "infinity"), ("Description", "another run")])
def test_service_cleanup_refuses_other_identity_or_weakened_enforcement(tmp_path, field, value):
    values = unit_values(tmp_path)
    values[field] = value
    with pytest.raises(ValueError):
        api("verify_unit_identity")(values, "colbert-1234-1.service", tmp_path, 1001, "worker", "a" * 32)


def test_internal_worker_checks_kernel_caps_before_loading_or_downloading(tmp_path):
    values = {"memory.max": "6442450944", "memory.swap.max": "0", "cpu.max": "300000 100000", "pids.max": "128"}
    for name, text in values.items():
        (tmp_path / name).write_text(text + "\n")
    api("verify_kernel_caps")(tmp_path)
    (tmp_path / "memory.swap.max").write_text("max\n")
    with pytest.raises(ValueError):
        api("verify_kernel_caps")(tmp_path)


def test_logs_only_archive_round_trip_preserves_original_byte_streams(tmp_path, capsys):
    work = tmp_path / "work"
    evidence = work / "evidence"
    evidence.mkdir(parents=True)
    raw = b"original runtime stderr\r\n\x00binary byte witness\n"
    (evidence / "seed.stderr.log").write_bytes(raw)
    api("seal_evidence")(evidence)
    assert api("report_evidence")(work) == 0
    logs = tmp_path / "retrieved-job.log"
    logs.write_text("\n".join("2026-12-30T00:00:00Z " + line for line in capsys.readouterr().out.splitlines()) + "\n")
    target = tmp_path / "restored"
    api("restore_report")(logs, target)
    assert (target / "seed.stderr.log").read_bytes() == raw
    assert (target / "manifest.json").read_bytes() == (evidence / "manifest.json").read_bytes()
    with pytest.raises(FileExistsError):
        api("restore_report")(logs, target)
    logs.write_text(logs.read_text() + logs.read_text())
    with pytest.raises(ValueError):
        api("restore_report")(logs, tmp_path / "duplicate")


def test_prerequisite_stage_tests_work_on_real_authored_activation(tmp_path):
    root = authored_checkout(tmp_path / "activated", unresolved=False, include_tests=True)
    held = json.loads(invoke("plan", root=root).stdout)
    assert held["blockers"] == ["source_not_activated"]
    activate_authored_checkout(root)
    result = invoke("plan", root=root)
    assert result.returncode == 0, result.stderr
    activated = json.loads(result.stdout)
    assert activated["execution_enabled"] is True and activated["native_execution"] is False
    assert activated["blockers"] == [] and activated["planned_searches"] == 60
    selected = "plan_keeps_native or held_execute or source_lock_keeps or internal_native_entry"
    result = subprocess.run([sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q",
                             "training/tests/test_colbert_native_durability.py", "-k", selected],
                            cwd=root, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "6 passed" in result.stdout


@pytest.mark.parametrize("python_tag,abi,platform,accepted", [
    ("cp38", "abi3", "manylinux_2_17_x86_64", True),
    ("cp36", "abi3", "manylinux2010_x86_64", True),
    ("cp39", "abi3", "manylinux2014_x86_64", True),
    ("py312", "none", "any", True),
    ("cp312", "cp312", "manylinux_2_28_x86_64", True),
    ("cp312", "abi3", "linux_x86_64", True),
    ("cp313", "abi3", "manylinux_2_28_x86_64", False),
    ("cp38", "cp38", "manylinux_2_17_x86_64", False),
    ("cp312", "cp311", "manylinux_2_28_x86_64", False),
    ("py312", "abi3", "any", False),
    ("cp312", "cp312", "any", False),
    ("py313", "none", "any", False),
    ("py3", "none", "musllinux_1_2_x86_64", False),
    ("py3", "none", "manylinux_2_28_aarch64", False),
    ("cp312", "cp312", "manylinux_2_40_x86_64", False),
    ("cp312", "cp312", "win_amd64", False),
])
def test_wheel_tags_are_precise_for_fixed_cpython312_glibc_target(python_tag, abi, platform, accepted):
    assert api("supported_wheel_tag")(python_tag, abi, platform) is accepted


def test_exact_cpu_metadata_proposal_is_admissible_but_not_a_runtime_receipt():
    source = json.loads((ROOT / "training/mem0/colbert_native_sources.json").read_bytes())
    proposal = source["runtime"]["metadata_proposal"]
    assert proposal["original_status"] == "proposed_metadata_only_not_source_accepted"
    assert proposal["proposal_sha256"] == "c430531ef60808b527cf23dde99ef7869b801ae78aa45dc5ac6dcc0b4b843016"
    assert len(source["runtime"]["wheels"]) == 72
    assert sum(row["bytes"] for row in source["runtime"]["wheels"]) == 363157834
    canonical = json.dumps(source["runtime"]["wheels"], sort_keys=True, separators=(",", ":")).encode()
    assert hashlib.sha256(canonical).hexdigest() == "35e3a72531b89d8bd8ee8b75c88cd8fa76083bba989d7007cb6b62162f193cd9"
    api("validate_wheels")(source["runtime"])


@pytest.mark.parametrize("change", ["other_path", "other_host", "http", "query", "different_torch"])
def test_new_torch_host_exception_is_bound_to_exact_observed_cpu_asset(change):
    source = json.loads((ROOT / "training/mem0/colbert_native_sources.json").read_bytes())
    runtime = source["runtime"]
    torch = next(row for row in runtime["wheels"] if row["package"] == "torch")
    if change == "other_path":
        torch["url"] = torch["url"].replace("/whl/cpu/", "/other/")
    elif change == "other_host":
        torch["url"] = torch["url"].replace("download-r2.", "download-r3.")
    elif change == "http":
        torch["url"] = torch["url"].replace("https:", "http:")
    elif change == "query":
        torch["url"] += "?source=unreviewed"
    else:
        torch["sha256"] = "0" * 64
    with pytest.raises(ValueError):
        api("validate_wheels")(runtime)


def decode_captured_export(work, target, capsys):
    status = api("report_evidence")(work)
    log = target.parent / (target.name + ".log")
    log.write_text(capsys.readouterr().out)
    report = api("restore_report")(log, target)
    return status, report, json.loads((target / "manifest.json").read_bytes())


def test_interrupted_unsealed_originals_export_without_inventing_cleanup(tmp_path, capsys):
    work = tmp_path / "work"
    evidence = work / "evidence"
    (evidence / "seed").mkdir(parents=True)
    original = {"seed/started.json": b'{"phase":"seed","pid":123}\n',
                "seed/query-00.request.json": b'{"query":"inert fixture"}\n',
                "seed.stderr.log": b"original partial output\r\n\x00",
                "manifest.json.partial": b'{"interrupted_seal":'}
    for name, raw in original.items():
        (evidence / name).write_bytes(raw)
    status, receipt, manifest = decode_captured_export(work, tmp_path / "restored", capsys)
    assert status == 1 and receipt["retention_status"] == "incomplete"
    assert manifest["retention_status"] == "incomplete"
    summary = json.loads((tmp_path / "restored/summary.json").read_bytes())
    assert summary["status"] == "failed" and summary["cleanup_confirmed"] is None
    assert summary["producer_execution_status"] == "unconfirmed"
    assert summary["planned_searches"] == 60 and len(summary["phases"]) == 7
    for name, raw in original.items():
        assert (tmp_path / "restored/originals" / name).read_bytes() == raw
        assert (evidence / name).read_bytes() == raw
    assert not (evidence / "manifest.json").exists()


@pytest.mark.parametrize("kind", ["oversized_log", "total_limit", "tampered_seal"])
def test_tail_export_failures_retain_bounded_originals_or_explicit_omissions(tmp_path, capsys, kind):
    module = importlib.import_module("training.mem0.colbert_native_durability")
    work = tmp_path / "work"
    evidence = work / "evidence"
    evidence.mkdir(parents=True)
    receipt = b'{"status":"failed","error_type":"InertTailFailure"}\n'
    (evidence / "controller.failed.json").write_bytes(receipt)
    if kind == "oversized_log":
        with (evidence / "oversized.log").open("wb") as stream:
            stream.truncate(module.LIMITS["max_evidence_bytes"] + 1)
    elif kind == "total_limit":
        for index in range(5):
            with (evidence / f"bounded-{index}.log").open("wb") as stream:
                stream.truncate(7 * 1024 ** 2)
    else:
        api("seal_evidence")(evidence)
        (evidence / "changed-after-seal.json").write_bytes(b"{}\n")
    if kind != "tampered_seal":
        with pytest.raises(ValueError):
            api("seal_evidence")(evidence)
    status, report, manifest = decode_captured_export(work, tmp_path / "restored", capsys)
    assert status == 1 and report["retention_status"] == "incomplete"
    assert sum(path.stat().st_size for path in (tmp_path / "restored").rglob("*") if path.is_file()) <= module.LIMITS["max_evidence_bytes"]
    assert (tmp_path / "restored/originals/controller.failed.json").read_bytes() == receipt
    assert (evidence / "controller.failed.json").read_bytes() == receipt
    if kind != "tampered_seal":
        assert manifest["omissions"]
        for row in manifest["omissions"]:
            assert row["observed_bytes"] > 0 and row["captured_bytes"] == 0
    else:
        assert (tmp_path / "restored/originals/manifest.json").read_bytes() == (evidence / "manifest.json").read_bytes()


def test_normal_seal_reserves_manifest_bytes_inside_final_total(tmp_path):
    module = importlib.import_module("training.mem0.colbert_native_durability")
    for index in range(4):
        with (tmp_path / f"output-{index}.log").open("wb") as stream:
            stream.truncate(8 * 1024 ** 2)
    with pytest.raises(ValueError, match="reserve|bound"):
        api("seal_evidence")(tmp_path)
    assert not (tmp_path / "manifest.json").exists()


def test_partial_export_has_finite_inventory_and_nonlog_file_allowances(tmp_path, monkeypatch):
    module = importlib.import_module("training.mem0.colbert_native_durability")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    with (evidence / "oversized.json").open("wb") as stream:
        stream.truncate(module.MAX_EXPORT_FILE_BYTES + 1)
    (evidence / "small.json").write_bytes(b"{}\n")
    snapshot = api("partial_evidence")(evidence, "inert_missing_seal")
    manifest = json.loads(snapshot["manifest.json"])
    assert next(row for row in manifest["omissions"] if row["source_path"] == "oversized.json")["reason"] == "per_file_limit"
    for index in range(5):
        (evidence / f"extra-{index}.json").write_bytes(b"{}\n")
    monkeypatch.setattr(module, "MAX_INVENTORY_ENTRIES", 2)
    snapshot = api("partial_evidence")(evidence, "inert_missing_seal")
    manifest = json.loads(snapshot["manifest.json"])
    assert manifest["inventory_complete"] is False and manifest["unlisted_entry_count"] is None
    assert len(manifest["original_files"]) <= 2
    assert sum(map(len, snapshot.values())) <= module.LIMITS["max_evidence_bytes"]


def test_tag_decisions_match_packaging_target_tags_for_proposed_wheels():
    from packaging.tags import Tag, compatible_tags, cpython_tags
    from packaging.utils import parse_wheel_filename
    source = json.loads((ROOT / "training/mem0/colbert_native_sources.json").read_bytes())
    platforms = [f"manylinux_2_{minor}_x86_64" for minor in range(39, 4, -1)]
    platforms += ["manylinux1_x86_64", "manylinux2010_x86_64", "manylinux2014_x86_64", "linux_x86_64"]
    target = set(cpython_tags((3, 12), ["cp312"], platforms))
    target.update(compatible_tags((3, 12), interpreter="cp312", platforms=platforms))
    for row in source["runtime"]["wheels"]:
        _, _, _, tags = parse_wheel_filename(row["filename"])
        assert tags & target
        for tag in tags:
            assert api("supported_wheel_tag")(tag.interpreter, tag.abi, tag.platform) is (Tag(tag.interpreter, tag.abi, tag.platform) in target)
