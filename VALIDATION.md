# Validation record

The original scientific input commit is 2478a500f48fb9eb2ddea3e49d3df280e529057d. results/scientific-freeze.json has SHA-256 8a54fcbcd4f926e2ebc8b5664ea0a72f35de2cebd5abf5b44ecd874cd1c0d1c9 and binds 24 scientific files plus 12 private input files. Its private input bytes remain local; the historical provenance ledgers permit exact source acquisition without distributing source text.

The prospective clarifications in AMENDMENTS.md were written before scoring and remain unchanged inside that freeze. Its statement that no freeze had happened describes that historical point, not the project's current state.

## Independent checks

- Authored Python tests cover fitting, leakage boundaries, Unicode/annotation offsets, exact budgets, ties, failures and independent corruption checks. JavaScript tests cover native grid association and the separately authored local workbench.
- results/native-parity.json records 64 native cache-object checks and 5,934 RAGTruth association checks against the exact unchanged upstream module.
- results/development-validation.json checks the raw fit/development source groups and all 12 fitted models, numerical stationarity, predictions, selection and queue values.
- Development-lock commit 7cd7572aa3ce16563b188dcd035cc95287375f70 predates test scoring. The lock SHA-256 is 426d27e0337db15cb0c8a0093da6d6f9f6e0265646997044401c9f373527278d. Root independently checked its eight bound artifacts and the absence of test outputs before authorizing the held-out run.
- results/test-validation.json passed independent raw reconstruction, all frozen queues/counts/curves, 6,000 bootstrap positions and secondary slices. The primary status is missed; validation success does not mean the extension succeeded.

## Recheck saved results

Use Python 3.14 with requirements.txt and Node 24.4.0. The public repository contains derived numeric artifacts and the licensed native module. Reading saved numeric artifacts does not require a provider or model call.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
node --test tests/test_adapter.mjs tests/test_workbench.mjs
.venv/bin/python scripts/check_results.py --phase test --out analysis/recheck-numeric.json
.venv/bin/python website/build.py
.venv/bin/python website/check.py
python3 -m http.server 8872 --bind 127.0.0.1 --directory website/dist
```

For raw-source validation, scripts/acquire.py fetches immutable inputs and checks their original hashes. This restores sources to ignored local paths, including historical audit metadata. It does not repeat the original manual paper reading. Then use the independent checker with --require-raw. Output paths must be new because validation reports are written exclusively; preserve previous evidence. Full scientific reruns need a separate checkout and new output paths; do not overwrite the original frozen study or development lock.

## Interface evidence is separate

The static bundle checker reconstructs 6,750 case/budget/policy views and compares their totals to the frozen study. It also checks syntax, resource links, duplicate IDs and private-path/token patterns. Native interaction, whole-document axe, responsive screenshots and hosted performance have their own dated QA record in QUALITY.md. None of these is a spoken screen-reader or physical-device certification.
