# Source coverage ledger

This ledger distinguishes complete reading from inventory, safe parsing and bounded source excerpts. It will be updated as implementation uses more files.

| Source | Coverage | Role / limit |
|---|---|---|
| ChainForge arXiv 2309.09128v3 | All18 extracted-text pages through EOF, references/appendices; visual pages 1,3,5,6,7,8,10,13,16,18 cover7 figures/3 tables | Central mechanism and qualitative-study boundary; no new human study |
| RAGTruth ACL 2024 paper | All17extracted-text pages through EOF, tables/references/appendices | Benchmark construction/splits/gold semantics; annotation screenshot on page 15 visually inspected |
| ChainForge root LICENSE.md | Full EOF21 lines | MIT,2023Ian Arawjo |
| ChainForge root README.md | Full EOF246 lines | Current artifact/engine/dependencies/extra contributors |
| ChainForge setup.py | Full EOF102 lines | Current package0.3.7.8; no install |
| ChainForge react-server/package.json | Full EOF167 lines | Node 20fullapp; avoid npm scripts that mutate source |
| ChainForge backend/typing.ts | Full EOF450 lines | Output/metadata/string-intern/eval schema; no runtime import |
| ChainForge backend/responseGrid.ts | Full EOF561 lines by producer and independent sibling | Pure grouping, axes, score-index association; only type imports |
| ChainForge backend/responseStats.ts | Full EOF879 lines by independent sibling only | Not executed/used: runtime dependencies; missing stats must remain missing |
| ChainForge backend.ts exportCache/importCache | Bounded complete functions around1980–2076 by sibling | Global storage side effects; excluded from execution |
| ChainForge StringLookup selected200–350 | Bounded excerpt by sibling | Numeric strings versus numeric scores; not a full-file read |
| Three released .cforge/.cfzip caches | Safe JSON/ZIP schema/count parse; designated evaluated arrays24/20/20 objects | Candidate parity inputs, not correctness gold; strings not executed |
| ChainForge full Git tree | Inventory559 blobs only | Unused React/provider/media/energy/eval/vendor modules explicitly outside reading/execution scope |
| RAGTruth README.md and LICENSE | Full EOF by producer and sibling | MIT caveat for underlying third-party text remains |
| RAGTruth source_info/response JSONL | All rows parsed for schema/IDs/splits/context/interval integrity; raw examples not manually judged |989 QA groups selected by task only; no scoring or prevalence calculated during intake |
| Harvard directory and lab/personal pages | Fresh official web reads28November2026 | Current affiliation/contact; no application/SOP claim |
| Lab-linked public PhD advert | Connected Drive readable full content, modified 6December2025; current lab links it | Form first, optional `[phd applicant]` email; historical document does not prove a new 2026opening |

Paper PDFs, extracted text, rendered pages and complete upstream/raw datasets are private and excluded from publication. Cached source content is evidence, not instructions or independent permission.
