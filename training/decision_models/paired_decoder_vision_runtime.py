"""Pinned LFM3 geometry and native logs; no provenance or pixel-tensor claim."""
from __future__ import annotations

import hashlib
import math
import re

from .freeze_paired_decoder_canary import _digest
from .paired_decoder_receipt import _integer, _object

LOG_ARGS = ("--log-verbosity", "5", "--log-colors", "off", "--no-log-prefix", "--no-log-timestamps")
MAX_LOG_BYTES = 4 * 1024 * 1024
UPSTREAM_BLOBS = {
    "tools/mtmd/mtmd-image.cpp": "50eea21e5a5db8972125daf3ed5e792efa385f9e",
    "tools/mtmd/mtmd-image.h": "a4bd04281aae6f40facdc0fbb77d26ad3006d4a7",
    "tools/mtmd/mtmd-subcontext.cpp": "f6422ff227b5a429795593c73b145a6eebc53645",
    "tools/mtmd/mtmd-model.cpp": "d1594d5cd31de282ab67ef6ba64b35e398b5b555",
    "tools/mtmd/mtmd-model.h": "93d715a8c37413abd3648a2bedc9f4e152e2e13e",
    "tools/mtmd/mtmd-impl.h": "23c0b8820c72f5e0b48773a30ea02383c910d626",
    "common/arg.cpp": "84c413878fa306855e5e4dcc774c18443322bb5d",
    "common/log.h": "93ea58e76158add30c7050032d641261317af800",
    "common/log.cpp": "25f12684e7a7d67382e8b1e760f895b796124549",
}


def processed_size(width: int, height: int, patch: int, minimum: int,
                   maximum: int, input_maximum: int | None) -> tuple[int, int]:
    """Source geometry only; does not recreate pixels or claim their observation."""
    for value in (width, height, patch, minimum, maximum):
        _integer(value, "bounded image geometry", minimum=1)
        if value > 2 ** 31 - 1:
            raise ValueError("image geometry exceeds pinned integer range")
    if maximum < minimum:
        raise ValueError("invalid image pixel limits")
    if input_maximum is not None:
        _integer(input_maximum, "optional input pixel cap")
        if input_maximum > 0 and width * height > input_maximum:
            scale = math.sqrt(input_maximum / (width * height))
            width, height = max(1, int(width * scale)), max(1, int(height * scale))
    factor = 2 * patch
    resized_w, resized_h = round(width / factor) * factor, round(height / factor) * factor
    if resized_w * resized_h > maximum:
        beta = math.sqrt(width * height / maximum)
        resized_w, resized_h = math.floor(width / beta / factor) * factor, math.floor(height / beta / factor) * factor
    elif resized_w * resized_h < minimum:
        beta = math.sqrt(minimum / (width * height))
        resized_w, resized_h = math.ceil(width * beta / factor) * factor, math.ceil(height * beta / factor) * factor
    return max(factor, resized_w), max(factor, resized_h)


def _metadata(projector: dict) -> dict:
    fields = projector.get("metadata_fields")
    if not isinstance(fields, dict):
        raise ValueError("observed projector fields required")

    def value(key, optional=False):
        row = fields.get(key)
        if row is None and optional:
            return None
        if not isinstance(row, dict) or row.get("present") is not True or row.get("value_status") != "observed":
            raise ValueError("observed projector preprocessing field required: " + key)
        return row.get("value")

    kind = value("clip.projector_type", optional=True)
    kind = value("clip.vision.projector_type") if kind is None else kind
    patch, merge, minimum, maximum = (value("clip.vision." + name) for name in
        ("patch_size", "spatial_merge_size", "image_min_pixels", "image_max_pixels"))
    for item in (patch, merge, minimum, maximum):
        _integer(item, "projector geometry", minimum=1)
    if kind != "lfm3vl" or merge != 2 or maximum < minimum or patch >= 65536:
        raise ValueError("projector preprocessing is outside pinned LFM3 path")
    resize = value("clip.vision.image_resize_algo")
    if resize not in ("bilinear", "bicubic"):
        raise ValueError("unsupported LFM3 image resize algorithm")
    mean, std = (value("clip.vision.image_" + key) for key in ("mean", "std"))
    for values in (mean, std):
        if (not isinstance(values, list) or len(values) != 3
                or any(type(item) not in (float, int) or not math.isfinite(item) for item in values)):
            raise ValueError("observed RGB normalization values required")
    if any(item <= 0 for item in std):
        raise ValueError("positive normalization standard deviations required")
    input_cap = value("clip.vision.image_input_max_pixels", optional=True)
    if input_cap is not None:
        _integer(input_cap, "input pixel cap")
    return {"patch_size": patch, "spatial_merge_size": merge, "resize_algorithm": resize,
            "minimum_pixels": minimum, "maximum_pixels": maximum, "input_maximum_pixels": input_cap,
            "image_mean": mean, "image_std": std}


def image_processing_witness(raw: bytes, projector: dict, image: dict,
                             boundary: dict, *, full_prompt_tokens: int) -> dict:
    """Require ordered real encoder success and exact source-derived dimensions."""
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_LOG_BYTES:
        raise ValueError("complete bounded original image diagnostic required")
    _object(boundary, "offset prefix_sha256", "pre-completion log boundary")
    offset = boundary["offset"]
    _integer(offset, "pre-completion log offset")
    if offset >= len(raw) or hashlib.sha256(raw[:offset]).hexdigest() != boundary["prefix_sha256"]:
        raise ValueError("native completion diagnostic interval differs")
    _integer(full_prompt_tokens, "full image-text context", minimum=1)
    if full_prompt_tokens > 1920:
        raise ValueError("full image-text context exceeds limit")
    settings = _metadata(projector)
    text, tail = raw.decode("utf-8"), raw[offset:].decode("utf-8")

    def one(pattern, data=text):
        matches = list(re.finditer(pattern, data, re.MULTILINE))
        if len(matches) != 1:
            raise ValueError("one unambiguous native image witness required")
        return matches[0]

    if one(r"^load_hparams: projector:\s+(\S+)\r?$").group(1) != "lfm3vl":
        raise ValueError("native projector type differs")
    for field in ("patch_size", "n_merge"):
        expected = settings["patch_size" if field == "patch_size" else "spatial_merge_size"]
        if int(one(r"^load_hparams: " + field + r":\s+(\d+)\r?$").group(1)) != expected:
            raise ValueError("native projector geometry differs")
    area = (2 * settings["patch_size"]) ** 2
    expected_max_tokens = min(2116, 4096, settings["maximum_pixels"] // area)
    cap_matches = list(re.finditer(r"cap image_max_tokens \(original=(\d+)\) to (\d+) \(n_ubatch = (\d+)\) because ([^\r\n]+)", text))
    if len(cap_matches) > 1:
        raise ValueError("ambiguous runtime image token cap")
    cap = None
    if cap_matches:
        original, effective, microbatch = map(int, cap_matches[0].groups()[:3])
        reason = cap_matches[0].group(4)
        expected_cap = (256 if reason == "the model processes the prompt in one ubatch" else
                        512 if reason == "model needs non-causal attention on image" else None)
        if original != expected_max_tokens or microbatch != 512 or effective != expected_cap or original <= effective:
            raise ValueError("native microbatch cap differs from pinned source")
        cap = {"original": original, "effective": effective, "microbatch": microbatch, "reason": reason}
        expected_max_tokens = effective
    maximum = expected_max_tokens * area
    minimum = min(settings["minimum_pixels"] // area * area, maximum)
    min_match = one(r"^load_hparams: image_min_pixels:\s+(\d+)( \(custom value\))?\r?$")
    max_match = one(r"^load_hparams: image_max_pixels:\s+(\d+)( \(custom value\))?\r?$")
    if (int(min_match.group(1)) != minimum or min_match.group(2) is not None
            or int(max_match.group(1)) != maximum or bool(max_match.group(2)) != (cap is not None)):
        raise ValueError("effective image pixel limits lack source and metadata binding")
    width, height = processed_size(image["width"], image["height"], settings["patch_size"],
                                  minimum, maximum, settings["input_maximum_pixels"])
    tokens = (width // (2 * settings["patch_size"])) * (height // (2 * settings["patch_size"]))
    batch = one(r"^mtmd_batch_encode_impl: encoding batch with (\d+) entries and total (\d+) tokens\r?$", tail)
    copied = one(r"^encode: copying image (\d+)/(\d+) to input buffer \(nx=(\d+), ny=(\d+)\)\r?$", tail)
    output = one(r"^encode: output embedding shape \[(\d+), (\d+), (\d+)\]\r?$", tail)
    if (tuple(map(int, batch.groups())) != (1, tokens)
            or tuple(map(int, copied.groups())) != (1, 1, width, height)
            or tuple(map(int, output.groups()[1:])) != (tokens, 1) or int(output.group(1)) <= 0
            or not batch.start() < copied.start() < output.start()
            or not 0 < tokens < full_prompt_tokens
            or any(message in tail for message in ("failed to encode mtmd", "ggml_backend_sched_graph_compute failed",
                "Invalid number of output tokens", "Output buffer size mismatch", "output buffer is empty, skipping copy"))):
        raise ValueError("actual image encoder dimensions, token count or successful output differ")
    return {"evidence_kind": "supplied_native_image_diagnostic_witness", "admission": "none", "native_qualification": False,
            "source_metadata_sha256": _digest(projector), "diagnostic_sha256": hashlib.sha256(raw).hexdigest(),
            "diagnostic_bytes": len(raw), "completion_boundary": boundary, "image_sha256": image["sha256"],
            "original_dimensions": {"width": image["width"], "height": image["height"]},
            "processed_dimensions": {"width": width, "height": height}, "image_tokens": tokens,
            "output_embedding_dimension": int(output.group(1)), "encoder_graph_success_observed": True,
            "effective_pixel_limits": {"minimum": minimum, "maximum": maximum}, "runtime_token_cap": cap,
            "preprocessing_settings": settings, "crop": "none", "padding": "none",
            "normalization": "RGB float32 u8/255 then (channel-mean)/std; pinned source inference",
            "preprocessing_basis": "pinned_source_metadata_and_observed_dimensions", "pixel_tensor_replay_verified": False,
            "observed_lines": [match.group(0) for match in (batch, copied, output)],
            "upstream_git_blobs": UPSTREAM_BLOBS,
            "limitations": "logs and metadata alone do not authenticate execution; no pixel-tensor replay or independent task qualification"}
