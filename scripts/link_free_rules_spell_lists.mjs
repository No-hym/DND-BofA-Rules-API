import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../catalog/', import.meta.url));
const spells = readdirSync(join(root, 'spells')).filter(name => name.endsWith('.json'))
  .map(name => JSON.parse(readFileSync(join(root, 'spells', name), 'utf8')))
  .filter(spell => spell.source?.startsWith('https://www.dndbeyond.com/sources/dnd/br-2024/spell-descriptions') || ['spell.tashas_hideous_laughter', 'spell.flaming_sphere', 'spell.mind_spike'].includes(spell.id));
for (const name of readdirSync(join(root, 'classes')).filter(name => name.endsWith('.json'))) {
  const path = join(root, 'classes', name);
  const characterClass = JSON.parse(readFileSync(path, 'utf8'));
  if (characterClass.id === 'class.artificer') continue;
  const selected = spells.filter(spell => spell.class_ids?.includes(characterClass.id));
  if (!selected.length) continue;
  const listId = `spell_list.${name.slice(0, -5)}_free_rules_2024`;
  const listPath = join(root, 'spell_lists', `${listId.slice('spell_list.'.length)}.json`);
  const list = {
    id: listId,
    name: { ru: `Заклинания ${characterClass.name.ru} — открытые правила 2024`, en: `${characterClass.name.en} spells — Free Rules 2024` },
    description: { ru: 'Часть списка класса, опубликованная в открытых правилах 2024 года. Дополнительные официальные книги учитываются отдельно.', en: 'The portion of the class list published in the 2024 Free Rules. Other official books are tracked separately.' },
    source: 'https://www.dndbeyond.com/sources/dnd/br-2024/character-classes',
    class_ids: [characterClass.id], spell_ids: selected.map(spell => spell.id).sort(),
    levels: [...new Set(selected.map(spell => spell.level))].sort((a, b) => a - b),
  };
  writeFileSync(listPath, `${JSON.stringify(list, null, 2)}\n`);
  characterClass.spell_list_ids = [...new Set([...(characterClass.spell_list_ids ?? []), listId])];
  if (characterClass.spellcasting) characterClass.spellcasting.spell_list_ids = [...new Set([...(characterClass.spellcasting.spell_list_ids ?? []), listId])];
  writeFileSync(path, `${JSON.stringify(characterClass, null, 2)}\n`);
}
