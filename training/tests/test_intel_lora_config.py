import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "fine-tuning" / "intel_lora_train.py"


def load_module():
    spec = importlib.util.spec_from_file_location("intel_lora_train", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_default_config_uses_bf16_and_lora_defaults():
    module = load_module()
    config = module.TrainingConfig()

    assert config.dtype == "bf16"
    assert config.lora_r == 16
    assert config.lora_alpha == 32
    assert config.use_ipex is True
    assert config.require_ipex is False


def test_ipex_resolution_can_fall_back_when_not_required():
    module = load_module()

    result = module.resolve_ipex(use_ipex=True, require_ipex=False)

    assert result.available is False
    assert "intel_extension_for_pytorch" in result.reason


def test_ipex_resolution_raises_when_required():
    module = load_module()

    try:
        module.resolve_ipex(use_ipex=True, require_ipex=True)
    except RuntimeError as exc:
        assert "intel_extension_for_pytorch" in str(exc)
    else:
        raise AssertionError("Expected missing IPEX to raise when require_ipex=True")


def test_format_training_text_prefers_text_field():
    module = load_module()

    text = module.format_training_text(
        {"text": "ready-made sample", "instruction": "ignore", "output": "ignore"}
    )

    assert text == "ready-made sample"


def test_format_training_text_builds_instruction_record():
    module = load_module()

    text = module.format_training_text(
        {
            "instruction": "Summarize",
            "input": "A long note",
            "output": "A short note",
        }
    )

    assert "### Instruction:\nSummarize" in text
    assert "### Input:\nA long note" in text
    assert "### Response:\nA short note" in text


def test_tokenize_training_example_copies_labels():
    module = load_module()

    class Tokenizer:
        def __call__(self, text, truncation, max_length):
            assert text == "sample"
            assert truncation is True
            assert max_length == 8
            return {"input_ids": [1, 2, 3], "attention_mask": [1, 1, 1]}

    tokenized = module.tokenize_training_example({"text": "sample"}, Tokenizer(), max_length=8)

    assert tokenized["input_ids"] == [1, 2, 3]
    assert tokenized["labels"] == [1, 2, 3]


@pytest.mark.parametrize("eval_split", [None, "validation"])
def test_training_propagates_pins_seeds_collation_and_optional_bounded_evaluation(monkeypatch, tmp_path, eval_split):
    module = load_module()
    seed = Mock()
    tokenizer = Mock(pad_token="pad")
    model = Mock()

    def load_model(*args, **kwargs):
        seed.assert_called_once_with(17)
        assert kwargs["revision"] == "a" * 40
        return model

    load_tokenizer = Mock(return_value=tokenizer)
    train_stream, eval_stream = Mock(), Mock()
    load_dataset = Mock(side_effect=lambda _, split, **kwargs: {
        "train": train_stream, "validation": eval_stream,
    }[split])
    training_args = Mock()
    trainer = Mock()
    trainer.evaluate.return_value = {"eval_loss": 0.4}
    trainer_factory = Mock(return_value=trainer)
    collator = Mock()
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(bfloat16="bf16"))
    monkeypatch.setitem(sys.modules, "peft", SimpleNamespace(
        LoraConfig=Mock(), get_peft_model=lambda base, config: base,
    ))
    monkeypatch.setitem(sys.modules, "datasets", SimpleNamespace(load_dataset=load_dataset))
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(
        AutoModelForCausalLM=SimpleNamespace(from_pretrained=load_model),
        AutoTokenizer=SimpleNamespace(from_pretrained=load_tokenizer),
        TrainingArguments=training_args, Trainer=trainer_factory, set_seed=seed,
        DataCollatorForSeq2Seq=collator,
    ))
    argv = [
        "intel_lora_train.py", "--dataset-id", "example/dataset",
        "--model-revision", "a" * 40, "--dataset-revision", "b" * 40,
        "--seed", "17", "--disable-ipex", "--output-dir", str(tmp_path),
    ]
    if eval_split:
        argv += ["--eval-split", eval_split, "--eval-max-samples", "2"]
    monkeypatch.setattr(sys, "argv", argv)
    config, _, _ = module.parse_args()
    module.run_training(config)

    load_tokenizer.assert_called_once_with(config.model_id, revision="a" * 40)
    expected_loads = [call("example/dataset", split="train", revision="b" * 40, streaming=True)]
    if eval_split:
        expected_loads.append(call("example/dataset", split="validation", revision="b" * 40, streaming=True))
        eval_stream.take.assert_called_once_with(2)
        eval_stream.map.assert_not_called()
        assert trainer_factory.call_args.kwargs["eval_dataset"] is eval_stream.take.return_value.map.return_value
        trainer.evaluate.assert_called_once_with()
        trainer.save_metrics.assert_called_once_with("eval", {"eval_loss": 0.4})
    else:
        assert config.eval_max_samples == 128
        assert trainer_factory.call_args.kwargs["eval_dataset"] is None
        trainer.evaluate.assert_not_called()
        trainer.save_metrics.assert_not_called()
    assert load_dataset.call_args_list == expected_loads
    collator.assert_called_once_with(
        tokenizer=tokenizer, model=None, padding=True,
        label_pad_token_id=-100, return_tensors="pt",
    )
    assert trainer_factory.call_args.kwargs["data_collator"] is collator.return_value
    assert training_args.call_args.kwargs["seed"] == 17
    assert training_args.call_args.kwargs["data_seed"] == 17
    assert training_args.call_args.kwargs["prediction_loss_only"] is True
    assert training_args.call_args.kwargs["per_device_eval_batch_size"] == config.per_device_train_batch_size
    trainer.train.assert_called_once_with()


@pytest.mark.parametrize("overrides", [
    {"eval_split": "train"}, {"eval_split": " train "}, {"eval_split": " "},
    {"eval_max_samples": 0}, {"eval_max_samples": -1}, {"eval_max_samples": True},
    {"eval_max_samples": 1.5},
])
def test_evaluation_rejects_invalid_limits_and_same_split_before_loading_dependencies(overrides):
    module = load_module()
    config = module.TrainingConfig(dataset_id="example/dataset", **overrides)
    with pytest.raises(ValueError, match="--eval-"):
        module.run_training(config)
