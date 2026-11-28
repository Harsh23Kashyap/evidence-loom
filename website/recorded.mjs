const $ = (selector) => document.querySelector(selector);
const fmt = (value) => Number(value).toLocaleString("en-US");
const pct = (value) =>
  value === null || value === undefined
    ? "Undefined"
    : `${(100 * value).toFixed(1)}%`;
const signed = (value) =>
  `${value >= 0 ? "+" : "−"}${Math.abs(value * 100).toFixed(2)} pp`;
const names = {
  extension: "Evidence + variation",
  evidence: "Evidence only",
  variation: "Variation only",
  answer: "Answer-level schedule",
  char_distance: "Character distance",
  context_novelty: "Context novelty",
  hash: "Hash shuffle",
  late: "Later units first",
  long: "Longest units first",
};
const budgets = ["0.05", "0.1", "0.2", "0.3", "0.5"];
const ns = "http://www.w3.org/2000/svg";
function el(tag, cls, text) {
  const item = document.createElement(tag);
  if (cls) item.className = cls;
  if (text !== undefined) item.textContent = text;
  return item;
}
function svg(tag, attributes = {}) {
  const item = document.createElementNS(ns, tag);
  for (const [key, value] of Object.entries(attributes)) {
    if (typeof value === "string" && value.includes("var("))
      item.style.setProperty(key, value);
    else item.setAttribute(key, value);
  }
  return item;
}
function image(label, viewBox) {
  const item = svg("svg", { viewBox, role: "img", "aria-label": label });
  return item;
}

export function startRecordedStudy({ notify, downloadJson }) {
  let site;
  let fraction = "0.2";
  let policy = "extension";
  let sourceId;
  let selectedCase;
  let contextPage = 0;
  let unitPage = 0;
  let selectedUnit = 0;
  let reveal = false;
  let query = "";
  let request = 0;
  let studyRequest = 0;
  let caseState = "empty";

  const actualPolicy = () =>
    policy === "control" ? site.summary.strongest_control : policy;
  const curve = () => site.summary.curves[fraction][actualPolicy()];
  const selectedRecord = () => selectedCase?.budgets[fraction][actualPolicy()];

  async function loadStudy() {
    const currentRequest = ++studyRequest;
    $("#study-loading").hidden = false;
    $("#study-error").hidden = true;
    try {
      const response = await fetch("site.json");
      if (!response.ok) throw new Error("The recorded result request failed.");
      const value = await response.json();
      if (currentRequest !== studyRequest) return;
      if (
        value.schema !== "evidence-loom/site-v1" ||
        !value.summary ||
        !Array.isArray(value.contexts) ||
        value.contexts.length !== 150
      )
        throw new Error("Unexpected result schema.");
      site = value;
      $("#study-content").hidden = false;
      $("#study-loading").hidden = true;
      renderSummary();
      renderCharts();
      renderContexts();
      if (site.contexts.length) await loadCase(site.contexts[0].source_id);
    } catch {
      if (currentRequest !== studyRequest) return;
      $("#study-loading").hidden = true;
      $("#study-error").hidden = false;
    }
  }

  function renderSummary() {
    const summary = site.summary,
      primary = summary.primary;
    $("#primary-delta").textContent =
      primary.delta === null ? "Undefined" : signed(primary.delta);
    $("#primary-interval").textContent = primary.ci95
      ? `95% paired interval: ${signed(primary.ci95[0])} to ${signed(primary.ci95[1])}`
      : "The primary interval is undefined.";
    $("#primary-verdict").textContent =
      primary.status === "met"
        ? "The fixed target was met."
        : primary.status === "missed"
          ? "The fixed target was not met."
          : "The planned comparison is inconclusive.";
    $("#primary-description").textContent =
      `Difference from ${names[summary.strongest_control].toLowerCase()}, selected on development contexts. Success required at least a 5 percentage-point gain and an interval above zero at the 20% unit budget.`;
    $("#study-counts").textContent =
      `${fmt(summary.test_sources)} held-out sources · 900 saved answers · ${fmt(summary.test_units)} review units`;
    $("#control-label").textContent =
      `${names[summary.strongest_control]} · strongest control`;
    if (summary.strongest_control === "evidence")
      document.getElementById("policy-evidence").closest("label").hidden = true;
    const interval = $("#interval-chart");
    interval.replaceChildren();
    if (primary.delta !== null && primary.ci95) {
      const low = Math.min(primary.ci95[0], 0) - 0.02,
        high = Math.max(primary.ci95[1], 0.05) + 0.02;
      const x = (value) => 24 + ((value - low) / (high - low)) * 952;
      const graphic = image(
        `Recall difference ${signed(primary.delta)}, interval ${signed(primary.ci95[0])} to ${signed(primary.ci95[1])}; fixed target plus 5 percentage points.`,
        "0 0 1000 100",
      );
      graphic.append(
        svg("path", {
          d: "M24 50H976",
          stroke: "var(--line)",
          "stroke-width": 1,
        }),
        svg("path", {
          d: `M${x(0)} 12V88`,
          stroke: "var(--comparison)",
          "stroke-dasharray": "4 4",
        }),
        svg("path", {
          d: `M${x(0.05)} 12V88`,
          stroke: "var(--accent)",
          "stroke-dasharray": "2 5",
        }),
        svg("path", {
          d: `M${x(primary.ci95[0])} 50H${x(primary.ci95[1])}`,
          stroke: "var(--accent)",
          "stroke-width": 5,
        }),
        svg("circle", {
          cx: x(primary.delta),
          cy: 50,
          r: 9,
          fill: "var(--accent)",
        }),
      );
      const labels = el("div", "interval-labels");
      labels.append(
        el("span", "", `${signed(low)} left edge`),
        el("span", "", "Dashed reference: 0 pp"),
        el("span", "", "Dotted target: +5 pp"),
        el("span", "", `${signed(high)} right edge`),
      );
      interval.append(labels, graphic);
    }
    if (site.links?.repository) {
      const links = $("#research-links");
      links.replaceChildren();
      for (const [label, url] of [
        ["Code and results", site.links.repository],
        ["Frozen protocol", site.links.protocol],
      ]) {
        if (!url) continue;
        const anchor = el("a", "", label + " ↗");
        anchor.href = url;
        links.append(anchor);
      }
      links.hidden = false;
    }
  }

  function renderCharts() {
    if (!site) return;
    const selectedPolicy = actualPolicy();
    const values = budgets.map(
      (b) => site.summary.curves[b][selectedPolicy].char_recall,
    );
    const chart = image(
      `${names[selectedPolicy]}: released-character recall at budgets 5, 10, 20, 30, 50 percent is ${values.map(pct).join(", ")}.`,
      "0 0 600 240",
    );
    chart.setAttribute("preserveAspectRatio", "none");
    const x = (index) => 8 + (Number(budgets[index]) / 0.5) * 584;
    const y = (value) => 232 - value * 224;
    [0, 0.5, 1].forEach((value) =>
      chart.append(
        svg("path", { d: `M8 ${y(value)}H592`, class: "plot-grid" }),
      ),
    );
    let drawing = false;
    const path = values
      .map((value, i) => {
        if (value === null) {
          drawing = false;
          return "";
        }
        const command = drawing ? "L" : "M";
        drawing = true;
        return `${command}${x(i)} ${y(value)}`;
      })
      .join(" ");
    chart.append(svg("path", { d: path, class: "plot-line" }));
    values.forEach((value, i) => {
      if (value !== null)
        chart.append(
          svg("circle", {
            cx: x(i),
            cy: y(value),
            r: budgets[i] === fraction ? 7 : 4,
            class: budgets[i] === fraction ? "plot-selected" : "plot-point",
          }),
        );
    });
    $("#capture-chart").replaceChildren(chart);
    $("#curve-value").textContent = pct(curve().char_recall);
    const comparison =
      site.summary.curves[fraction][site.summary.strongest_control];
    const costs = $("#cost-chart");
    costs.replaceChildren();
    for (const [label, value, baseline] of [
      [names[selectedPolicy], curve().review_char_fraction, false],
      ["Locked control", comparison.review_char_fraction, true],
    ]) {
      const lane = el("div", "cost-lane"),
        top = el("div");
      top.append(el("span", "", label), el("strong", "", pct(value)));
      const track = el("div", "cost-track"),
        fill = el("div", baseline ? "cost-fill comparison" : "cost-fill");
      fill.style.transform = `scaleX(${value || 0})`;
      track.append(fill);
      lane.append(top, track);
      costs.append(lane);
    }
    $("#cost-caption").textContent =
      `${fmt(curve().review_units)} units selected by this queue; ${pct(curve().unit_precision)} overlap a released annotation. These percentages measure the saved corpus, not reviewer time.`;
    const table = $("#curve-table tbody");
    table.replaceChildren();
    const uniquePolicies = [
      ...new Set([
        "extension",
        site.summary.strongest_control,
        "evidence",
        "variation",
      ]),
    ];
    for (const b of budgets)
      for (const key of uniquePolicies) {
        const stats = site.summary.curves[b][key],
          row = document.createElement("tr");
        [
          pct(Number(b)),
          names[key],
          pct(stats.char_recall),
          pct(stats.review_char_fraction),
          pct(stats.unit_precision),
        ].forEach((value) => row.append(el("td", "", value)));
        table.append(row);
      }
    const generators = $("#generator-results");
    generators.replaceChildren();
    const details =
      site.summary.secondary.policies[selectedPolicy].per_generator;
    for (let i = 0; i < 6; i++) {
      const item = details[String(i)],
        lane = el("div", "generator-lane");
      const track = el("div", "generator-track"),
        fill = el("span");
      fill.style.width = `${100 * (item.char_recall || 0)}%`;
      track.append(fill);
      lane.append(
        el("span", "", site.models[i]),
        track,
        el("strong", "", pct(item.char_recall)),
      );
      generators.append(lane);
    }
    generators.append(
      el(
        "p",
        "caption",
        "Generator lanes show the primary 20% budget only, even when the replay budget above changes.",
      ),
    );
    renderCase();
  }

  function renderContexts() {
    if (!site) return;
    const focusedContext = document.activeElement?.dataset.context;
    const filtered = site.contexts.filter((context) =>
      context.source_id.includes(query.trim()),
    );
    const pages = Math.ceil(filtered.length / 12);
    contextPage = Math.max(0, Math.min(contextPage, pages - 1));
    $("#context-list").replaceChildren(
      ...filtered
        .slice(contextPage * 12, contextPage * 12 + 12)
        .map((context) => {
          const button = el("button", "context-button");
          button.type = "button";
          button.dataset.context = context.source_id;
          button.setAttribute(
            "aria-pressed",
            String(sourceId === context.source_id),
          );
          button.append(
            el("span", "", context.source_id),
            el("small", "", `${context.unit_count} units`),
          );
          return button;
        }),
    );
    $("#context-count").textContent = filtered.length
      ? `${contextPage * 12 + 1}–${Math.min((contextPage + 1) * 12, filtered.length)} of ${filtered.length} contexts`
      : "0 contexts match. Reset filters to see all 150.";
    const selectedVisible = filtered.some(
      (context) => context.source_id === sourceId,
    );
    $("#case-content").hidden = !selectedVisible || caseState !== "ready";
    $("#case-loading").hidden = !selectedVisible || caseState !== "loading";
    $("#case-error").hidden = !selectedVisible || caseState !== "error";
    $("#contexts-back").disabled = contextPage === 0;
    $("#contexts-next").disabled = !pages || contextPage >= pages - 1;
    $("#contexts-reset").hidden = !query;
    if (focusedContext)
      [...document.querySelectorAll("[data-context]")]
        .find((button) => button.dataset.context === focusedContext)
        ?.focus({ preventScroll: true });
  }

  async function loadCase(id) {
    if (!site.contexts.some((context) => context.source_id === id)) return;
    const thisRequest = ++request;
    sourceId = id;
    selectedCase = undefined;
    caseState = "loading";
    $("#case-loading").hidden = false;
    $("#case-error").hidden = true;
    $("#case-content").hidden = true;
    renderContexts();
    try {
      const response = await fetch(`cases/${encodeURIComponent(id)}.json`);
      if (!response.ok) throw new Error("Context request failed");
      const value = await response.json();
      if (thisRequest !== request) return;
      if (
        value.schema !== "evidence-loom/case-v1" ||
        value.source_id !== id ||
        !Array.isArray(value.units)
      )
        throw new Error("Context identity mismatch");
      selectedCase = value;
      caseState = "ready";
      selectedUnit = value.budgets[fraction][actualPolicy()].order[0] ?? 0;
      unitPage = 0;
      $("#case-loading").hidden = true;
      $("#case-content").hidden = false;
      renderContexts();
      renderCase();
    } catch {
      if (thisRequest !== request) return;
      $("#case-loading").hidden = true;
      $("#case-error").hidden = false;
      caseState = "error";
      renderContexts();
    }
  }

  function renderCase() {
    if (!selectedCase) return;
    const focusedUnit = document.activeElement?.dataset.numericUnit;
    const record = selectedRecord();
    if (!record.order.includes(selectedUnit))
      selectedUnit = record.order[0] ?? 0;
    $("#case-title").textContent = `Context ${sourceId}`;
    $("#reveal-gold").textContent = reveal
      ? "Hide released annotations"
      : "Show released annotations";
    $("#reveal-gold").setAttribute("aria-pressed", String(reveal));
    $("#case-summary").replaceChildren(
      el(
        "span",
        "",
        `${record.selected.length} of ${selectedCase.units.length} units selected`,
      ),
      el("span", "", `Queue: ${names[actualPolicy()]}`),
      ...(reveal
        ? [
            el(
              "span",
              "",
              `${record.gold_captured} of ${record.gold_total} gold characters captured`,
            ),
          ]
        : []),
    );
    const totalPages = Math.ceil(record.order.length / 12);
    unitPage = Math.max(0, Math.min(unitPage, totalPages - 1));
    $("#unit-list").replaceChildren(
      ...record.order.slice(unitPage * 12, unitPage * 12 + 12).map((index) => {
        const unit = selectedCase.units[index],
          button = el("button", "unit-button");
        button.type = "button";
        button.dataset.numericUnit = String(index);
        button.setAttribute("aria-pressed", String(index === selectedUnit));
        const title = el("span");
        title.append(
          el("span", "", `${unit.model} · unit ${unit.unit_index + 1}`),
          el("span", "unit-meta", ` · offsets ${unit.start}–${unit.end}`),
        );
        button.append(
          title,
          el(
            "span",
            "unit-state",
            `${record.selected.includes(index) ? "Selected" : "Outside budget"}${reveal ? ` · ${unit.gold_chars} annotation characters` : ""}`,
          ),
        );
        return button;
      }),
    );
    const unit = selectedCase.units[selectedUnit],
      panel = $("#unit-detail");
    panel.replaceChildren();
    if (unit) {
      panel.append(
        el(
          "h4",
          "",
          `Response ${unit.response_id}, unit ${unit.unit_index + 1}`,
        ),
      );
      const dl = document.createElement("dl");
      const pairs = [
        [
          "Review rank",
          `${record.order.indexOf(selectedUnit) + 1} of ${record.order.length}`,
        ],
        ["Raw priority score", String(unit.scores[actualPolicy()])],
        ["Context word novelty", pct(unit.evidence[0])],
        ["Character distance", pct(unit.evidence[2])],
        ["Nearest-answer disagreement", pct(unit.variation[0])],
        [
          "Selected by this budget",
          record.selected.includes(selectedUnit) ? "Yes" : "No",
        ],
      ];
      if (reveal)
        pairs.push([
          "Released annotation overlap",
          `${unit.gold_chars} characters`,
        ]);
      for (const [label, value] of pairs) {
        const row = el("div");
        row.append(el("dt", "", label), el("dd", "", value));
        dl.append(row);
      }
      panel.append(
        dl,
        el(
          "p",
          "caption",
          "Priority is a queue score, not a calibrated probability of correctness. Rank ties use the frozen 10 decimal-place rule.",
        ),
      );
    }
    if (!unit)
      panel.append(el("p", "", "This context has no nonempty review units."));
    $("#unit-count").textContent = record.order.length
      ? `${unitPage * 12 + 1}–${Math.min((unitPage + 1) * 12, record.order.length)} of ${record.order.length} units`
      : "0 units";
    $("#units-back").disabled = unitPage === 0;
    $("#units-next").disabled = !totalPages || unitPage >= totalPages - 1;
    if (focusedUnit !== undefined)
      [...document.querySelectorAll("[data-numeric-unit]")]
        .find((button) => button.dataset.numericUnit === focusedUnit)
        ?.focus({ preventScroll: true });
  }

  document.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (
      !button ||
      (button.closest("#ui-content") && $("#ui-content").isContentEditable)
    )
      return;
    if (button.id === "retry-study") loadStudy();
    else if (button.id === "retry-case") loadCase(sourceId);
    else if (button.dataset.context) loadCase(button.dataset.context);
    else if (button.id === "contexts-back") {
      contextPage--;
      renderContexts();
    } else if (button.id === "contexts-next") {
      contextPage++;
      renderContexts();
    } else if (button.id === "contexts-reset") {
      query = "";
      contextPage = 0;
      $("#context-search").value = "";
      renderContexts();
    } else if (button.id === "units-back") {
      unitPage--;
      renderCase();
    } else if (button.id === "units-next") {
      unitPage++;
      renderCase();
    } else if (button.dataset.numericUnit) {
      selectedUnit = Number(button.dataset.numericUnit);
      renderCase();
    } else if (button.id === "reveal-gold") {
      reveal = !reveal;
      renderCase();
    } else if (button.id === "download-case" && selectedCase)
      downloadJson(selectedCase, `evidence-loom-context-${sourceId}.json`);
  });
  document.addEventListener("change", (event) => {
    if (!site) return;
    if (event.target.name === "budget") {
      fraction = event.target.value;
      unitPage = 0;
      renderCharts();
      notify(`Review budget ${pct(Number(fraction))}.`);
    }
    if (event.target.name === "policy") {
      policy = event.target.value;
      unitPage = 0;
      renderCharts();
      notify(`Queue: ${names[actualPolicy()]}.`);
    }
  });
  document.addEventListener("input", (event) => {
    if (event.target.id === "context-search") {
      query = event.target.value;
      contextPage = 0;
      renderContexts();
    }
  });
  loadStudy();
}
