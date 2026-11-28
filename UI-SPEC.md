# Evidence Loom UI contract

Prospective: written before frontend code and before outcome scoring, 28 November 2026. Scientific rules are in PROTOCOL.md. Research result copy remains data-driven and unavailable until validation.

| Property | Decision |
|---|---|
| Design system | Own small static ES-module application; no installed component system |
| Primitives | Native buttons, fieldsets/radios, range inputs, details and dialog; authored SVG |
| Icons | One custom inline SVG stroke family, 1.75px, viewBox and accessible button names |
| Typography | Barlow Semi Condensed display and Atkinson Hyperlegible Next UI, only after official OFL verification; system sans fallback |
| Concept | A loom of candidate evidence links connecting three sources to saved answer variations |
| Main structure | Broad comparison canvas, horizontal passage strip, sentence rows, a selected evidence margin; no repeated card grid |

Spacing: 4, 8, 12, 16, 24, 32, 48, 64 px. Desktop side gutter32px, mobile16px; workbench inner gap16px and section separation64px. Exceptions:1px rules and stroke widths. Geometry can use px; every text size responds to --font-scale. Body16/1.5 weight400; labels14/1.4 weight500; headings24/1.2 weight600; display48/1.05 weight600, reducing to36px on phone. Tabular numerals in scores and tables. Long prose max72ch; table/source IDs wrap or live in explicitly named keyboard-scroll regions. No clipped ellipses on the only copy of meaningful text.

| Role | Value | Reserved use |
|---|---|---|
| Dominant60% | #f7f8f4 | Long-reading canvas |
| Secondary30% | #e9eee7 / #ffffff | Passage lanes and selected working surface |
| Primary text | #25342b | Main copy and figure labels |
| Muted text | #506155 | Secondary copy, subject to measured AA contrast |
| Accent10% | #365e43 | Main action, selection mark, proposed-policy series, active evidence thread |
| On-accent | #ffffff | Text on green actions, measured AA |
| Border | #7b8b80 | Interactive input boundary; lighter purely decorative rules may be used |
| Focus | #294e36 |3px outline with3px offset |
| Destructive | #963f35 | Delete/reset only, and semantic error data with text label |
| Neutral comparison | #687771 | Baseline series and unselected source links |

Dark theme is designed separately using #17221b canvas, #233128 surface, #edf3ec text, #b5c7b9 muted and #adc7b2 accent with dark on-accent text. Source/editor utility palettes are scoped explicitly so dark application selectors cannot make their fixed light inputs unreadable. Actual contrast pairs must be computed before calling this contract verified.

Shape: controls8px, workbench12px, editorial rows/rules0px; compact selected markers4px. No pill containers as the default, gradients, glows, fake paper textures or nested panels. One subtle neutral elevation is reserved for the real overlay. All touch controls >=44×44 px with at least8px between adjacent small actions. Mobile changes layout rather than shrinking the desktop canvas.

| Surface | Required states and copy |
|---|---|
| Results loader | Static reserved chart area; “Loading recorded results”; failure “The result file could not be loaded. Retry results.” Never replace an unavailable result with sample numbers |
| Authored workbench | Always says “Authored example”; selected sentence and passage labels; “Candidate link, not a proof of support.” |
| Local import | “Import a text trace”; accepted type/version/size limits; inline parse error and “Choose another file”; no silent persistence/network calls |
| Reset | “Reset example” with confirmation only when local edits/import would be discarded; cancel preserves current state |
| Queue / matrix | Zero/one/many; “No contexts match these filters. Reset filters.” Counter says0contexts, not1/1 |
| Priority / gold | Score labelled “Review priority”, never calibrated correctness; reveal action “Show released annotations” |
| Budget | Radio steps5/10/20/30/50%;20% primary marked in plain text; live count and exact chosen-unit budget |
| Study policies | Evidence-only, strongest recorded control, variation extension and variation-only ablation; selected models/controls reflect actual locked results |
| Export | “Export this trace” / “Download numeric case”; success status and actual filename; no clipboard claim without observed readback |
| Motion | “Pause motion” / “Enable motion”, finite Replay action; reduced-motion preference honored |
| Source/edit utility | All Source/Save/Download/Cancel and Back actions remain reachable at390/200/250%; owned stylesheet#ui-page-styles; no host/extension CSS capture |

Accessibility: semantic headings/landmarks, explicit labels, visible focus, keyboard table scrolling, native radio semantics, polite updates only after actions. Skip link hides by its actual height using translateY, reveals on focus, and points to a focusable workbench heading. Inline SVG charts have title/description or visible labelled equivalents, and all exported SVGs retain accessible names. Text colors are never the only signal. No auto-focus steal on filter changes.

Motion tokens:--duration-feedback:150ms;--duration-bridge:180ms;--duration-explain:550ms;--ease-smooth-out:cubic-bezier(.22,1,.36,1). Transform/opacity only for routine UI; a finite SVG stroke trace is allowed for the explicit explanation. Keyboard-triggered swaps and reduced-motion paths are instant. No scroll reveals, infinite loops or value counters that delay access to data.

Before delivery: screenshot every section/state in native CUA, interact with every control family, test phone text growth and errors/retry/empty/import/export/editor, record actual checks and gaps. UI/Unslop critique targets every scored tell>=8; up to3repair rounds, with unresolved items named. Whole-document axe without exclusions and dated official PageSpeed are separate from spoken screen-reader and physical-device testing. Public scope requires parent's explicit per-file approval before the first push.
