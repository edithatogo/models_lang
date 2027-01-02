"""Offline contracts for the owned service; no sudo, models or network calls."""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import io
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
def proc_tree(statuses, children, *, threads=None, errors=None, task_statuses=None):
    """Supply only authored proc records; all other paths retain normal behavior."""
    errors = errors or {}
    threads = threads or {}
    task_statuses = task_statuses or {}
    files, tasks, reads = {}, {}, []
    for pid, status in statuses.items():
        base = "/proc/" + str(pid)
        files[base + "/status"] = status
        tasks[base + "/task"] = []
        for tid in threads.get(pid, [pid]):
            task = base + "/task/" + str(tid)
            files[task + "/children"] = " ".join(str(child) for child in children.get(tid, []))
            if tid in task_statuses or tid == pid:
                files[task + "/status"] = task_statuses.get(tid, status)
            tasks[base + "/task"].append(Path(task))
    original_read, original_iterdir, original_open = Path.read_text, Path.iterdir, Path.open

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

    def open_file(path, mode="r", *args, **kwargs):
        if not str(path).startswith("/proc/"):
            return original_open(path, mode, *args, **kwargs)
        value = read(path)
        if "b" in mode:
            return io.BytesIO(value.encode("utf-8") if isinstance(value, str) else value)
        return io.StringIO(value)

    with patch.object(Path, "read_text", read), patch.object(Path, "iterdir", iterdir), \
            patch.object(Path, "open", open_file):
        yield reads


class Clock:
    def __init__(self, now=101):
        self.now = now

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class LiquidIsolationTests(unittest.TestCase):
    def test_historical_dispatch_commands_remain_byte_identical(self):
        expected = {
            "work": "4e66be13995c7f675394b5e91af93b7cc7120f7d975f03d24543b997b11bbe75",
            "liquid-d03-cpu-123": "2468fcda92164bb7eda5686aaef41072ad98eda89200c4eb013a10da2cc13b93",
            "d03-wave-base-123": "856a94755469a32f22c1e72a85b8114dd55024bcc295fb4f87f0d0b586befc4d",
            "d03-wave-rubric-123": "26f6ee53dd26f3e289a97c6a4a7a024d3db2d0bb2ead28007fbe158ed56dab1b",
            "d03-wave-pairs-123": "da07aada3eb7dcdb57942c77c8d375360baa07cc33b8316532ff73947ece4feb",
            "d03-wave-rank-123": "edcdc14559764b6479e1657f6b302c5921e30250c299f37194b7f7b97be862c9",
            "prompt-stage-p00-123": "b955276ba2d3dbeb87472e989ff4e13853c6424af65c7e95b4145c2d87dcad9b",
            "prompt-stage-instructions-123": "611db8927b7e2f49acb9883afde49cc9c4e57822b5925a7292a0509c2db01fb1",
            "prompt-stage-definitions-123": "d7b752907b98f3ad5b510e1c54ded2e39db914e3090d60bb0a4c7b9a6c28c188",
            "prompt-stage-combined-123": "83e37ab9c16ab4bc4ff68b760f625a3e060cd83cb5c056153142eecd4337c57e",
        }
        for name, digest in expected.items():
            with self.subTest(name=name):
                command = isolation.service_command("liquid-test-123.service", Path("/tmp") / name,
                                                    Path("/tmp/producer"), Path("/usr/bin/python3"), 1001)
                raw = json.dumps(command, separators=(",", ":")).encode()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)

    def test_prompt_stage_has_one_explicit_worker_and_fixed_limits(self):
        for arm in ("p00", "instructions", "definitions", "combined"):
            work = Path("/tmp/prompt-stage-" + arm + "-123")
            args = isolation.service_command(UNIT, work, REPO, Path("/usr/bin/python3"), 1001)
            self.assertEqual(args[args.index("-m") + 1], "training.prompt_qualification_stage")
            for setting in ("CPUQuota=300%", "TasksMax=128", "ReadOnlyPaths=" + str(work / "assets"),
                            "MemoryMax=6442450944", "MemorySwapMax=0", "PrivateNetwork=yes",
                            "RuntimeMaxSec=640", "TimeoutStopSec=20"):
                self.assertIn("--property=" + setting, args)
        for name in ("prompt-stage-unknown-123", "prompt-stage-p00-0", "prompt-stage-p00-01",
                     "prompt-stage-p00-123-extra", "prompt-stage-training.other-123"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                isolation.service_command(UNIT, Path("/tmp") / name, REPO, Path("/usr/bin/python3"), 1001)

    def test_prompt_stage_readback_refuses_wrong_identity_or_limits(self):
        work = Path("/tmp/prompt-stage-p00-123")
        values = properties(work, ReadOnlyPaths=str(work / "assets"), TasksMax="128", CPUQuotaPerSecUSec="3s")
        values["ExecStart"] = values["ExecStart"].replace("training.decision_models.liquid_cpu_canary",
                                                       "training.prompt_qualification_stage")
        self.assertTrue(self.memory_observation(work, values=values)["verified"])
        changes = [{"ReadOnlyPaths": ""}, {"TasksMax": "129"}, {"PrivateNetwork": "no"}]
        for module in ("training.decision_models.d03_wave", "training.decision_models.liquid_cpu_canary",
                       "training.anything"):
            changes.append({"ExecStart": values["ExecStart"].replace("training.prompt_qualification_stage", module)})
        for change in changes:
            with self.subTest(change=change):
                self.assertFalse(self.memory_observation(work, values={**values, **change})["verified"])
        for quota in ("", "2s", "4s"):
            with self.subTest(quota=quota):
                self.assertFalse(self.memory_observation(work, values={**values, "CPUQuotaPerSecUSec": quota})["verified"])

    def test_ranking_stage_uses_only_explicit_module_and_identical_limits(self):
        for arm in ("r00", "r02"):
            work = Path("/tmp/ranking-stage-" + arm + "-123")
            args = isolation.service_command(UNIT, work, REPO, Path("/usr/bin/python3"), 1001)
            self.assertEqual(args[args.index("-m") + 1], "training.prompt_ranking_stage")
            for setting in ("CPUQuota=300%", "MemoryMax=6442450944", "MemorySwapMax=0", "TasksMax=128",
                            "ReadOnlyPaths=" + str(work / "assets"), "PrivateNetwork=yes"):
                self.assertIn("--property=" + setting, args)
            values = properties(work, ReadOnlyPaths=str(work / "assets"), TasksMax="128", CPUQuotaPerSecUSec="3s")
            values["ExecStart"] = values["ExecStart"].replace("training.decision_models.liquid_cpu_canary",
                                                           "training.prompt_ranking_stage")
            self.assertTrue(self.memory_observation(work, values=values)["verified"])
            values["ExecStart"] = values["ExecStart"].replace("training.prompt_ranking_stage", "training.anything")
            self.assertFalse(self.memory_observation(work, values=values)["verified"])
        for name in ("ranking-stage-r01-123", "ranking-stage-r02-0", "ranking-stage-r00-01",
                     "ranking-stage-r00-123-more"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                isolation.service_command(UNIT, Path("/tmp") / name, REPO, Path("/usr/bin/python3"), 1001)

    def transition_fixture(self, work, *, now=101.25):
        prior = self.memory_observation(work)
        prior["observed_monotonic"] = 101.0
        sample = deepcopy(prior)
        sample["observed_monotonic"] = 101.1
        completed = receipt(inference_started_monotonic=100.1, inference_completed_monotonic=101.0)
        completed.update(phase="worker_complete", status="completed", worker_terminal_memory=sample)
        failed = {**deepcopy(prior), "verified": False, "active": False,
                  "private_network_verified": False, "network_namespace": None,
                  "observed_monotonic": now}
        report = {"before_stop_properties": properties(work), "last_resource_observation": failed,
                  "resource_observation_failure": {"stage": "resource_readback",
                                                   "failed_monotonic": now, "observation": failed}}
        finished = properties(work, MainPID="0", SubState="exited", ExecMainCode="1",
                              ExecMainExitTimestampMonotonic="101500000")
        return prior, completed, report, finished

    @contextmanager
    def vanished_worker(self, error=None):
        original = Path.stat

        def stat(path, *args, **kwargs):
            if str(path) == "/proc/11":
                raise FileNotFoundError(str(path)) if error is None else error
            return original(path, *args, **kwargs)

        with patch.object(Path, "stat", stat):
            yield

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

    def test_retired_task_diagnostics_distinguish_retired_and_live_threads_without_acceptance(self):
        statuses = {11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n", 12: "State:\tZ (zombie)\n"}
        for state, rss, child_ids in (("Z (zombie)", "", []), ("X (dead)", "", []),
                                     ("S (sleeping)", "VmRSS:\t40 kB\n", [14])):
            with self.subTest(state=state), proc_tree(
                    statuses, {11: [12], 13: child_ids}, threads={12: [12, 13]},
                    task_statuses={13: "Name:\tPRIVATE_TASK\nState:\t" + state + "\n" + rss}):
                detail = {}
                with self.assertRaisesRegex(ValueError, "retired descendant task or child observation is ambiguous"):
                    isolation._process_tree_rss(11, diagnostic=detail)
            self.assertEqual(detail["reason"], "retired_tasks_ambiguous")
            witness = detail["retired_tasks"]
            self.assertIs(witness["diagnostic_only"], True)
            self.assertEqual(witness["task_limit"], 128)
            self.assertFalse(witness["task_limit_exceeded"])
            self.assertEqual([row["tid"] for row in witness["tasks"]], [12, 13])
            self.assertEqual([row["state"] for row in witness["tasks"]], ["Z", state[0]])
            self.assertEqual(witness["tasks"][1]["rss_fields"], int(bool(rss)))
            self.assertEqual(witness["tasks"][1]["child_pids"], child_ids)
            self.assertEqual(witness["tasks"][1]["child_count"], len(child_ids))
            self.assertNotIn("PRIVATE_", json.dumps(detail))

    def test_retired_task_diagnostics_are_optional_and_keep_all_other_reader_paths_unchanged(self):
        statuses = {11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n", 12: "State:\tZ (zombie)\n"}
        with proc_tree(statuses, {11: [12]}, threads={12: [12, 13]}) as reads:
            with self.assertRaisesRegex(ValueError, "retired descendant task or child observation is ambiguous"):
                isolation._process_tree_rss(11)
        self.assertFalse(any(name.endswith("/status") and "/task/" in name for name in reads))
        with proc_tree(statuses, {11: [12]}) as reads:
            detail = {}
            self.assertEqual(isolation._process_tree_rss(11, diagnostic=detail), 100 * 1024)
        self.assertNotIn("retired_tasks", detail)
        self.assertNotIn("/proc/12/task/12/status", reads)

    def test_retired_task_diagnostics_retain_failed_reads_without_overwriting_the_original_failure(self):
        statuses = {11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n", 12: "State:\tZ (zombie)\n"}
        for entry in ("status", "children"):
            for error, kind in ((FileNotFoundError("PRIVATE_ERROR"), "FileNotFoundError"),
                                (PermissionError("PRIVATE_ERROR"), "PermissionError"),
                                (UnicodeError("PRIVATE_ERROR"), "UnicodeError"),
                                (RuntimeError("PRIVATE_ERROR"), "unclassified"),
                                (KeyboardInterrupt(), "KeyboardInterrupt")):
                with self.subTest(entry=entry, kind=kind), proc_tree(
                        statuses, {11: [12]}, threads={12: [12, 13]},
                        task_statuses={13: "State:\tS (sleeping)\nVmRSS:\t40 kB\n"},
                        errors={"/proc/12/task/13/" + entry: error}):
                    detail = {}
                    with self.assertRaisesRegex(ValueError, "retired descendant task or child observation is ambiguous"):
                        isolation._process_tree_rss(11, diagnostic=detail)
                row = detail["retired_tasks"]["tasks"][1]
                self.assertEqual(row[entry + "_error"], kind)
                self.assertEqual(row["state"] if entry == "status" else row["child_count"], None)
                self.assertEqual(detail["reader_stage"], "retired_tasks_validation")
                self.assertNotIn("PRIVATE_", json.dumps(detail))

    def test_retired_task_diagnostics_bound_task_and_child_counts_and_sanitize_invalid_fields(self):
        statuses = {11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n", 12: "State:\tZ (zombie)\n"}
        tids = list(range(12, 142))
        child_ids = list(range(1000, 1130))
        with proc_tree(statuses, {11: [12], 13: child_ids, 14: [1, "PRIVATE_CHILD"]}, threads={12: tids},
                       task_statuses={tid: "State:\tPRIVATE_STATE\nVmRSS:\tPRIVATE_RSS kB\n" for tid in tids}) as reads:
            detail = {}
            with self.assertRaisesRegex(ValueError, "retired descendant task or child observation is ambiguous"):
                isolation._process_tree_rss(11, diagnostic=detail)
        witness = detail["retired_tasks"]
        self.assertEqual(detail["task_count"], 129)
        self.assertEqual(len(witness["tasks"]), 128)
        self.assertTrue(witness["task_limit_exceeded"])
        self.assertEqual(witness["tasks"][-1]["tid"], 139)
        self.assertFalse(any(name.startswith(("/proc/12/task/140/", "/proc/12/task/141/")) for name in reads))
        self.assertEqual(witness["tasks"][1]["child_pids"], child_ids[:128])
        self.assertEqual(witness["tasks"][1]["child_count"], 129)
        self.assertTrue(witness["tasks"][1]["child_limit_exceeded"])
        self.assertEqual(witness["tasks"][2]["child_pids"], [1, None])
        self.assertIsNone(witness["tasks"][0]["state"])
        self.assertNotIn("PRIVATE_", json.dumps(detail))
        self.assertLess(len(json.dumps(detail)), 512 * 1024)

    def test_retired_task_diagnostics_bound_each_read_and_reject_invalid_task_id_without_reading_it(self):
        statuses = {11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n", 12: "State:\tZ (zombie)\n"}
        with proc_tree(statuses, {11: [12], 13: ["PRIVATE_CHILD" * 1000]}, threads={12: [12, 13, "PRIVATE_TID"]},
                       task_statuses={13: "PRIVATE_STATUS" * 1000}) as reads:
            detail = {}
            with self.assertRaisesRegex(ValueError, "retired descendant task or child observation is ambiguous"):
                isolation._process_tree_rss(11, diagnostic=detail)
        row, invalid = detail["retired_tasks"]["tasks"][1:]
        self.assertEqual((row["status_bytes"], row["children_bytes"]), (4097, 4097))
        self.assertEqual((row["status_error"], row["children_error"]), ("byte_limit_exceeded", "byte_limit_exceeded"))
        self.assertIsNone(row["state"])
        self.assertIsNone(row["child_count"])
        self.assertIsNone(invalid["tid"])
        self.assertEqual(invalid["status_error"], "task_id_unavailable")
        self.assertFalse(any("PRIVATE_TID" in name for name in reads))
        self.assertNotIn("PRIVATE_", json.dumps(detail))

    def test_retired_task_diagnostics_cannot_replace_failure_when_the_witness_collector_is_interrupted(self):
        statuses = {11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n", 12: "State:\tZ (zombie)\n"}
        for error, kind in ((RuntimeError("PRIVATE_ERROR"), "unclassified"), (KeyboardInterrupt(), "KeyboardInterrupt")):
            with self.subTest(kind=kind), proc_tree(statuses, {11: [12]}, threads={12: [12, 13]}), \
                    patch.object(isolation, "_retired_tasks_diagnostic", side_effect=error):
                detail = {}
                with self.assertRaisesRegex(ValueError, "retired descendant task or child observation is ambiguous"):
                    isolation._process_tree_rss(11, diagnostic=detail)
            self.assertEqual(detail["retired_tasks"], {"diagnostic_only": True, "error_type": kind})
            self.assertEqual(detail["reason"], "retired_tasks_ambiguous")
            self.assertNotIn("PRIVATE_", json.dumps(detail))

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

    def test_rss_failures_keep_distinct_bounded_reader_diagnostics_and_original_rejection(self):
        cases = (
            ("State:\tPRIVATE_UNKNOWN_STATE\nVmRSS:\t40 kB\n", {}, {},
             "state_validation", "state_unavailable", None, 1, 1),
            ("State:\tS (sleeping)\nPRIVATE_STATUS_CONTENT\n", {}, {},
             "rss_validation", "rss_unavailable", "S", 1, 0),
            ("State:\tZ (zombie)\n", {12: [12, 13]}, {},
             "retired_tasks_validation", "retired_tasks_ambiguous", "Z", 1, 0),
            ("State:\tZ (zombie)\n", {}, {12: [13]},
             "retired_children_validation", "retired_children_ambiguous", "Z", 1, 0),
            ("State:\tS (sleeping)\nVmRSS:\tPRIVATE_NUMBER kB\n", {}, {},
             "rss_integer_validation", "integer_unavailable", "S", 1, 1),
            (("State:\tS (sleeping)\nVmRSS:\t40 kB\n" * 100), {}, {},
             "state_validation", "state_unavailable", None, 2, 2),
        )
        for status, threads, children, stage, reason, state, state_fields, rss_fields in cases:
            with self.subTest(reason=reason, state_fields=state_fields), tempfile.TemporaryDirectory() as directory:
                work, clock = Path(directory), Clock()
                running = properties(work)
                sample = self.memory_observation(work)
                cleaning = receipt(inference_started_monotonic=100.1, inference_completed_monotonic=100.9)
                statuses = {11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n", 12: status}
                with proc_tree(statuses, {11: [12], **children}, threads=threads), \
                        patch.object(isolation.time, "monotonic", clock.monotonic), \
                        patch.object(isolation.os, "getuid", return_value=1001), \
                        patch.object(isolation, "_show", return_value=running), \
                        patch.object(isolation, "_read_receipt", return_value=cleaning), \
                        patch.object(isolation, "service_memory", return_value=sample), \
                        patch.object(isolation, "_cleanup", return_value={"confirmed": True}) as cleanup:
                    result = isolation.monitor_service(UNIT, work)
                failure = result["resource_observation_failure"]
                self.assertEqual((failure["stage"], failure["error_type"]), ("rss", "ValueError"))
                detail = failure["diagnostic"]
                self.assertEqual((detail["reader_stage"], detail["reason"]), (stage, reason))
                self.assertEqual((detail["pid"], detail["pid_role"]), (12, "descendant"))
                self.assertEqual((detail["state"], detail["state_fields"], detail["rss_fields"]),
                                 (state, state_fields, rss_fields))
                self.assertIs(detail["diagnostic_only"], True)
                self.assertNotIn("PRIVATE_", json.dumps(result))
                self.assertEqual(result["terminal_transition"]["stop_reason"], "terminal_memory_missing")
                self.assertEqual(result["status"], "failed")
                self.assertTrue(result["cleanup_confirmed"])
                cleanup.assert_called_once()

    def test_rss_read_diagnostics_preserve_permission_and_missing_errors_without_raw_text(self):
        cases = (("/proc/11/status", "status_read", 11, "worker"),
                 ("/proc/12/status", "status_read", 12, "descendant"),
                 ("/proc/12/task", "task_list", 12, "descendant"),
                 ("/proc/12/task/12/children", "children_read", 12, "descendant"))
        statuses = {11: "State:\tS (sleeping)\nVmRSS:\t100 kB\n",
                    12: "State:\tS (sleeping)\nVmRSS:\t40 kB\n"}
        for path, stage, pid, role in cases:
            for error_type in (FileNotFoundError, PermissionError):
                with self.subTest(path=path, error_type=error_type.__name__), \
                        proc_tree(statuses, {11: [12]}, errors={path: error_type("PRIVATE_ERROR_TEXT")}):
                    detail = {}
                    with self.assertRaises(error_type):
                        isolation._process_tree_rss(11, diagnostic=detail)
                    self.assertEqual((detail["reader_stage"], detail["reason"]), (stage, "read_failed"))
                    self.assertEqual((detail["pid"], detail["pid_role"]), (pid, role))
                    self.assertNotIn("PRIVATE_", json.dumps(detail))

    def test_present_worker_state_is_bounded_diagnostic_only_and_never_admitted(self):
        cases = ((b"State:\tS (sleeping)\nVmRSS:\t100 kB\nPRIVATE_DATA\n", "S", "present_process_observed"),
                 (b"State:\tZ (zombie)\nPRIVATE_DATA\n", "Z", "present_process_observed"),
                 (b"State:\tPRIVATE_STATE\n", None, "state_unavailable"),
                 (b"PRIVATE_DATA" * 1000, None, "status_too_large"))
        for raw, state, reason in cases:
            with self.subTest(state=state, reason=reason), tempfile.TemporaryDirectory() as directory:
                work, clock = Path(directory), Clock(now=101.5)
                prior, completed, report, _ = self.transition_fixture(work)
                with patch.object(isolation.time, "monotonic", clock.monotonic), \
                        patch.object(isolation.os, "getuid", return_value=1001), \
                        patch.object(Path, "stat", return_value=object()), \
                        patch.object(Path, "open", return_value=io.BytesIO(raw)):
                    with self.assertRaisesRegex(ValueError, "terminal_transition_worker_still_present"):
                        isolation._terminal_transition(UNIT, work, completed, properties(work),
                                                       100, {}, prior, report)
                transition = report["terminal_transition"]
                detail = transition["present_worker"]
                self.assertEqual((detail["pid"], detail["pid_role"]), (11, "worker"))
                self.assertEqual((detail["state"], detail["reason"]), (state, reason))
                self.assertIs(detail["diagnostic_only"], True)
                self.assertLessEqual(detail["status_bytes"], 4097)
                self.assertFalse(transition["eligible"])
                self.assertEqual(transition["observations"], [])
                self.assertNotIn("PRIVATE_", json.dumps(report))

    def test_present_worker_diagnostic_errors_cannot_replace_failure_or_prevent_cleanup(self):
        for error in (PermissionError("PRIVATE_ERROR"), FileNotFoundError("PRIVATE_ERROR"),
                      UnicodeError("PRIVATE_ERROR"), RuntimeError("PRIVATE_ERROR"), KeyboardInterrupt()):
            with self.subTest(error_type=type(error).__name__), tempfile.TemporaryDirectory() as directory:
                work, clock = Path(directory), Clock(now=101.25)
                prior, completed, saved, _ = self.transition_fixture(work)
                failed = saved["resource_observation_failure"]["observation"]
                original_open, original_stat = Path.open, Path.stat

                def open_file(path, *args, **kwargs):
                    if str(path) == "/proc/11/status":
                        raise error
                    return original_open(path, *args, **kwargs)

                def stat_file(path, *args, **kwargs):
                    if str(path) == "/proc/11":
                        return object()
                    return original_stat(path, *args, **kwargs)

                with patch.object(isolation.time, "monotonic", clock.monotonic), \
                        patch.object(isolation.time, "sleep", clock.sleep), \
                        patch.object(isolation.os, "getuid", return_value=1001), \
                        patch.object(isolation, "_show", return_value=properties(work)), \
                        patch.object(isolation, "_read_receipt", return_value=completed), \
                        patch.object(isolation, "service_memory", side_effect=[prior, failed]), \
                        patch.object(isolation, "_process_tree_rss", return_value=321), \
                        patch.object(Path, "open", open_file), patch.object(Path, "stat", stat_file), \
                        patch.object(isolation, "_cleanup", return_value={"confirmed": True}) as cleanup:
                    result = isolation.monitor_service(UNIT, work)
                self.assertEqual(result["status"], "failed")
                self.assertEqual(result["stop_reason"], "supervision_observation_failed:ValueError")
                self.assertEqual(result["resource_observation_failure"]["observation"], failed)
                self.assertEqual(result["terminal_transition"]["stop_reason"],
                                 "terminal_transition_worker_still_present")
                self.assertEqual(result["terminal_transition"]["present_worker"]["reason"], "status_unavailable")
                self.assertNotIn("PRIVATE_", json.dumps(result))
                self.assertTrue(result["cleanup_confirmed"])
                cleanup.assert_called_once()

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

    def test_vanished_worker_waits_for_bound_terminal_state_after_readback_or_rss_race(self):
        for stage in ("resource_readback", "rss"):
            for cleanup_ok in (True, False):
                with self.subTest(stage=stage, cleanup_ok=cleanup_ok), tempfile.TemporaryDirectory() as directory:
                    work = Path(directory)
                    clock = Clock()
                    prior, complete, failure, finished = self.transition_fixture(work)
                    if stage == "resource_readback":
                        failure["last_resource_observation"]["cgroup"] = {
                            "accounting_complete": False, "observations": [],
                            "hierarchy_root": {"namespace": None, "mountinfo_readable": False,
                                               "matching_mount_count": 0, "filesystem": None,
                                               "mount_root": None, "nested_mounts": []},
                        }
                        failure["last_resource_observation"]["effective_available_memory_bytes"] = None
                    active = receipt(inference_started_monotonic=100.1)
                    observations = [prior, failure["last_resource_observation"] if stage == "resource_readback" else prior]
                    rss = [321] if stage == "resource_readback" else [321, FileNotFoundError("retired worker")]
                    with self.vanished_worker(), \
                            patch.object(isolation.time, "monotonic", clock.monotonic), \
                            patch.object(isolation.time, "sleep", clock.sleep), \
                            patch.object(isolation.os, "getuid", return_value=1001), \
                            patch.object(isolation, "_show", side_effect=[properties(work)] * 4 + [finished]), \
                            patch.object(isolation, "_read_receipt", side_effect=[active, complete, complete, complete]), \
                            patch.object(isolation, "service_memory", side_effect=observations), \
                            patch.object(isolation, "_process_tree_rss", side_effect=rss), \
                            patch.object(isolation, "_counters", side_effect=FileNotFoundError()), \
                            patch.object(isolation, "_empty_group", return_value=True), \
                            patch.object(isolation, "_cleanup", return_value={"confirmed": cleanup_ok}):
                        result = isolation.monitor_service(UNIT, work)
                    self.assertEqual(result["status"], "passed" if cleanup_ok else "failed")
                    self.assertEqual(result["resource_observation_failure"]["stage"], stage)
                    if stage == "resource_readback":
                        self.assertEqual(result["last_resource_observation"], failure["last_resource_observation"])
                    self.assertEqual(result["terminal_transition"]["status"], "terminal_observed")
                    self.assertEqual(len(result["terminal_transition"]["observations"]), 2)
                    self.assertLessEqual(clock.now - 101.25, 2)
                    self.assertTrue(result["terminal_memory"]["verified"])
                    self.assertEqual(result["terminal_memory"]["worker_snapshot"], complete["worker_terminal_memory"])
                    self.assertEqual(result["before_stop_properties"]["ExecMainStatus"], "0")
                    self.assertEqual(result["observed_peak_rss_bytes"], 321)
                    self.assertEqual(result["observed_cgroup_peak_bytes"], 456)

    def test_terminal_transition_requires_complete_bound_proof_without_resource_faults(self):
        faults = (
            "no_prior", "unverified_prior", "no_sample", "unverified_sample", "incomplete_phase",
            "failed_worker", "active_inference", "unfinished_inference", "loading", "sample_pid",
            "sample_invocation", "sample_before_inference", "sample_in_future", "prior_pid",
            "sample_network", "prior_oom", "sample_oom", "failed_readback_oom",
            "sample_limit", "failed_readback_permission", "missing_readback_with_oom", "rss_permission",
            "manager_invocation", "manager_pid",
            "manager_limit", "nonzero_exit", "receipt_changed", "nonempty_group",
            "failed_manager", "failed_containment", "failed_oom_group", "failed_namespace_parent",
            "failed_namespace_changed", "failed_accounting", "failed_cgroup_namespace",
            "failed_effective_memory", "failed_max_event_missing", "failed_max_event_invalid",
        )
        for fault in faults:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                prior, completed, report, finished = self.transition_fixture(work)
                clock = Clock(now=101.5)
                refreshed = deepcopy(completed)
                if fault == "no_prior": prior = None
                elif fault == "unverified_prior": prior["verified"] = False
                elif fault == "no_sample": completed.pop("worker_terminal_memory")
                elif fault == "unverified_sample": completed["worker_terminal_memory"]["verified"] = False
                elif fault == "incomplete_phase": completed["phase"] = "cleanup"
                elif fault == "failed_worker": completed["status"] = "failed"
                elif fault == "active_inference": completed["runtime"]["active_request_started_monotonic"] = 101.0
                elif fault == "unfinished_inference": completed["runtime"].pop("inference_completed_monotonic")
                elif fault == "loading": completed["runtime"]["load_started_monotonic"] = 100.1
                elif fault == "sample_pid": completed["worker_terminal_memory"]["main_pid"] = 12
                elif fault == "sample_invocation": completed["worker_terminal_memory"]["properties"]["InvocationID"] = "b" * 32
                elif fault == "sample_before_inference": completed["worker_terminal_memory"]["observed_monotonic"] = 100.5
                elif fault == "sample_in_future": completed["worker_terminal_memory"]["observed_monotonic"] = 102
                elif fault == "prior_pid": prior["main_pid"] = 12
                elif fault == "sample_network": completed["worker_terminal_memory"]["network_namespace"] = "net:[9]"
                elif fault == "prior_oom": prior["memory_events"]["oom"] = 1
                elif fault == "sample_oom": completed["worker_terminal_memory"]["memory_events"]["oom_kill"] = 1
                elif fault == "failed_readback_oom": report["resource_observation_failure"]["observation"]["memory_events"]["oom"] = 1
                elif fault == "sample_limit": completed["worker_terminal_memory"]["memory_peak_bytes"] = isolation.MEMORY_MAX + 1
                elif fault == "failed_readback_permission": report["resource_observation_failure"]["observation"]["error_type"] = "PermissionError"
                elif fault == "missing_readback_with_oom":
                    report["resource_observation_failure"]["observation"].update(error_type="FileNotFoundError")
                    report["resource_observation_failure"]["observation"]["memory_events"]["oom"] = 1
                elif fault == "rss_permission":
                    report["resource_observation_failure"].update(stage="rss", error_type="PermissionError")
                elif fault == "manager_invocation": finished["InvocationID"] = "b" * 32
                elif fault == "manager_pid": finished["ExecMainPID"] = "12"
                elif fault == "manager_limit": finished["MemoryMax"] = "infinity"
                elif fault == "nonzero_exit": finished["ExecMainStatus"] = "1"
                elif fault == "receipt_changed": refreshed["worker_terminal_memory"]["memory_peak_bytes"] += 1
                elif fault == "failed_manager": report["resource_observation_failure"]["observation"]["manager_limits_verified"] = False
                elif fault == "failed_containment": report["resource_observation_failure"]["observation"]["process_containment"]["verified"] = False
                elif fault == "failed_oom_group": report["resource_observation_failure"]["observation"]["memory_oom_group"] = 0
                elif fault == "failed_namespace_parent": report["resource_observation_failure"]["observation"]["network_namespace"] = "net:[1]"
                elif fault == "failed_namespace_changed": report["resource_observation_failure"]["observation"]["network_namespace"] = "net:[9]"
                elif fault == "failed_accounting": report["resource_observation_failure"]["observation"]["cgroup"]["accounting_complete"] = False
                elif fault == "failed_effective_memory": report["resource_observation_failure"]["observation"]["effective_available_memory_bytes"] = None
                elif fault == "failed_max_event_missing": report["resource_observation_failure"]["observation"]["memory_events"].pop("max")
                elif fault == "failed_max_event_invalid": report["resource_observation_failure"]["observation"]["memory_events"]["max"] = "0"
                elif fault == "failed_cgroup_namespace":
                    report["resource_observation_failure"]["observation"]["cgroup"] = {
                        "accounting_complete": False, "observations": [],
                        "hierarchy_root": {"namespace": "cgroup:[999]", "mountinfo_readable": False,
                                           "matching_mount_count": 0, "filesystem": None,
                                           "mount_root": None, "nested_mounts": []},
                    }
                with self.vanished_worker(), \
                        patch.object(isolation.time, "monotonic", clock.monotonic), \
                        patch.object(isolation.time, "sleep", clock.sleep), \
                        patch.object(isolation.os, "getuid", return_value=1001), \
                        patch.object(isolation, "_show", return_value=finished), \
                        patch.object(isolation, "_read_receipt", return_value=refreshed), \
                        patch.object(isolation, "_empty_group", return_value=fault != "nonempty_group"):
                    with self.assertRaises((OSError, ValueError)):
                        isolation._terminal_transition(UNIT, work, completed, properties(work), 100, {}, prior, report)
                self.assertEqual(report["terminal_transition"]["status"], "failed")
                self.assertTrue(report["terminal_transition"]["stop_reason"])

    def test_disappearance_readback_keeps_nonzero_memory_max_counter_semantics(self):
        with tempfile.TemporaryDirectory() as directory:
            prior, _, report, _ = self.transition_fixture(Path(directory))
            failed = report["resource_observation_failure"]["observation"]
            failed["memory_events"]["max"] = 2
            self.assertTrue(isolation._disappearance_readback(failed, prior))

    def test_terminal_transition_rejects_live_or_permission_denied_pid(self):
        for inaccessible in (False, True):
            with self.subTest(inaccessible=inaccessible), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                prior, completed, report, finished = self.transition_fixture(work)
                original = Path.stat

                def stat(path, *args, **kwargs):
                    if str(path) != "/proc/11": return original(path, *args, **kwargs)
                    if inaccessible: raise PermissionError(str(path))
                    return object()

                with patch.object(Path, "stat", stat), \
                        patch.object(isolation.os, "getuid", return_value=1001), \
                        patch.object(isolation.time, "monotonic", return_value=101.5), \
                        patch.object(isolation, "_show", return_value=finished) as show:
                    with self.assertRaises((PermissionError, ValueError)):
                        isolation._terminal_transition(UNIT, work, completed, properties(work), 100, {}, prior, report)
                show.assert_not_called()

    def test_terminal_transition_is_bounded_by_two_seconds_and_original_deadline(self):
        for start in (101.25, 739.75):
            with self.subTest(start=start), tempfile.TemporaryDirectory() as directory:
                work = Path(directory)
                prior, completed, report, _ = self.transition_fixture(work, now=start)
                clock = Clock(now=start)
                with self.vanished_worker(), \
                        patch.object(isolation.time, "monotonic", clock.monotonic), \
                        patch.object(isolation.time, "sleep", clock.sleep), \
                        patch.object(isolation.os, "getuid", return_value=1001), \
                        patch.object(isolation, "_show", return_value=properties(work)) as show, \
                        patch.object(isolation, "_read_receipt", return_value=completed), \
                        patch.object(isolation, "_empty_group", return_value=True):
                    with self.assertRaises(ValueError):
                        isolation._terminal_transition(UNIT, work, completed, properties(work), 100, {}, prior, report)
                self.assertLessEqual(clock.now, min(start + 2, 740))
                self.assertLessEqual(show.call_count, 9)
                self.assertEqual(report["terminal_transition"]["status"], "failed")

    def test_terminal_transition_rechecks_deadline_after_manager_read(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            prior, completed, report, finished = self.transition_fixture(work)
            clock = Clock(now=101.5)

            def slow_show(unit, timeout):
                self.assertLessEqual(timeout, 1)
                clock.now += 3
                return finished

            with self.vanished_worker(), \
                    patch.object(isolation.time, "monotonic", clock.monotonic), \
                    patch.object(isolation.time, "sleep", clock.sleep), \
                    patch.object(isolation.os, "getuid", return_value=1001), \
                    patch.object(isolation, "_show", side_effect=slow_show), \
                    patch.object(isolation, "_read_receipt", return_value=completed), \
                    patch.object(isolation, "_empty_group", return_value=True):
                with self.assertRaises(ValueError):
                    isolation._terminal_transition(UNIT, work, completed, properties(work), 100, {}, prior, report)
            self.assertEqual(report["terminal_transition"]["status"], "failed")

    def test_terminal_memory_read_cannot_overrun_original_deadline(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            clock = Clock(now=739.5)
            prior, completed, _, finished = self.transition_fixture(work)

            def final_memory(*args):
                clock.now = 740.0
                return {"verified": True, "memory_peak_bytes": 456}

            with patch.object(isolation.time, "monotonic", clock.monotonic), \
                    patch.object(isolation.time, "sleep", clock.sleep), \
                    patch.object(isolation.os, "getuid", return_value=1001), \
                    patch.object(isolation, "_show", side_effect=[properties(work), properties(work), finished]), \
                    patch.object(isolation, "_read_receipt", return_value=completed), \
                    patch.object(isolation, "service_memory", return_value=prior), \
                    patch.object(isolation, "_process_tree_rss", return_value=321), \
                    patch.object(isolation, "_terminal_memory", side_effect=final_memory), \
                    patch.object(isolation, "_cleanup", return_value={"confirmed": True}):
                result = isolation.monitor_service(UNIT, work)
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["stop_reason"], "worker_cleanup_reserve_exhausted")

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
