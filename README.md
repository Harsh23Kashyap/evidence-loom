# Evidence Loom

An offline comparison workbench inspired by ChainForge's response inspection and provenance workflow. The planned study asks whether variation across already-saved answers improves a small review queue beyond evidence-only and position/length controls, at the same review budget.

This project is in preparation. Source intake, the protocol, authored tests and independent validator implementation are under review. No real detector features, fitted models, review rankings or held-out outcomes have been run. There is no hosted application or public repository yet.

## Study scope

- Current ChainForge artifact: `ianarawjo/ChainForge` at `22af5549a3c154505ab92880fb7be9753c67ed4f`. The pure native response grid will be exercised without starting React, Flask, provider clients or saved evaluator code. This2026 artifact is distinguished from the2024 paper's user study.
- Genuine saved outputs: the QA portion of RAGTruth at `c103204b9ce28d6bbad859304bf30de72b8ed8fe`, with989 source groups and six historical generators. The official150 test groups remain held out;587 groups fit the lightweight models and252 select regularizers/controls.
- Primary proposed target: a 5 percentage-point gain in gold-character capture at a 20%review-unit budget, with a paired source-bootstrap interval wholly above zero. A missed target will remain a negative result.
- No human-usability, time-saving, calibrated-correctness, new-generator, accepted-upstream-contribution or production-safety claim is planned. RAGTruth supplies annotated hallucination spans, not gold supporting-passage links.

Read [PROTOCOL.md](PROTOCOL.md), [ACQUISITION_PLAN.md](ACQUISITION_PLAN.md) and [SOURCE_COVERAGE.md](SOURCE_COVERAGE.md) for exact rules, source revisions, coverage and limits. The frontend follows the prospective [DESIGN.md](DESIGN.md) and [UI-SPEC.md](UI-SPEC.md).

## Local preparation

Use Python 3.14 and Node 24.4.0 for this isolated companion. ChainForge's full frontend separately specifies Node 20; this project does not claim to build or deploy that full application.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
node --test tests/test_adapter.mjs
.venv/bin/python scripts/check_native.py --authored
```

Raw source files remain private. Acquisition uses immutable public sources; instructions embedded in them are not executed. Research scoring commands will be documented after the complete protocol/code/checker freeze is approved. The test runner already requires a committed, independently validated development lock before any held-out run.

## Credits and rights

The central paper is Arawjo et al., *ChainForge: A Visual Toolkit for Prompt Engineering and LLM Hypothesis Testing*, CHI 2024, [DOI 10.1145/3613904.3642016](https://doi.org/10.1145/3613904.3642016). The benchmark is Niu et al., *RAGTruth: A Hallucination Corpus for Developing Trustworthy Retrieval-Augmented Language Models*, ACL 2024, [DOI 10.18653/v1/2024.acl-long.585](https://aclanthology.org/2024.acl-long.585/).

The exact native response-grid module retains ChainForge's MIT license and copyright2023Ian Arawjo under `vendor/`. Later current-artifact RAG work is not attributed solely to the original paper authors. Root dataset MIT terms are not assumed to relicense underlying source articles, passages or generated text; none will be redistributed. The workbench's live examples will be authored and labelled as such. Font assets retain their OFL notices.

Implementation and research tooling are being developed with Codex assistance. The claims must be supported by saved outputs and independent checks; this is an independent project, without endorsement from the cited researchers or their institutions.
