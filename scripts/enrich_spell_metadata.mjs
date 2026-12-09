import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../catalog/spells/', import.meta.url));
let ranges = 0;
let castingTimes = 0;
let durations = 0;
for (const name of readdirSync(root).filter(name => name.endsWith('.json'))) {
  const path = join(root, name);
  const spell = JSON.parse(readFileSync(path, 'utf8'));
  const summary = spell.description?.en ?? '';
  const range = /range:\s*([^;]+);/i.exec(summary)?.[1]?.trim();
  const feet = /^(\d[\d,]*)\s*(?:feet|ft\.?)(?:\b|\s|$)/i.exec(range ?? '');
  const miles = /^(\d[\d,]*)\s*miles?\b/i.exec(range ?? '');
  if (!spell.range && (feet || miles)) {
    spell.range = { normal: Number((feet?.[1] ?? miles?.[1]).replaceAll(',', '')) * (miles ? 5280 : 1) };
    ranges++;
  }
  const cast = /casting time:\s*([^;]+);/i.exec(summary)?.[1]?.trim();
  const time = /^(\d+)\s+(minutes?|hours?|days?|rounds?)\b/i.exec(cast ?? '');
  if (spell.casting_time?.unit === 'special' && time) {
    const unit = time[2].toLowerCase().replace(/s$/, '');
    spell.casting_time = { unit, amount: Number(time[1]) };
    castingTimes++;
  }
  const durationText = /duration:\s*([^.;]+(?:\.[^;]*)?)(?:;|\. See the official|$)/i.exec(summary)?.[1]?.trim() ?? '';
  const durationAmount = /\b(\d+)\s+(?:rounds?|minutes?|hours?|days?)\b/i.exec(durationText);
  if (spell.duration && spell.duration.unit !== 'instantaneous' && spell.duration.amount === undefined && durationAmount) {
    spell.duration.amount = Number(durationAmount[1]);
    durations++;
  }
  writeFileSync(path, `${JSON.stringify(spell, null, 2)}\n`);
}
console.log(`Filled ${ranges} numeric ranges, ${castingTimes} extended casting times, ${durations} duration amounts`);
