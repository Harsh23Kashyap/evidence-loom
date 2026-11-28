# Acquisition boundary

The private source intake is complete. This document precedes feature scoring, fitting and test evaluation. Both papers' extracted text was read through EOF; the central paper's seven figures and three tables were visually inspected on pages 1,3,5,6,7,8,10,13,16,18. The supporting paper's text includes all17 pages, references and appendices; its annotation screenshot on page 15 was visually inspected. This is not a claim to have read every file of either GitHub repository.

## Pinned inputs

- ChainForge paper: arXiv 2309.09128v3,18 pages,3,674,242B; SHA256 `8b5108d287d3a09c906dfb9b1dfa16d72e960c7195e65a9927486ef3dc355c1a`. DOI 10.1145/3613904.3642016.
- ChainForge artifact: author/lab-linked `ianarawjo/ChainForge`, commit `22af5549a3c154505ab92880fb7be9753c67ed4f`, dated 29October2026. Downloaded codeload archive18,918,528B; SHA256 `9dbfa07b03d684d66385eb185970f63784e202a17b4f23b469f99d367dc4dad9`.559 blobs,65,781,616 uncompressed bytes. Safe extraction rejected links/special files and capped100MB. No backend, app install, provider call or saved evaluator was run. Root MIT is read; copyright2023Ian Arawjo. Current RAG features include later contributors; this is not the exact2024 release.
- RAGTruth paper: official ACL 2024PDF,17 pages,1,020,530B; SHA256 `17afb377ca5ea8cf672efa9a95fca5889713e94c6fd0355f89f8e01651ddfd4d`. DOI 10.18653/v1/2024.acl-long.585.
- RAGTruth artifact: `ParticleMedia/RAGTruth`, commit `c103204b9ce28d6bbad859304bf30de72b8ed8fe`. Both ordinary raw-file acquisition and a 7,387,799 B codeload archive yielded identical selected file hashes. Archive SHA256 `fb72a6f0a47c4ca3d39251003c2f75617f2698b5f16bc0ada2799e9cdfdedadd`. Response JSONL21,458,735B and source JSONL15,117,971B. Exact file hashes are in the protocol and private manifests. Root MIT copyright2023Particle Media is read in full. Underlying source text comes from MS MARCO, news publishers and Yelp; root MIT is not assumed to relicense all third-party text. Only QA is in the experiment; no raw source/model output text will be public.

## Input-only checks already performed

The release has2,965unique source IDs and17,790unique response IDs. QA has989 groups×6responses,839 official train and150 official test groups. All six generator names occur in every group and all QA inputs have question/passages fields. Every context has exactly three explicit passage markers. All QA label intervals have valid half-open Unicode code-point bounds, match their released text exactly, and optional flags are booleans. This integrity check does not calculate detector scores, label prevalence, fit a model or choose a policy.

An input-only graph connects identical normalized questions or full-context token 5-shingle Jaccard≥0.8. Its989 components are singletons; there are no train/test mixed components or exact normalized context duplicates. This threshold does not establish absence of semantic/partial overlap. The complete private graph and schema audit will be bound by the scientific freeze.

## Execution and publication scope

Execute only the current artifact's pure response-grid module with injected accessors, outside React/Flask. Its only imports are TypeScript types. Full application's engine is Node 20; the isolated parity runner will record its actual runtime (currently Node 24.4.0) and will not claim a full supported-app deployment. Do not import the global cache backend: its native import path clears live state and touches browser storage/media. Do not decode numeric evaluation scores through the string table. Do not invent absent RAGTruth latency, cost or token usage.

Private: raw corpora, source article/passage/answer text, example bundles, source archives, paper PDFs/text/images, complete app checkout, acquisition internals, QA captures, contact/application material and any generated environments. Public candidate scope: own code, exact attributed MIT grid module if needed, source URLs/revisions/licenses, numeric per-example features/scores/offsets/counts, aggregate reports, frozen cohort/bootstrap IDs, authored fixture/demo text and the static application. Numeric output is not a blanket permission to bundle raw labels or article excerpts. Parent must review an explicit per-file path/bytes/hash allowlist before the initial public push.

No paid API/model calls, new benchmark generation, human study, email/form submission or upstream PR is authorized by the source intake. The user's authorization covers our own research/project publication after the explicit review gate. No contact has been made.
