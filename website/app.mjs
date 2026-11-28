import {
  examples,
  highlighted,
  inspectTrace,
  validateTrace,
} from "./workbench.mjs";
import { startRecordedStudy } from "./recorded.mjs";

const $ = (selector) => document.querySelector(selector);
const clone = (value) => structuredClone(value);
let exampleKey = "numbers";
let trace = clone(examples[exampleKey]);
let reviewUnits = inspectTrace(trace);
let selectedId = reviewUnits[0].id;
let sourceIndex = reviewUnits[0].links[0].index;
let localInput = false;
let dirty = false;
let statusTimer;
const reduce = matchMedia("(prefers-reduced-motion: reduce)");
function preference(key, value) {
  try {
    if (value === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, value);
  } catch {
    // Preferences are optional when browser storage is unavailable.
  }
  return null;
}
let motion =
  !reduce.matches && preference("evidence-loom-motion") !== "off";
let dark = preference("evidence-loom-theme") === "dark";

function element(tag, className, text) {
  const result = document.createElement(tag);
  if (className) result.className = className;
  if (text !== undefined) result.textContent = text;
  return result;
}

export function notify(message) {
  const target = $("#app-status");
  clearTimeout(statusTimer);
  if (target) target.textContent = message;
  statusTimer = setTimeout(() => {
    if (target) target.textContent = "";
  }, 4000);
}

export function downloadJson(value, filename) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2) + "\n"], {
      type: "application/json",
    }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  notify(`Downloaded ${filename}`);
}

function setPreferences() {
  document.documentElement.dataset.motion =
    motion && !reduce.matches ? "on" : "off";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  document.documentElement.dataset.largeText = String(
    parseFloat(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--font-scale",
      ),
    ) >= 1.8,
  );
  if (!motion || reduce.matches)
    document.getAnimations().forEach((animation) => animation.cancel());
  if ($("#replay-threads"))
    $("#replay-threads").disabled = !motion || reduce.matches;
  if ($("#motion-toggle")) {
    $("#motion-toggle").textContent =
      motion && !reduce.matches ? "Motion on" : "Motion off";
    $("#motion-toggle").setAttribute(
      "aria-pressed",
      String(motion && !reduce.matches),
    );
  }
  if ($("#theme-toggle")) {
    $("#theme-toggle").textContent = dark ? "Light theme" : "Dark theme";
    $("#theme-toggle").setAttribute("aria-pressed", String(dark));
  }
}

function replay() {
  if (!motion || reduce.matches || !$(".opening-figure")) return;
  const target = $(".opening-figure");
  target.classList.remove("play-threads");
  requestAnimationFrame(() => target.classList.add("play-threads"));
}

function selected() {
  return reviewUnits.find((unit) => unit.id === selectedId) || reviewUnits[0];
}

function renderSelection(pointerFeedback = false) {
  const unit = selected();
  if (!unit || !$("#selected-sentence")) return;
  $("#selected-sentence").textContent = unit.text;
  $("#selected-origin").textContent =
    `${trace.answers[unit.answerIndex].model} · review unit ${unit.unitIndex + 1}`;
  const shared =
    unit.agreement === null
      ? "No other answer to compare"
      : `${Math.round(unit.agreement * 100)}% maximum content-word overlap with another answer`;
  $("#selected-metadata").replaceChildren(
    element(
      "span",
      "",
      `${unit.codePointEnd - unit.codePointStart} characters`,
    ),
    element("span", "", shared),
  );
  document
    .querySelectorAll("[data-unit]")
    .forEach((button) =>
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.unit === unit.id),
      ),
    );
  document
    .querySelectorAll("[data-passage]")
    .forEach((button) =>
      button.setAttribute(
        "aria-pressed",
        String(Number(button.dataset.passage) === sourceIndex),
      ),
    );
  for (let i = 0; i < 3; i++)
    $(`#thread-${i}`)?.classList.toggle("active", i === sourceIndex);
  $("#passage-heading").textContent = !unit.wordCount
    ? "Source passages"
    : sourceIndex === unit.links[0].index
      ? "Suggested source"
      : "Selected source";
  $("#passage-number").textContent = `Passage ${sourceIndex + 1}`;
  const fragment = document.createDocumentFragment();
  highlighted(fragment, trace.passages[sourceIndex].text, unit.text);
  $("#passage-text").replaceChildren(fragment);
  const coverage = unit.links.find(
    (link) => link.index === sourceIndex,
  ).coverage;
  $("#link-caption").textContent =
    coverage === null
      ? "No content words to compare. Read the full sentence alongside its source."
      : `${Math.round(coverage * 100)}% of distinct content words appear in this passage. A matching word can still occur in a contradiction.`;
  if (pointerFeedback && motion && !reduce.matches) {
    const margin = $(".evidence-margin");
    margin.getAnimations().forEach((animation) => animation.cancel());
    margin.animate([{ opacity: 0.55 }, { opacity: 1 }], {
      duration: 150,
      easing: "cubic-bezier(.22,1,.36,1)",
    });
  }
}

function renderFields() {
  const passageFields = $("#passage-fields"),
    answerFields = $("#answer-fields");
  if (!passageFields || !answerFields) return;
  const field = (id, label, text, maxLength) => {
    const row = element("div");
    const title = element("label", "", label);
    title.htmlFor = id;
    const input = document.createElement("textarea");
    input.id = id;
    input.name = id;
    input.value = text;
    input.maxLength = maxLength;
    input.required = true;
    row.append(title, input);
    return row;
  };
  passageFields.replaceChildren(
    ...trace.passages.map((passage, index) =>
      field(
        `passage-field-${index}`,
        `Passage ${index + 1}`,
        passage.text,
        20000,
      ),
    ),
  );
  answerFields.replaceChildren(
    ...trace.answers.map((answer, index) =>
      field(`answer-field-${index}`, answer.model, answer.text, 10000),
    ),
  );
}

function renderWorkbench() {
  reviewUnits = inspectTrace(trace);
  if (!reviewUnits.some((unit) => unit.id === selectedId))
    selectedId = reviewUnits[0]?.id;
  const current = selected();
  sourceIndex = current?.links[0].index || 0;
  if (!$("#source-strip") || !$("#answer-list")) return;
  $("#trace-kind").textContent = localInput
    ? "Local trace · unvalidated"
    : dirty
      ? "Edited authored example"
      : "Authored example · not a benchmark record";
  $("#trace-question").textContent = trace.question;
  $("#trace-question").hidden = !trace.question;
  $("#source-strip").replaceChildren(
    ...trace.passages.map((passage, index) => {
      const button = element("button", "source-button");
      button.type = "button";
      button.dataset.passage = index;
      button.append(
        element("span", "caption", `Passage ${index + 1}`),
        element("span", "source-excerpt", passage.text),
      );
      return button;
    }),
  );
  $("#answer-list").replaceChildren(
    ...trace.answers.map((answer, index) => {
      const group = element("section", "answer-group");
      group.append(element("span", "answer-name", answer.model));
      for (const unit of reviewUnits.filter(
        (candidate) => candidate.answerIndex === index,
      )) {
        const button = element("button", "sentence-choice", unit.text);
        button.type = "button";
        button.dataset.unit = unit.id;
        group.append(button);
      }
      return group;
    }),
  );
  $("#example-lesson").textContent =
    localInput || dirty
      ? "This local text is outside the recorded experiment. Links compare wording; they do not validate the answer."
      : {
          numbers:
            "One changed number can matter more than many matching words. Compare the opening time and the Monday exception.",
          paraphrase:
            "Faithful wording can have little literal overlap. “No charge” and “free” show a limit of lexical matching.",
          agreement:
            "Repeated answers can share an unsupported addition. Agreement does not turn a guided tour into source evidence.",
        }[exampleKey];
  renderFields();
  renderSelection();
}

function resetExample(restoreFocus = true) {
  trace = clone(examples[exampleKey]);
  selectedId = undefined;
  localInput = false;
  dirty = false;
  renderWorkbench();
  $("#reset-dialog")?.close();
  notify("Restored the authored example.");
  if (restoreFocus) $("#reset-trace")?.focus({ preventScroll: true });
}

document.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (
    !button ||
    (button.closest("#ui-content") && $("#ui-content").isContentEditable)
  )
    return;
  if (button.dataset.unit !== undefined) {
    selectedId = button.dataset.unit;
    sourceIndex = selected().links[0].index;
    renderSelection(event.detail > 0);
  } else if (button.dataset.passage !== undefined) {
    sourceIndex = Number(button.dataset.passage);
    renderSelection(event.detail > 0);
  } else if (button.id === "next-sentence") {
    const index = reviewUnits.findIndex((unit) => unit.id === selectedId);
    selectedId = reviewUnits[(index + 1) % reviewUnits.length].id;
    sourceIndex = selected().links[0].index;
    renderSelection();
    notify(
      `Selected ${trace.answers[selected().answerIndex].model}, unit ${selected().unitIndex + 1}.`,
    );
  } else if (button.id === "replay-threads") replay();
  else if (button.id === "motion-toggle") {
    motion = !motion;
    preference("evidence-loom-motion", motion ? "on" : "off");
    setPreferences();
    notify(
      reduce.matches
        ? "Your system reduced-motion preference is active."
        : `Motion ${motion ? "enabled" : "paused"}.`,
    );
  } else if (button.id === "theme-toggle") {
    dark = !dark;
    preference("evidence-loom-theme", dark ? "dark" : "light");
    setPreferences();
  } else if (button.id === "export-trace")
    downloadJson(
      trace,
      `evidence-loom-${trace.source_id.replace(/[^a-z0-9_-]/gi, "-").slice(0, 80) || "local"}.json`,
    );
  else if (button.id === "reset-trace") {
    if (dirty || localInput) $("#reset-dialog").showModal();
    else resetExample();
  } else if (button.id === "reset-cancel") $("#reset-dialog").close();
  else if (button.id === "reset-confirm") resetExample();
});

document.addEventListener("change", async (event) => {
  if (event.target.name === "example") {
    exampleKey = event.target.value;
    resetExample(false);
  }
  if (event.target.id === "trace-file") {
    const file = event.target.files?.[0];
    if (!file) return;
    const error = $("#import-error");
    error.hidden = true;
    try {
      if (file.size > 128 * 1024)
        throw new Error(
          "This file exceeds the 128 KiB text-trace limit. Choose a smaller file.",
        );
      trace = validateTrace(JSON.parse(await file.text()));
      localInput = true;
      dirty = false;
      selectedId = undefined;
      renderWorkbench();
      notify("Imported text locally. Nothing was uploaded.");
    } catch (reason) {
      error.textContent = `${reason.message} Choose another file.`;
      error.hidden = false;
    } finally {
      event.target.value = "";
    }
  }
});

document.addEventListener("submit", (event) => {
  if (event.target.id !== "trace-form") return;
  event.preventDefault();
  const error = $("#text-error");
  error.hidden = true;
  try {
    const proposed = clone(trace);
    proposed.passages.forEach(
      (passage, i) => (passage.text = $(`#passage-field-${i}`).value),
    );
    proposed.answers.forEach(
      (answer, i) => (answer.text = $(`#answer-field-${i}`).value),
    );
    trace = validateTrace(proposed);
    dirty = true;
    renderWorkbench();
    notify("Updated the local example and recomputed candidate links.");
  } catch (reason) {
    error.textContent = reason.message;
    error.hidden = false;
  }
});

reduce.addEventListener("change", setPreferences);
document.addEventListener("evidence-loom-font-scale", setPreferences);
document.addEventListener("ui-content-restored", setPreferences);
setPreferences();
renderWorkbench();
startRecordedStudy({ notify, downloadJson });
replay();
