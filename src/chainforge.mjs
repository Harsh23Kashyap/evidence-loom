import { buildGrid, collectGridItems, scoreOf, MODEL_AXIS } from '../vendor/chainforge-response-grid.ts';

const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const primitive = value => typeof value === 'string' || typeof value === 'boolean' || (typeof value === 'number' && Number.isFinite(value));

function score(value) {
  if (value === null || primitive(value)) return value;
  if (!object(value) || !Object.values(value).every(primitive)) throw new Error('Unsupported evaluation score');
  return Object.fromEntries(Object.entries(value));
}

export function resolveText(value, table) {
  if (typeof value === 'string') return value;
  if (Number.isInteger(value) && value >= 0 && value < table.length && typeof table[value] === 'string') return table[value];
  throw new Error('Invalid text or string-table reference');
}

export function fromChainForge(responses, stringTable = []) {
  if (!Array.isArray(responses) || !Array.isArray(stringTable)) throw new Error('Invalid response array');
  return { schema: 'evidence-loom/chainforge-v1', records: responses.map(response => {
    if (!object(response) || !Array.isArray(response.responses) || !object(response.vars) || !object(response.metavars)) throw new Error('Invalid text-only ChainForge response');
    const llm = object(response.llm) ? response.llm.name : response.llm;
    const record = {
      uid: resolveText(response.uid, stringTable), model: resolveText(llm, stringTable),
      prompt: resolveText(response.prompt, stringTable),
      vars: Object.fromEntries(Object.entries(response.vars).map(([key, value]) => [key, resolveText(value, stringTable)])),
      metavars: Object.fromEntries(Object.entries(response.metavars).map(([key, value]) => [key, resolveText(value, stringTable)])),
      responses: response.responses.map(value => resolveText(value, stringTable)),
    };
    if (response.eval_res !== undefined) {
      const evaluation = response.eval_res;
      if (!object(evaluation) || typeof evaluation.dtype !== 'string' || !Array.isArray(evaluation.items) || evaluation.items.length !== response.responses.length) throw new Error('Evaluation alignment mismatch');
      record.evaluation = { dtype: evaluation.dtype, items: evaluation.items.map(score) };
    }
    return record;
  }) };
}

export function toChainForge(bundle) {
  if (!object(bundle) || bundle.schema !== 'evidence-loom/chainforge-v1' || !Array.isArray(bundle.records)) throw new Error('Unsupported trace schema');
  const rebuilt = bundle.records.map(record => {
    if (!object(record)) throw new Error('Invalid trace record');
    const result = { uid: record.uid, llm: record.model, prompt: record.prompt,
      vars: record.vars, metavars: record.metavars, responses: record.responses };
    if (record.evaluation !== undefined) result.eval_res = record.evaluation;
    return result;
  });
  // Validate the reconstructed type and alignment without invoking any evaluators.
  fromChainForge(rebuilt);
  return rebuilt;
}

export function nativeGrid(responses, rows, cols = MODEL_AXIS, filters = {}) {
  const accessors = {
    modelOf: response => typeof response.llm === 'string' ? response.llm : response.llm.name,
    valueOf: (response, key) => response.vars[key], textOf: value => value,
  };
  const items = collectGridItems(responses, accessors);
  const grid = buildGrid(items, { rows, cols }, filters, accessors);
  return {
    rowValues: grid.rowValues, colValues: grid.colValues,
    cells: grid.sections.map(section => section.cells.map(row => row.map(cell => cell.map(item => ({
      uid: item.response.uid, index: item.index, text: item.text, score: scoreOf(item) ?? null,
    }))))),
    ordered: grid.ordered.map(item => [item.response.uid, item.index]),
  };
}
