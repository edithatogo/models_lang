"""Fine-tune LFM2-ColBERT-350M for mem0 retrieval.

The training path follows PyLate's contrastive ColBERT workflow: a triplet
dataset with `query`, `positive`, and `negative` columns is used to optimize
MaxSim late-interaction retrieval.
"""

from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_MODEL_ID = "LiquidAI/LFM2-ColBERT-350M"
DEFAULT_OUTPUT_DIR = Path("training/fine-tuning/lfm2-colbert-350m-mem0")
REQUIRED_TRIPLET_FIELDS = ("query", "positive", "negative")


@dataclass(frozen=True)
class ColbertFineTuneConfig:
    model_id: str = DEFAULT_MODEL_ID
    model_revision: str | None = None
    dataset_id: str | None = None
    dataset_revision: str | None = None
    dataset_name: str | None = None
    dataset_split: str = "train"
    group_field: str = "query"
    seed: int = 42
    output_dir: Path = DEFAULT_OUTPUT_DIR
    batch_size: int = 8
    eval_ratio: float = 0.01
    max_steps: int = 100
    num_train_epochs: float = 1.0
    learning_rate: float = 3e-6
    temperature: float = 0.02
    fp16: bool = False
    bf16: bool = True
    torch_compile: bool = False


def validate_triplet_example(example: dict[str, Any]) -> None:
    missing = [field for field in REQUIRED_TRIPLET_FIELDS if not str(example.get(field) or "").strip()]
    if missing:
        raise ValueError(f"Triplet example is missing required fields: {', '.join(missing)}")


def normalize_triplet_example(example: dict[str, Any]) -> dict[str, str]:
    validate_triplet_example(example)
    return {field: str(example[field]).strip() for field in REQUIRED_TRIPLET_FIELDS}


def split_group_indices(
    groups: list[str], eval_ratio: float, seed: int
) -> tuple[list[int], list[int]]:
    """Keep every row in a group together; the ratio counts groups, not rows."""
    if not 0 < eval_ratio < 1:
        raise ValueError("eval_ratio must be between 0 and 1")
    if any(not isinstance(group, str) or not group.strip() for group in groups):
        raise ValueError("Every row needs a non-empty string grouping value")
    groups = [group.strip() for group in groups]
    distinct = sorted(set(groups))
    if len(distinct) < 2:
        raise ValueError("Training and evaluation require at least two distinct groups")
    random.Random(seed).shuffle(distinct)
    eval_count = min(len(distinct) - 1, max(1, math.ceil(len(distinct) * eval_ratio)))
    eval_groups = set(distinct[:eval_count])
    train = [index for index, group in enumerate(groups) if group not in eval_groups]
    evaluation = [index for index, group in enumerate(groups) if group in eval_groups]
    return train, evaluation


def prepare_triplet_datasets(dataset, config: ColbertFineTuneConfig):
    """Validate and normalize all rows before selecting source/query groups."""
    if config.group_field not in dataset.column_names:
        raise ValueError(f"Missing grouping column: {config.group_field}")
    dataset = dataset.map(normalize_triplet_example)
    train_indices, eval_indices = split_group_indices(
        list(dataset[config.group_field]), config.eval_ratio, config.seed
    )
    train = dataset.select(train_indices)
    evaluation = dataset.select(eval_indices)
    if set(train["query"]) & set(evaluation["query"]):
        raise ValueError("Query leakage across source groups; consolidate the grouping values")
    # Metadata must not become extra text inputs to the contrastive trainer.
    return (
        train.select_columns(list(REQUIRED_TRIPLET_FIELDS)),
        evaluation.select_columns(list(REQUIRED_TRIPLET_FIELDS)),
    )


def run_training(config: ColbertFineTuneConfig) -> None:
    if not config.dataset_id:
        raise ValueError("--dataset-id is required for ColBERT fine-tuning")
    if config.fp16 and config.bf16:
        raise ValueError("fp16 and bf16 cannot both be enabled")
    if not 0 < config.eval_ratio < 1:
        raise ValueError("eval_ratio must be between 0 and 1")

    import torch
    from datasets import load_dataset
    from sentence_transformers import SentenceTransformerTrainer, SentenceTransformerTrainingArguments
    from transformers import set_seed

    from pylate import evaluation, losses, models, utils

    if config.dataset_name:
        dataset = load_dataset(
            config.dataset_id, config.dataset_name,
            split=config.dataset_split, revision=config.dataset_revision,
        )
    else:
        dataset = load_dataset(
            config.dataset_id, split=config.dataset_split, revision=config.dataset_revision
        )

    train_dataset, eval_dataset = prepare_triplet_datasets(dataset, config)
    set_seed(config.seed)
    model = models.ColBERT(model_name_or_path=config.model_id, revision=config.model_revision)
    if config.torch_compile:
        model = torch.compile(model)

    train_loss = losses.Contrastive(model=model, temperature=config.temperature)
    evaluator = evaluation.ColBERTTripletEvaluator(
        anchors=eval_dataset["query"],
        positives=eval_dataset["positive"],
        negatives=eval_dataset["negative"],
    )
    args = SentenceTransformerTrainingArguments(
        output_dir=str(config.output_dir),
        max_steps=config.max_steps,
        num_train_epochs=config.num_train_epochs,
        per_device_train_batch_size=config.batch_size,
        per_device_eval_batch_size=config.batch_size,
        learning_rate=config.learning_rate,
        fp16=config.fp16,
        bf16=config.bf16,
        report_to=[],
        run_name=config.output_dir.name,
        seed=config.seed,
        data_seed=config.seed,
    )
    trainer = SentenceTransformerTrainer(
        model=model,
        args=args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        loss=train_loss,
        evaluator=evaluator,
        data_collator=utils.ColBERTCollator(tokenize_fn=model.tokenize),
    )
    trainer.train()
    trainer.save_metrics("eval", trainer.evaluate())
    model.save_pretrained(str(config.output_dir))


def parse_args() -> ColbertFineTuneConfig:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID)
    parser.add_argument("--model-revision", help="Exact model commit for reproducible training")
    parser.add_argument("--dataset-id")
    parser.add_argument("--dataset-revision", help="Exact dataset commit for reproducible training")
    parser.add_argument("--dataset-name")
    parser.add_argument("--dataset-split", default="train")
    parser.add_argument("--group-field", default="query", help="Source/family ID column, or query")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--eval-ratio", type=float, default=0.01)
    parser.add_argument("--max-steps", type=int, default=100)
    parser.add_argument("--num-train-epochs", type=float, default=1.0)
    parser.add_argument("--learning-rate", type=float, default=3e-6)
    parser.add_argument("--temperature", type=float, default=0.02)
    parser.add_argument("--fp16", action="store_true")
    parser.add_argument("--no-bf16", action="store_true")
    parser.add_argument("--torch-compile", action="store_true")
    args = parser.parse_args()
    return ColbertFineTuneConfig(
        model_id=args.model_id,
        model_revision=args.model_revision,
        dataset_id=args.dataset_id,
        dataset_revision=args.dataset_revision,
        dataset_name=args.dataset_name,
        dataset_split=args.dataset_split,
        group_field=args.group_field,
        seed=args.seed,
        output_dir=args.output_dir,
        batch_size=args.batch_size,
        eval_ratio=args.eval_ratio,
        max_steps=args.max_steps,
        num_train_epochs=args.num_train_epochs,
        learning_rate=args.learning_rate,
        temperature=args.temperature,
        fp16=args.fp16,
        bf16=not args.no_bf16,
        torch_compile=args.torch_compile,
    )


def main() -> None:
    run_training(parse_args())


if __name__ == "__main__":
    main()
