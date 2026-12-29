"""Offline contracts for the owned service; no sudo, models or network calls."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from training.decision_models import liquid_cpu_isolation as isolation

UNIT = "liquid-canary-123.service"
REPO = Path(isolation.__file__).resolve().parents[2]


def properties(work, **changes):
    result = {
        "Id": UNIT, "Description": isolation._description(work), "Transient": "yes",
        "LoadState": "loaded", "ActiveState": "active", "SubState": "running",
        "MainPID": "11", "ControlPID": "0", "ExecMainPID": "11", "ExecMainCode": "0",
        "ExecMainStatus": "0", "ExecMainStartTimestampMonotonic": "100000000",
        "ExecMainExitTimestampMonotonic": "0", "Result": "success",
        "ControlGroup": "/system.slice/" + UNIT, "User": "1001", "Type": "exec",
        "MemoryAccounting": "yes", "MemoryMax": str(isolation.MEMORY_MAX), "MemorySwapMax": "0",
        "RuntimeMaxUSec": "10min 40s", "TimeoutStopUSec": "20s", "KillMode": "control-group",
        "SendSIGKILL": "yes", "Restart": "no", "OOMPolicy": "kill", "RemainAfterExit": "yes",
        "PrivateNetwork": "yes", "PrivateDevices": "yes", "NoNewPrivileges": "yes",
        "ProtectSystem": "strict", "ReadWritePaths": str(work), "WorkingDirectory": str(REPO),
        "InvocationID": "a" * 32,
        "ExecStart": "{ path=/usr/bin/env ; argv[]=/usr/bin/env -i PATH=/usr/bin:/bin /usr/bin/python3 -B -m training.decision_models.liquid_cpu_canary worker --work " + str(work) + " ; ignore_errors=no ; }",
    }
    result.update(changes)
    return result


def receipt(**runtime):
    result = {
        "phase": "native", "parent_netns": "net:[1]", "runtime": {
            "worker_started_monotonic": 100.01, "load_started_monotonic": None,
            "inference_started_monotonic": None, "active_request_started_monotonic": None,
        },
    }
    result["runtime"].update(runtime)
    return result


@contextmanager
def proc_tree(statuses, children, *, threads=None, errors=None):
    """Supply only authored proc records; all other paths retain normal behavior."""
    errors = errors or {}
    threads = threads or {}
    files, tasks, reads = {}, {}, []
    for pid, status in statuses.items():
        base = "/proc/" + str(pid)
        files[base + "/status"] = status
        tasks[base + "/task"] = []
        for tid in threads.get(pid, [pid]):
            task = base + "/task/" + str(tid)
            files[task + "/children"] = " ".join(str(child) for child in children.get(tid, []))
            tasks[base + "/task"].append(Path(task))
    original_read, original_iterdir = Path.read_text, Path.iterdir

    def read(path, *args, **kwargs):
        name = str(path)
        if not name.startswith("/proc/"):
            return original_read(path, *args, **kwargs)
        reads.append(name)
        if name in errors:
            raise errors[name]
        if name not in files:
            raise FileNotFoundError(name)
        return files[name]

    def iterdir(path):
        name = str(path)
        if not name.startswith("/proc/"):
            return original_iterdir(path)
        if name in errors:
            raise errors[name]
        if name not in tasks:
            raise FileNotFoundError(name)
        return iter(tasks[name])

    with patch.object(Path, "read_text", read), patch.object(Path, "iterdir", iterdir):
        yield reads


class Clock:
    def __init__(self, now=101):
        self.now = now

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class LiquidIsolationTests(unittest.TestCase):
    def test_command_has_fixed_kernel_limits_and_an_empty_worker_environment(self):
        args = isolation.service_command(UNIT, Path("/tmp/work"), REPO, Path("/usr/bin/python3"), 1001)
        self.assertEqual(args[:5], ["sudo", "-n", "/usr/bin/systemd-run", "--system", "--no-ask-password"])
        for setting in (f"MemoryMax={6 * 1024**3}", "MemorySwapMax=0", "RuntimeMaxSec=640",
                        "TimeoutStopSec=20", "KillMode=control-group", "RemainAfterExit=yes",
                        "PrivateNetwork=yes", "PrivateDevices=yes", "NoNewPrivileges=yes",
                        "ProtectSystem=strict", "ReadWritePaths=/tmp/work", "User=1001", "OOMPolicy=kill"):
            self.assertIn("--property=" + setting, args)
        self.assertEqual(args[args.index("/usr/bin/env") + 1], "-i")
        self.assertEqual(args[-7:], ["/usr/bin/python3", "-B", "-m", "training.decision_models.liquid_cpu_canary", "worker", "--work", "/tmp/work"])
        self.assertNotIn("--collect", args)
        self.assertNotIn("--wait", args)
        self.assertFalse(any(item.startswith(("GH_TOKEN=", "GITHUB_TOKEN=", "HF_TOKEN=", "TOKEN=", "HOME=")) for item in args))

    def test_command_rejects_unsafe_names_paths_and_root(self):
        for unit, work, uid in (("*.service", "/tmp/work", 1001), ("other.service", "/tmp/work", 1001),
                                (UNIT, "relative", 1001), (UNIT, "/tmp/../work", 1001),
                                (UNIT, "/tmp/%u", 1001), (UNIT, "/tmp/work", 0),
                                (UNIT, "/tmp/work", True)):
            with self.subTest(unit=unit, work=work, uid=uid), self.assertRaises(ValueError):
                isolation.service_command(unit, Path(work), REPO, Path("/usr/bin/python3"), uid)

    def test_outer_headroom_uses_ancestor_available_memory(self):
        group = {"accounting_complete": True, "observations": [{"limit_bytes": 12 * isolation.GIB, "current_bytes": 4 * isolation.GIB}]}
        with patch.object(isolation.capacity, "read_text", return_value="MemAvailable: 16777216 kB\n"), \
                patch.object(isolation.capacity, "read_namespace", return_value="net:[1]"), \
                patch.object(isolation.capacity, "cgroup_memory", return_value=group), \
                patch.object(isolation.capacity, "disk_info", return_value={"free_bytes": 4 * isolation.GIB}), \
                patch.object(isolation.platform, "machine", return_value="x86_64"):
            self.assertTrue(isolation.hardware_preflight(Path("/tmp"))["passed"])
            group["observations"][0]["current_bytes"] += 1
            self.assertFalse(isolation.hardware_preflight(Path("/tmp"))["passed"])
            group["accounting_complete"] = False
            self.assertIsNone(isolation.hardware_preflight(Path("/tmp"))["effective_available_memory_bytes"])

    def memory_observation(self, work, *, overrides=None, group_complete=True, namespace="net:[2]", contained=True, values=None):
        leaf = "/sys/fs/cgroup/system.slice/" + UNIT
        files = {
            "/proc/11/cgroup": "0::/system.slice/" + UNIT + "\n", "/proc/11/mountinfo": "fixture",
            "/proc/meminfo": "MemAvailable: 16777216 kB\n",
            leaf + "/memory.max": str(isolation.MEMORY_MAX), leaf + "/memory.swap.max": "0",
            leaf + "/memory.current": "123", leaf + "/memory.peak": "456",
            leaf + "/memory.events": "low 0\nhigh 0\nmax 0\noom 0\noom_kill 0\n",
            leaf + "/memory.oom.group": "1", leaf + "/cgroup.events": "populated 1\nfrozen 0\n",
        }
        files.update(overrides or {})

        def read(path, *args, **kwargs):
            if str(path) not in files:
                raise FileNotFoundError(str(path))
            return files[str(path)]

        group = {"accounting_complete": group_complete, "observations": [{"limit_bytes": isolation.MEMORY_MAX, "current_bytes": 123}]}
        with patch.object(isolation, "_show", return_value=values or properties(work)), \
                patch.object(isolation.os, "getuid", return_value=1001), \
                patch.object(Path, "read_text", read), \
                patch.object(isolation.capacity, "cgroup_memory", return_value=group), \
                patch.object(isolation.capacity, "read_namespace", side_effect=lambda path: namespace if str(path).endswith("/net") else isolation.capacity.INITIAL_CGROUP_NAMESPACE), \
                patch.object(isolation, "_contained_processes", return_value={"verified": contained, "observed_pids": [11]}):
            return isolation.service_memory(UNIT, expected_parent_netns="net:[1]", work=work)

    def test_admission_aliases_require_actual_complete_observation(self):
        work = Path("/tmp/work")
        result = self.memory_observation(work)
        self.assertTrue(result["verified"])
        for field in ("active", "all_processes_contained", "limits_read_back_verified"):
            self.assertTrue(result[field])
        self.assertEqual(result["memory_max_bytes"], isolation.MEMORY_MAX)
        self.assertEqual(result["memory_swap_max_bytes"], 0)
        self.assertEqual(result["controller"], "cgroup_v2")
        self.assertEqual(result["accounting"], "cgroup_v2_memory_current_including_cache")
        self.assertEqual(result["effective_available_memory_bytes"], isolation.MEMORY_MAX - 123)
        invalid = [
            {"group_complete": False}, {"namespace": "net:[1]"}, {"namespace": None}, {"contained": False},
            {"values": properties(work, Description="another job")},
            {"values": properties(work, RuntimeMaxUSec="11min")},
            {"overrides": {"/sys/fs/cgroup/system.slice/" + UNIT + "/memory.max": "max"}},
            {"overrides": {"/sys/fs/cgroup/system.slice/" + UNIT + "/memory.oom.group": "0"}},
            {"overrides": {"/sys/fs/cgroup/system.slice/" + UNIT + "/memory.events": "max 2\noom 1\noom_kill 1\n"}},
        ]
        for change in invalid:
            with self.subTest(change=change):
                observed = self.memory_observation(work, **change)
                self.assertFalse(observed["verified"])
                self.assertTrue(all(observed[field] is False for field in ("active", "all_processes_contained", "limits_read_back_verified")))

    def test_descendant_in_another_cgroup_is_not_contained(self):
        def read(path, *args, **kwargs):
            return {
                "/proc/11/cgroup": "0::/system.slice/" + UNIT + "\n",
                "/proc/11/task/11/children": "12", "/proc/12/cgroup": "0::/other.service\n",
            }[str(path)]

        with patch.object(Path, "read_text", read), \
                patch.object(Path, "iterdir", return_value=iter([Path("/proc/11/task/11")])):
            result = isolation._contained_processes(11, "/system.slice/" + UNIT)
        self.assertFalse(result["verified"])
        self.assertEqual(result["observed_pids"], [11, 12])

    def test_rss_retires_only_explicit_zombie_or_dead_descendants(self):
        for state in ("Z (zombie)", "X (dead)"):
            statuses = {
                11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n",
                12: "State:\t" + state + "\n",
                13: "State:\tR (running)\nVmRSS:\t40 kB\n",
            }
            with self.subTest(state=state), proc_tree(statuses, {11: [12, 13]}) as reads:
                self.assertEqual(isolation._process_tree_rss(11), 140 * 1024)
            self.assertIn("/proc/12/task/12/children", reads)
            self.assertIn("/proc/13/task/13/children", reads)

    def test_retired_child_requires_a_singleton_task_without_children(self):
        statuses = {
            11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n",
            12: "State:\tZ (zombie)\n",
            13: "State:\tS (sleeping)\nVmRSS:\t40 kB\n",
        }
        cases = (({12: [12, 13]}, {11: [12]}), ({12: []}, {11: [12]}),
                 ({}, {11: [12], 12: [13]}))
        for threads, children in cases:
            with self.subTest(threads=threads, children=children), \
                    proc_tree(statuses, children, threads=threads):
                with self.assertRaises(ValueError):
                    isolation._process_tree_rss(11)

    def test_rss_does_not_retire_the_worker_itself(self):
        for state in ("Z (zombie)", "X (dead)"):
            with self.subTest(state=state), proc_tree({11: "State:\t" + state + "\n"}, {}):
                with self.assertRaises(ValueError):
                    isolation._process_tree_rss(11)
        for pid in (0, -1, True, "11"):
            with self.subTest(pid=pid), self.assertRaises(ValueError):
                isolation._process_tree_rss(pid)

    def test_rss_rejects_live_unknown_and_malformed_observations(self):
        invalid = (
            "State:\tS (sleeping)\n",
            "State:\t? (unknown)\nVmRSS:\t40 kB\n",
            "VmRSS:\t40 kB\n",
            "State:\nVmRSS:\t40 kB\n",
            "State:\tZ\n",
            "State:\tS (sleeping)\nState:\tZ (zombie)\n",
            "State:\tZ (zombie)\nVmRSS:\t0 kB\n",
            "State:\tS (sleeping)\nVmRSS:\t40 MB\n",
            "State:\tS (sleeping)\nVmRSS:\tunknown kB\n",
            "State:\tS (sleeping)\nVmRSS:\t-1 kB\n",
            "State:\tS (sleeping)\nVmRSS:\t40 kB\nVmRSS:\t41 kB\n",
        )
        for status in invalid:
            statuses = {11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n", 12: status}
            with self.subTest(status=status), proc_tree(statuses, {11: [12]}):
                with self.assertRaises(ValueError):
                    isolation._process_tree_rss(11)

    def test_rss_does_not_skip_unreadable_or_disappeared_process_records(self):
        paths = ("/proc/11/status", "/proc/12/status", "/proc/12/task", "/proc/12/task/12/children")
        for status in ("State:\tS (sleeping)\nVmRSS:\t40 kB\n", "State:\tZ (zombie)\n"):
            statuses = {11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n", 12: status}
            for path in paths:
                for error_type in (FileNotFoundError, PermissionError):
                    with self.subTest(path=path, status=status, error=error_type.__name__), \
                            proc_tree(statuses, {11: [12]}, errors={path: error_type(path)}):
                        with self.assertRaises(error_type):
                            isolation._process_tree_rss(11)

    def test_absolute_deadlines_and_cleanup_reserve(self):
        cases = [
            (740, receipt(), "worker_cleanup_reserve_exhausted"),
            (240, receipt(load_started_monotonic=120), "load_deadline_exhausted"),
            (200, receipt(inference_started_monotonic=110, active_request_started_monotonic=140), "request_deadline_exhausted"),
            (590, receipt(inference_started_monotonic=110), "aggregate_request_deadline_exhausted"),
            (150, receipt(inference_started_monotonic=110, active_request_started_monotonic=140), None),
        ]
        for now, value, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(isolation._deadline_reason(value, now, 100, {}), expected)
        preparing = receipt(worker_started_monotonic=None)
        preparing["phase"] = "preparing"
        self.assertIsNone(isolation._deadline_reason(preparing, 109, 100, {}))
        self.assertEqual(isolation._deadline_reason(preparing, 110, 100, {}), "worker_start_receipt_unavailable")
        for bad in (True, float("nan"), float("inf"), 999):
            with self.subTest(clock=bad), self.assertRaises(ValueError):
                isolation._deadline_reason(receipt(load_started_monotonic=bad), 150, 100, {})
        anchors = {}
        isolation._deadline_reason(receipt(inference_started_monotonic=110), 120, 100, anchors)
        with self.assertRaises(ValueError):
            isolation._deadline_reason(receipt(inference_started_monotonic=111), 121, 100, anchors)

    def test_absent_or_unowned_unit_is_never_signalled(self):
        absent = {"LoadState": "not-found", "ActiveState": "inactive"}
        with patch.object(isolation, "_empty_group", return_value=True), patch.object(isolation, "_run") as run:
            result = isolation._cleanup(UNIT, None, owned=False, initial=absent)
            self.assertTrue(result["confirmed"])
            self.assertTrue(result["unit_absent"])
            result = isolation._cleanup(UNIT, None, owned=False, initial={"LoadState": "loaded"})
            self.assertFalse(result["confirmed"])
            run.assert_not_called()

    def test_completed_native_budget_is_not_charged_for_cleanup(self):
        anchors = {}
        value = receipt(inference_started_monotonic=110, inference_completed_monotonic=589)
        self.assertIsNone(isolation._deadline_reason(value, 600, 100, anchors))
        self.assertIsNone(isolation._deadline_reason(value, 610, 100, anchors))
        for changed in (None, 590, 109, 999):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                isolation._deadline_reason(receipt(inference_started_monotonic=110,
                                                  inference_completed_monotonic=changed), 610, 100, anchors)
        self.assertEqual(isolation._deadline_reason(receipt(inference_started_monotonic=110), 600, 100, {}),
                         "aggregate_request_deadline_exhausted")
        self.assertEqual(isolation._deadline_reason(receipt(inference_started_monotonic=110,
                                                           inference_completed_monotonic=591), 600, 100, {}),
                         "aggregate_request_deadline_exhausted")

    def test_stop_is_requested_even_when_worker_already_exited(self):
        inactive = {"ActiveState": "inactive", "SubState": "dead", "MainPID": "0", "ControlPID": "0"}
        with patch.object(isolation, "_show", return_value=inactive), \
                patch.object(isolation, "_empty_group", return_value=True), \
                patch.object(isolation, "_run", return_value=subprocess.CompletedProcess([], 0, "", "")) as run:
            result = isolation._cleanup(UNIT, "/system.slice/" + UNIT, owned=True, initial={})
        self.assertTrue(result["confirmed"])
        self.assertEqual(run.call_args.args[0][-3:], ["stop", "--no-block", UNIT])

    def test_unreadable_manager_still_gets_owned_stop_and_bounded_kill(self):
        clock = Clock()
        with patch.object(isolation.time, "monotonic", clock.monotonic), \
                patch.object(isolation.time, "sleep", clock.sleep), \
                patch.object(isolation, "_show", side_effect=RuntimeError("unreadable")), \
                patch.object(isolation, "_run", return_value=subprocess.CompletedProcess([], 0, "", "")) as run:
            result = isolation._cleanup(UNIT, "/system.slice/" + UNIT, owned=True, initial={})
        self.assertFalse(result["confirmed"])
        self.assertTrue(result["forced_kill"])
        self.assertEqual(result["elapsed_seconds"], 20)
        self.assertTrue(any("--kill-whom=all" in call.args[0] for call in run.call_args_list))
        self.assertTrue(all(call.args[1] <= 2 for call in run.call_args_list))

    def test_terminal_preexit_snapshot_survives_documented_cgroup_pruning(self):
        work = Path("/tmp/work")
        value = receipt()
        sample = self.memory_observation(work)
        sample["observed_monotonic"] = 109
        value["worker_terminal_memory"] = sample
        finished = properties(work, MainPID="0", SubState="exited", ExecMainCode="1", ExecMainExitTimestampMonotonic="110000000")
        with patch.object(isolation.os, "getuid", return_value=1001), \
                patch.object(isolation, "_counters", side_effect=FileNotFoundError()), \
                patch.object(isolation, "_empty_group", return_value=True):
            result = isolation._terminal_memory(UNIT, work, value, properties(work), finished)
            self.assertTrue(result["verified"])
            self.assertTrue(result["kernel_cgroup_pruned"])
            self.assertEqual(result["memory_peak_bytes"], 456)
            value["worker_terminal_memory"]["properties"]["InvocationID"] = "b" * 32
            with self.assertRaises(ValueError):
                isolation._terminal_memory(UNIT, work, value, properties(work), finished)

    def test_monitor_failed_creation_is_failed_even_with_noop_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            absent = {"Id": UNIT, "LoadState": "not-found", "ActiveState": "inactive", "SubState": "dead"}
            with patch.object(isolation, "_show", return_value=absent), \
                    patch.object(isolation, "_empty_group", return_value=True), \
                    patch.object(isolation, "_run") as run:
                result = isolation.monitor_service(UNIT, work)
            self.assertEqual(result["status"], "failed")
            self.assertTrue(result["cleanup_confirmed"])
            self.assertEqual(json.loads((work / "supervision.json").read_text()), result)
            run.assert_not_called()

    def test_monitor_stops_on_interrupt_and_persists_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            clock = Clock()
            with patch.object(isolation.time, "monotonic", clock.monotonic), \
                    patch.object(isolation.os, "getuid", return_value=1001), \
                    patch.object(isolation, "_show", side_effect=[properties(work), KeyboardInterrupt()]), \
                    patch.object(isolation, "_cleanup", return_value={"confirmed": True}) as cleanup:
                result = isolation.monitor_service(UNIT, work)
            self.assertEqual(result["status"], "failed")
            self.assertTrue(result["cleanup_confirmed"])
            self.assertEqual(result["stop_reason"], "supervision_observation_failed:KeyboardInterrupt")
            self.assertTrue(cleanup.call_args.kwargs["owned"])
            self.assertEqual(cleanup.call_args.kwargs["worker_deadline"], 760)

    def test_complete_monitor_requires_verified_memory_exit_and_cleanup(self):
        for cleanup_ok in (True, False):
            with self.subTest(cleanup_ok=cleanup_ok), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                clock = Clock()
                running = properties(work)
                finished = properties(work, MainPID="0", SubState="exited", ExecMainCode="1", ControlGroup="",
                                      ExecMainExitTimestampMonotonic="101200000")
                active_receipt = receipt(inference_started_monotonic=100.1)
                complete_receipt = receipt(inference_started_monotonic=100.1)
                complete_receipt["phase"] = "worker_complete"
                sample = self.memory_observation(work)
                sample["observed_monotonic"] = 101.1
                complete_receipt["worker_terminal_memory"] = sample
                with patch.object(isolation.time, "monotonic", clock.monotonic), \
                        patch.object(isolation.time, "sleep", clock.sleep), \
                        patch.object(isolation.os, "getuid", return_value=1001), \
                        patch.object(isolation, "_show", side_effect=[running, running, finished]), \
                        patch.object(isolation, "_read_receipt", side_effect=[active_receipt, complete_receipt]), \
                        patch.object(isolation, "service_memory", return_value=sample), \
                        patch.object(isolation, "_process_tree_rss", return_value=321), \
                        patch.object(isolation, "_counters", side_effect=FileNotFoundError()), \
                        patch.object(isolation, "_empty_group", return_value=True), \
                        patch.object(isolation, "_cleanup", return_value={"confirmed": cleanup_ok}) as cleanup:
                    result = isolation.monitor_service(UNIT, work)
                self.assertEqual(result["status"], "passed" if cleanup_ok else "failed")
                self.assertEqual(result["observed_peak_rss_bytes"], 321)
                self.assertTrue(result["terminal_memory"]["kernel_cgroup_pruned"])
                self.assertEqual(result["before_stop_properties"]["ExecMainStatus"], "0")
                self.assertTrue(cleanup.call_args.kwargs["owned"])

    def test_retired_child_during_cleanup_still_requires_final_worker_proof(self):
        cases = (
            ("worker_complete", True, "0", "passed"),
            ("worker_complete", False, "0", "failed"),
            ("cleanup", True, "0", "failed"),
            ("worker_complete", True, "1", "failed"),
        )
        for phase, terminal_proof, exit_status, expected in cases:
            with self.subTest(phase=phase, proof=terminal_proof, exit_status=exit_status), \
                    tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                clock = Clock()
                running = properties(work)
                finished = properties(work, MainPID="0", SubState="exited", ExecMainCode="1",
                                      ExecMainStatus=exit_status, ControlGroup="",
                                      ExecMainExitTimestampMonotonic="101400000")
                cleaning = receipt(inference_started_monotonic=100.1, inference_completed_monotonic=100.9)
                cleaning["phase"] = "cleanup"
                complete = receipt(inference_started_monotonic=100.1, inference_completed_monotonic=100.9)
                complete["phase"] = phase
                sample = self.memory_observation(work)
                if terminal_proof:
                    complete["worker_terminal_memory"] = {**sample, "observed_monotonic": 101.3}
                statuses = {
                    11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n",
                    12: "State:\tZ (zombie)\n",
                }
                with proc_tree(statuses, {11: [12]}), \
                        patch.object(isolation.time, "monotonic", clock.monotonic), \
                        patch.object(isolation.time, "sleep", clock.sleep), \
                        patch.object(isolation.os, "getuid", return_value=1001), \
                        patch.object(isolation, "_show", side_effect=[running, running, running, finished]) as show, \
                        patch.object(isolation, "_read_receipt", side_effect=[cleaning, cleaning, complete]), \
                        patch.object(isolation, "service_memory", return_value=sample), \
                        patch.object(isolation, "_counters", side_effect=FileNotFoundError()), \
                        patch.object(isolation, "_empty_group", return_value=True), \
                        patch.object(isolation, "_cleanup", return_value={"confirmed": True}):
                    result = isolation.monitor_service(UNIT, work)
                self.assertEqual(result["status"], expected)
                self.assertTrue(result["cleanup_confirmed"])
                self.assertEqual(result["observed_peak_rss_bytes"], 100 * 1024)
                self.assertEqual(show.call_count, 4)
                self.assertEqual(result["observation_stage"], "terminal_memory")
                self.assertEqual(json.loads((work / "supervision.json").read_text()), result)

    def test_rss_failure_stays_failed_and_preserves_latest_verified_kernel_peak(self):
        for unavailable in (ValueError("unavailable"), FileNotFoundError("unavailable"), 0):
            with self.subTest(unavailable=repr(unavailable)), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                clock = Clock()
                running = properties(work)
                sample = self.memory_observation(work)
                latest = {**sample, "memory_peak_bytes": 789}
                cleaning = receipt(inference_started_monotonic=100.1, inference_completed_monotonic=100.9)
                cleaning["phase"] = "cleanup"
                with patch.object(isolation.time, "monotonic", clock.monotonic), \
                        patch.object(isolation.time, "sleep", clock.sleep), \
                        patch.object(isolation.os, "getuid", return_value=1001), \
                        patch.object(isolation, "_show", return_value=running), \
                        patch.object(isolation, "_read_receipt", return_value=cleaning), \
                        patch.object(isolation, "service_memory", side_effect=[sample, latest]), \
                        patch.object(isolation, "_process_tree_rss", side_effect=[321, unavailable]), \
                        patch.object(isolation, "_cleanup", return_value={"confirmed": True}):
                    result = isolation.monitor_service(UNIT, work)
                self.assertEqual(result["status"], "failed")
                self.assertTrue(result["cleanup_confirmed"])
                self.assertTrue(result["stop_reason"].startswith("supervision_observation_failed:"))
                self.assertEqual(result["observation_stage"], "rss")
                self.assertEqual(result["observed_peak_rss_bytes"], 321)
                self.assertEqual(result["observed_cgroup_peak_bytes"], 789)
                self.assertEqual(result["last_resource_observation"]["memory_peak_bytes"], 789)
                self.assertNotIn("terminal_memory", result)

    def test_cleanup_does_not_outlive_the_absolute_worker_budget(self):
        clock = Clock()
        busy = {"ActiveState": "deactivating", "SubState": "stop-sigterm", "MainPID": "11"}
        with patch.object(isolation.time, "monotonic", clock.monotonic), \
                patch.object(isolation.time, "sleep", clock.sleep), \
                patch.object(isolation, "_show", return_value=busy), \
                patch.object(isolation, "_empty_group", return_value=False), \
                patch.object(isolation, "_run", return_value=subprocess.CompletedProcess([], 0, "", "")):
            result = isolation._cleanup(UNIT, "/system.slice/" + UNIT, owned=True, initial={}, worker_deadline=104)
        self.assertFalse(result["confirmed"])
        self.assertTrue(result["forced_kill"])
        self.assertEqual(result["elapsed_seconds"], 3)

    def test_receipt_read_is_bounded_before_parsing(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / "receipt.json").write_text(json.dumps(receipt()))
            self.assertEqual(isolation._read_receipt(work), receipt())
            with patch.object(isolation, "MAX_RECEIPT_BYTES", 10):
                with self.assertRaises(ValueError):
                    isolation._read_receipt(work)


if __name__ == "__main__":
    unittest.main()
