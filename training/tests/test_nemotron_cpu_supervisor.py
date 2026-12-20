"""Exercise finite budgets and interrupted receipts with synthetic callbacks only."""
import copy
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from tests import test_cpu_admission as admission_fixtures
from training.decision_models import nemotron_cpu_canary as canary
from training.decision_models import nemotron_cpu_smoke as tiny


def publisher_response(request):
    answers = {}
    for name, question in request["questions"].items():
        kind = question["type"]
        if kind == "choice":
            options = list(question["criteria"])
            answers[name] = {"choice": options[0],
                             "probabilities": {key: float(index == 0)
                                               for index, key in enumerate(options)}}
        elif kind == "noul":
            answers[name] = {"noul": 0.25}
        else:
            answers[name] = {"score": 0.0,
                             "probabilities": {str(index): float(index == 0)
                                               for index in range(len(question["criteria"]))}}
        answers[name]["confidence"] = 0.37
    return {"answers": answers, "usage": {"input_tokens": 7, "output_tokens": 3}}


class CPUSupervisorTests(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.condition = canary.read_json(canary.CONDITION_PATH)
        self.context = {"experiment_id": "nemotron-cpu-synthetic", "maximum_spend_usd": 0}
        fixtures = admission_fixtures.CPUAdmissionTests()
        fixtures.setUp()
        self.admission = fixtures.ready()

    def reserve(self, name="trial"):
        with redirect_stdout(io.StringIO()):
            report = canary.reserve_experiment(self.root / name, self.context, self.condition)
        return report

    def test_default_plan_never_loads_proofs_starts_a_process_or_opens_network(self):
        with patch.object(canary, "condition_and_proofs") as proofs, \
                patch.object(canary, "supervise") as supervise, \
                patch.object(canary, "build_opener") as network, redirect_stdout(io.StringIO()) as output:
            self.assertEqual(canary.main([]), 0)
        value = json.loads(output.getvalue())
        self.assertFalse(value["inference_executed"])
        self.assertEqual(value["planned_requests"], 4)
        self.assertEqual(value["maximum_spend_usd"], 0)
        proofs.assert_not_called()
        supervise.assert_not_called()
        network.assert_not_called()

    def test_changed_finite_limits_and_boolean_substitutions_are_rejected(self):
        canary.validate_condition(self.condition)
        for key, value in [
            ("maximum_spend_usd", False), ("maximum_native_requests", 5),
            ("maximum_native_forward_attempts", 13), ("native_elapsed_seconds", float("inf")),
            ("maximum_worker_elapsed_seconds", 2401), ("maximum_complete_input_tokens", 1024),
            ("loader_resident_limit_bytes", 9 * canary.GIB),
            ("minimum_effective_available_memory_bytes", 8 * canary.GIB),
            ("full_checkpoint_execution_enabled", 1),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                canary.validate_condition({**self.condition, key: value})

    def test_disabled_execution_rejects_before_reading_proofs(self):
        condition = {**self.condition, "full_checkpoint_execution_enabled": False}
        with patch.object(canary, "read_json", return_value=condition), \
                patch.object(canary, "read_bound_proof") as proofs:
            with self.assertRaisesRegex(ValueError, "deferred"):
                canary.condition_and_proofs(require_execution=True)
        proofs.assert_not_called()

    def test_frozen_resource_proof_keeps_raw_observations_and_no_inference_claim(self):
        value, sha = canary.read_bound_proof(self.condition["required_proofs"]["resources"])
        self.assertEqual(sha, self.condition["required_proofs"]["resources"]["sha256"])
        self.assertNotIn("status", value)
        self.assertNotIn("source_revision", value)
        self.assertFalse(value["native_execution_admitted"])
        self.assertEqual(value["native_inference_attempts"], 0)
        self.assertEqual(value["model_weight_downloads"], 0)
        self.assertFalse(canary.validate_capacity(value, self.condition)["cuda_available"])

    def test_missing_or_changed_public_proof_is_not_accepted(self):
        with self.assertRaisesRegex(ValueError, "not been frozen"):
            canary.read_bound_proof(None, self.root)
        source = self.root / "proof.json"
        source.write_text('{"status":"passed"}')
        reference = {"path": "proof.json", "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
        self.assertEqual(canary.read_bound_proof(reference, self.root)[0], {"status": "passed"})
        source.write_text('{"status":"failed"}')
        with self.assertRaisesRegex(ValueError, "bytes changed"):
            canary.read_bound_proof(reference, self.root)
        with self.assertRaisesRegex(ValueError, "relative"):
            canary.read_bound_proof({"path": "../elsewhere", "sha256": "a" * 64}, self.root)

    def test_existing_experiment_never_starts_another_worker(self):
        self.reserve()
        with patch.object(canary.multiprocessing, "get_context") as spawn:
            with self.assertRaises(FileExistsError):
                canary.supervise(self.root / "trial", self.condition, {}, {}, {}, self.context)
        spawn.assert_not_called()

    def test_reservation_preserves_four_ordered_request_byte_hashes(self):
        report = self.reserve()
        bundle_bytes = (self.root / "trial" / "bundle.json").read_bytes()
        self.assertEqual(report["bundle_sha256"], hashlib.sha256(bundle_bytes).hexdigest())
        self.assertEqual(len(report["records"]), 4)
        self.assertTrue(all(row["status"] == "not_attempted" for row in report["records"]))
        self.assertEqual([row["request_sha256"] for row in report["records"]],
                         [row["request_sha256"] for row in report["bundle"]["requests"]])
        self.assertFalse(report["actual_native_inference_observed"])
        self.assertFalse(report["trained_checkpoint_weights_loaded"])

    def reason(self, report=None, **changes):
        values = {"elapsed": 1.0, "now": 100.0, "rss": canary.GIB, "available": 8 * canary.GIB}
        values.update(changes)
        return canary.watchdog_reason(self.condition, report or {"phase": "native_calls"}, **values)

    def test_loader_and_inference_rss_have_distinct_enforced_limits(self):
        seven_gib = 7 * canary.GIB
        self.assertIsNone(self.reason({"phase": "trained_load"}, rss=seven_gib))
        self.assertEqual(self.reason({"phase": "native_calls"}, rss=seven_gib),
                         "phase_rss_budget_exhausted")
        self.assertIsNone(self.reason(rss=6 * canary.GIB))
        self.assertEqual(self.reason({"phase": "trained_load"},
                                     rss=self.condition["loader_resident_limit_bytes"] + 1),
                         "phase_rss_budget_exhausted")

    def test_deadlines_and_unknown_resource_observations_stop_work(self):
        cases = [
            ({"elapsed": 2400}, "worker_deadline_exhausted"),
            ({"elapsed": float("nan")}, "clock_observation_invalid"),
            ({"rss": 0}, "rss_observation_unavailable"),
            ({"rss": True}, "rss_observation_unavailable"),
            ({"available": None}, "cgroup_memory_observation_unavailable"),
            ({"available": False}, "cgroup_memory_observation_unavailable"),
            ({"available": 512 * 1024 ** 2 - 1}, "remaining_effective_memory_exhausted"),
        ]
        for changed, expected in cases:
            with self.subTest(changed=changed):
                self.assertEqual(self.reason(**changed), expected)
        self.assertEqual(self.reason({"native_started_monotonic": 1}, now=301),
                         "native_deadline_exhausted")
        self.assertEqual(self.reason({"native_started_monotonic": float("nan")}),
                         "native_clock_observation_invalid")

    def interrupted_report(self, name="trial"):
        report = self.reserve(name)
        report.update(admission=self.admission, native_request_attempts=2,
                      native_forward_attempts=4, native_forward_successes=3,
                      actual_native_inference_observed=True)
        request = report["bundle"]["requests"][0]["request"]
        raw = publisher_response(request)
        envelope = canary.serving_envelope(request, raw, self.admission["verified_loaded_identity"])
        report["records"][0].update(status="response", publisher_response=raw,
                                    serving_response=envelope, latency_ms=12.0)
        report["records"][1]["status"] = "in_progress_unknown_if_interrupted"
        return report

    def test_interruption_keeps_prior_raw_result_unknown_active_row_and_full_denominator(self):
        report = self.interrupted_report()
        before = copy.deepcopy(report)
        run = canary.derive_interrupted_run(report, "a" * 64)
        self.assertEqual(report, before)
        self.assertEqual(len(run["records"]), 4)
        self.assertEqual(run["execution_mode"], "live")
        self.assertEqual(run["valid_responses"], 1)
        self.assertEqual(run["attempted_requests"], 2)
        self.assertTrue(run["inference_executed"])
        self.assertEqual(run["records"][0]["publisher_response"], report["records"][0]["publisher_response"])
        self.assertEqual(run["records"][1]["error"], "supervisor_interrupted_outcome_unknown")
        self.assertTrue(all(row["error"] == "not_attempted_after_supervisor_stop"
                            for row in run["records"][2:]))
        self.assertEqual(run["qualification_status"], "unqualified")
        self.assertEqual(run["provenance"]["cpu_execution_receipt_sha256"], "a" * 64)

    def test_interrupted_result_rejects_row_order_raw_and_identity_tampering(self):
        report = self.interrupted_report()
        for field, value in [("case_id", "different"), ("request_sha256", "0" * 64)]:
            changed = copy.deepcopy(report)
            changed["records"][1][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "frozen bundle"):
                canary.derive_interrupted_run(changed, "a" * 64)
        changed = copy.deepcopy(report)
        changed["records"][0]["publisher_response"]["usage"]["output_tokens"] = 4
        # Copy the envelope separately to break the original alias deliberately.
        changed["records"][0]["serving_response"] = copy.deepcopy(report["records"][0]["serving_response"])
        with self.assertRaisesRegex(ValueError, "binding changed"):
            canary.derive_interrupted_run(changed, "a" * 64)

    def test_failed_preparation_is_a_complete_preflight_without_callback_execution(self):
        report = self.reserve()
        run = canary.derive_interrupted_run(report, "b" * 64)
        self.assertEqual(run["execution_mode"], "preflight")
        self.assertFalse(run["inference_executed"])
        self.assertEqual(run["valid_responses"], 0)
        self.assertEqual(len(run["records"]), 4)
        self.assertTrue(all(row["status"] == "error" for row in run["records"]))


    def test_watchdog_stops_only_owned_process_group_and_retains_a_failed_receipt(self):
        class Child:
            pid = 12345
            exitcode = None
            alive = False
            stopped = False

            def start(self):
                self.alive = True

            def is_alive(self):
                return self.alive

            def join(self, timeout):
                if self.stopped:
                    self.alive = False
                    self.exitcode = -15

            def terminate(self):
                self.stopped = True

            def kill(self):
                self.stopped = True

        child = Child()
        receive, send = Mock(), Mock()
        receive.poll.return_value = True
        receive.recv.return_value = child.pid
        ctx = Mock()
        ctx.Pipe.return_value = (receive, send)
        ctx.Process.return_value = child

        def signal_group(group, sig):
            self.assertEqual(group, child.pid)
            self.assertEqual(sig, canary.signal.SIGTERM)
            child.stopped = True

        with patch.object(canary.multiprocessing, "get_context", return_value=ctx), \
                patch.object(canary, "process_tree_rss", return_value=7 * canary.GIB), \
                patch.object(canary, "observed_available_memory", return_value=8 * canary.GIB), \
                patch.object(canary.os, "killpg", side_effect=signal_group) as kill, \
                redirect_stdout(io.StringIO()):
            result = canary.supervise(self.root / "guarded", self.condition, {}, {}, {}, self.context)
        self.assertEqual(result, 1)
        kill.assert_called_once()
        supervision = canary.read_json(self.root / "guarded" / "supervision.json")
        self.assertEqual(supervision["stop_reason"], "phase_rss_budget_exhausted")
        run = canary.read_json(self.root / "guarded" / "native-run.json")
        self.assertEqual(len(run["records"]), 4)
        self.assertFalse(run["inference_executed"])
        manifest = canary.read_json(self.root / "guarded" / "experiment-manifest.json")
        self.assertEqual(manifest["status"], "failed")
        self.assertEqual(manifest["files"]["native-run.json"]["sha256"],
                         hashlib.sha256((self.root / "guarded" / "native-run.json").read_bytes()).hexdigest())

    def test_process_tree_rss_counts_children_from_every_thread_once(self):
        proc = self.root / "proc"
        for pid, rss, tasks in [(10, 100, {10: "11", 12: "11 13"}),
                                (11, 200, {11: ""}), (13, 300, {13: ""})]:
            base = proc / str(pid)
            base.mkdir(parents=True)
            (base / "status").write_text("Name: synthetic\nVmRSS: " + str(rss) + " kB\n")
            for tid, children in tasks.items():
                folder = base / "task" / str(tid)
                folder.mkdir(parents=True)
                (folder / "children").write_text(children)
        with patch.object(canary, "Path", side_effect=lambda value: proc if value == "/proc" else Path(value)):
            self.assertEqual(canary.process_tree_rss(10), 600 * 1024)
            (proc / "13" / "status").write_text("Name: unknown\n")
            with self.assertRaisesRegex(ValueError, "RSS observation"):
                canary.process_tree_rss(10)

    def toy_receipt(self):
        manifest_raw = (canary.ROOT / "training/decision_models/nemotron_cpu_smoke.json").read_bytes()
        manifest = json.loads(manifest_raw)
        frozen, requests = tiny.build_toy_requests()
        value = {
            "runner_context": self.admission["runner_context"],
            "condition_id": manifest["condition_id"],
            "condition_sha256": hashlib.sha256(manifest_raw).hexdigest(),
            "qualification_status": "unqualified", "accuracy_evaluated": False,
            "inference_executed": True,
            "metadata_assets": [{key: row[key] for key in ("path", "bytes", "sha256")}
                                for row in manifest["metadata_assets"]],
            "input_provenance": {"fixture_sha256": frozen["fixture_sha256"],
                                 "protocol_sha256": frozen["protocol_sha256"],
                                 "expected_answers_used": False},
            "records": [],
        }
        for phase in ("resident_cpu", "disk_offload_cpu"):
            for row in requests:
                raw = publisher_response(row["request"])
                value["records"].append({
                    "phase": phase, **copy.deepcopy(row), "status": "response",
                    "raw_response": raw,
                    "normalized_toy_response": tiny.normalize_toy_response(row["request"], raw)})
        return value

    def test_prior_tiny_proof_revalidates_every_raw_response_and_request_order(self):
        software = self.toy_receipt()
        canary.validate_tiny_proof(software)
        mutations = [
            lambda value: value["records"].pop(),
            lambda value: value["records"].reverse(),
            lambda value: value["records"][0].update(status="incomplete"),
            lambda value: value["records"][0]["request"]["questions"]["route"].update(
                criteria=dict(reversed(list(value["records"][0]["request"]["questions"]["route"]["criteria"].items())))),
            lambda value: value["records"][0]["raw_response"]["answers"]["urgent"].update(noul=float("nan")),
        ]
        for mutate in mutations:
            changed = copy.deepcopy(software)
            mutate(changed)
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                canary.validate_tiny_proof(changed)

    def test_prior_tiny_proof_parity_is_recomputed_from_raw_numeric_outputs(self):
        software = self.toy_receipt()
        row = software["records"][4]
        row["raw_response"]["answers"]["urgent"]["noul"] = 0.5
        row["normalized_toy_response"] = tiny.normalize_toy_response(row["request"], row["raw_response"])
        with self.assertRaisesRegex(ValueError, "numeric parity"):
            canary.validate_tiny_proof(software)

    def runtime_observations(self):
        versions = [("torch", "2.13.0+cpu"), ("transformers", "5.25.0"), ("accelerate", "1.15.0")]
        rows = [{"name": name, "version": version,
                 "url": "https://files.pythonhosted.org/packages/" + name + ".whl",
                 "sha256": str(index + 1) * 64} for index, (name, version) in enumerate(versions)]
        software = {"runtime": {"observed_installation_archives": copy.deepcopy(rows),
                                "installed_packages": [{"name": name, "version": version}
                                                       for name, version in [*versions, ("pip", "1.0")]]}}
        return {"evidence_kind": "cpu_runtime_wheel_lock", "wheels": rows}, software

    def test_runtime_lock_binds_every_installed_nonbootstrap_wheel(self):
        lock, software = self.runtime_observations()
        canary.verify_lock_observations(lock, software)
        for changed in ["hash", "extra-installed", "missing-archive"]:
            candidate, observations = copy.deepcopy((lock, software))
            if changed == "hash":
                candidate["wheels"][0]["sha256"] = "e" * 64
            elif changed == "extra-installed":
                observations["runtime"]["installed_packages"].append({"name": "extra", "version": "1.0"})
            else:
                observations["runtime"]["observed_installation_archives"].pop()
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                canary.verify_lock_observations(candidate, observations)

    def test_native_rotary_constructor_uses_supported_config_only_and_preserves_fp32(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        import sys

        class Rotary:
            def __init__(self, config):
                self._non_persistent_buffers_set = {"inv_freq", "original_inv_freq"}
                self.attention_scaling = 1.25
                self.buffers = {key: SimpleNamespace(device=SimpleNamespace(type="cpu"),
                                                    dtype="fp32", shape=[8], values=[1.0] * 8)
                                for key in self._non_persistent_buffers_set}

            def named_buffers(self):
                return self.buffers.items()

        config = SimpleNamespace(head_dim=16)
        rotary = Rotary(config)
        model = SimpleNamespace(config=config, model=SimpleNamespace(config=config, rotary_emb=rotary))
        torch = SimpleNamespace(device=lambda name: nullcontext(), float32="fp32",
                                equal=lambda left, right: left.values == right.values)
        with patch.dict(sys.modules, {"torch": torch}), patch.object(tiny, "tensor_digest", return_value="a" * 64):
            observed = canary.verify_rotary_buffers(model)
            self.assertEqual(observed["inv_freq"]["dtype"], "torch.float32")
            self.assertEqual(observed["attention_scaling"], 1.25)
            rotary.buffers["inv_freq"].dtype = "bf16"
            with self.assertRaisesRegex(ValueError, "FP32 rotary buffer"):
                canary.verify_rotary_buffers(model)


    def test_interrupted_native_ledger_publication_preserves_staging_and_recovers_without_calls(self):
        for point in ("during_write", "before_link"):
            with self.subTest(point=point):
                report = self.interrupted_report(point)
                work = self.root / point
                receipt = work / "execution-receipt.json"
                with receipt.open("w", encoding="utf-8") as handle:
                    tiny.write_receipt(handle, report)
                before = receipt.read_bytes()
                value = canary.derive_interrupted_run(report, hashlib.sha256(before).hexdigest())
                destination = work / "native-run.json"

                def partial_write(handle, result):
                    handle.write('{"schema_version":1,')
                    handle.flush()
                    canary.os.fsync(handle.fileno())
                    raise InterruptedError("synthetic publication stop")

                interruption = (patch.object(tiny, "write_receipt", side_effect=partial_write)
                                if point == "during_write" else
                                patch.object(canary.os, "link", side_effect=InterruptedError("synthetic before-link stop")))
                with interruption, self.assertRaises(InterruptedError):
                    canary.publish_native_run(destination, value)
                self.assertFalse(destination.exists())
                stages = list(work.glob("native-run.json.staging-*"))
                self.assertEqual(len(stages), 1)
                interrupted_bytes = stages[0].read_bytes()
                self.assertTrue(interrupted_bytes)

                with patch.object(canary, "run_bundle", wraps=canary.run_bundle) as recorder, \
                        redirect_stdout(io.StringIO()):
                    self.assertEqual(canary.finish_experiment(work, {"status": "failed"}), 1)
                recorder.assert_called_once()
                self.assertEqual(recorder.call_args.kwargs["execution_mode"], "preflight")
                self.assertEqual(len(recorder.call_args.args), 1)  # No invoke callback.
                self.assertEqual(stages[0].read_bytes(), interrupted_bytes)
                self.assertEqual(receipt.read_bytes(), before)
                run = canary.read_json(destination)
                self.assertEqual(run["valid_responses"], 1)
                self.assertEqual(len(run["records"]), 4)
                self.assertEqual(run["records"][0]["publisher_response"], report["records"][0]["publisher_response"])
                self.assertEqual(run["records"][1]["error"], "supervisor_interrupted_outcome_unknown")
                self.assertEqual(run["provenance"]["cpu_execution_receipt_sha256"], hashlib.sha256(before).hexdigest())
                complete = destination.read_bytes()
                with self.assertRaises(FileExistsError):
                    canary.publish_native_run(destination, {"replacement": True})
                self.assertEqual(destination.read_bytes(), complete)

    def test_post_publication_interruption_keeps_the_referenced_cpu_receipt_immutable(self):
        report = self.interrupted_report("published")
        work = self.root / "published"
        receipt = work / "execution-receipt.json"
        with receipt.open("w", encoding="utf-8") as handle:
            tiny.write_receipt(handle, report)
        before = receipt.read_bytes()
        sha = hashlib.sha256(before).hexdigest()

        def publish_then_interrupt(current, directory, *args):
            canary.publish_native_run(directory / "native-run.json",
                                      canary.derive_interrupted_run(current, sha))
            raise InterruptedError("synthetic interruption after atomic link")

        with patch.object(canary.os, "setsid"), patch.object(canary.signal, "signal"), \
                patch.object(canary, "execute_worker", side_effect=publish_then_interrupt):
            with self.assertRaises(SystemExit) as stopped:
                canary.worker_entry(str(work), {}, {}, {}, {}, Mock())
        self.assertEqual(stopped.exception.code, 1)
        self.assertEqual(receipt.read_bytes(), before)
        run = canary.read_json(work / "native-run.json")
        self.assertEqual(run["provenance"]["cpu_execution_receipt_sha256"], sha)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(canary.finish_experiment(work, {"status": "failed"}), 1)
        self.assertEqual(receipt.read_bytes(), before)
        self.assertEqual(len(canary.read_json(work / "native-run.json")["records"]), 4)


if __name__ == "__main__":
    unittest.main()
