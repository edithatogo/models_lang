# Corrected three-profile load readiness

[Run 52479507213](https://github.com/edithatogo/models_lang/actions/runs/52479507213) completed at received source `b48681cc317f4ddca27d4e9f962b1ed31d82066d`, manual attempt 1. [Native job 162350421953](https://github.com/edithatogo/models_lang/actions/runs/52479507213/job/162350421953) retains the complete bounded export in its public log.

## Observed result

All three profiles—standard, DFlash2 and DSpark—completed readiness with exit code zero, confirmed process cleanup and temporary-asset removal. Independent review reconstructed all 76 exported JSON files (166,541 bytes) and verified their exact byte counts and SHA-256 identities. It also verified all 54 retained HTTP responses and matching rendered-prompt and token-ID witnesses for all eight frozen cases across all three profiles.

| Profile | Health readiness (seconds) | Sampled maximum process-tree RSS (bytes) | Minimum observed available memory (bytes) |
| --- | ---: | ---: | ---: |
| Standard | 1.141108182 | 1,985,503,232 | 14,326,239,232 |
| DFlash2 | 1.014020040 | 2,463,010,816 | 14,355,537,920 |
| DSpark | 1.014802552 | 2,433,568,768 | 14,564,245,504 |

These are sampled observations on one hosted CPU condition, not kernel peak measurements or personal-device observations. Both drafter shutdown logs include nonfatal CPU compute-buffer-size mismatch warnings; they remain in the complete bounded export.

## Archive coverage

This directory imports the seven byte-exact JSON documents consumed by the native readiness gate: the top-level receipt, three results and three launch descriptors. `manifest.json` lists the exact identities of all 76 emitted JSON files and explicitly identifies which seven are present here. `independent-review.json` is a derived review record, not a replacement for the raw observations.

The entire bounded export is also saved as `models-lang-qs04-load-52479507213.zip` in the user's Library: 188,157 bytes, SHA-256 `eca4f9734ee4c7333d68e60e839a451cc9e990708d7388aedf552f4e0c7285b2`. It contains all 76 raw JSON files, the parsed original export records, diagnostics, the manifest and review records. All JSON bytes are preserved; no model weights are included. The public job log provides the same original exported data independently of Library access.

Twelve diagnostic files are complete and independently hash-verified. `runtime-help.log` contains only the exported first 8,192 of 64,511 bytes; the archive labels that body as an excerpt. The producer's complete-file hash cannot be recomputed from the excerpt. A complete bounded export does not mean complete unbounded runtime logs.

## Admission boundary

This run performed zero inference and records admission `none` and `native_qualification: false`. It satisfies the observed three-profile load-readiness prerequisite. It does not establish draft activity, greedy fidelity, sampled-decoding validity, vision support or task utility. The separately reviewed native greedy activation must bind the exact receipt before a first-attempt manual run. The earlier failed run `52465040043` remains unchanged in its original archive.
