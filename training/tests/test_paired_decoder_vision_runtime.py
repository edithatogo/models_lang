"""Authored diagnostics prove parser behavior, not native preprocessing."""
import copy
import hashlib
import json
from pathlib import Path
import unittest
import zipfile


def projector_metadata():
    values = {"clip.projector_type": "lfm3vl", "clip.vision.patch_size": 14,
        "clip.vision.spatial_merge_size": 2, "clip.vision.image_resize_algo": "bilinear",
        "clip.vision.image_min_pixels": 3136, "clip.vision.image_max_pixels": 4194304,
        "clip.vision.image_mean": [0.5, 0.5, 0.5], "clip.vision.image_std": [0.5, 0.5, 0.5]}
    return {"metadata_fields": {key: {"present": True, "value_status": "observed", "value": value,
        "size_bytes": 4, "sha256": hashlib.sha256(key.encode()).hexdigest()} for key, value in values.items()}}


def startup(cap=False):
    prefix = ("cap image_max_tokens (original=2116) to 256 (n_ubatch = 512) because the model processes the prompt in one ubatch\n"
              if cap else "")
    return (prefix + "load_hparams: projector:          lfm3vl\n"
            "load_hparams: patch_size:         14\nload_hparams: n_merge:            2\n"
            "load_hparams: image_min_pixels:   3136\nload_hparams: image_max_pixels:   "
            + ("200704 (custom value)" if cap else "1658944") + "\n").encode()


def encoding():
    return (b"mtmd_batch_encode_impl: encoding batch with 1 entries and total 28 tokens\n"
            b"encode: copying image 1/1 to input buffer (nx=196, ny=112)\n"
            b"encode: output embedding shape [2048, 28, 1]\n")


class ImageRuntimeTests(unittest.TestCase):
    def setUp(self):
        from training.decision_models import paired_decoder_vision_runtime as runtime
        self.runtime = runtime

    def witness(self, raw=None, metadata=None, offset=None):
        start = startup()
        raw = start + encoding() if raw is None else raw
        return self.runtime.image_processing_witness(raw, projector_metadata() if metadata is None else metadata,
            {"width": 192, "height": 112, "sha256": "a" * 64},
            {"offset": len(start) if offset is None else offset,
             "prefix_sha256": hashlib.sha256(raw[:len(start) if offset is None else offset]).hexdigest()},
            full_prompt_tokens=40)

    def test_actual_output_shape_and_copied_dimensions_bind_success(self):
        result = self.witness()
        self.assertEqual(result["image_tokens"], 28)
        self.assertEqual(result["processed_dimensions"], {"width": 196, "height": 112})
        self.assertTrue(result["encoder_graph_success_observed"])
        self.assertEqual(result["preprocessing_basis"], "pinned_source_metadata_and_observed_dimensions")
        self.assertFalse(result["pixel_tensor_replay_verified"])
        self.assertFalse(result["native_qualification"])
        self.assertEqual(result["crop"], "none")

    def test_diagnostics_explicitly_select_unprefixed_plain_lines(self):
        self.assertEqual(self.runtime.LOG_ARGS, ("--log-verbosity", "5", "--log-colors", "off",
            "--no-log-prefix", "--no-log-timestamps"))

    def test_received_projector_metadata_supports_source_geometry_without_encoding_claim(self):
        root = Path(__file__).resolve().parents[2]
        original = root / "conductor/tracks/qualification-system_20261229/evidence/paired-hosted-35af-20261229/paired-vision-52557389537-original-receiving.zip"
        with zipfile.ZipFile(original) as bundle:
            metadata = json.loads(bundle.read("reconstructed/evidence/metadata-projector.json"))
        settings = self.runtime._metadata(metadata)
        self.assertEqual(settings["patch_size"], 16)
        self.assertEqual(settings["minimum_pixels"], 65536)
        self.assertEqual(settings["maximum_pixels"], 16777216)
        self.assertEqual(settings["resize_algorithm"], "bicubic")
        self.assertIsNone(settings["input_maximum_pixels"])
        self.assertEqual(self.runtime.processed_size(192, 112, 16, 65536, 256 * 32 ** 2, None), (352, 224))
        self.assertFalse(metadata["preprocessing_verified"])
        self.assertEqual(metadata["image_encoding_attempts"], 0)

    def test_placeholder_and_partial_failed_duplicated_or_unbound_graph_are_rejected(self):
        for tail in (b"preproc_out has 1 entries\n", encoding().splitlines(keepends=True)[0],
                     encoding().replace(b"196", b"192"), encoding().replace(b"[2048, 28, 1]", b"[2048, 27, 1]"),
                     encoding() + encoding(), encoding() + b"failed to encode mtmd batch\n",
                     encoding() + b"encode: output buffer is empty, skipping copy\n"):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                self.witness(startup() + tail)
        with self.assertRaises(ValueError):
            self.witness(startup() + encoding(), offset=len(startup() + encoding()))

    def test_runtime_cap_is_accounted_and_metadata_changes_reject(self):
        raw = startup(True) + encoding()
        result = self.witness(raw, offset=len(startup(True)))
        self.assertEqual(result["effective_pixel_limits"]["maximum"], 200704)
        self.assertEqual(result["runtime_token_cap"], {"original": 2116, "effective": 256, "microbatch": 512,
            "reason": "the model processes the prompt in one ubatch"})
        for key, value in (("clip.vision.spatial_merge_size", 3), ("clip.vision.image_std", [0, 0.5, 0.5]),
                           ("clip.vision.patch_size", 16), ("clip.projector_type", "another")):
            metadata = copy.deepcopy(projector_metadata())
            metadata["metadata_fields"][key]["value"] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.witness(metadata=metadata)

    def test_preliminary_cap_and_rounding_follow_pinned_integer_geometry(self):
        self.assertEqual(self.runtime.processed_size(192, 112, 14, 3136, 1658944, None), (196, 112))
        self.assertEqual(self.runtime.processed_size(192, 112, 14, 3136, 1658944, 5376), (84, 56))
        self.assertEqual(self.runtime.processed_size(42, 42, 14, 784, 100000, None), (56, 56))

    def test_half_factor_ties_match_pinned_nearbyint_nearest_even(self):
        # LFM3 target_size delegates to Qwen3 smart_resize at the pinned blob.
        # Its std::nearbyint uses nearest/even under the default FE_TONEAREST;
        # std::round's half-away behavior would fail the 2.5 and 4.5 cases.
        for width, height, patch, expected in (
                (80, 112, 16, (64, 128)),
                (144, 176, 16, (128, 192)),
                (79, 81, 16, (64, 96)),
                (70, 98, 14, (56, 112)),
                (126, 154, 14, (112, 168))):
            with self.subTest(width=width, height=height, patch=patch):
                self.assertEqual(self.runtime.processed_size(width, height, patch, 1, 1000000, None), expected)


if __name__ == "__main__":
    unittest.main()
