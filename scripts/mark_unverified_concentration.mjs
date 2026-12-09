import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../catalog/spells/', import.meta.url));
const verified = new Set(['spell.tashas_hideous_laughter', 'spell.flaming_sphere', 'spell.mind_spike']);
let unknown = 0;
for (const name of readdirSync(root).filter(name => name.endsWith('.json'))) {
  const path = join(root, name);
  const spell = JSON.parse(readFileSync(path, 'utf8'));
  if (!spell.source?.startsWith('https://www.dndbeyond.com/spells/')) continue;
  if (verified.has(spell.id)) spell.concentration = true;
  else { delete spell.concentration; unknown++; }
  writeFileSync(path, `${JSON.stringify(spell, null, 2)}\n`);
}
console.log(`${unknown} public spell cards have concentration unset pending source recheck`);
