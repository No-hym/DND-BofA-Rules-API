import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../catalog/', import.meta.url));
const grants = {
  'lineages/elf_drow': [[1, 'dancing_lights'], [3, 'faerie_fire'], [5, 'darkness']],
  'lineages/elf_high': [[1, 'prestidigitation'], [3, 'detect_magic'], [5, 'misty_step']],
  'lineages/elf_wood': [[1, 'druidcraft'], [3, 'longstrider'], [5, 'pass_without_trace']],
  'lineages/gnome_forest': [[1, 'minor_illusion'], [1, 'speak_with_animals']],
  'lineages/gnome_rock': [[1, 'mending'], [1, 'prestidigitation']],
  'lineages/tiefling_abyssal': [[1, 'poison_spray'], [3, 'ray_of_sickness'], [5, 'hold_person']],
  'lineages/tiefling_chthonic': [[1, 'chill_touch'], [3, 'false_life'], [5, 'ray_of_enfeeblement']],
  'lineages/tiefling_infernal': [[1, 'fire_bolt'], [3, 'hellish_rebuke'], [5, 'darkness']],
  'species/tiefling': [[1, 'thaumaturgy']],
};
for (const [owner, options] of Object.entries(grants)) {
  const path = join(root, `${owner}.json`);
  const object = JSON.parse(readFileSync(path, 'utf8'));
  const newGrants = options.map(([level, slug]) => {
    const spell_id = `spell.${slug}`;
    const spell = JSON.parse(readFileSync(join(root, 'spells', `${slug}.json`), 'utf8'));
    if (spell.id !== spell_id) throw new Error(`Missing ${spell_id}`);
    return { spell_id, unlock_level: level, mode: level === 1 && spell.level === 0 ? 'known' : 'prepared', allow_spell_slots: level > 1 };
  });
  object.spell_grants = newGrants;
  writeFileSync(path, `${JSON.stringify(object, null, 2)}\n`);
}
