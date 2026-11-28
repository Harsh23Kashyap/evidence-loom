import { readFileSync, writeFileSync } from 'node:fs';
import { fromChainForge, toChainForge, nativeGrid } from '../src/chainforge.mjs';

const [inputPath, outputPath] = process.argv.slice(2);
if (!inputPath || !outputPath) throw new Error('Provide explicit private input and output paths');
const inputs = JSON.parse(readFileSync(inputPath, 'utf8'));
const output = inputs.map(input => {
  const trace = fromChainForge(input.responses, input.stringTable);
  const roundTrip = toChainForge(JSON.parse(JSON.stringify(trace)));
  return {
    name: input.name, canonical: fromChainForge(roundTrip),
    grid: nativeGrid(roundTrip, input.rowAxis),
  };
});
writeFileSync(outputPath, JSON.stringify(output));
