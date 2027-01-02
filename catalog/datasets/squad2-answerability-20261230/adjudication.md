# Preserved public references; independent adjudication remains unresolved

This is a proposed answerability classification intake from SQuAD 2.0 by
Pranav Rajpurkar, Robin Jia and Percy Liang. The [publisher](https://rajpurkar.github.io/SQuAD-explorer/)
and [paper](https://aclanthology.org/P18-2124/) describe crowdsourced questions
and deliberately unanswerable questions. Those are external human reference
labels, not target-model output. This preparation does not authenticate
individual annotators, independent adjudicators or blinding for these cases.
The contract therefore retains `origin: authored` and an empty adjudication
record list; that conservative contract state describes this preparation's
uncompleted independent review, not a claim that an agent authored SQuAD.

For a supplied original question and paragraph, `is_impossible: false` maps
to `answerability: answerable`; `true` maps to `unanswerable`. A non-boolean
label, an answerable case with no original answers, an unanswerable case with
answers, or an invalid original answer/plausible-answer span rejects the
preparation. No missing label, offset or reference is inferred or repaired.

Every original payload remains byte-identical. Selected cases retain the
entire original QA object, all alternative answers, plausible answers and
character offsets, original question ID, article title/index, paragraph
index and context digest. Context whitespace is preserved because changing
it can invalidate original offsets. All questions' original locations and
article components remain in the separate full-source lineage inventory.

Grouping and selection use titles, normalized exact paragraph text and
question IDs only. Connected groups spanning original train and dev are
quarantined from selection. Train-only groups map deterministically to
development or calibration; dev-only groups map to prospective holdout.
The small selected holdout is not an independently qualified final test or
a claim that the original public development file has never been exposed.

Before an independent task assessment, review the exact original labels,
article aliases and near duplicates, benchmark/pretraining exposure, task
transfer, rights/attribution, independent adjudication, appropriate sample
size and the final prespecified scoring/abstention and uncertainty protocol.
No thresholds, predictions, scores, calibration, model execution, task
qualification or deployment permission are produced here.

The data and this derived selection/lineage carry the publisher's CC BY-SA
4.0 terms; retain attribution, this change description and the exact licence
copy. The publisher repository's MIT licence concerns copied code/page
source and does not replace the dataset's share-alike terms. This document
is an authored review procedure, not evidence of completed adjudication.
