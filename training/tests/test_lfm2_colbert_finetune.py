import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "mem0" / "lfm2_colbert_finetune.py"


def load_module():
    spec = importlib.util.spec_from_file_location("lfm2_colbert_finetune", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_default_colbert_finetune_config_targets_lfm2_colbert():
    module = load_module()
    config = module.ColbertFineTuneConfig()

    assert config.model_id == "LiquidAI/LFM2-ColBERT-350M"
    assert config.output_dir.as_posix() == "training/fine-tuning/lfm2-colbert-350m-mem0"
    assert config.temperature == 0.02
    assert config.bf16 is True


def test_normalize_triplet_example_trims_required_fields():
    module = load_module()

    normalized = module.normalize_triplet_example(
        {"query": " q ", "positive": " p ", "negative": " n ", "ignored": "x"}
    )

    assert normalized == {"query": "q", "positive": "p", "negative": "n"}


def test_validate_triplet_example_rejects_missing_required_fields():
    module = load_module()

    try:
        module.validate_triplet_example({"query": "q", "positive": "p"})
    except ValueError as exc:
        assert "negative" in str(exc)
    else:
        raise AssertionError("Expected missing negative field to raise")


class DatasetRows:
    """Small in-memory substitute for the Dataset operations used by this script."""

    def __init__(self, rows):
        self.rows = rows
        self.column_names = list(rows[0]) if rows else []

    def __getitem__(self, column):
        return [row[column] for row in self.rows]

    def map(self, function):
        return DatasetRows([{**row, **function(row)} for row in self.rows])

    def select(self, indices):
        return DatasetRows([self.rows[index] for index in indices])

    def select_columns(self, columns):
        return DatasetRows([{key: row[key] for key in columns} for row in self.rows])


def test_group_split_keeps_repeats_together_and_is_order_independent():
    module = load_module()
    groups = ["query A", "query B", " query A ", "query C", "query D"]
    train, evaluation = module.split_group_indices(groups, 0.4, 19)
    train_groups = {groups[index].strip() for index in train}
    eval_groups = {groups[index].strip() for index in evaluation}
    assert not train_groups & eval_groups
    assert sorted(train + evaluation) == list(range(len(groups)))
    assert len(eval_groups) == 2
    reordered = list(reversed(groups))
    _, reordered_eval = module.split_group_indices(reordered, 0.4, 19)
    assert {reordered[index].strip() for index in reordered_eval} == eval_groups


def test_preparation_validates_all_rows_and_rejects_leaking_or_empty_groups():
    module = load_module()
    config = module.ColbertFineTuneConfig(group_field="source", eval_ratio=0.5)
    rows = [
        {"query": " q ", "positive": " p ", "negative": " n ", "source": "A"},
        {"query": " r ", "positive": " s ", "negative": " t ", "source": "B"},
    ]
    train, evaluation = module.prepare_triplet_datasets(DatasetRows(rows), config)
    assert train.column_names == evaluation.column_names == ["query", "positive", "negative"]
    assert sorted(train.rows + evaluation.rows, key=lambda row: row["query"]) == [
        {"query": "q", "positive": "p", "negative": "n"},
        {"query": "r", "positive": "s", "negative": "t"},
    ]
    with pytest.raises(ValueError, match="negative"):
        module.prepare_triplet_datasets(DatasetRows([rows[0], {**rows[1], "negative": " "}]), config)
    with pytest.raises(ValueError, match="Query leakage"):
        module.prepare_triplet_datasets(DatasetRows([rows[0], {**rows[1], "query": "q"}]), config)
    with pytest.raises(ValueError, match="grouping column"):
        module.prepare_triplet_datasets(DatasetRows(rows), module.ColbertFineTuneConfig(group_field="absent"))
    for groups, ratio in [([], 0.5), (["q", "q"], 0.5), (["q", ""], 0.5), (["q", "r"], 0)]:
        with pytest.raises(ValueError):
            module.split_group_indices(groups, ratio, 42)


def test_training_propagates_pins_seed_and_evaluates_normalized_holdout(monkeypatch, tmp_path):
    module = load_module()
    seed = Mock()
    model = Mock()

    def load_model(**kwargs):
        seed.assert_called_once_with(17)
        assert kwargs["revision"] == "a" * 40
        return model

    rows = DatasetRows([
        {"query": f" q{index} ", "positive": " p ", "negative": " n ", "source": str(index)}
        for index in range(4)
    ])
    load_dataset = Mock(return_value=rows)
    training_args = Mock()
    trainer = Mock()
    trainer.evaluate.return_value = {"eval_loss": 0.5}
    trainer_factory = Mock(return_value=trainer)
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace())
    monkeypatch.setitem(sys.modules, "datasets", SimpleNamespace(load_dataset=load_dataset))
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(set_seed=seed))
    monkeypatch.setitem(sys.modules, "sentence_transformers", SimpleNamespace(
        SentenceTransformerTrainer=trainer_factory, SentenceTransformerTrainingArguments=training_args,
    ))
    monkeypatch.setitem(sys.modules, "pylate", SimpleNamespace(
        evaluation=SimpleNamespace(ColBERTTripletEvaluator=Mock()),
        losses=SimpleNamespace(Contrastive=Mock()), models=SimpleNamespace(ColBERT=load_model),
        utils=SimpleNamespace(ColBERTCollator=Mock()),
    ))
    monkeypatch.setattr(sys, "argv", [
        "lfm2_colbert_finetune.py", "--dataset-id", "example/triplets", "--dataset-name", "triplet",
        "--model-revision", "a" * 40, "--dataset-revision", "b" * 40,
        "--seed", "17", "--group-field", "source", "--eval-ratio", "0.5",
        "--output-dir", str(tmp_path),
    ])
    module.run_training(module.parse_args())

    load_dataset.assert_called_once_with(
        "example/triplets", "triplet", split="train", revision="b" * 40
    )
    assert training_args.call_args.kwargs["seed"] == 17
    assert training_args.call_args.kwargs["data_seed"] == 17
    arguments = trainer_factory.call_args.kwargs
    assert not set(arguments["train_dataset"]["query"]) & set(arguments["eval_dataset"]["query"])
    trainer.train.assert_called_once_with()
    trainer.evaluate.assert_called_once_with()
    trainer.save_metrics.assert_called_once_with("eval", {"eval_loss": 0.5})


def test_training_rejects_conflicting_precisions_before_loading_dependencies():
    module = load_module()
    with pytest.raises(ValueError, match="fp16 and bf16"):
        module.run_training(module.ColbertFineTuneConfig(dataset_id="example/triplets", fp16=True, bf16=True))
