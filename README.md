# Evidence Loom

[Interactive review](https://harsh23kashyap.github.io/evidence-loom/upgraded/)

A local evidence-linking workbench and a held-out study of review queues for saved model answers, inspired by ChainForge.

The extension missed its fixed target. Across 150 held-out RAGTruth QA contexts, cross-answer variation added 0.82 percentage points of annotation-character recall over the development-selected evidence-only control. The 95% paired interval was [-2.78, +4.88] points; the target required at least 5 points and an interval above zero. See [findings](FINDINGS.md), [protocol](PROTOCOL.md) and [independent validation](VALIDATION.md).

The application has two distinct parts:

- A live workbench links explicitly authored or locally imported sentences to candidate source passages. It highlights shared wording, including examples where agreement or overlap is misleading. Imported text stays in the tab; there are no provider calls or uploads.
- A recorded replay exposes the actual saved numeric study: five budgets, policy comparisons, the primary interval, generator slices, 150 contexts and downloadable numeric cases. Raw dataset text is excluded.

[Study site](https://harsh23kashyap.github.io/evidence-loom/) · [Repository](https://github.com/Harsh23Kashyap/evidence-loom). The published app has verified CI and hosted assets. The dated mobile/desktop performance measurement and manual QA gaps are in QUALITY.md.

## Run locally


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python website/build.py
.venv/bin/python website/check.py
python3 -m http.server 8872 --bind 127.0.0.1 --directory website/dist
```

Open http://127.0.0.1:8872. The build requires the saved independent validation and checks all declared numeric-view totals. It never substitutes sample results when data is unavailable. See [validation](VALIDATION.md) for authored tests, numeric rechecking and private raw-source acquisition.

## Sources and scope

The central paper is Arawjo et al., *ChainForge: A Visual Toolkit for Prompt Engineering and LLM Hypothesis Testing*, CHI 2024, [DOI 10.1145/3613904.3642016](https://doi.org/10.1145/3613904.3642016). The supporting benchmark is Niu et al., *RAGTruth*, ACL 2024, [paper](https://aclanthology.org/2024.acl-long.585/).

The pure current response-grid module at ChainForge commit 22af5549a3c154505ab92880fb7be9753c67ed4f is copied unchanged with its MIT notice and checked through an isolated runner. This 2026 artifact is distinguished from the 2024 paper and human study. RAGTruth is pinned to c103204b9ce28d6bbad859304bf30de72b8ed8fe. Source groups and development selection precede test scoring. This project does not deploy the full ChainForge stack or claim improved human review.

Own implementation and authored examples are MIT-licensed. Third-party code and fonts retain their original notices; see [source coverage](SOURCE_COVERAGE.md) and [third-party material](THIRD_PARTY.md). Raw papers, dataset text, private QA, application material and correspondence are excluded from publication.

Independent work; no affiliation or endorsement implied.
