import test from "node:test";
import assert from "node:assert/strict";
import {
  examples,
  inspectTrace,
  splitUnits,
  validateTrace,
} from "../website/workbench.mjs";

test("Unicode code-point offsets and browser UTF-16 offsets remain distinguishable", () => {
  const value = " A😀 is 3.14 units.\nCafé stays open! ";
  const units = splitUnits(value);
  assert.equal(units.length, 2);
  assert.equal(value.slice(units[0].start, units[0].end), "A😀 is 3.14 units.");
  assert.equal(
    units[1].codePointStart,
    [...value.slice(0, units[1].start)].length,
  );
  assert.equal(units[1].start - units[1].codePointStart, 1);
});

test("authored examples distinguish lexical overlap from factual support", () => {
  const repeated = inspectTrace(examples.agreement);
  const first = repeated[0];
  assert.ok(first.agreement > 0);
  assert.ok(first.novelty > 0);
  assert.equal(first.links.length, 3);
  assert.ok(inspectTrace(examples.paraphrase)[0].novelty > 0);
  assert.deepEqual(
    validateTrace(JSON.parse(JSON.stringify(examples.numbers))),
    examples.numbers,
  );
});

test("local import rejects oversized, missing and media-shaped inputs without execution", () => {
  for (const change of [
    (x) => (x.schema = "unknown"),
    (x) => (x.answers = []),
    (x) => x.passages.pop(),
    (x) => (x.answers[0].text = { t: "img", d: "x" }),
    (x) => (x.answers[0].text = "x".repeat(5001)),
  ]) {
    const value = structuredClone(examples.numbers);
    change(value);
    assert.throws(() => validateTrace(value));
  }
  const value = structuredClone(examples.numbers);
  value.code = 'throw Error("executed")';
  assert.equal(validateTrace(value).code, undefined);
});

test("versioned text traces preserve supplied provenance IDs without silent truncation", () => {
  const value = structuredClone(examples.numbers);
  value.source_id = "source-😀";
  value.answers[0].id = "original-response-42";
  value.passages[0].id = "original-passage-9";
  const restored = validateTrace(JSON.parse(JSON.stringify(value)));
  assert.equal(restored.source_id, value.source_id);
  assert.equal(restored.answers[0].id, "original-response-42");
  assert.equal(restored.passages[0].id, "original-passage-9");
  value.answers[1].id = value.answers[0].id;
  assert.throws(() => validateTrace(value));
  value.answers[1].id = "different";
  value.source_id = "x".repeat(101);
  assert.throws(() => validateTrace(value));
  value.source_id = "valid";
  value.question = "x".repeat(501);
  assert.throws(() => validateTrace(value));
});

test("sentence-unit import limit bounds cross-answer comparison work", () => {
  const value = structuredClone(examples.numbers);
  value.answers = value.answers.slice(0, 1);
  value.answers[0].text = "A. ".repeat(600);
  assert.equal(inspectTrace(validateTrace(value)).length, 600);
  value.answers[0].text += "B.";
  assert.throws(() => validateTrace(value), /600 sentence units/);
});
