# Evidence Loom: recorded findings

The proposed variation extension did not meet its fixed target. On 150 official held-out RAGTruth QA source groups (900 saved answers,7,048 sentence units), adding cross-answer variation to evidence-only features increased captured annotation-character recall by 0.8202 percentage points. The paired95%source-cluster bootstrap interval was [-2.7832, +4.8773] percentage points. Success required at least 5 points and an interval above zero at a 20% unit budget.

## What was run

The QA subset contains 989 source groups, each with outputs from six historical generators. All outputs of a source stay together. The 839 official training groups were split by the fixed input hash into 587 fit and 252 development groups; the 150 official test groups remained held out. All 12 declared logistic fits converged, with lambda 0.001 selected for the feature families. Development selected evidence-only as the strongest fixed control.

The extension adds three variation features to six lexical evidence features and a generator indicator. Nine queues, including strong evidence, length, position, hash and answer-level controls, were evaluated at the same source-specific unit budgets. All refusals, error-shaped outputs and other quality categories remain represented according to the fixed inclusion rules. A sentence budget is not an equal character or reviewer-time budget.

At the primary 20% budget, the extension captured 65.0% of released annotation characters; the strongest control captured 64.2%. They selected the same total 1,473 units, while reviewing 22.7% and 23.5% of all answer characters respectively. These are corpus measurements, not measured user productivity. The full five-budget curves, generator slices and exact numerator/denominator counts are saved in results/test-summary.json.

## Native mechanism checked

The exact MIT-licensed current ChainForge response-grid module was executed through an isolated runner. Independent scalar grouping and score association matched 64 released saved-cache response objects and all 5,934 mapped RAGTruth QA outputs. The RAGTruth association values used by that parity check are deterministic sentinels, not predictions or accuracy measurements.

The current 2026 artifact postdates the 2024 ChainForge paper. This is a companion application and a new bounded saved-output study, not a repetition of the paper's human study or a full upstream deployment.

## Independent validation

The independent checker imports no producer, optimizer or provider code. It rederives source/text offsets, labels, features, model scaling, objective stationarity, predictions, selection, ordering, budgets, counts and all 6,000 bootstrap draw positions. It checked 54,037 units across 989 source groups, including 7,048 test units. The pre-test development lock was committed and independently verified before test scoring. All test checks passed, with no undefined bootstrap draws.

## Application and limits

The live evidence workbench suggests passages by shared wording and compares answer variations. Its text is explicitly authored or locally imported. Candidate links do not prove support: a repeated hallucination may have high agreement, and a faithful paraphrase may have low literal overlap. RAGTruth supplies hallucination spans, not gold supporting-passage links.

The public recorded replay contains IDs, offsets and derived numeric results. Raw passages, questions, answer text and annotation comments are excluded. The study does not establish gains for new generators, new domains, reviewer speed, calibrated correctness or human usability. A positive secondary slice cannot replace the missed primary target.
