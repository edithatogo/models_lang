"""Receive exact vision load-only source assertions without executing them.

Local Git ancestry and retained bytes do not authenticate reviewer independence
or GitHub receiving. The separate manual context and source switches apply.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

from . import paired_decoder_load_condition as acquisition
from .freeze_paired_decoder_canary import _digest
from .paired_decoder_receipt import _object
from .runner_policy import verify_github_context
from .score_paired_decoder_native import _strict_json

ROOT = acquisition.ROOT
MODULE_PATH = "training/decision_models/paired_decoder_vision_load_condition.py"
CONDITION_PATH = "training/decision_models/paired_decoder_vision_load_condition.json"
WORKFLOW_PATH = ".github/workflows/paired-decoder-vision-load-only.yml"
PROFILE = "paired-vision-load-activation-v1"
SCOPE = "fixed_public_cpu_three_profile_vision_load_only"
MAX_REFERENCE_BYTES = 1024 * 1024
SOURCE_PATHS = (
    MODULE_PATH, CONDITION_PATH, "training/decision_models/paired_decoder_vision_admission.py",
    "training/decision_models/paired_decoder_load_condition.py",
    "training/decision_models/paired_decoder_load_condition.json",
    "training/decision_models/paired_decoder_load_only.py",
    "training/decision_models/paired_decoder_llama_adapter.py",
    "training/decision_models/paired_decoder_llama_session.py",
    "training/decision_models/paired_decoder_supervisor.py",
    "training/decision_models/paired_decoder_ledger.py",
    "training/decision_models/paired_decoder_receipt.py",
    "training/decision_models/paired_decoder_native_condition.py",
    "training/decision_models/score_paired_decoder_native.py",
    "training/decision_models/freeze_paired_decoder_canary.py",
    "training/decision_models/freeze_paired_decoder_extensions.py",
    "training/decision_models/liquid_cpu_canary.py",
    "training/decision_models/nemotron_cpu_canary.py",
    "training/decision_models/probe_public_cpu.py",
    "training/decision_models/device_inventory.py",
    "training/decision_models/runner_policy.py",
    "src/models_lang_decisions/contract.py", WORKFLOW_PATH,
)


def source_bindings() -> dict:
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in SOURCE_PATHS}


def preserved_condition_sha256(condition: dict) -> str:
    return _digest({key: value for key, value in condition.items()
                    if key not in ("execution_enabled", "received_activation")})


def helper_bindings() -> dict:
    return {name: digest for name, digest in source_bindings().items()
            if name not in (MODULE_PATH, CONDITION_PATH)}


def reference_bytes(reference: dict, label: str) -> bytes:
    _object(reference, "path sha256", label)
    name, digest = reference["path"], reference["sha256"]
    if (not isinstance(name, str) or not name or len(name) > 512 or "\\" in name
            or not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None):
        raise ValueError(label + ": relative path and exact digest required")
    relative = PurePosixPath(name)
    if (relative.is_absolute() or ".." in relative.parts or relative.as_posix() != name
            or relative.parts[:3] != ("conductor", "tracks", "qualification-system_20261229")):
        raise ValueError(label + ": qualification track path required")
    path = ROOT.joinpath(*relative.parts)
    if (any(ROOT.joinpath(*relative.parts[:i]).is_symlink() for i in range(1, len(relative.parts) + 1))
            or not path.resolve().is_relative_to(ROOT.resolve() / "conductor/tracks/qualification-system_20261229")
            or not path.is_file() or not 0 < path.stat().st_size <= MAX_REFERENCE_BYTES):
        raise ValueError(label + ": bounded retained file required")
    raw = path.read_bytes()
    if not raw.strip() or len(raw) > MAX_REFERENCE_BYTES or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(label + ": retained bytes differ")
    return raw


def _git(*args: str) -> bytes:
    try:
        raw = subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.DEVNULL, timeout=10)
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError("required local receiving history unavailable") from error
    if len(raw) > MAX_REFERENCE_BYTES:
        raise ValueError("local receiving source exceeds bound")
    return raw


def _module_activation_projection(raw: bytes, *, enabled_literal: str = "NATIVE_VISION_LOAD_ENABLED") -> tuple[bytes, bool, str]:
    """Permit only the two reviewed literal activation-line edits."""
    if not isinstance(enabled_literal, str) or re.fullmatch(r"NATIVE_[A-Z_]+_ENABLED", enabled_literal) is None:
        raise ValueError("exact native activation switch name required")
    literal = enabled_literal.encode("ascii")
    patterns = (
        (rb"^" + literal + rb" = (False|True)\n$", literal + b" = False\n"),
        (rb'^CONDITION_SHA256 = "([0-9a-f]{64})"\n$', b'CONDITION_SHA256 = "' + b'0' * 64 + b'"\n'),
    )
    lines, values = raw.splitlines(keepends=True), []
    for pattern, replacement in patterns:
        found = [(i, re.fullmatch(pattern, line)) for i, line in enumerate(lines) if re.fullmatch(pattern, line)]
        if len(found) != 1:
            raise ValueError("exact vision activation source literals required")
        index, match = found[0]
        values.append(match.group(1))
        lines[index] = replacement
    return b"".join(lines), values[0] == b"True", values[1].decode("ascii")


def load_activation(condition: dict) -> dict:
    activation_raw = reference_bytes(condition["received_activation"], "vision activation")
    value = _strict_json(activation_raw)
    _object(value, "schema_version profile decision execution_scope preserved_condition_sha256 "
                  "reviewed_disabled_source reviewed_unchanged_helper_sha256 "
                  "image_encoding_authorised inference_authorised native_qualification admission", "vision activation")
    if (type(value["schema_version"]) is not int or value["schema_version"] != 1
            or value["profile"] != PROFILE or value["decision"] != "manual_condition_admitted"
            or value["execution_scope"] != SCOPE
            or value["preserved_condition_sha256"] != preserved_condition_sha256(condition)
            or value["reviewed_unchanged_helper_sha256"] != helper_bindings()
            or value["image_encoding_authorised"] is not False or value["inference_authorised"] is not False
            or value["native_qualification"] is not False or value["admission"] != "none"):
        raise ValueError("vision activation scope, preserved condition or helper binding differs")
    return verify_received_source(condition, condition["received_activation"], value["reviewed_disabled_source"],
                                  value["reviewed_unchanged_helper_sha256"])


def verify_received_source(condition: dict, reference: dict, reviewed: dict, helpers: dict, *,
                           module_path: str = MODULE_PATH, condition_path: str = CONDITION_PATH,
                           enabled_literal: str = "NATIVE_VISION_LOAD_ENABLED") -> dict:
    """Reuse exact local receiving, ancestor, helper and two-literal checks.

    The condition-specific caller validates activation schema, scope and
    permissions first. This helper authenticates neither humans nor hosting.
    """
    activation_raw = reference_bytes(reference, "vision activation")
    reviewed = _object(reviewed,
                       "repository revision tree review_path review_sha256", "reviewed disabled vision source")
    if (reviewed["repository"] != "edithatogo/models_lang"
            or any(not isinstance(reviewed[key], str) or re.fullmatch(r"[0-9a-f]{40}", reviewed[key]) is None
                   or reviewed[key] == "0" * 40 for key in ("revision", "tree"))):
        raise ValueError("actual received source revision and tree required")
    review_raw = reference_bytes({"path": reviewed["review_path"], "sha256": reviewed["review_sha256"]}, "vision source review")
    revision = reviewed["revision"]
    if (_git("cat-file", "-t", revision).strip() != b"commit"
            or _git("rev-parse", revision + "^{tree}").strip().decode("ascii") != reviewed["tree"]):
        raise ValueError("received source commit or tree differs")
    _git("merge-base", "--is-ancestor", revision, "HEAD")
    for name, digest in helpers.items():
        if hashlib.sha256(_git("show", revision + ":" + name)).hexdigest() != digest:
            raise ValueError("helper differs from the received disabled source: " + name)
    old_condition_raw = _git("show", revision + ":" + condition_path)
    old_condition = _strict_json(old_condition_raw)
    if (not isinstance(old_condition, dict) or old_condition.get("execution_enabled") is not False
            or old_condition.get("received_activation") is not None
            or preserved_condition_sha256(old_condition) != preserved_condition_sha256(condition)):
        raise ValueError("preserved condition differs from received disabled source")
    current_condition_raw = (ROOT / condition_path).read_bytes()
    if _strict_json(current_condition_raw) != condition:
        raise ValueError("activation condition differs from local source bytes")
    old_module, old_enabled, old_digest = _module_activation_projection(_git("show", revision + ":" + module_path), enabled_literal=enabled_literal)
    current_module, _, current_digest = _module_activation_projection((ROOT / module_path).read_bytes(), enabled_literal=enabled_literal)
    if (old_enabled or old_module != current_module
            or old_digest != hashlib.sha256(old_condition_raw).hexdigest()
            or current_digest != hashlib.sha256(current_condition_raw).hexdigest()):
        raise ValueError("vision module differs beyond the two activation literals")
    for path, raw in ((reference["path"], activation_raw), (reviewed["review_path"], review_raw)):
        if _git("show", "HEAD:" + path) != raw:
            raise ValueError("activation or review bytes are not retained at the current source revision")
    return {"receipt": reference, "reviewed_disabled_source": reviewed,
            "local_source_ancestry_verified": True,
            "review_identity_semantics": "retained source/review assertions; independent review and GitHub receiving are not authenticated"}


def github_context(event: dict, environment: dict, source: str) -> dict:
    context = verify_github_context(event, environment)
    required = {"GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_REPOSITORY_ID": "1255096671",
                "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main",
                "GITHUB_RUN_ATTEMPT": "1", "RUNNER_OS": "Linux", "RUNNER_ARCH": "X64",
                "GITHUB_WORKFLOW_REF": "edithatogo/models_lang/" + WORKFLOW_PATH + "@refs/heads/main",
                "GITHUB_WORKFLOW_SHA": source}
    repository = event.get("repository", {})
    if (any(environment.get(key) != expected for key, expected in required.items())
            or repository.get("id") != 1255096671 or repository.get("fork") is not False
            or repository.get("archived") is not False or repository.get("default_branch") != "main"
            or not (event.get("inputs", {}).get("execute_vision_load_only") is True
                    or event.get("inputs", {}).get("execute_vision_load_only") == "true")
            or not isinstance(source, str) or re.fullmatch(r"[0-9a-f]{40}", source) is None
            or environment.get("GITHUB_SHA") != source):
        raise ValueError("explicit first-attempt received-main vision load dispatch required")
    return {**context, "scope": "native_vision_load_only_no_image_encoding_or_inference",
            "checked_out_source_sha": source, "workflow_ref": environment["GITHUB_WORKFLOW_REF"],
            "workflow_sha": environment["GITHUB_WORKFLOW_SHA"], "run_id": environment["GITHUB_RUN_ID"],
            "run_attempt": 1, "image_encoding_executed": False, "inference_executed": False}


def bound_context(work: Path) -> dict:
    source = _git("rev-parse", "HEAD").strip().decode("ascii")
    if _git("status", "--porcelain"):
        raise ValueError("received clean vision checkout required")
    environment = dict(os.environ)
    event_path = Path(environment["GITHUB_EVENT_PATH"])
    if not 0 < event_path.stat().st_size <= MAX_REFERENCE_BYTES:
        raise ValueError("bounded GitHub event required")
    context = github_context(_strict_json(event_path.read_bytes()), environment, source)
    if (work.resolve().parent != Path(environment["RUNNER_TEMP"]).resolve()
            or work.name != "paired-vision-load-" + context["run_id"] or work.exists() or work.is_symlink()):
        raise ValueError("fresh owned vision work directory required")
    return context
