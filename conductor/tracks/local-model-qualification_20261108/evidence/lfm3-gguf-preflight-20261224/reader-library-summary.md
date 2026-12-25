# Observed text GGUF reader and software library evidence — summary

24 December 2026. Read-only preflight completed, native admission none.

- [Exact observation run 51467162600](https://github.com/edithatogo/models_lang/actions/runs/51467162600), job 159046902104, [one-off PR #47](https://github.com/edithatogo/models_lang/pull/47), [observed receipt](https://github.com/edithatogo/models_lang/pull/47#issuecomment-8013607011). Candidate `211ae3e8bb1020abda22236b452ffa3cc2d23223`, base `79dab9f39b391d5264f71ff1691892a334d96f92`, actual checkout `20d07272c6b0f7f3712ba35e26e4ebeaad44d63a`; all three candidate workflows passed.
- Exact upstream llama.cpp reader source revision `08c00f2becc85024ef5cb4d705e402bf9a65b0a0`; gguf-py tree `52aa7d622f95d6779209d0ca20d766b99898e6d6`, thirteen checked source/licence/metadata blobs. Python 3.12.3, NumPy 2.5.5 and PyYAML 6.0.5 reused from received CPU lock blob `0bac073f8af24d724fc3ac3418c95436bef4b859`. The exact wheel and source inventories remain in the run. Scope is the exercised source-only reader subset, not all package features.

| File | Architecture | Tensors | Raw tokenizer fields |
| --- | --- | ---: | ---: |
| LFM3-1.7B-QAD-Q4_0.gguf | lfm3 | 287 | 11 |
| LFM3-1.7B-DFlash2-Q4_0.gguf | dflash | 81 | 12 |
| LFM3-1.7B-DSpark-Q4_0.gguf | dflash | 62 | 12 |

All three exact text file byte identities and licence bytes were independently rechecked. Both drafters match all eleven target tokenizer fields byte-for-byte; each adds one identical mask-token field. All three chat template bytes and licences match. This is an observed metadata result, not a native tokenizer, template-rendering or decoder compatibility result. Preserve the extra mask-field difference for review rather than requiring full manifest equality.

Software-only verified server version invocation: fourteen observed loader initialization paths, twenty-eight unique packaged library files hashed. The full observed inventory and loader-trace digest are in the linked run. These are not model-load library observations.

## Privacy scan disposition and evidence boundary

The previous [full archive candidate #48](https://github.com/edithatogo/models_lang/pull/48), head `04cbc7b54fa040915b73a12a01d933a3662caf95`, failed [privacy run 51467874103](https://github.com/edithatogo/models_lang/actions/runs/51467874103), job 159049284134, with three generic-api-key findings at lines 183, 265 and 347 of the proposed JSON. The three fields were tokenizer manifest SHA-256 values copied from the successful public observation, not credential material. The failure is retained; no scanner setting, suppression, history rewrite or exception is requested. This summary does not copy the flagged values or the raw metadata/library manifests into a new permanent archive. Reviewers must consult the original source/run/receipt for exact values. This record does not establish independent provenance acceptance or change execution gates.

All temporary weights were deleted. Zero native model loads or inference attempts. No additional expenditure. Do not merge the temporary acquisition trigger from #47. The next scientific/native prerequisite is a separately reviewed and received load-only qualification condition, actual loaded-library and CPU observations, native template/tokenizer checks and explicit execution admission. No native run is enabled by this record.
