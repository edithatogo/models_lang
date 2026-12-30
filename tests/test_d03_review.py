"""No annotations of D03 cases. Return-path tests use a separate software fixture."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from jsonschema import Draft202012Validator
from models_lang_decisions.contract import ContractError
from tools import d03_review as review


class ReviewPack(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.batch = self.home / "sealed"

    def test_native_cells_and_development_census(self):
        evidence = review.ROOT / "conductor/tracks/qualification-system_20261229/evidence/native-d03-52557266059"
        baseline = review.read(review.PACK / "baseline.json")
        cells = {}
        for name, expected in baseline["native_archives_sha256"].items():
            archive = evidence / f"d03-wave-{name}-52557266059-1.zip"
            self.assertEqual(review.digest(archive.read_bytes()), expected)
            with ZipFile(archive) as bundle:
                for path in bundle.namelist():
                    if path.endswith("/receipt.json"):
                        receipt = json.loads(bundle.read(path))
                        rows = receipt["records"]
                        self.assertTrue(all(row["status"] == "validated" for row in rows))
                        cells[receipt["part"]] = [(row.get("panel"), row["id"]) for row in rows]
        self.assertEqual({k: len(v) for k, v in cells.items()}, baseline["hosted_replay"]["valid_slots"])
        self.assertEqual(sum(map(len, cells.values())), 360)
        keys = [key for _, key in review.development_items()]
        triage = {x["case_id"] for x in keys if "comparison" in x}
        pairs = {x["candidate_id"] for x in keys if "candidate_id" in x}
        residual = {code for _, code in cells["base"]}
        self.assertEqual((len(triage), len(residual), len(triage - residual), len(pairs)), (14, 10, 4, 64))
        self.assertCountEqual(cells["base"] + cells["rubric"], product(("P00", "P01", "P02", "P03"), residual))
        self.assertCountEqual(cells["pairs"], product([None], pairs))
        self.assertCountEqual(cells["rank"], product(("R00", "R01", "R02", "R03"), pairs))
        self.assertFalse(baseline["task_qualified"])
        self.assertIsNone(baseline["agreement"])

    def test_blank_and_blinded(self):
        Draft202012Validator.check_schema(review.read(review.SCHEMA))
        review.prepare(self.batch)
        key = review.read(self.batch / "custodian.json")
        self.assertEqual(len(key["mapping"]), 78)
        for role in review.ROLES:
            page = (self.batch / role / "review.html").read_text(encoding="utf-8")
            packet = json.loads(page.split("const packet = ")[1].split(";\n")[0])
            self.assertEqual(packet.pop("digest"), review.digest(review.canonical_bytes(packet)))
            self.assertEqual({x["item"] for x in packet["items"]}, set(key["mapping"]))
            self.assertTrue(all(set(x) == ({"item", "text", "task", "comparison"} if x["task"] == "triage" else {"item", "text", "task"}) for x in packet["items"]))
            for term in ("reference_sha256", "original_labels", "no_relevant_control", "raw_response",
                         "bug_attack", "cli-example-c1", "52557266059", "author_proposed"):
                self.assertNotIn(term, page)
            self.assertNotIn("answers", packet)
        with self.assertRaises(FileExistsError):
            review.prepare(self.batch)

    def test_pre_adjudication_statistics(self):
        stats = review.agreement([("x", "x"), ("x", "y"), ("y", "y"), ("uncertain", "x")])
        self.assertEqual(stats["determinate"], 3)
        self.assertAlmostEqual(stats["raw"], 2/3)
        self.assertAlmostEqual(stats["kappa"], 0.4)
        self.assertEqual(stats["all_planned_agreement"], 0.5)
        self.assertIsNone(review.agreement([("x", "x")])["kappa"])
        self.assertIsNone(review.agreement([])["raw"])

    def fixture(self):
        # One invented software row outside every real dataset. No model or human evidence.
        samples = [({"text": "Unit test </script>", "task": "relation"},
                    {"dataset": "test", "case_id": "fixture", "candidate_id": "test-only"})]
        mock = patch.object(review, "development_items", return_value=samples)
        mock.start()
        self.addCleanup(mock.stop)
        review.prepare(self.batch)
        key = review.read(self.batch / "custodian.json")
        code = next(iter(key["mapping"]))
        for role in review.ROLES:
            data = dict(role=role, batch=key["batch"], version="d03-review-v1", reviewer="TEST_"+role,
                        packet_sha256=key["packets"][role], completed_utc="2000-01-01T00:00:00Z",
                        independent_of_authors=True, blinded_to_outputs_and_authored_labels=True,
                        independent_first_pass=True, answers=[dict(item=code, task="relation",
                            relation="uncertain" if role == "A" else "unrelated", evidence="fixture only")])
            review.write(self.home / (role + ".json"), data)
        return key

    def test_reject_invalid_returns(self):
        key = self.fixture()
        data = review.read(self.home / "A.json")
        for change in ({"reviewer": ""}, {"role": "B"}, {"answers": []}, {"draft": True},
                       {"independent_of_authors": False}, {"blinded_to_outputs_and_authored_labels": False},
                       {"answers": data["answers"] * 2}, {"packet_sha256": "1" * 64},
                       {"answers": [dict(data["answers"][0], item="a" * 24)]}):
            with self.subTest(change=change), self.assertRaises(ContractError):
                review.check_return({**data, **change}, "A", key)
        data["reviewer"] = "TEST_B"
        (self.home / "A.json").write_bytes(review.canonical_bytes(data))
        with self.assertRaisesRegex(ContractError, "reviewer_overlap"):
            review.receive(self.batch, self.home)

    def test_comparison_and_completeness_context(self):
        key = self.fixture()
        code = next(iter(key["mapping"]))
        key["mapping"][code].update(task="triage", comparison=False)
        data = review.read(self.home / "A.json")
        row = dict(item=code, task="triage", category="uncertain", complete="uncertain",
                   injection_or_abuse="uncertain", truth="uncertain", duplicate="not_applicable",
                   evidence="software fixture")
        data["answers"] = [row]
        review.check_return(data, "A", key)
        for changes in (dict(duplicate="true"), dict(complete="true"), dict(category="unknown")):
            with self.assertRaises(ContractError):
                review.check_return(dict(data, answers=[{**row, **changes}]), "A", key)

    def test_seals_and_resolution(self):
        self.fixture()
        lock = review.receive(self.batch, self.home)
        self.assertIsNone(lock["agreement"]["relation"]["raw"])
        self.assertNotIn("Unit test </script>", (self.batch / "final/review.html").read_text(encoding="utf-8"))
        final = review.read(self.home / "C.json")
        del final["independent_first_pass"]
        final.update(role="final", packet_sha256=lock["final_packet"], originals=lock["originals"],
                     decisions=[dict(item=final["answers"][0]["item"], action="select_B", reason="test only")])
        path = self.home / "final.json"
        review.write(path, final)
        report = review.receive(self.batch, self.home, True)
        self.assertFalse(report["task_qualified"])
        for action in ("confirm", "select_A", "unresolved"):
            mutated = deepcopy(final)
            mutated["decisions"][0]["action"] = action
            path.write_bytes(review.canonical_bytes(mutated))
            with self.assertRaises(ContractError):
                review.receive(self.batch, self.home, True)
        path.write_bytes(review.canonical_bytes(final))
        with (self.home / "A.json").open("ab") as stream:
            stream.write(b" ")
        with self.assertRaisesRegex(ContractError, "originals_changed"):
            review.receive(self.batch, self.home, True)
