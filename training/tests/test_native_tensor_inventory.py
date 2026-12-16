"""Synthetic header/index checks only; no Torch, weights or network access."""
import hashlib
import json
import math
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from training.decision_models import native_tensor_inventory as inventory


class NativeTensorInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.expected = {
            "first.weight": {"shape": [1, 2], "dtype": "BF16"},
            "second.weight": {"shape": [2], "dtype": "BF16"},
        }
        self.names = ["model-00001-of-00002.safetensors",
                      "model-00002-of-00002.safetensors"]
        self.weight_map = dict(zip(self.expected, self.names))
        self.write_fixture()

    def write_header(self, name, header, data_bytes=4, *, raw=None):
        encoded = (json.dumps(header, separators=(",", ":")).encode("utf-8")
                   if raw is None else raw)
        (self.root / name).write_bytes(
            struct.pack("<Q", len(encoded)) + encoded + b"\x00" * data_bytes)

    def write_index(self, value=None, *, raw=None):
        if value is None:
            value = {"metadata": {"total_size": sum(
                2 * math.prod(row["shape"]) for row in self.expected.values())},
                     "weight_map": self.weight_map}
        (self.root / "model.safetensors.index.json").write_bytes(
            json.dumps(value).encode("utf-8") if raw is None else raw)

    def write_fixture(self):
        for path in self.root.glob("*.safetensors"):
            path.unlink()
        for shard in set(self.weight_map.values()):
            header = {}
            cursor = 0
            for name, entry in self.expected.items():
                if self.weight_map[name] != shard:
                    continue
                size = 2 * math.prod(entry["shape"])
                header[name] = {**entry, "data_offsets": [cursor, cursor + size]}
                cursor += size
            self.write_header(shard, header, cursor)
        self.write_index()

    def inspect(self, **kwargs):
        return inventory.inspect_sharded_inventory(
            self.root, self.expected, **kwargs)

    def one_header(self, **changes):
        return {"first.weight": {"shape": [1, 2], "dtype": "BF16",
                                 "data_offsets": [0, 4], **changes}}

    def test_valid_inventory_is_complete_sorted_and_digest_bound(self):
        result = self.inspect(allowed_shards=list(reversed(self.names)))
        self.assertEqual(result["tensor_count"], 2)
        self.assertEqual(result["total_tensor_bytes"], 8)
        self.assertEqual(list(result["tensors"]), sorted(self.expected))
        self.assertEqual(list(result["shards"]), self.names)
        self.assertEqual(result["tensors"]["first.weight"], {
            "shape": [1, 2], "dtype": "BF16", "shard": self.names[0],
            "data_offsets": [0, 4], "bytes": 4})
        canonical = json.dumps(result["tensors"], ensure_ascii=False,
                               sort_keys=True, separators=(",", ":"),
                               allow_nan=False).encode("utf-8")
        self.assertEqual(result["inventory_sha256"],
                         hashlib.sha256(canonical).hexdigest())
        for name, row in result["shards"].items():
            self.assertEqual(row["file_bytes"], (self.root / name).stat().st_size)
            self.assertEqual(row["file_bytes"], 8 + row["header_bytes"] + 4)
        self.weight_map = dict(reversed(list(self.weight_map.items())))
        self.write_index()
        self.assertEqual(self.inspect()["inventory_sha256"],
                         result["inventory_sha256"])

    def test_309_synthetic_keys_across_four_shards(self):
        self.expected = {
            f"synthetic.layer_{index}.weight": {"shape": [1, 2], "dtype": "BF16"}
            for index in range(309)}
        self.weight_map = {
            name: f"model-0000{index % 4 + 1}-of-00004.safetensors"
            for index, name in enumerate(self.expected)}
        self.write_fixture()
        result = self.inspect(allowed_shards=sorted(set(self.weight_map.values())))
        self.assertEqual(result["tensor_count"], 309)
        self.assertEqual(result["total_tensor_bytes"], 309 * 4)
        self.assertEqual(len(result["shards"]), 4)

    def test_scalar_empty_tensor_and_header_space_padding_are_valid(self):
        self.expected = {"scalar": {"shape": [], "dtype": "BF16"},
                         "empty": {"shape": [0, 3], "dtype": "BF16"}}
        self.weight_map = {"scalar": self.names[0], "empty": self.names[0]}
        self.write_fixture()
        header = {"scalar": {"shape": [], "dtype": "BF16", "data_offsets": [0, 2]},
                  "empty": {"shape": [0, 3], "dtype": "BF16", "data_offsets": [0, 0]},
                  "__metadata__": {"format": "pt"}}
        self.write_header(self.names[0], header, 2,
                          raw=json.dumps(header).encode("utf-8") + b"   ")
        result = self.inspect()
        self.assertEqual(result["total_tensor_bytes"], 2)
        self.assertEqual(result["tensors"]["empty"]["bytes"], 0)

    def test_index_missing_or_extra_keys_are_rejected(self):
        for weight_map in [
            {"first.weight": self.names[0]},
            {**self.weight_map, "extra.weight": self.names[0]},
        ]:
            with self.subTest(weight_map=weight_map):
                self.write_index({"weight_map": weight_map})
                with self.assertRaisesRegex(inventory.InventoryError, "index tensor keys"):
                    self.inspect()

    def test_header_missing_or_extra_keys_are_rejected(self):
        for header, size in [({}, 0), ({"extra.weight": {
                "shape": [2], "dtype": "BF16", "data_offsets": [0, 4]}}, 4)]:
            with self.subTest(header=header):
                self.write_header(self.names[0], header, size)
                with self.assertRaises(inventory.InventoryError):
                    self.inspect()

    def test_duplicate_json_keys_at_any_level_are_rejected(self):
        raw_headers = [
            b'{"first.weight":{"dtype":"BF16","shape":[1,2],"data_offsets":[0,4]},'
            b'"first.weight":{"dtype":"BF16","shape":[1,2],"data_offsets":[0,4]}}',
            b'{"first.weight":{"dtype":"BF16","dtype":"BF16","shape":[1,2],'
            b'"data_offsets":[0,4]}}',
            b'{"__metadata__":{"format":"pt","format":"pt"},"first.weight":'
            b'{"dtype":"BF16","shape":[1,2],"data_offsets":[0,4]}}',
        ]
        for raw in raw_headers:
            with self.subTest(raw=raw):
                self.write_header(self.names[0], {}, raw=raw)
                with self.assertRaisesRegex(inventory.InventoryError, "duplicate-key"):
                    self.inspect()
        self.write_fixture()
        self.write_index(raw=b'{"weight_map":{"first.weight":"a.safetensors",'
                         b'"first.weight":"b.safetensors"}}')
        with self.assertRaisesRegex(inventory.InventoryError, "duplicate-key"):
            self.inspect()

    def test_duplicate_tensors_across_shards_are_rejected(self):
        self.write_header(self.names[1], self.one_header())
        with self.assertRaisesRegex(inventory.InventoryError, "duplicate tensor"):
            self.inspect()

    def test_expected_inventory_is_validated_before_file_access(self):
        invalid = [{}, {"__metadata__": {"shape": [1], "dtype": "BF16"}},
                   {"x": {"shape": [1], "dtype": "F16"}},
                   {"x": {"shape": [True], "dtype": "BF16"}},
                   {"x": {"shape": [-1], "dtype": "BF16"}},
                   {"x": {"shape": [1.0], "dtype": "BF16"}}]
        for expected in invalid:
            with self.subTest(expected=expected), patch.object(
                    inventory, "_read_index") as read:
                with self.assertRaises(inventory.InventoryError):
                    inventory.inspect_sharded_inventory(self.root, expected)
                read.assert_not_called()

    def test_exact_bf16_shapes_and_tensor_schema_are_required(self):
        changes = [{"dtype": "F16"}, {"shape": [2, 1]}, {"shape": [True, 2]},
                   {"shape": [-1, 2]}, {"shape": [1.0, 2]}, {"extra": "field"}]
        for change in changes:
            with self.subTest(change=change):
                self.write_header(self.names[0], self.one_header(**change))
                with self.assertRaises(inventory.InventoryError):
                    self.inspect()

    def test_offsets_require_bounded_integer_spans_and_correct_byte_count(self):
        for offsets in [[-1, 3], [4, 0], [0, 6], [0, 2],
                        [False, 4], [0, 4.0], [0], [0, 2, 4], "0,4"]:
            with self.subTest(offsets=offsets):
                self.write_header(self.names[0], self.one_header(data_offsets=offsets))
                with self.assertRaises(inventory.InventoryError):
                    self.inspect()

    def test_overlap_gap_and_unindexed_trailing_data_are_rejected(self):
        self.weight_map = dict.fromkeys(self.expected, self.names[0])
        self.write_fixture()
        for second, data_bytes in [([0, 4], 8), ([6, 10], 10), ([4, 8], 10)]:
            with self.subTest(second=second, data_bytes=data_bytes):
                header = {**self.one_header(), "second.weight": {
                    "shape": [2], "dtype": "BF16", "data_offsets": second}}
                self.write_header(self.names[0], header, data_bytes)
                with self.assertRaises(inventory.InventoryError):
                    self.inspect()

    def test_index_mapping_must_match_actual_shards(self):
        self.write_index({"weight_map": {
            "first.weight": self.names[1], "second.weight": self.names[0]}})
        with self.assertRaisesRegex(inventory.InventoryError, "differs from index"):
            self.inspect()

    def test_missing_and_unlisted_shard_files_are_rejected(self):
        (self.root / self.names[1]).unlink()
        with self.assertRaisesRegex(inventory.InventoryError, "directory shard inventory"):
            self.inspect()
        self.write_fixture()
        (self.root / "extra.safetensors").write_bytes(b"")
        with self.assertRaisesRegex(inventory.InventoryError, "directory shard inventory"):
            self.inspect()

    def test_allowlist_requires_exact_unique_named_shards(self):
        for allowed in [[], [self.names[0]], self.names + [self.names[0]],
                        self.names + ["extra.safetensors"], self.names[0]]:
            with self.subTest(allowed=allowed):
                with self.assertRaises(inventory.InventoryError):
                    self.inspect(allowed_shards=allowed)

    def test_index_and_shard_paths_must_be_safe_flat_filenames(self):
        for path in ["../escape.safetensors", "/escape.safetensors",
                     "sub/file.safetensors", r"C:\\file.safetensors",
                     r"sub\file.safetensors", "file.bin", "file\x00.safetensors"]:
            with self.subTest(path=path):
                self.write_index({"weight_map": dict.fromkeys(self.expected, path)})
                with self.assertRaisesRegex(inventory.InventoryError, "filename"):
                    self.inspect()
        self.write_fixture()
        for name in ["../index.json", "/index.json", r"sub\index.json",
                     "sub/index.json", "index.txt"]:
            with self.subTest(index=name):
                with self.assertRaisesRegex(inventory.InventoryError, "filename"):
                    self.inspect(index_filename=name)

    def test_index_and_shard_symlinks_or_directories_are_rejected(self):
        for name in ["model.safetensors.index.json", self.names[0]]:
            with self.subTest(name=name):
                self.write_fixture()
                path = self.root / name
                saved = self.root / "saved-asset"
                saved.write_bytes(path.read_bytes())
                path.unlink()
                path.symlink_to(saved)
                with self.assertRaisesRegex(inventory.InventoryError, "regular file"):
                    self.inspect()
                path.unlink()
                path.mkdir()
                with self.assertRaisesRegex(inventory.InventoryError, "regular file"):
                    self.inspect()
                path.rmdir()

    def test_truncated_and_oversized_header_lengths_are_rejected(self):
        for raw in [b"", b"1234567", struct.pack("<Q", 0),
                    struct.pack("<Q", inventory.MAX_HEADER_BYTES + 1),
                    struct.pack("<Q", 100) + b"{}"]:
            with self.subTest(raw=raw):
                (self.root / self.names[0]).write_bytes(raw)
                with self.assertRaises(inventory.InventoryError):
                    self.inspect()

    def test_header_json_requires_object_utf8_and_valid_metadata(self):
        for raw in [b"[]", b" {}", b"{broken}", b"{\xff}",
                    b'{"x":NaN}', b"{} trailing",
                    b'{"__metadata__":{"format":1}}',
                    b'{"__metadata__":[]}']:
            with self.subTest(raw=raw):
                self.write_header(self.names[0], {}, 0, raw=raw)
                with self.assertRaises(inventory.InventoryError):
                    self.inspect()

    def test_index_json_and_total_size_must_be_valid(self):
        for total in [9, -1, True, 8.0, None]:
            with self.subTest(total=total):
                self.write_index({"weight_map": self.weight_map,
                                  "metadata": {"total_size": total}})
                with self.assertRaisesRegex(inventory.InventoryError, "total_size"):
                    self.inspect()
        for value in [[], {"weight_map": self.weight_map, "metadata": []},
                      {"weight_map": self.weight_map, "extra": "field"},
                      {"weight_map": []}]:
            with self.subTest(value=value):
                self.write_index(value)
                with self.assertRaises(inventory.InventoryError):
                    self.inspect()
        self.write_index({"weight_map": self.weight_map})
        self.assertEqual(self.inspect()["total_tensor_bytes"], 8)

    def test_index_has_its_own_read_budget(self):
        with patch.object(inventory, "MAX_INDEX_BYTES", 16):
            with self.assertRaisesRegex(inventory.InventoryError, "index size"):
                self.inspect()

    def test_only_length_prefix_and_header_are_read_from_each_shard(self):
        original_open = Path.open
        reads = {}
        limits = {}
        for name in self.names:
            with original_open(self.root / name, "rb") as handle:
                limits[name] = 8 + struct.unpack("<Q", handle.read(8))[0]

        class HeaderOnly:
            def __init__(self, handle, name):
                self.handle, self.name = handle, name

            def __enter__(self):
                self.handle.__enter__()
                return self

            def __exit__(self, *args):
                return self.handle.__exit__(*args)

            def fileno(self):
                return self.handle.fileno()

            def read(self, size=-1):
                if size < 0 or self.handle.tell() + size > limits[self.name]:
                    raise AssertionError("unbounded read or tensor payload access")
                reads.setdefault(self.name, []).append(size)
                return self.handle.read(size)

        def watched_open(path, mode="r", *args, **kwargs):
            handle = original_open(path, mode, *args, **kwargs)
            if path.name.endswith(".safetensors") and mode == "rb":
                self.assertEqual(kwargs.get("buffering"), 0)
                return HeaderOnly(handle, path.name)
            return handle

        with patch.object(Path, "open", new=watched_open):
            result = self.inspect()
        self.assertEqual(result["tensor_count"], 2)
        for name in self.names:
            self.assertEqual(reads[name], [8, limits[name] - 8])


if __name__ == "__main__":
    unittest.main()
