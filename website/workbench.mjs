import { stopwords } from "./stopwords.mjs";
const ignoredWords = new Set(stopwords);
const fold = (value) => value.toLocaleLowerCase("en").replaceAll("ß", "ss");
const words = (value) =>
  new Set(
    (fold(value).match(/[\p{L}\p{N}_]+/gu) || []).filter(
      (token) => !ignoredWords.has(token),
    ),
  );
const overlap = (a, b) => [...a].filter((value) => b.has(value)).length;
const jaccard = (a, b) =>
  a.size || b.size ? overlap(a, b) / new Set([...a, ...b]).size : 0;

export function splitUnits(value) {
  const output = [];
  let start = 0;
  const append = (end) => {
    let a = start,
      b = end;
    while (a < b && /\s/u.test(value[a])) a++;
    while (b > a && /\s/u.test(value[b - 1])) b--;
    if (a < b)
      output.push({
        text: value.slice(a, b),
        start: a,
        end: b,
        codePointStart: [...value.slice(0, a)].length,
        codePointEnd: [...value.slice(0, b)].length,
      });
    start = end;
  };
  for (let i = 0; i < value.length; i++) {
    if (
      /[\r\n]/u.test(value[i]) ||
      (/[.!?]/u.test(value[i]) &&
        i + 1 < value.length &&
        /\s/u.test(value[i + 1]))
    )
      append(i + 1);
  }
  append(value.length);
  return output;
}

export function inspectTrace(trace) {
  const passageWords = trace.passages.map((p) => words(p.text));
  const parsed = trace.answers.map((answer) =>
    splitUnits(answer.text).map((unit) => ({
      ...unit,
      content: words(unit.text),
    })),
  );
  const sourceWords = new Set(passageWords.flatMap((set) => [...set]));
  const all = [];
  parsed.forEach((units, answerIndex) =>
    units.forEach((unit, unitIndex) => {
      const { content, ...position } = unit;
      const links = passageWords
        .map((set, index) => ({
          index,
          coverage: content.size ? overlap(content, set) / content.size : null,
        }))
        .sort(
          (a, b) =>
            (b.coverage ?? -1) - (a.coverage ?? -1) || a.index - b.index,
        );
      const comparisons = parsed
        .filter((_, index) => index !== answerIndex)
        .map((other) =>
          Math.max(
            0,
            ...other.map((candidate) => jaccard(content, candidate.content)),
          ),
        );
      all.push({
        ...position,
        id: `${answerIndex}:${unitIndex}`,
        answerIndex,
        unitIndex,
        links,
        wordCount: content.size,
        novelty: content.size
          ? [...content].filter((token) => !sourceWords.has(token)).length /
            content.size
          : 0,
        agreement: comparisons.length ? Math.max(...comparisons) : null,
      });
    }),
  );
  return all;
}

export function highlighted(fragment, text, selectedText) {
  const tokens = words(selectedText);
  const pattern = /[\p{L}\p{N}_]+/gu;
  let cursor = 0;
  for (const match of text.matchAll(pattern)) {
    fragment.append(document.createTextNode(text.slice(cursor, match.index)));
    const element = document.createElement(
      tokens.has(fold(match[0])) ? "mark" : "span",
    );
    element.textContent = match[0];
    fragment.append(element);
    cursor = match.index + match[0].length;
  }
  fragment.append(document.createTextNode(text.slice(cursor)));
  return fragment;
}

export function validateTrace(value) {
  if (
    !value ||
    typeof value !== "object" ||
    Array.isArray(value) ||
    value.schema !== "evidence-loom/text-v1"
  )
    throw new Error(
      "Use an Evidence Loom text-v1 trace. Export an example to see the format.",
    );
  if (!Array.isArray(value.passages) || value.passages.length !== 3)
    throw new Error("Provide three source passages.");
  if (
    !Array.isArray(value.answers) ||
    value.answers.length < 1 ||
    value.answers.length > 6
  )
    throw new Error("Provide one to six text answers.");
  const cleanText = (text, limit, name) => {
    if (typeof text !== "string" || !text.trim() || [...text].length > limit)
      throw new Error(
        `${name} must be nonempty text within ${limit.toLocaleString()} characters.`,
      );
    return text;
  };
  const passages = value.passages.map((p, i) => ({
    id: cleanText(p?.id ?? `p${i + 1}`, 100, "Each passage ID"),
    text: cleanText(p?.text, 10000, "Each passage"),
  }));
  const answers = value.answers.map((a, i) => ({
    id: cleanText(a?.id ?? `a${i + 1}`, 100, "Each answer ID"),
    model: cleanText(a?.model, 100, "Each model name"),
    text: cleanText(a?.text, 5000, "Each answer"),
  }));
  if (
    answers.reduce(
      (count, answer) => count + splitUnits(answer.text).length,
      0,
    ) > 600
  )
    throw new Error("Use at most 600 sentence units across all answers.");
  if (
    new Set(passages.map((p) => p.id)).size !== passages.length ||
    new Set(answers.map((a) => a.id)).size !== answers.length
  )
    throw new Error(
      "Passage and answer IDs must be unique within their group.",
    );
  if (
    value.question !== undefined &&
    (typeof value.question !== "string" || [...value.question].length > 500)
  )
    throw new Error("The question must be text within 500 characters.");
  return {
    schema: "evidence-loom/text-v1",
    source_id: cleanText(value.source_id ?? "local-trace", 100, "Source ID"),
    question: value.question ?? "",
    passages,
    answers,
  };
}

const make = (source_id, question, passages, answers) =>
  validateTrace({
    schema: "evidence-loom/text-v1",
    source_id,
    question,
    passages: passages.map((text) => ({ text })),
    answers: answers.map((text, i) => ({
      model: `Answer ${String.fromCharCode(65 + i)}`,
      text,
    })),
  });

export const examples = {
  numbers: make(
    "authored-museum",
    "When can I visit the museum?",
    [
      "The museum opens at 10 am on weekdays and closes at 5 pm.",
      "The museum is closed on Mondays. Weekend opening begins at 11 am.",
      "Admission is free. Visitors can reserve a ticket online.",
    ],
    [
      "The museum opens at 9 am every day. Admission is free.",
      "Visit from 10 am to 5 pm on a weekday other than Monday.",
      "The museum is closed on Mondays. It opens at 11 am on weekends.",
      "Admission is free and you can book a ticket online.",
      "The museum opens at 10 am on weekdays. Weekend opening begins at 11 am.",
      "The museum is open every day from 9 am. Guided tours are included.",
    ],
  ),
  paraphrase: make(
    "authored-paraphrase",
    "What does admission cost?",
    [
      "Admission to the museum is free for all visitors.",
      "The ticket office does not charge an entry fee.",
      "Special workshops require a separate reservation.",
    ],
    [
      "There is no charge to enter the museum.",
      "Admission is free for all visitors.",
      "Visitors pay nothing for entry. Workshops need a separate reservation.",
      "You can enter without buying a ticket.",
      "The museum does not charge an entry fee.",
      "Entry is free. All workshops are free too.",
    ],
  ),
  agreement: make(
    "authored-consensus",
    "What does a ticket include?",
    [
      "The ticket includes admission to the permanent collection.",
      "The museum has a cafe and a public reading room.",
      "Temporary exhibitions require a separate ticket.",
    ],
    [
      "The ticket includes a guided tour and admission to the permanent collection.",
      "A guided tour is included with every ticket.",
      "Your ticket includes the permanent collection and a guided tour.",
      "Every ticket comes with a guided tour.",
      "A ticket includes admission to the permanent collection.",
      "Temporary exhibitions require a separate ticket.",
    ],
  ),
};
