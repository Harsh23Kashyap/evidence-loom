import test from 'node:test';
import assert from 'node:assert/strict';
import { fromChainForge, toChainForge, nativeGrid } from '../src/chainforge.mjs';

const fixture = () => [
  { uid: 'a', llm: { name: 'Model A' }, prompt: 0, vars: { Source: 1 }, metavars: { original: 2 }, responses: [3, 4], eval_res: { dtype: 'Numeric', items: [0, .75] } },
  { uid: 'b', llm: 'Model B', prompt: 0, vars: { Source: 1 }, metavars: {}, responses: [4], eval_res: { dtype: 'KeyValue_Mixed', items: [{ overlap: .5, check: true }] } },
];
const strings = ['Question', 'S1', 'ancestor', 'A😀', 'B'];

test('interned text resolves while numeric evaluation scores remain numeric', () => {
  const bundle = fromChainForge(fixture(), strings);
  assert.equal(bundle.records[0].responses[0], 'A😀');
  assert.deepEqual(bundle.records[0].evaluation.items, [0, .75]);
  assert.equal(bundle.records[0].metavars.original, 'ancestor');
  assert.deepEqual(fromChainForge(toChainForge(JSON.parse(JSON.stringify(bundle)))), bundle);
});

test('native grid keeps the response index and named score association', () => {
  const rows = toChainForge(fromChainForge(fixture(), strings));
  const grid = nativeGrid(rows, 'Source');
  assert.deepEqual(grid.ordered, [['a', 0], ['a', 1], ['b', 0]]);
  assert.equal(grid.cells[0][0][0][1].score, .75);
  assert.deepEqual(grid.cells[0][0][1][0].score, { overlap: .5, check: true });
  assert.deepEqual(nativeGrid(rows, 'Source', '$LLM', { '$LLM': 'Model B' }).ordered, [['b', 0]]);
});

test('null and absent scores are unscored, never invented zeros', () => {
  const rows = fixture(); rows[0].eval_res.items = [null, 0]; delete rows[1].eval_res;
  const grid = nativeGrid(toChainForge(fromChainForge(rows, strings)), 'Source');
  assert.equal(grid.cells[0][0][0][0].score, null);
  assert.equal(grid.cells[0][0][0][1].score, 0);
  assert.equal(grid.cells[0][0][1][0].score, null);
});

test('invalid media, interner, score alignment and schema fail closed', () => {
  for (const change of [r => r[0].responses[0] = { t: 'img', d: 'private' },
    r => r[0].prompt = 100, r => r[0].eval_res.items.pop(),
    r => r[0].eval_res.items[0] = Number.NaN]) {
    const rows = fixture(); change(rows);
    assert.throws(() => fromChainForge(rows, strings));
  }
  assert.throws(() => toChainForge({ schema: 'unknown', records: [] }));
});
