"""Synthetic stdlib guards only; no Torch imports, network or checkpoint execution."""
import copy
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from training.decision_models import nemotron_cpu_canary as canary


class BoundedResponse(io.BytesIO):
    """A synthetic HTTP body that rejects unbounded read requests."""
    def __init__(self, raw):
        super().__init__(raw)
        self.read_sizes = []

    def read(self, size=-1):
        if not 0 < size <= 1024 * 1024:
            raise AssertionError("asset reads must be positive and at most one MiB")
        self.read_sizes.append(size)
        return super().read(size)


class NemotronCPUCanaryGuardTests(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def ready_context(self):
        sha = "a" * 40
        event = {"repository": {"private": False, "visibility": "public",
                                "full_name": "edithatogo/models_lang"},
                 "action": "ready_for_review",
                 "pull_request": {"draft": False, "head": {
                     "sha": sha, "repo": {"full_name": "edithatogo/models_lang"}}}}
        environment = {
            "GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted",
            "DECISION_RUNNER_LABEL": "ubuntu-24.04",
            "GITHUB_REPOSITORY": "edithatogo/models_lang", "GITHUB_RUN_ID": "123",
            "GITHUB_RUN_ATTEMPT": "1", "GITHUB_EVENT_NAME": "pull_request",
            "CPU_REVIEWED_SOURCE_SHA": sha, "GITHUB_SHA": "b" * 40,
            "GITHUB_REF": "refs/pull/27/merge",
        }
        return event, environment

    def capacity_fixture(self):
        # These small synthetic thresholds exercise the guard, never model admission.
        condition = {"minimum_effective_available_memory_bytes": 4096,
                     "minimum_disk_free_bytes": 8192}
        report = {
            "runner_context": {"route": "github_standard_public",
                               "runner_label": "ubuntu-24.04",
                               "repository": "edithatogo/models_lang",
                               "repository_visibility": "public"},
            "memory": {"effective_available_bytes": 4096,
                       "cgroup": {"accounting_complete": True}},
            "disk": {"runner_temp": {"free_bytes": 8192}},
            "cpu": {"architecture": "x86_64"},
        }
        return report, condition

    def wheel_lock(self):
        # Synthetic metadata, not claimed wheel hashes or a deployable runtime lock.
        versions = [("torch", "2.13.0+cpu"), ("transformers", "5.25.0"),
                    ("accelerate", "1.15.0")]
        return {"evidence_kind": "cpu_runtime_wheel_lock", "wheels": [
            {"name": name, "version": version,
             "url": ("https://download.pytorch.org/whl/cpu/" if name == "torch"
                     else "https://files.pythonhosted.org/packages/") + name + ".whl",
             "sha256": str(index + 1) * 64}
            for index, (name, version) in enumerate(versions)]}

    def asset(self, name, raw, kind="lfs_sha256"):
        sha = hashlib.sha256(raw).hexdigest()
        publisher = (hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                     if kind == "git_blob_sha1" else sha)
        return {"path": name, "bytes": len(raw), "sha256": sha,
                "verified_as": kind, "publisher_content_digest": publisher}

    def envelope_fixture(self):
        request = {"model": canary.MODEL}
        raw = {"answers": {"route": {
            "choice": "billing", "probabilities": {"billing": 0.7, "other": 0.3},
            "confidence": 0.2}}, "usage": {"input_tokens": 7, "output_tokens": 3}}
        identity = {"model_id": canary.MODEL, "checkpoint_revision": canary.REVISION,
                    "identity_kind": "verified_loaded_assets"}
        return request, raw, identity

    def test_ready_event_binds_reviewed_head_and_free_public_route(self):
        event, environment = self.ready_context()
        before = copy.deepcopy((event, environment))
        result = canary.execution_context(event, environment)
        self.assertEqual(result["trigger"], "same_repo_ready_for_review")
        self.assertEqual(result["reviewed_source_sha"], "a" * 40)
        self.assertEqual(result["experiment_id"], "nemotron-cpu-123")
        self.assertEqual(result["maximum_spend_usd"], 0)
        self.assertFalse(result["inference_executed"])
        self.assertEqual((event, environment), before)

    def test_manual_context_requires_receiving_main_and_matching_source(self):
        event, environment = self.ready_context()
        environment.update(GITHUB_EVENT_NAME="workflow_dispatch",
                           GITHUB_REF="refs/heads/main", GITHUB_SHA="a" * 40)
        self.assertEqual(canary.execution_context(event, environment)["trigger"],
                         "workflow_dispatch")
        for field, value in [("GITHUB_REF", "refs/heads/feature"),
                             ("GITHUB_SHA", "c" * 40)]:
            with self.subTest(field=field):
                invalid = {**environment, field: value}
                with self.assertRaisesRegex(ValueError, "receiving main"):
                    canary.execution_context(event, invalid)

    def test_push_and_automatic_pull_request_actions_never_admit(self):
        event, environment = self.ready_context()
        for event_name in ["push", "schedule", "pull_request_target"]:
            with self.subTest(event_name=event_name):
                with self.assertRaisesRegex(ValueError, "not automatic"):
                    canary.execution_context(event, {**environment,
                                                      "GITHUB_EVENT_NAME": event_name})
        for action in ["opened", "synchronize", "reopened", "edited"]:
            with self.subTest(action=action):
                with self.assertRaisesRegex(ValueError, "ready event"):
                    canary.execution_context({**event, "action": action}, environment)

    def test_draft_fork_and_source_mismatch_are_rejected(self):
        event, environment = self.ready_context()
        changes = [
            lambda e: e["pull_request"].update(draft=True),
            lambda e: e["pull_request"]["head"]["repo"].update(full_name="other/fork"),
            lambda e: e["pull_request"]["head"].update(sha="c" * 40),
        ]
        for change in changes:
            changed = copy.deepcopy(event)
            change(changed)
            with self.subTest(event=changed):
                with self.assertRaisesRegex(ValueError, "ready event"):
                    canary.execution_context(changed, environment)
        for source in ["a" * 39, "A" * 40, "z" * 40]:
            changed = copy.deepcopy(event)
            changed["pull_request"]["head"]["sha"] = source
            with self.subTest(source=source):
                with self.assertRaisesRegex(ValueError, "immutable reviewed source"):
                    canary.execution_context(changed, {
                        **environment, "CPU_REVIEWED_SOURCE_SHA": source})

    def test_rerun_private_and_nonstandard_runner_contexts_are_rejected(self):
        event, environment = self.ready_context()
        for field, value in [("GITHUB_RUN_ATTEMPT", "2"), ("GITHUB_RUN_ATTEMPT", ""),
                             ("RUNNER_ENVIRONMENT", "self-hosted"),
                             ("DECISION_RUNNER_LABEL", "paid-large-runner")]:
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    canary.execution_context(event, {**environment, field: value})
        event["repository"]["private"] = True
        with self.assertRaisesRegex(ValueError, "only public"):
            canary.execution_context(event, environment)

    def test_capacity_accepts_exact_boundaries_without_mutating_the_receipt(self):
        report, condition = self.capacity_fixture()
        before = copy.deepcopy(report)
        result = canary.validate_capacity(report, condition)
        self.assertEqual(result, {
            "cuda_available": False, "gpu_memory_bytes": 0, "architecture": "x86_64",
            "effective_available_memory_bytes": 4096, "disk_free_bytes": 8192})
        self.assertEqual(report, before)

    def test_capacity_rejects_unknown_noninteger_and_insufficient_headroom(self):
        report, condition = self.capacity_fixture()
        for value in [None, True, 4096.0, 4095, -1]:
            changed = copy.deepcopy(report)
            changed["memory"]["effective_available_bytes"] = value
            with self.subTest(memory=value):
                with self.assertRaisesRegex(ValueError, "headroom"):
                    canary.validate_capacity(changed, condition)
        for value in [None, True, 8192.0, 8191, -1]:
            changed = copy.deepcopy(report)
            changed["disk"]["runner_temp"]["free_bytes"] = value
            with self.subTest(disk=value):
                with self.assertRaisesRegex(ValueError, "headroom"):
                    canary.validate_capacity(changed, condition)
        for complete in [False, None, 1]:
            changed = copy.deepcopy(report)
            changed["memory"]["cgroup"]["accounting_complete"] = complete
            with self.subTest(accounting_complete=complete):
                with self.assertRaisesRegex(ValueError, "headroom"):
                    canary.validate_capacity(changed, condition)

    def test_capacity_requires_the_public_reviewed_platform(self):
        report, condition = self.capacity_fixture()
        for field, value in [("route", "self_hosted"), ("runner_label", "ubuntu-latest"),
                             ("repository", "other/repo"),
                             ("repository_visibility", "private")]:
            changed = copy.deepcopy(report)
            changed["runner_context"][field] = value
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, "free public standard"):
                    canary.validate_capacity(changed, condition)
        report["cpu"]["architecture"] = "aarch64"
        with self.assertRaisesRegex(ValueError, "x86_64"):
            canary.validate_capacity(report, condition)

    def test_runtime_lock_accepts_only_the_exact_direct_cpu_versions(self):
        lock = self.wheel_lock()
        before = copy.deepcopy(lock)
        self.assertEqual(canary.validate_runtime_lock(lock), lock["wheels"])
        self.assertEqual(lock, before)
        for index in range(3):
            changed = copy.deepcopy(lock)
            changed["wheels"][index]["version"] = "0.0.0"
            with self.subTest(package=changed["wheels"][index]["name"]):
                with self.assertRaisesRegex(ValueError, "direct runtime versions"):
                    canary.validate_runtime_lock(changed)
        lock["wheels"].pop()
        with self.assertRaisesRegex(ValueError, "direct runtime versions"):
            canary.validate_runtime_lock(lock)

    def test_runtime_lock_rejects_gpu_packages_and_normalized_duplicates(self):
        lock = self.wheel_lock()
        for name in ["nvidia-cublas-cu12", "triton", "Torch"]:
            changed = copy.deepcopy(lock)
            changed["wheels"].append({**changed["wheels"][0], "name": name})
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "unique exact public CPU wheels"):
                    canary.validate_runtime_lock(changed)

    def test_runtime_lock_requires_public_https_wheels_and_exact_hashes(self):
        urls = ["http://files.pythonhosted.org/a.whl", "https://example.org/a.whl",
                "https://user:secret@files.pythonhosted.org/a.whl",
                "https://files.pythonhosted.org/a.whl?token=secret",
                "https://files.pythonhosted.org/a.whl#fragment",
                "https://files.pythonhosted.org/a.tar.gz"]
        for url in urls:
            lock = self.wheel_lock()
            lock["wheels"][1]["url"] = url
            with self.subTest(url=url):
                with self.assertRaisesRegex(ValueError, "public CPU wheels"):
                    canary.validate_runtime_lock(lock)
        for sha in ["0" * 63, "G" * 64, "A" * 64, None]:
            lock = self.wheel_lock()
            lock["wheels"][1]["sha256"] = sha
            with self.subTest(sha=sha):
                with self.assertRaisesRegex(ValueError, "public CPU wheels"):
                    canary.validate_runtime_lock(lock)

    def test_runtime_lock_cannot_be_missing_or_another_evidence_kind(self):
        for lock in [{}, {"evidence_kind": "other"},
                     {"evidence_kind": "cpu_runtime_wheel_lock", "wheels": []},
                     {"evidence_kind": "cpu_runtime_wheel_lock", "wheels": {}}]:
            with self.subTest(lock=lock):
                with self.assertRaises(ValueError):
                    canary.validate_runtime_lock(lock)

    def test_streaming_is_bounded_anonymous_and_uses_the_immutable_source(self):
        raw = b"synthetic" * ((1024 * 1024) // 9 + 2)
        asset = self.asset("synthetic.bin", raw)
        response = BoundedResponse(raw)
        opener = Mock()
        opener.open.return_value = response
        progress = Mock()
        destination = self.root / "bounded"
        with patch.object(canary, "build_opener", return_value=opener):
            result = canary.stream_assets([asset], destination, progress)
        opener.open.assert_called_once()
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://huggingface.co/" + canary.MODEL
                         + "/resolve/" + canary.REVISION + "/synthetic.bin")
        self.assertEqual(opener.open.call_args.kwargs, {"timeout": 30})
        self.assertFalse(request.has_header("Authorization"))
        self.assertEqual(response.read_sizes[0], 1024 * 1024)
        self.assertEqual(response.read_sizes[-1], 1)
        self.assertEqual((destination / "synthetic.bin").read_bytes(), raw)
        self.assertEqual(result, [{"path": asset["path"], "bytes": len(raw),
                                   "sha256": asset["sha256"]}])
        progress.assert_called_once_with(result)

    def test_both_publisher_hash_forms_and_verified_progress_are_preserved(self):
        first, second = b"synthetic metadata", b"synthetic payload"
        assets = [self.asset("config.json", first, "git_blob_sha1"),
                  self.asset("fixture.bin", second)]
        opener = Mock()
        opener.open.side_effect = [BoundedResponse(first), BoundedResponse(second)]
        progress = []
        with patch.object(canary, "build_opener", return_value=opener):
            rows = canary.stream_assets(assets, self.root / "both",
                                        lambda values: progress.append(copy.deepcopy(values)))
        self.assertEqual(opener.open.call_count, 2)
        self.assertEqual([len(rows) for rows in progress], [1, 2])
        self.assertEqual(progress[-1], rows)

    def test_stream_rejects_short_oversized_corrupted_or_wrong_publisher_bytes(self):
        original = b"abc"
        cases = [(b"ab", None), (b"abcd", None), (b"abd", None),
                 (original, "0" * 64)]
        for index, (received, publisher) in enumerate(cases):
            asset = self.asset("fixture.bin", original)
            if publisher is not None:
                asset["publisher_content_digest"] = publisher
            opener = Mock()
            opener.open.return_value = BoundedResponse(received)
            progress = Mock()
            with self.subTest(case=index), patch.object(
                    canary, "build_opener", return_value=opener):
                with self.assertRaises(ValueError):
                    canary.stream_assets([asset], self.root / str(index), progress)
            opener.open.assert_called_once()
            progress.assert_not_called()

    def test_transport_error_is_not_retried(self):
        asset = self.asset("fixture.bin", b"abc")
        opener = Mock()
        opener.open.side_effect = OSError("synthetic transport failure")
        progress = Mock()
        with patch.object(canary, "build_opener", return_value=opener):
            with self.assertRaisesRegex(OSError, "synthetic transport"):
                canary.stream_assets([asset], self.root / "failed", progress)
        opener.open.assert_called_once()
        progress.assert_not_called()

    def test_failure_stops_later_assets_and_retains_only_verified_progress(self):
        assets = [self.asset("first.bin", b"a"), self.asset("second.bin", b"b"),
                  self.asset("third.bin", b"c")]
        opener = Mock()
        opener.open.side_effect = [BoundedResponse(b"a"), BoundedResponse(b"x"),
                                  BoundedResponse(b"c")]
        progress = []
        with patch.object(canary, "build_opener", return_value=opener):
            with self.assertRaisesRegex(ValueError, "digest/size"):
                canary.stream_assets(assets, self.root / "partial",
                                     lambda rows: progress.append(copy.deepcopy(rows)))
        self.assertEqual(opener.open.call_count, 2)
        self.assertEqual(len(progress), 1)
        self.assertEqual([row["path"] for row in progress[0]], ["first.bin"])

    def test_existing_directory_and_unsafe_names_never_open_network(self):
        with patch.object(canary, "build_opener") as build:
            with self.assertRaises(FileExistsError):
                canary.stream_assets([self.asset("x.bin", b"x")], self.root, Mock())
            build.assert_not_called()
        for index, name in enumerate(["../escape.bin", "/escape.bin", ".", ".."]):
            opener = Mock()
            with self.subTest(name=name), patch.object(
                    canary, "build_opener", return_value=opener):
                with self.assertRaisesRegex(ValueError, "flat frozen asset"):
                    canary.stream_assets([self.asset(name, b"x")],
                                         self.root / str(index), Mock())
            opener.open.assert_not_called()

    def test_loaded_receipt_binds_ordered_cpu_and_disk_payloads_without_mutation(self):
        class Device(str):
            @property
            def type(self):
                return str(self)

        class Tensor:
            def __init__(self, raw, device):
                self.raw = raw
                self.device = Device(device)
                self.dtype = "bfloat16"
                self.shape = (len(raw) // 2,)

            def numel(self):
                return len(self.raw) // 2

            def detach(self):
                return self

            def reshape(self, _shape):
                return self

            def __getitem__(self, span):
                return Tensor(self.raw[2 * span.start:2 * span.stop], self.device)

            def contiguous(self):
                return self

            def view(self, dtype):
                if dtype != "uint8":
                    raise AssertionError("the payload must be inspected as bytes")
                return SimpleNamespace(numpy=lambda: memoryview(self.raw))

        disk_name = "model.layers.0.self_attn.q_proj.weight"
        parameters = {
            "lm_head.weight": Tensor(bytes.fromhex("a03fc03f"), "cpu"),
            disk_name: Tensor(bytes.fromhex("00402040"), "meta"),
            "model.embed_tokens.weight": Tensor(bytes.fromhex("003f803f"), "cpu"),
        }
        parameter_order = list(parameters)
        original_payloads = {name: value.raw for name, value in parameters.items()}
        checkpoint, offload, source = (self.root / name for name in
                                       ("checkpoint", "offload", "source"))
        for path in (checkpoint, offload, source):
            path.mkdir()
        shard_name = "model-00001-of-00001.safetensors"

        def write_fixture():
            header, payload = {}, b""
            for name, value in parameters.items():
                header[name] = {"dtype": "BF16", "shape": list(value.shape),
                                "data_offsets": [len(payload), len(payload) + len(value.raw)]}
                payload += value.raw
            encoded = json.dumps(header).encode()
            (checkpoint / shard_name).write_bytes(struct.pack("<Q", len(encoded)) + encoded + payload)
            (checkpoint / "model.safetensors.index.json").write_text(json.dumps({
                "metadata": {"total_size": len(payload)},
                "weight_map": dict.fromkeys(parameters, shard_name)}))
            (offload / (disk_name + ".dat")).write_bytes(parameters[disk_name].raw)
            (offload / "index.json").write_text(json.dumps({disk_name: {"dtype": "bfloat16"}}))

        decision = type("SyntheticDecisionConfig", (), {
            "decision_attention_layout": "state_sees_own_question"})()
        type(decision).from_pretrained = Mock(return_value=decision)
        block = type("Ministral3DecoderLayer", (), {})()
        block._hf_hook = SimpleNamespace(offload=True, place_submodules=True)
        config = SimpleNamespace(num_hidden_layers=1, _attn_implementation="sdpa")
        model = SimpleNamespace(
            config=config, model=SimpleNamespace(config=config, layers=[block]),
            decision_config=decision, state_dict=lambda: parameters.copy(),
            named_parameters=lambda: ((name, parameters[name]) for name in parameter_order),
            get_input_embeddings=lambda: SimpleNamespace(weight=parameters["model.embed_tokens.weight"]),
            lm_head=SimpleNamespace(weight=parameters["lm_head.weight"]))
        model.eval = Mock(return_value=model)
        tokenizer = object()
        dispatch = Mock(return_value=model)
        modules = {
            "torch": SimpleNamespace(bfloat16="bfloat16", uint8="uint8"),
            "accelerate": SimpleNamespace(load_checkpoint_and_dispatch=dispatch),
            "transformers": SimpleNamespace(AutoTokenizer=SimpleNamespace(
                from_pretrained=Mock(return_value=tokenizer))),
        }

        def load_receipt():
            before_files = {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
            before_parameters = {name: value.raw for name, value in parameters.items()}
            loaded_model, loaded_tokenizer, receipt = canary.load_and_verify(
                object(), {}, checkpoint, source, offload, [shard_name], full=False)
            self.assertIs(loaded_model, model)
            self.assertIs(loaded_tokenizer, tokenizer)
            self.assertEqual({path: path.read_bytes() for path in self.root.rglob("*")
                              if path.is_file()}, before_files)
            self.assertEqual({name: value.raw for name, value in parameters.items()}, before_parameters)
            return receipt

        write_fixture()
        with patch.dict(sys.modules, modules), patch.object(
                canary, "new_meta_model", return_value=model), patch.object(
                canary, "verify_rotary_buffers", return_value={"synthetic": "unchanged"}):
            first = load_receipt()
            # Fixed vector for head(cpu), block(disk), embedding(cpu), in that order.
            self.assertEqual(first["verified_tensor_payloads_sha256"],
                             "0e71d63fcbad8c941fbf5b85d9f0d2d001d7690069c87c5a698221ffae915fc1")
            self.assertEqual((first["tensor_count"], first["tensor_bytes"]), (3, 12))
            self.assertEqual(first["device_map"]["model.layers.0"], "disk")
            self.assertEqual((first["embedding_device"], first["head_device"]), ("cpu", "cpu"))
            self.assertEqual(load_receipt(), first)
            parameter_order.reverse()
            reordered = load_receipt()
            self.assertNotEqual(reordered["verified_tensor_payloads_sha256"],
                                first["verified_tensor_payloads_sha256"])
            self.assertEqual(reordered["tensor_inventory_sha256"], first["tensor_inventory_sha256"])
            self.assertEqual(reordered["device_map_sha256"], first["device_map_sha256"])
            parameter_order.reverse()
            for name in ("lm_head.weight", disk_name):
                with self.subTest(changed_payload=name):
                    parameters[name].raw = bytes.fromhex("40406040")
                    write_fixture()
                    changed = load_receipt()
                    self.assertNotEqual(changed["verified_tensor_payloads_sha256"],
                                        first["verified_tensor_payloads_sha256"])
                    self.assertEqual(changed["tensor_inventory_sha256"], first["tensor_inventory_sha256"])
                    self.assertEqual(changed["device_map_sha256"], first["device_map_sha256"])
                    parameters[name].raw = original_payloads[name]

    def test_serving_envelope_preserves_raw_response_and_separate_loaded_identity(self):
        request, raw, identity = self.envelope_fixture()
        before = copy.deepcopy(raw)
        result = canary.serving_envelope(request, raw, identity)
        self.assertEqual(raw, before)
        self.assertNotIn("model", raw)
        self.assertIs(result["publisher_response"], raw)
        self.assertIs(result["answers"], raw["answers"])
        self.assertEqual(result["usage"]["output_tokens"], 3)
        self.assertEqual(result["answers"]["route"]["confidence"], 0.2)
        self.assertEqual(result["answers"]["route"]["probabilities"]["billing"], 0.7)
        self.assertEqual(result["verified_loaded_identity"], identity)
        self.assertFalse(result["publisher_model_echo_verified"])
        self.assertEqual(result["identity_kind"], "verified_loaded_assets_adapter")
        self.assertEqual(result["publisher_response_sha256"],
                         hashlib.sha256(canary.request_bytes(raw)).hexdigest())

    def test_serving_envelope_rejects_identity_or_publisher_schema_mismatch(self):
        request, raw, identity = self.envelope_fixture()
        for key, value in [("model_id", "another/model"),
                           ("checkpoint_revision", "0" * 40),
                           ("identity_kind", "requested_model_only")]:
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, "envelope mismatch"):
                    canary.serving_envelope(request, raw, {**identity, key: value})
        for changed in [{**raw, "model": canary.MODEL}, {"answers": raw["answers"]},
                        {**raw, "extra": "field"}]:
            with self.subTest(raw=changed):
                with self.assertRaisesRegex(ValueError, "envelope mismatch"):
                    canary.serving_envelope(request, changed, identity)

    def test_publisher_digest_preserves_original_json_insertion_order(self):
        request, raw, identity = self.envelope_fixture()
        reordered = dict(reversed(list(raw.items())))
        first = canary.serving_envelope(request, raw, identity)
        second = canary.serving_envelope(request, reordered, identity)
        self.assertEqual(raw, reordered)
        self.assertNotEqual(first["publisher_response_sha256"],
                            second["publisher_response_sha256"])
        self.assertEqual(list(second["publisher_response"]), ["usage", "answers"])


if __name__ == "__main__":
    unittest.main()
