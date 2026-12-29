# Intel LoRA Script Notes

Date: 2026-05-31

## Added

- `training/fine-tuning/intel_lora_train.py`
- `training/tests/test_intel_lora_config.py`

## Configuration

The script defaults to:

- Model: `LiquidAI/lfm2.5-1.2b-instruct`
- Output: `training/fine-tuning/lfm2.5-1.2b-intel-lora`
- Mixed precision: BF16
- LoRA rank: `16`
- LoRA alpha: `32`
- LoRA dropout: `0.05`
- Target modules: `q_proj`, `k_proj`, `v_proj`, `o_proj`
- Native PyTorch BF16 path by default; IPEX optimization only when available

Because IPEX is unavailable in the current Windows environment and has moved into legacy optional status, the script supports native PyTorch fallback mode by default and has `--require-ipex` only for compatible Linux environments where IPEX must be mandatory.

## Verification

```powershell
python -m pytest training\tests\test_intel_lora_config.py
```

Current result:

```text
10 passed
```

Pytest reported a cache write warning under `.pytest_cache`, but the tests passed.

## Remaining Runtime Dependencies

Full training execution still requires:

- `peft`
- `datasets`
- `accelerate`

The script imports these lazily only when `run_training` is executed.

## Reproducibility controls — 29 December 2026

`--model-revision` is passed to both the tokenizer and model loader;
`--dataset-revision` is passed to the streaming dataset loader. For a qualification
run, supply the exact immutable repository commits and retain the corresponding
asset and environment receipts. The arguments remain optional for compatibility;
an omitted or mutable revision is an exploratory run, not reproducible qualification
evidence.

`--seed` defaults to `42` and is applied before model/LoRA construction and to the
Trainer's model and data seeds. This controls the requested random state; it does
not establish deterministic kernels or numerical equivalence between devices.

## Optional bounded evaluation and collation — 29 December 2026

Supply `--eval-split validation` to evaluate after training against that separate
split of the same dataset and revision. `--eval-max-samples` defaults to `128`
and must be a positive integer. The streaming loader takes at most that many
examples before tokenization; this is a prefix of the declared split, not a
random or independently adjudicated sample. Empty split names and the same
training/evaluation split name are rejected before loading training dependencies.
Distinct names alone do not prove that cases, sources or families are disjoint.
The study owner must prepare and audit those boundaries.

The Trainer saves the actual final evaluation metrics to `eval_results.json`
only when evaluation was requested. This loss-only evaluation avoids retaining
full vocabulary logits and uses the configured training batch size for evaluation.
Without `--eval-split`, the script retains its training-only behavior and writes
no new evaluation metrics. An existing output directory may contain earlier
results; use a fresh output directory for each experiment.

Both training and evaluation use the Transformers
[`DataCollatorForSeq2Seq`](https://huggingface.co/docs/transformers/en/main_classes/data_collator#transformers.DataCollatorForSeq2Seq)
for dynamic batch padding, with `model=None` and `label_pad_token_id=-100`.
This preserves the supplied causal labels, including real EOS tokens, and masks
only added label padding; it does not create decoder inputs. The source still
trains on full-sequence labels and does not claim assistant-only loss masking.

These changes supply preparation and evaluation plumbing. Independent final
holdout qualification, assistant-only loss where appropriate, task-quality
comparisons and real-model export fidelity remain open. Offline tests mock the
training dependencies; no model training or inference was performed.
