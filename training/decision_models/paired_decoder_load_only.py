"""Bounded load-only observation for the fixed local LFM3 server.

No completion endpoint, model evaluation or inference receipt. Tests exercise
owned inert servers. The native entrypoint is limited to the independently
reviewed manual public-CPU load condition. A health response alone does not
prove draft-model compatibility or active acceleration.
"""
from __future__ import annotations

import base64
import hashlib
import http.client
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import time

from . import paired_decoder_ledger as ledger
from . import paired_decoder_llama_adapter as adapter
from . import paired_decoder_llama_session as session
from . import paired_decoder_supervisor as supervisor
from .freeze_paired_decoder_canary import _digest
from .runner_policy import verify_github_context
from .score_paired_decoder_native import CONTEXT, MAX_OUTPUT, _ids, _strict_json

# Enabled for the reviewed paired_decoder_load_condition and its manual
# first-attempt public-main workflow. Changing this source flag is a reviewed
# receiving change; the original paired-inference gate remains separate.
NATIVE_LOAD_ONLY_ENABLED = True


def load_ordinals(inputs: dict) -> dict[str, int]:
    """Select one representative for each distinct fixed launch condition."""
    arms = adapter.planned_arms(inputs)
    return {
        "standard": next(i for i, row in enumerate(arms) if row["arm"] == "baseline"),
        **{method: next(i for i, row in enumerate(arms)
                       if row["method"] == method and row["arm"] == "accelerated")
           for method in ("dflash2", "dspark")},
    }


def _listener_owned(child: subprocess.Popen, port: int) -> bool:
    """Inspect only the owned child's IPv4 loopback listening socket."""
    if not supervisor._owned_group(child):
        return False
    proc = Path("/proc") / str(child.pid)
    sockets = set()
    for fd in (proc / "fd").iterdir():
        try:
            link = os.readlink(fd)
        except FileNotFoundError:
            continue
        match = re.fullmatch(r"socket:\[(\d+)\]", link)
        if match:
            sockets.add(match.group(1))
    address = f"0100007F:{port:04X}"
    for line in (proc / "net/tcp").read_text().splitlines()[1:]:
        fields = line.split()
        if len(fields) > 9 and fields[1] == address and fields[3] == "0A" and fields[9] in sockets:
            return child.poll() is None
    return False


def mapped_libraries(pid: int) -> list[dict]:
    """Hash regular shared libraries actually mapped at this observation."""
    proc = Path("/proc") / str(pid)
    paths = {}
    for line in (proc / "maps").read_text().splitlines():
        parts = line.split(None, 5)
        if len(parts) != 6 or not parts[5].startswith("/"):
            continue
        name = parts[5]
        if not re.search(r"\.so(?:\.|$)", Path(name.removesuffix(" (deleted)")).name):
            continue
        if name.endswith(" (deleted)"):
            raise ValueError("mapped library has been deleted")
        dev = tuple(int(x, 16) for x in parts[3].split(":"))
        paths[Path(name)] = (dev, int(parts[4]))
    rows = []
    for path, (dev, inode) in sorted(paths.items()):
        with path.open("rb") as stream:
            before = os.fstat(stream.fileno())
            if (os.major(before.st_dev), os.minor(before.st_dev)) != dev or before.st_ino != inode:
                raise ValueError("mapped library file identity changed")
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
            after = os.fstat(stream.fileno())
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise ValueError("mapped library bytes changed")
        rows.append({"path": str(path), "size_bytes": before.st_size, "sha256": digest})
    if not rows:
        raise ValueError("mapped shared library inventory unavailable")
    return rows


def load_properties_witness(props: dict, metadata: dict, native_launch: dict | None = None) -> dict:
    """Validate the pinned props shape without claiming active draft execution.

    server-context.cpp get_res_props (5690-5726 at the pinned revision) creates
    fresh task_params and copies only sampling. Its speculative.types is a
    default-task value, independent of the configured server launch mode.
    """
    projection = adapter.validate_runtime_chat_template(
        props.get("chat_template"), metadata, required=native_launch is not None)
    settings = props.get("default_generation_settings")
    if (type(props.get("total_slots")) is not int or props["total_slots"] != 1
            or not isinstance(settings, dict) or type(settings.get("n_ctx")) is not int
            or settings["n_ctx"] != CONTEXT):
        raise ValueError("loaded slot count or context differs from condition")
    result = {"runtime_chat_template": projection, "configured_decoder_mode": None,
              "reported_default_task_speculative_types": None, "reported_build_info": None,
              "draft_activity_verified": False, "decoder_compatibility_verified": False}
    if native_launch is not None:
        if (set(settings) != {"params", "n_ctx"} or not isinstance(settings["params"], dict)
                or settings["params"].get("speculative.types") != "none"):
            raise ValueError("reported default-task settings differ from pinned props source")
        if props.get("model_path") != native_launch["assets"]["target"]["local_path"]:
            raise ValueError("reported target path differs from verified asset")
        if props.get("build_info") != "b13358-08c00f2be":
            raise ValueError("reported build identity differs from pinned executable")
        argv = native_launch["argv"]
        if argv.count("--spec-type") != 1 or argv.index("--spec-type") + 1 >= len(argv):
            raise ValueError("configured decoder mode unavailable")
        mode = argv[argv.index("--spec-type") + 1]
        if (mode not in ("none", "draft-dflash2", "draft-dspark")
                or (mode != "none") != ("drafter" in native_launch["assets"])):
            raise ValueError("configured decoder mode differs from verified launch assets")
        result.update(configured_decoder_mode=mode,
                      reported_default_task_speculative_types=settings["params"]["speculative.types"],
                      reported_build_info=props["build_info"])
    return result


def _observe(inputs: dict, metadata: dict, work: Path, *, spawn, port: int,
             budget_end: float, sample, limits: supervisor.Limits,
             native_launch: dict | None) -> dict:
    _validate_observation_inputs(metadata, port, budget_end, native_launch)
    ordinals = load_ordinals(inputs)
    adapter.arm_plan(inputs, ordinals["standard"])
    return observe_validated_load(
        metadata, work, frozen_plan_sha256=_digest(adapter.build_plan(inputs)),
        template_fixtures=inputs["fixtures"]["cases"], spawn=spawn, port=port,
        budget_end=budget_end, sample=sample, limits=limits, native_launch=native_launch)


def _validate_observation_inputs(metadata: dict, port: int, budget_end: float,
                                 native_launch: dict | None) -> None:
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("invalid owned local port")
    if type(budget_end) not in (int, float) or not math.isfinite(budget_end):
        raise ValueError("invalid overall deadline")
    if (not isinstance(metadata, dict) or not metadata.get("fields")
            or metadata.get("tokenizer_sha256") != _digest(metadata["fields"])
            or not metadata.get("chat_template_sha256")):
        raise ValueError("missing target metadata witness")
    if native_launch is not None:
        adapter.template_projection(metadata, required=True)


def observe_validated_load(metadata: dict, work: Path, *, frozen_plan_sha256: str,
                           template_fixtures: list, spawn, port: int, budget_end: float,
                           sample, limits: supervisor.Limits, native_launch: dict | None,
                           properties_witness=load_properties_witness) -> dict:
    """Reuse bounded owned-process readiness for a caller-validated condition.

    The caller supplies trusted local properties validation and optional text
    probes. An empty probe list makes no rendering/tokenization claim. This
    helper never selects a condition or grants native execution admission.
    """
    if (not isinstance(frozen_plan_sha256, str)
            or re.fullmatch(r"[0-9a-f]{64}", frozen_plan_sha256) is None
            or not isinstance(template_fixtures, list)):
        raise ValueError("validated load plan and explicit probes required")
    _validate_observation_inputs(metadata, port, budget_end, native_launch)
    work.mkdir(exist_ok=False)
    directory = os.open(work.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    report = {
        "evidence_kind": ("native_load_only_observation" if native_launch is not None
                          else "load_only_fixture_observation"),
        "admission": "none", "native_qualification": False,
        "inference_attempts": 0, "status": "not_attempted", "reason": None,
        "ready_observed": False, "cleanup_confirmed": False,
        "child_exit_code": None, "observed_peak_rss_bytes": None,
        "minimum_observed_available_bytes": None, "mapped_libraries": [],
        "prompt_witnesses": {}, "steps": [], "startup_seconds": None,
        "process_affinity": None, "elapsed_seconds": None,
        "launch_descriptor_sha256": _digest(native_launch) if native_launch else None,
        "raw_gguf_chat_template_sha256": metadata["chat_template_sha256"],
        "reported_runtime_chat_template_sha256": None,
        "runtime_chat_template": None,
        "configured_decoder_mode": None, "reported_default_task_speculative_types": None,
        "reported_build_info": None, "draft_activity_verified": False,
        "decoder_compatibility_verified": False,
    }

    def publish():
        ledger._put(work / "result.json", report)
        return report

    started = time.monotonic()
    needed = limits.ready_seconds + limits.task_seconds + limits.cleanup_seconds + limits.rest_seconds
    if budget_end - started < needed:
        report["reason"] = "insufficient_overall_budget"
        return publish()
    try:
        _, available = sample(None)
    except (OSError, ValueError, RuntimeError, ImportError):
        available = None
    if type(available) is not int or available < 12 * supervisor.GIB:
        report["reason"] = "preflight_memory_unavailable_or_insufficient"
        return publish()
    report["minimum_observed_available_bytes"] = available
    ledger._put(work / "start.json", {
        "evidence_kind": report["evidence_kind"], "admission": "none",
        "frozen_plan_sha256": frozen_plan_sha256,
        "launch_descriptor_sha256": report["launch_descriptor_sha256"],
        "inference_attempts": 0,
    })
    child = None
    owned = False
    start = time.monotonic()
    report["status"] = "failed"
    phase = "ready"
    cutoff = budget_end - limits.cleanup_seconds - limits.rest_seconds

    def observe_resources():
        if child.poll() is not None:
            raise ValueError("owned server exited")
        rss, available = sample(child.pid)
        if type(rss) is not int or rss < 0 or type(available) is not int or available < 0:
            raise ValueError("resource observation unavailable")
        peak = report["observed_peak_rss_bytes"]
        report["observed_peak_rss_bytes"] = rss if peak is None else max(peak, rss)
        report["minimum_observed_available_bytes"] = min(
            report["minimum_observed_available_bytes"], available)
        if rss > 8 * supervisor.GIB or available < 2 * supervisor.GIB:
            raise ValueError("observed resource limit exceeded")
        if native_launch is not None and (work / "server.log").stat().st_size > 4 * 1024 * 1024:
            raise ValueError("startup log bound exceeded")

    def read(path, request, deadline):
        # Only the three fixed metadata/tokenizer operations are allowed.
        if path not in ("/health", "/props", "/apply-template", "/tokenize"):
            raise ValueError("load-only endpoint required")
        if not _listener_owned(child, port):
            raise ValueError("owned loopback listener unconfirmed")
        observe_resources()
        raw = session._read_local(port, path, request, min(deadline, time.monotonic() + 1))
        step = {"path": path, "request": request, "response_bytes": len(raw),
                "response_sha256": hashlib.sha256(raw).hexdigest()}
        ledger._put(work / f"step-{len(report['steps']):03d}.json", {
            **step, "raw_response_base64": base64.b64encode(raw).decode("ascii")})
        report["steps"].append(step)
        session._remaining(deadline)
        observe_resources()
        value = _strict_json(raw)
        if not isinstance(value, dict):
            raise ValueError("load-only response must be an object")
        return value

    try:
        child = spawn()
        if not isinstance(child, subprocess.Popen):
            raise ValueError("expected owned subprocess")
        owned = supervisor._owned_group(child)
        if not owned:
            raise ValueError("fresh owned process group required")
        if native_launch is not None:
            if not os.path.samefile(Path("/proc") / str(child.pid) / "exe",
                                    native_launch["argv"][0]):
                raise ValueError("actual executable differs from verified launch")
        ready_end = min(start + limits.ready_seconds, cutoff)
        while True:
            session._remaining(ready_end)
            observe_resources()
            if _listener_owned(child, port):
                try:
                    health = read("/health", None, ready_end)
                except TimeoutError:
                    # A single short socket probe may expire while the owned
                    # server is still starting. Keep the original phase end.
                    session._remaining(ready_end)
                except ValueError as exc:
                    # The pinned server reports HTTP 503 while loading.
                    # Other malformed responses fail rather than qualify.
                    if str(exc) != "local native HTTP response is not successful":
                        raise
                else:
                    if health.get("status") != "ok":
                        raise ValueError("unexpected health response")
                    break
            time.sleep(limits.poll_seconds)
        report["ready_observed"] = True
        report["startup_seconds"] = time.monotonic() - start
        phase = "task"
        task_end = min(time.monotonic() + limits.task_seconds, cutoff)
        report["process_affinity"] = sorted(os.sched_getaffinity(child.pid))
        if native_launch is not None and len(report["process_affinity"]) != 4:
            raise ValueError("actual process affinity differs from frozen condition")
        report["mapped_libraries"] = mapped_libraries(child.pid)
        session._remaining(task_end)
        props = read("/props", None, task_end)
        template = props.get("chat_template")
        if isinstance(template, str):
            report["reported_runtime_chat_template_sha256"] = hashlib.sha256(template.encode("utf-8")).hexdigest()
        report.update(properties_witness(props, metadata, native_launch))
        for fixture in template_fixtures:
            rendered = read("/apply-template", fixture["request"], task_end).get("prompt")
            if not isinstance(rendered, str) or not rendered.strip():
                raise ValueError("invalid rendered prompt")
            ids = _ids(read("/tokenize", {"content": rendered, "add_special": True,
                                          "parse_special": True, "with_pieces": False},
                            task_end).get("tokens"), CONTEXT - MAX_OUTPUT, allow_empty=False)
            report["prompt_witnesses"][fixture["id"]] = {
                "rendered_prompt_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
                "prompt_ids_sha256": _digest(ids), "prompt_token_count": len(ids),
            }
        session._remaining(task_end)
        report["status"] = "completed"
    except TimeoutError:
        report.update(status="timed_out", reason=phase + "_deadline_exhausted")
    except (OSError, ValueError, RuntimeError, ImportError, http.client.HTTPException,
            subprocess.SubprocessError, KeyboardInterrupt) as exc:
        report.update(status="unknown" if isinstance(exc, KeyboardInterrupt) else "failed",
                      reason=type(exc).__name__ + ": " + str(exc)[:300])
    finally:
        if isinstance(child, subprocess.Popen):
            report["cleanup_confirmed"] = supervisor._cleanup(child, owned, limits.cleanup_seconds)
            report["child_exit_code"] = child.poll()
        if not report["cleanup_confirmed"]:
            report.update(status="unknown", reason="cleanup_not_confirmed")
        else:
            time.sleep(limits.rest_seconds)
    report["elapsed_seconds"] = time.monotonic() - start
    return publish()


def observe_load_fixture(inputs: dict, metadata: dict, work: Path, *, spawn,
                         port: int, budget_end: float, sample=supervisor.sample_resources,
                         limits: supervisor.Limits = supervisor.Limits()) -> dict:
    """Exercise the load-only controller with a trusted inert child."""
    return _observe(inputs, metadata, work, spawn=spawn, port=port, budget_end=budget_end,
                    sample=sample, limits=limits, native_launch=None)


def run_native_load_only(inputs: dict, method: str, runtime: Path, assets: Path,
                         home: Path, work: Path, metadata: dict, *, event: dict,
                         environment: dict, budget_end: float) -> dict:
    """Entrypoint for one reviewed native load-only condition.

    A separate reviewed condition and workflow must bind actual reader/asset,
    archive attestation, rights, source and independent review evidence before
    calling this function. The context checks alone do not supply admission.
    """
    if not NATIVE_LOAD_ONLY_ENABLED:
        raise ValueError("native load-only execution is held")
    context = verify_github_context(event, environment)
    if (context["repository"] != "edithatogo/models_lang"
            or environment.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
            or environment.get("GITHUB_REF") != "refs/heads/main"
            or environment.get("GITHUB_RUN_ATTEMPT") != "1"
            or platform.machine() != "x86_64" or len(os.sched_getaffinity(0)) != 4
            or shutil.disk_usage(work.parent).free < 4 * supervisor.GIB):
        raise ValueError("fixed native runner prerequisite unavailable")
    if not 0 < budget_end - time.monotonic() <= 3300:
        raise ValueError("native overall resource budget unavailable")
    ordinal = load_ordinals(inputs).get(method)
    if ordinal is None:
        raise ValueError("unknown load-only condition")
    launch = session.prepare_launch(inputs, ordinal, runtime, assets, home)

    def spawn():
        with (work / "server.log").open("xb") as log:
            return subprocess.Popen(
                launch["argv"], env=launch["environment"], cwd=home,
                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                start_new_session=True,
            )

    return _observe(inputs, metadata, work, spawn=spawn, port=9931, budget_end=budget_end,
                    sample=supervisor.sample_resources, limits=supervisor.Limits(),
                    native_launch=launch)
