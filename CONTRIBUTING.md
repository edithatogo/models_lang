# Contributing to models_lang

Contributions improve local-model qualification, fine-tuning, and optimization experiments while preserving explicit distinctions between candidate discovery, pipeline tests, and benchmark qualification.

## Before you start

Read the [README](README.md) and the [qualification track](conductor/tracks/local-model-qualification_20261108/index.md). Respect the versioned qualification result contract and the existing separation between Intel/OpenVINO training, retrieval sidecars, and other runtime environments.

Search existing issues and pull requests to avoid duplicating work. Describe substantial proposals before implementation, and use repository issue or pull request templates when available. Small corrections can go directly into a focused pull request.

For bug reports, include the affected version or commit, environment, minimal reproduction, expected and actual behavior, and sanitized diagnostics. For feature requests, explain the use case and intended outcome.

## Development and validation

Create an isolated, lightweight development environment once:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
```

Then run the complete active offline check with one command:

```sh
.venv/bin/python tools/check.py
```

On Windows, use `.venv\Scripts\python.exe` instead. The check runs source merge-marker
guards, qualification registry and generated status validation, the pinned
[consumer evaluation intake](docs/consumer-evaluation-intake.md), every test in
`tests/` and `training/tests/`, and strict package typing. The version-pinned
development requirements include transitive dependencies for the tested
CPython 3.12 environment used in CI.
The tests use synthetic inputs, mocks and inert local process/HTTP fixtures;
they do not load model weights or call external inference services. Dependencies
are installed during setup, not by the check itself. Existing focused workflow
checks and independently admitted native workflows remain separate.

For a change based on an existing commit, add `--base-ref <full-40-character-SHA>`
to reject modifications/deletions of archived evidence. CI supplies the PR base
automatically. `--source-only` runs just these source guards. Add a new evidence
directory and an explicit superseding receipt when correcting an experiment;
never rewrite the historical input, result or dependency files. The base comparison
also preserves existing registry records and invalidations and rejects a snapshot
date moving backwards; append new records or invalidations for new evidence.
Renovate updates
active dependency files but leaves `conductor/tracks/**/evidence/**` unchanged;
this does not exempt those files from security or privacy scanning.

The README also lists focused verification and experiment commands. Keep their
runtime environments separate from this lightweight test environment.

Use the documented environment for the affected lane and run the corresponding tests, recording exact versions and results. Keep synthetic smoke-training evidence separate from held-out performance measurements and live runtime acceptance.

A catalogue entry is discovery metadata, not certification. Record model and dataset revisions, licenses, hardware, resource limits, evaluation conditions, and known dependency conflicts. Preserve isolated environments where the README describes incompatible stacks. Do not change model defaults or claim qualification based on an unrelated model's result. Keep weights and caches outside ordinary source changes.

Update affected documentation and examples alongside behavior changes. Add a focused regression case for a bug fix where executable tests are appropriate. Record checks that were not run and the reason.

## Submitting a pull request

Create a focused branch from the current `main` branch and open a pull request back to it. Keep unrelated formatting, refactoring, and dependency changes separate.

Include:

- The problem, proposed change, and resulting behavior.
- Related issues or existing track references.
- Exact validation commands or inspection steps, results, and limitations.
- Compatibility implications and any data or dependency provenance.

Inspect the complete diff before submission. Required automated checks must pass before merge. Follow the existing repository and account policies; this guide does not introduce a second-person approval requirement or relax existing checks.

## Security and sensitive information

Follow the [account security policy](https://github.com/edithatogo/.github/blob/main/SECURITY.md). Report vulnerabilities privately through GitHub's **Report a vulnerability** option if available. Otherwise request a private reporting contact without disclosing the vulnerability publicly. Keep credentials, personal data, and unredacted logs out of commits, issues, and examples.

## Licensing and conduct

Original repository code uses [Apache License 2.0](LICENSE). Preserve existing attribution and applicable third-party source, model and dataset terms; see [licence scope](docs/licensing.md). Submit only material you are entitled to contribute, and document unclear permissions before adding third-party content. Follow the [account code of conduct](https://github.com/edithatogo/.github/blob/main/CODE_OF_CONDUCT.md). This guide adds no CLA or mandatory sign-off.

## Reference guidance

- [GitHub contributor guidelines](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors)
- [OpenSSF Best Practices criteria](https://www.bestpractices.dev/en/criteria)
