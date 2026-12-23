"""Held, single-writer supervision of owned inert fixture processes.

Trusted local callbacks only. No executable selection from input data, native
launcher, network transport, observed model receipt, or execution admission.
Deadlines and memory observations are sampled bounds, not hard guarantees.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import time

from . import paired_decoder_ledger as ledger
from .score_paired_decoder_native import summarize_evidence

GIB = 1024 ** 3


@dataclass(frozen=True)
class Limits:
    ready_seconds: float = 45
    task_seconds: float = 90
    cleanup_seconds: float = 10
    rest_seconds: float = 2
    poll_seconds: float = 0.25

    def __post_init__(self):
        for value, maximum in zip(
            (self.ready_seconds, self.task_seconds, self.cleanup_seconds,
             self.rest_seconds, self.poll_seconds),
            (45, 90, 10, 2, 0.25),
        ):
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= maximum:
                raise ValueError("invalid fixture supervision bound")


def sample_resources(pid: int | None) -> tuple[int | None, int | None]:
    # Reuse the existing Linux CPU observations without changing their source.
    # As for the existing CPU canary, the typed package must be importable.
    from .nemotron_cpu_canary import observed_available_memory, process_tree_rss
    return (process_tree_rss(pid) if pid is not None else None, observed_available_memory())


def _owned_group(child: subprocess.Popen) -> bool:
    try:
        return (child.poll() is None and os.getpgid(child.pid) == child.pid
                and os.getsid(child.pid) == child.pid)
    except ProcessLookupError:
        return False


def _cleanup(child: subprocess.Popen, owned: bool, seconds: float) -> bool:
    """Signal only the owned child or its confirmed fresh process group."""
    deadline = time.monotonic() + seconds
    try:
        if child.poll() is None:
            owned = owned and _owned_group(child)
            try:
                if owned:
                    os.killpg(child.pid, signal.SIGTERM)
                else:
                    child.terminate()
            except ProcessLookupError:
                pass
            try:
                child.wait(timeout=max(0, (deadline - time.monotonic()) / 2))
            except subprocess.TimeoutExpired:
                if child.poll() is None:
                    owned = owned and _owned_group(child)
                    try:
                        if owned:
                            os.killpg(child.pid, signal.SIGKILL)
                        else:
                            child.kill()
                    except ProcessLookupError:
                        pass
                child.wait(timeout=max(0, deadline - time.monotonic()))
        if not owned or child.poll() is None:
            return False
        # Do not signal a group after reaping its leader. If descendants are
        # still present (or identity is uncertain), halt rather than continue.
        try:
            os.killpg(child.pid, 0)
        except ProcessLookupError:
            return True
        return False
    except (OSError, subprocess.SubprocessError, ValueError):
        return False


def _sidecar(work: Path, index: int) -> Path:
    return work.parent / f"{work.name}-{index:03d}.supervision.json"


def supervise_fixture_arm(
    work: Path, inputs: dict, index: int, *, spawn, ready, read_record,
    budget_end: float, sample=sample_resources, limits: Limits = Limits(),
) -> dict:
    """Supervise one trusted inert fixture; do not expose a native launch path.

    The spawn callback returns an owned Popen child created in a fresh session.
    Readiness and result callbacks are bounded local operations supplied by the
    fixture. Future runtime-specific adapters and their actual measurements
    require separate review. Shorter bounds exist for offline software tests.
    """
    if type(budget_end) not in (int, float) or not math.isfinite(budget_end):
        raise ValueError("invalid overall monotonic budget")
    plan, rows, states = ledger._state(work, inputs)
    if type(index) is not int or not 0 <= index < len(rows) or states[index] != "unstarted":
        raise ValueError("arm is not an unstarted frozen slot")
    for prior in range(index):
        if rows[prior]["status"] != "completed":
            raise ValueError("prior arm is not complete")
        proof = ledger._read(_sidecar(work, prior))
        if (proof.get("marker") != ledger._marker(plan, prior)
                or proof.get("cleanup_confirmed") is not True
                or proof.get("status") != "completed"):
            raise ValueError("prior fixture cleanup not established")
    if _sidecar(work, index).exists():
        raise ValueError("supervision evidence already exists")
    report = {
        "evidence_kind": "held_fixture_process_supervision", "admission": "none",
        "marker": ledger._marker(plan, index), "status": "not_attempted",
        "reason": None, "cleanup_confirmed": False, "child_exit_code": None,
        "observed_peak_rss_bytes": None, "minimum_observed_available_bytes": None,
        "ready_observed": False, "elapsed_seconds": None,
    }
    start = time.monotonic()
    needed = limits.ready_seconds + limits.task_seconds + limits.cleanup_seconds + limits.rest_seconds
    if budget_end - start < needed:
        report["reason"] = "insufficient_overall_budget"
        return report
    try:
        _, available = sample(None)
    except (OSError, ValueError, RuntimeError, ImportError):
        available = None
    if type(available) is not int or available < 12 * GIB:
        report["reason"] = "preflight_memory_unavailable_or_insufficient"
        return report
    report["minimum_observed_available_bytes"] = available
    # No process starts until the frozen arm start receipt is durable.
    ledger.start_arm(work, inputs, index)
    child = None
    owned = False
    ready_at = None
    status, reason = "failed", None
    record = None
    start = time.monotonic()
    try:
        child = spawn()
        if not isinstance(child, subprocess.Popen):
            raise ValueError("expected owned subprocess handle")
        owned = _owned_group(child)
        if not owned:
            reason = "process_group_unconfirmed"
        while reason is None:
            now = time.monotonic()
            phase = "ready" if ready_at is None else "task"
            phase_end = (start + limits.ready_seconds if ready_at is None
                         else ready_at + limits.task_seconds)
            if now >= budget_end - limits.cleanup_seconds - limits.rest_seconds:
                status, reason = "timed_out", "overall_deadline_exhausted"
                break
            if now >= phase_end:
                status, reason = "timed_out", phase + "_deadline_exhausted"
                break
            code = child.poll()
            if code is not None:
                if code != 0:
                    reason = "worker_nonzero_exit"
                elif ready_at is None:
                    reason = "worker_exited_before_observed_readiness"
                else:
                    status = "completed"
                break
            if ready_at is None and ready():
                ready_at = now
                report["ready_observed"] = True
            try:
                rss, available = sample(child.pid)
            except (OSError, ValueError, RuntimeError, ImportError):
                if child.poll() is not None:
                    continue
                reason = "resource_observation_unavailable"
                break
            if type(rss) is not int or rss < 0 or type(available) is not int or available < 0:
                reason = "resource_observation_unavailable"
                break
            old = report["observed_peak_rss_bytes"]
            report["observed_peak_rss_bytes"] = rss if old is None else max(old, rss)
            report["minimum_observed_available_bytes"] = min(
                report["minimum_observed_available_bytes"], available)
            if rss > 8 * GIB:
                reason = "observed_rss_limit_exceeded"
                break
            if available < 2 * GIB:
                reason = "observed_memory_headroom_below_limit"
                break
            time.sleep(limits.poll_seconds)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
        status, reason = "unknown", "fixture_supervision_interrupted"
    finally:
        if isinstance(child, subprocess.Popen):
            report["cleanup_confirmed"] = _cleanup(child, owned, limits.cleanup_seconds)
            report["child_exit_code"] = child.poll()
        if not report["cleanup_confirmed"]:
            status, reason = "unknown", "cleanup_not_confirmed"
        else:
            time.sleep(limits.rest_seconds)
    if status == "completed":
        try:
            record = read_record()
            if record["status"] != "completed":
                raise ValueError("expected completed fixture record")
            raw = record["raw_response"]
            if isinstance(raw, bytes) and len(raw) > ledger.MAX_RAW_BYTES:
                report["omitted_raw_response_bytes"] = len(raw)
                report["omitted_raw_response_sha256"] = hashlib.sha256(raw).hexdigest()
                raise ValueError("saved response too large")
            recovered = ledger.recover(work, inputs)
            recovered[index] = record
            summarize_evidence(inputs, recovered)
        except (OSError, ValueError, TypeError, KeyError, RuntimeError):
            status, reason = "failed", "terminal_fixture_evidence_invalid"
    if status != "completed":
        raw = record.get("raw_response") if isinstance(record, dict) else None
        record = ledger._empty(plan["arms"][index], True)
        record.update(status=status, reason=reason,
                      raw_response=raw if isinstance(raw, bytes) and len(raw) <= ledger.MAX_RAW_BYTES else None)
    report.update(status=status, reason=reason, elapsed_seconds=time.monotonic() - start)
    # Publish the process evidence first. If interrupted before terminal
    # publication, recovery retains an unknown started arm, never a replay.
    ledger._put(_sidecar(work, index), report)
    ledger.finish_arm(work, inputs, index, record)
    return report
