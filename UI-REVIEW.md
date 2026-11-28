# UI review

Audited 28 November 2026 against UI-SPEC.md. Native screenshots cover the opening, workbench, research summary, light/dark themes and enlarged phone content; private evidence is excluded from publication. A requested later tablet override did not take effect and is not counted as tablet proof.

| Pillar | Score | Finding |
|---|---|---|
| Copywriting | 3/4 | The selected sentence and failed target lead; methodological detail is disclosed on demand. Long model IDs still require careful reading. |
| Visuals | 3/4 | The source-strip/thread/selected-sentence structure carries the evidence-linking task. SVGs and charts explain specific choices; the text-only numeric replay is intentionally less immediate than the live example. |
| Color | 3/4 | One green selection accent, neutral surfaces and a separately authored dark palette. Automated scans found no contrast violations, but incomplete nodes remain for manual review. |
| Typography | 3/4 | Barlow Semi Condensed establishes headings; Atkinson Hyperlegible Next carries reading and tabular data. The large primary result exceeds the general heading ramp to distinguish the measured finding. |
| Spacing | 3/4 | Shared gutters and source lanes follow the declared scale. Enlarged text wraps controls and uses internal table scrolling; a fresh actual tablet screenshot remains a coverage gap. |
| Experience | 3/4 | Import errors, confirmation, empty search, loaders and Retry paths work. Keyboard selection preserves focus. Spoken reader and physical-device testing remain incomplete. |

Overall: 18/24. These scores describe the inspected scope, not a certification.

## Repairs made during review

- In website/recorded.mjs, the original equally spaced positions misrepresented unequal numeric budget intervals. The curve now uses a proportional 0–50% axis, with 0/25/50 labels and all five values in a table. preserveAspectRatio=none keeps the plot and external tick labels aligned at narrow widths.
- website/app.mjs and website/editor.html now treat saved preferences as optional. Denied localStorage, corrupt JSON and nonfinite stored scales cannot prevent initialization.
- website/template.html uses labelled groups for the source strip, evidence margin and selected numeric unit. Nested complementary landmarks were removed.
- Context and unit rerenders preserve the focused selection. An actual Enter key retained the selected unit button and its pressed state.
- Source/Save/Download/Cancel wrap at enlarged phone text; the source editor captures the owned stylesheet rather than unrelated styles.

## Unslop critique

Concept: evidence threads connect a selected answer sentence to candidate source passages, while the recorded study exposes the consequences of queue choices.

The opening has one source-to-answer figure. The workbench places passages above the selected sentence and answer variants alongside evidence, rather than a repeated feature-card grid. The actual negative finding is the research section's focal point. The page uses authored SVGs, native inputs, explicit units, semantic controls and finite action-triggered motion.

All visible rubric tells were rated 8 or above for the inspected light/dark and phone states. The weaker areas are dense numeric model IDs (T9), long expanded methodological copy (T12) and the less immediate text-only benchmark detail (T15). T17 was inspected in CSS and through motion/replay controls; the OS reduced-motion preference was not toggled. No screen score implies untested tablet or screen-reader coverage. The rubric is the local UI skill's integrated Unslop adaptation, with its upstream credit retained in the skill.

## Remaining checks and evidence boundaries

Whole-document axe used WCAG 2 A/AA, WCAG 2.1 A/AA and best-practice tags, without excluding page utilities. Its incomplete contrast nodes are retained. Actual local file exports were read back and compared, rather than inferred from a click or success message. The result/context503fixtures are authored failures, separate from scientific data.

A private harness initially selected text-size controls by an attribute they did not have. Its mislabeled early scans are preserved and superseded by reports recording actual 32px/40px body size and 200%/250% labels at 390px. A failed native subframe source-editor click is also retained as a harness/input limitation. Real-page source controls were exercised separately.

Files reviewed: website/template.html, styles.css, app.mjs, recorded.mjs, workbench.mjs, editor.html, build.py and check.py; corresponding authored tests and private QA reports. No screenshot binaries are committed.
