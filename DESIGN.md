# Evidence Loom design

Written before frontend implementation and before research outcomes. The user asked us to choose a direction, keep the application expressive, and proceed without repeated questions. A later result must determine the research headline; this document supplies no invented result.

## Core loop

A reviewer compares a sentence with its source passages and other saved model answers, then decides what to inspect next. The visual mechanism is a small loom: source passages are fixed threads, answers run across them, and selecting a review unit makes their relationship visible. Threads are candidate lexical links, never entailment certificates.

Three directions considered before implementation:

| Direction | Structure / type / palette | Signature | Fit and risk |
|---|---|---|---|
| Evidence Loom | Horizontal source-to-answer tracks, a broad working canvas, condensed headings, neutral paper and moss ink | Three source threads meet one selected sentence, with the other five model outputs kept in view | Best fit for many-to-many provenance and variation; crowded links need a selected-unit focus |
| Proof desk | Two long text columns, margin marks, book typography, cool white and proof red | A sentence's evidence appears as a linked margin note | Excellent close reading; too similar to a conventional annotation document and to the existing claim desk |
| Index cabinet | Vertical queue with numbered drawer tabs, compact sans, slate and ochre | A review unit pulls its source card forward | Strong queue navigation; provenance becomes a secondary detail and the layout risks ordinary dashboard chrome |

Choose Evidence Loom. Borrow only the proof desk's restrained margin note for the selected passage; do not combine all three visual systems. Private native-browser direction captures will be used to challenge this choice before final polishing. The comparison above is prospective reasoning, not a claim that screenshots have already passed.

## Surface and hierarchy

One scrolling static application with two distinct modes of evidence on the same page. The opening leads into an authored, editable workbench; its label stays visible. A separate recorded-study section shows the real held-out numeric results after validation. Neither silently substitutes for the other.

The workbench has a horizontal source strip and a sentence queue on desktop. Selecting a sentence reveals the candidate passage, lexical overlap, source/response identity and cross-model variation. Three authored examples exercise a changed number, a faithful paraphrase, and a shared unsupported claim. An optional local text-trace import feeds the same workflow, with a versioned export and safe reset. No content or import leaves the browser, and arbitrary saved evaluator code is never executed.

The study section leads with the measured primary delta and uncertainty, including a missed target if observed. A budget/capture curve, paired interval, generator lanes and a paginated context matrix make the evaluation inspectable. A source selection opens a numeric review-unit replay: actual IDs, offsets, priority scores, selected policy and gold-character counts, with labels revealed deliberately. Raw benchmark passage and answer text remain private. Methods and limits live in short disclosures and linked repository files.

This is a comparison tool, not a marketing funnel. Avoid a generic three-card feature row, oversized slogan, fabricated testimonial, percentage without a denominator, or a single dropdown controlling every view.

## Motion

One finite opening thread trace can explain the source-to-sentence relation. Pointer-triggered sentence selection may crossfade its candidate links in 150ms; keyboard selection is immediate. Budget/chart changes happen in response to controls, with an interruptible 180ms transform/opacity bridge. A deliberate Replay action runs the authored explanation; no idle pulsing, auto-playing charts, floating decoration or endless text animation. Native reduced-motion preferences and the visible motion switch suppress nonessential movement. Numbers always expose their final value immediately.

## Design research and component sources

Use the current local UI skill's app method, UI-SPEC contract, animation craft and integrated Unslop rubric; standalone unslop is unavailable. UI Skills was requested via npx and its routing/baseline/accessibility/performance guidance will be read and recorded. No paid asset or registry is required.

Fresh primary references: ChainForge's response inspector for provenance and cross-output comparison; Google's Learning Interpretability Tool for linked datapoint/model comparison; Observable Plot's pointer interaction for a persistent selected datum rather than hover-only information. These are interaction references, not copied screens or bundled code. HTML buttons/radios/ranges, native details/dialog and authored SVG supply the actual components. All interactive figures also have readable text and a table or numeric equivalent.

## Verification contract

Write the implementation to UI-SPEC.md. Keep mandatory editing/source/font-scale/drag controls outside main#ui-content, and use the corrected shared utility fragment rather than known broken defaults. Test true desktop1440, tablet768, phone390, and phone at200% and250% application text scale. Native CUA, screenshots and every component interaction are required; do not substitute a headless-render success for a real control check. Run whole-document axe on main, expanded, editor and source surfaces without exclusions, reporting incomplete checks separately. Spoken screen-reader use, real OS motion preferences and real physical-phone behavior remain unclaimed unless actually tested.

Publication requires independent scientific validation, a rendered UI/slop review, source/privacy/license review of an explicit per-file manifest, exact-head CI/Pages delivery, hosted byte equality and dated official mobile/desktop PageSpeed measurements. None of those has happened for this new project yet.
