#!/usr/bin/env python3
"""Freeze held sampled/vision plans and summarize fictional or retained scores."""
from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import math
from pathlib import Path
import struct
import zlib

try:
    from .freeze_paired_decoder_canary import (
        _candidate, _digest, _index, _unique_object, build_plan, read_inputs as read_greedy,
    )
except ImportError:
    from freeze_paired_decoder_canary import (
        _candidate, _digest, _index, _unique_object, build_plan, read_inputs as read_greedy,
    )

HERE = Path(__file__).resolve().parent / "paired_decoder_extensions"
FILES = {"protocol": "protocol.json", "vision_fixtures": "vision-fixtures.json",
         "vision_references": "vision-references.json"}
ARMS = ("baseline", "accelerated")
STATUSES = ("completed", "failed", "timed_out", "cancelled", "unsupported", "not_attempted", "unknown")
FEATURES = ("completed", "valid_json", "correct", "normalised_length")
FAMILY_ENDPOINTS = 16
ALPHA = 0.05
MARGIN = 0.10
MAX_OUTPUT = 128


def read_inputs() -> dict:
    return {**{key: json.loads((HERE / path).read_bytes(), object_pairs_hook=_unique_object)
               for key, path in FILES.items()}, "greedy": read_greedy()}


def confirmatory_design() -> dict:
    """Conservative fixed-sample precision design, not a dispatch schedule."""
    # Independent paired differences are in [-1, 1]. Hoeffding plus a
    # union bound over four endpoints in each of four sampled conditions.
    minimum = math.ceil(2 * math.log(2 * FAMILY_ENDPOINTS / ALPHA) / (MARGIN / 2) ** 2)
    pairs = 8 * math.ceil(minimum / 8)
    return {"family_endpoints": FAMILY_ENDPOINTS, "alpha": ALPHA, "margin": MARGIN,
            "pairs_per_condition": pairs, "repetitions_per_fixture": pairs // 8,
            "simultaneous_halfwidth": math.sqrt(2 * math.log(2 * FAMILY_ENDPOINTS / ALPHA) / pairs),
            "scheduled": False, "admission": "none",
            "assumptions": "fixed balanced fixture set; independently sampled fresh seeds and reset pairs; no repeated inspection",
            "scope": "equivalence of four bounded projections only, not full sequence distribution",
            "review_required": True}


def _png_image(value: str, width: int, height: int) -> bytes:
    """Check our small, frozen, 1-bit grayscale PNG fixture representation."""
    try:
        raw = base64.b64decode(value, validate=True)
        if not raw.startswith(b"\x89PNG\r\n\x1a\n") or len(raw) > 100_000:
            raise ValueError("unexpected image envelope")
        pos, chunks = 8, []
        while pos < len(raw):
            length = struct.unpack_from(">I", raw, pos)[0]
            kind = raw[pos + 4:pos + 8]
            payload = raw[pos + 8:pos + 8 + length]
            end = pos + 8 + length
            checksum = struct.unpack_from(">I", raw, end)[0]
            if binascii.crc32(kind + payload) & 0xffffffff != checksum:
                raise ValueError("invalid PNG checksum")
            chunks.append((kind, payload))
            pos = end + 4
        if [kind for kind, _ in chunks] != [b"IHDR", b"IDAT", b"IEND"]:
            raise ValueError("unexpected PNG chunks")
        if (chunks[0][1] != struct.pack(">IIBBBBB", width, height, 1, 0, 0, 0, 0)
                or chunks[2][1] != b""):
            raise ValueError("unexpected PNG dimensions or format")
        stride = width // 8 + 1
        decoded = zlib.decompressobj()
        pixels = decoded.decompress(chunks[1][1], stride * height + 1)
        if (len(pixels) != stride * height or not decoded.eof or decoded.unused_data
                or any(pixels[i] != 0 for i in range(0, len(pixels), stride))):
            raise ValueError("unexpected PNG scanlines")
        return raw
    except (binascii.Error, struct.error, zlib.error, TypeError) as exc:
        raise ValueError("invalid frozen image") from exc


def build_plans(inputs: dict) -> list[dict]:
    """Produce three additive plans, with no trained-model observations."""
    if set(inputs) != {*FILES, "greedy"}:
        raise ValueError("unexpected inputs")
    p, vf, vr, old = (inputs[k] for k in ("protocol", "vision_fixtures", "vision_references", "greedy"))
    parent = build_plan(old)
    if (p.get("protocol_id") != "lfm3-sampled-and-vision-extension-20261223"
            or p.get("schema_version") != 1 or p.get("data_class") != "synthetic"
            or p.get("evidence_kind") != "prospective_plan_only"
            or p.get("execution_enabled") is not False or p.get("admission") != "none"
            or type(p.get("maximum_spend_usd")) is not int or p["maximum_spend_usd"] != 0
            or p["parent_greedy_candidate"] != "bf9f649ce34d74dbeec702169acefc237d4dbf3e"
            or p["parent_greedy_protocol_blob"] != "93fb64f644aee121b11c393858c3b8ae35ca8e68"
            or (p["context_tokens"], p["max_output_tokens"], p["batch_size"]) != (2048, MAX_OUTPUT, 1)
            or p["order"] != "alternate_fixture_direction_and_first_arm_by_repetition"):
        raise ValueError("frozen extension protocol changed")
    rt = p["runtime_candidate"]
    if rt != {"name": "llama.cpp", "reference_revision": "08c00f2becc85024ef5cb4d705e402bf9a65b0a0",
              "build_admitted": False, "device_admitted": False}:
        raise ValueError("runtime admission or identity changed")
    sampled, vision = p["sampled"], p["vision"]
    if (sampled["repetitions"] != 8 or sampled["seed_namespace"] != 20261223
            or sampled["scope"] != "descriptive_canary_not_equivalence"
            or sampled["sampling"] != {"temperature": 0.7, "top_p": 0.95, "top_k": 50, "repeat_penalty": 1.0}
            or vision["greedy_repetitions"] != 2):
        raise ValueError("frozen sampling or repetition settings changed")
    if (vf.get("schema_version") != 1 or vr.get("schema_version") != 1
            or vf["data_class"] != "synthetic" or vr["data_class"] != "synthetic"
            or vf["modality"] != "image_text" or vf["image_format"] != "png"
            or (vf["width"], vf["height"]) != (192, 112)
            or vr["scoring"] != "exact_json_object_keys_values_and_types"):
        raise ValueError("vision fixture scope changed")
    cases, answers = _index(vf["cases"], "id"), _index(vr["answers"], "id")
    if len(cases) != 8 or list(cases) != vision["fixture_ids"] or set(cases) != set(answers):
        raise ValueError("vision fixture/reference denominator mismatch")
    images, visual_digests = [], {}
    for case in cases.values():
        identity = case["id"]
        if (set(case) != {"id", "group", "prompt", "image_png_base64"}
                or not isinstance(case["prompt"], str) or not case["prompt"].strip()
                or set(answers[identity]) != {"id", "expected"}
                or not isinstance(answers[identity]["expected"], dict)):
            raise ValueError("invalid vision fixture/reference")
        raw = _png_image(case["image_png_base64"], vf["width"], vf["height"])
        digest = hashlib.sha256(raw).hexdigest()
        images.append({"fixture_id": identity, "sha256": digest, "bytes": len(raw),
                       "width": vf["width"], "height": vf["height"]})
        visual_digests[identity] = _digest({"prompt": case["prompt"], "image_sha256": digest})
    if len({row["sha256"] for row in images}) != 8:
        raise ValueError("repeated vision image bytes")
    pairs = list(cases.values())
    groups = set()
    for a, b in zip(pairs[::2], pairs[1::2]):
        if (a["group"] != b["group"] or a["group"] in groups or a["prompt"] != b["prompt"]
                or answers[a["id"]]["expected"] == answers[b["id"]]["expected"]):
            raise ValueError("invalid visual contrast pair")
        groups.add(a["group"])

    catalogue = old["catalogue"]
    target = _candidate(vision["target"], _index(catalogue["models"], "hf_model_id"))
    if target["hf_model_id"] != "LiquidAI/LFM3-VL-2B-GGUF" or not target.get("projection_required_for_vision"):
        raise ValueError("invalid vision target")
    projection = vision["projection"]
    if (projection["asset_path"] != "mmproj-LFM3-VL-2B-F16.gguf"
            or not any(all(asset.get(k) == v for k, v in
                           (("path", projection["asset_path"]), ("hub_oid", projection["hub_oid"]),
                            ("size_bytes", projection["size_bytes"]))) for asset in target["assets"])):
        raise ValueError("vision projector mismatch")
    drafter_index = _index(catalogue["speculative_drafters"], "hf_model_id")
    decoders = _index(vision["decoders"], "method")
    if list(decoders) != ["dflash2", "dspark"]:
        raise ValueError("vision decoder conditions changed")
    for method, spec in decoders.items():
        row = _candidate(spec, drafter_index)
        if (row.get("method") != method or row.get("role") != "speculative_drafter"
                or row.get("target_id") != target["hf_model_id"] or row.get("target_revision") != target["revision"]
                or row.get("target_family") != target["target_family"] or spec["verifier"] != "single_path"):
            raise ValueError("vision drafter/target mismatch")

    text_digests = {case["id"]: _digest(case["request"]) for case in old["fixtures"]["cases"]}
    plans, seen_seeds = [], set()
    for name, modality, mode in (("sampled-text", "text", "sampled"),
                                 ("greedy-vision", "image_text", "greedy"),
                                 ("sampled-vision", "image_text", "sampled")):
        visual = modality == "image_text"
        digests = visual_digests if visual else text_digests
        repetitions = sampled["repetitions"] if mode == "sampled" else vision["greedy_repetitions"]
        specs = vision["decoders"] if visual else old["protocol"]["decoders"]
        conditions = []
        for spec in specs:
            schedule = []
            ids = list(digests)
            for repetition in range(repetitions):
                for identity in (ids if repetition % 2 == 0 else list(reversed(ids))):
                    pair_id = f"{name}:{spec['method']}:{identity}:{repetition}"
                    seed = None
                    if mode == "sampled":
                        seed = int.from_bytes(hashlib.sha256(
                            f"{sampled['seed_namespace']}:{pair_id}".encode()).digest()[:4], "big") & 0x7fffffff
                        if seed in seen_seeds:
                            raise ValueError("seed collision in frozen schedule")
                        seen_seeds.add(seed)
                    schedule.append({"pair_id": pair_id, "fixture_id": identity, "repetition": repetition,
                                     "seed": seed, "input_sha256": digests[identity],
                                     "first_arm": ARMS[(ids.index(identity) + repetition) % 2]})
            conditions.append({"method": spec["method"], "verifier": spec["verifier"],
                               "drafter_id": spec["id"], "drafter_revision": spec["revision"],
                               "drafter_asset_path": spec["asset_path"], "drafter_quantisation": spec["quantisation"],
                               "schedule": schedule})
        n = sum(len(c["schedule"]) for c in conditions)
        plans.append({"schema_version": 1, "protocol_id": f"{p['protocol_id']}:{name}",
                      "evidence_kind": "prospective_plan_only", "execution_enabled": False,
                      "admission": "none", "maximum_spend_usd": 0, "data_class": "synthetic",
                      "modality": modality, "mode": mode, "context_tokens": 2048,
                      "max_output_tokens": MAX_OUTPUT, "batch_size": 1,
                      "sampling": dict(sampled["sampling"]) if mode == "sampled" else None,
                      "scope": "descriptive_canary_not_equivalence" if mode == "sampled" else "visual_functional_canary",
                      "target": dict(vision["target"] if visual else parent["target"]),
                      "projection": dict(projection) if visual else None,
                      "images": images if visual else [], "runtime_candidate": dict(rt),
                      "input_sha256": {k: _digest(v) for k, v in inputs.items()},
                      "planned_pairs": n, "planned_arm_attempts": 2*n, "conditions": conditions,
                      "observations": [], "status": "held_pending_review_and_native_prerequisites"})
    return plans


def summarize_sampled(schedule: list[dict], observations: list[dict]) -> dict:
    """Descriptive paired projected outcomes; no admission or equivalence verdict."""
    planned = _index(schedule, "pair_id")
    rows = _index(observations, "pair_id")
    if set(rows) != set(planned):
        raise ValueError("observation denominator differs from schedule")
    counts = {arm: {status: 0 for status in STATUSES} for arm in ARMS}
    differences = {f: [] for f in FEATURES}
    complete = 0
    for identity in planned:
        row = rows[identity]
        values = {}
        for arm in ARMS:
            outcome = row[arm]
            status = outcome["status"]
            if status not in STATUSES:
                raise ValueError("unknown outcome status")
            counts[arm][status] += 1
            valid, correct, tokens = (outcome[k] for k in ("valid_json", "correct", "output_tokens"))
            if status == "completed":
                if (type(valid) is not bool or type(correct) is not bool or (correct and not valid)
                        or type(tokens) is not int or not 0 <= tokens <= MAX_OUTPUT):
                    raise ValueError("invalid completed score")
                values[arm] = (1, int(valid), int(correct), tokens / MAX_OUTPUT)
            else:
                if any(x is not None for x in (valid, correct, tokens)):
                    raise ValueError("incomplete outcomes have no final score")
                values[arm] = (0, 0, 0, None)
        if values["baseline"][0] and values["accelerated"][0]:
            complete += 1
        for i, feature in enumerate(FEATURES):
            a, b = values["baseline"][i], values["accelerated"][i]
            if a is not None and b is not None:
                differences[feature].append(b - a)
    n = len(planned)
    return {"evidence_kind": "descriptive_sampled_score_summary", "admission": "none",
            "planned_pairs": n, "complete_pairs": complete, "outcome_counts": counts,
            "mean_differences": {key: sum(vals) / n if len(vals) == n else None for key, vals in differences.items()},
            "equivalence_established": False,
            "limitations": "descriptive fixed canary only; length unavailable if any pair incomplete; independently reviewed raw receipt binding required"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    bundle = {"plans": build_plans(read_inputs()), "confirmatory_design": confirmatory_design()}
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(bundle, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    main()
