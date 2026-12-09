import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const classes = [['bard', 1], ['cleric', 2], ['druid', 3], ['paladin', 4], ['ranger', 5], ['sorcerer', 6], ['warlock', 7], ['wizard', 8]];
const decode = value => value.replace(/&#x27;|&#39;|&apos;/g, "'").replace(/&amp;/g, '&').replace(/&nbsp;/g, ' ').trim();
const plain = value => decode(value.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' '));
const slug = name => name.normalize('NFKD').replace(/['’]/g, '').replace(/[^a-zA-Z0-9]+/g, '_').replace(/^_|_$/g, '').toLowerCase();
const all = new Map();
const lists = [];

for (const [className, classNumber] of classes) {
  const source = `https://www.dndbeyond.com/spells/class/${classNumber}-${className}`;
  const response = await fetch(source);
  if (!response.ok) throw new Error(`${className} list returned HTTP ${response.status}`);
  const html = await response.text();
  const chunks = html.split('<div class="info" data-isopen="false"').slice(1);
  const ids = [];
  for (const chunk of chunks) {
    const head = chunk.slice(0, chunk.indexOf('row spell-cast-time'));
    if (/class="badge-label"[^>]*>\s*Legacy/.test(head)) continue;
    const link = /<a href="(\/spells\/[^\"]+)" class="link">([^<]+)<\/a>/.exec(head);
    const levelText = /<div class="row spell-level">\s*<span>([^<]+)<\/span>/.exec(head)?.[1];
    const school = /<div class="school ([a-z]+)"/.exec(head)?.[1];
    const field = label => plain(new RegExp(`<div class="row spell-${label}">([\\s\\S]*?)<\\/div>`).exec(chunk)?.[1] ?? '');
    if (!link || !levelText || !school) throw new Error(`Unrecognized ${className} spell listing`);
    const name = decode(link[2]);
    const level = levelText === 'Cantrip' ? 0 : Number.parseInt(levelText, 10);
    if (!Number.isInteger(level) || level > 9) throw new Error(`Unexpected level: ${name}: ${levelText}`);
    const id = `spell.${slug(name)}`;
    const row = { id, name, level, school, url: `https://www.dndbeyond.com${link[1]}`, cast: field('cast-time'), duration: field('duration'), range: field('range'), ritual: /class="i-ritual"/.test(head), concentration: /i-concentration/.test(head), components: plain(head.slice(head.indexOf('</a>'))).match(/\b[VSM](?:,\s*[VSM])*\b/)?.[0] ?? '', class_ids: [`class.${className}`] };
    const prior = all.get(id);
    if (prior) {
      if (prior.name !== row.name || prior.level !== row.level || prior.school !== row.school) throw new Error(`Conflicting public spell: ${name}`);
      prior.class_ids.push(...row.class_ids);
    } else all.set(id, row);
    ids.push(id);
  }
  if (ids.length < 50 || new Set(ids).size !== ids.length) throw new Error(`Unexpected ${className} list: ${ids.length} entries`);
  lists.push({ className, source, ids, capped: chunks.length === 500 });
  console.log(`${className}: ${ids.length} current spells, ${chunks.length - ids.length} Legacy${chunks.length === 500 ? ' (500-row cap possible)' : ''}`);
}
console.log(`${all.size} distinct public spells across eight classes`);
const conflicts = [...all.values()].filter(row => {
  const path = join(root, 'catalog', 'spells', `${row.id.slice(6)}.json`);
  if (!existsSync(path)) return false;
  const current = JSON.parse(readFileSync(path, 'utf8'));
  return current.id !== row.id || current.level !== row.level || current.school !== row.school;
});
console.log('Metadata conflicts:', conflicts.map(row => ({ name: row.name, level: row.level, school: row.school, concentration: row.concentration, url: row.url })));
const correctedIds = new Set(['spell.tashas_hideous_laughter', 'spell.flaming_sphere', 'spell.mind_spike']);
if (conflicts.some(row => !correctedIds.has(row.id))) throw new Error('Unreviewed metadata conflict');

if (process.argv.includes('--write')) {
  let created = 0;
  for (const row of all.values()) {
    const path = join(root, 'catalog', 'spells', `${row.id.slice(6)}.json`);
    if (existsSync(path)) {
      const current = JSON.parse(readFileSync(path, 'utf8'));
      if (current.id !== row.id) throw new Error(`Spell collision: ${row.name}`);
      if (current.source === row.url) current.concentration = row.concentration;
      if (correctedIds.has(row.id)) {
        current.level = row.level;
        current.school = row.school;
        current.source = row.url;
        current.description = { ru: `Заклинание ${row.level} уровня школы ${row.school}. Время: ${row.cast}; дистанция: ${row.range}; длительность: ${row.duration}. Подробные правила — в официальном источнике.`, en: `Level ${row.level} ${row.school}. Casting time: ${row.cast}; range: ${row.range}; duration: ${row.duration}. See the official source for full rules.` };
        current.concentration = row.concentration;
        current.ritual = row.ritual;
        current.duration = { unit: /Minute/i.test(row.duration) ? 'minute' : /Hour/i.test(row.duration) ? 'hour' : 'special', amount: Number.parseInt(row.duration, 10) || 1 };
        current.class_ids = [...new Set([...row.class_ids, ...(current.class_ids?.includes('class.artificer') ? ['class.artificer'] : [])])].sort();
      } else current.class_ids = [...new Set([...(current.class_ids ?? []), ...row.class_ids])].sort();
      writeFileSync(path, `${JSON.stringify(current, null, 2)}\n`);
      continue;
    }
    created++;
    const unit = /Instantaneous/i.test(row.duration) ? 'instantaneous' : /Minute/i.test(row.duration) ? 'minute' : /Hour/i.test(row.duration) ? 'hour' : /Day/i.test(row.duration) ? 'day' : /Round/i.test(row.duration) ? 'round' : 'special';
    const amount = Number.parseInt(row.duration, 10);
    const activation_type = /Bonus Action/i.test(row.cast) ? 'bonus_action' : /Reaction/i.test(row.cast) ? 'reaction' : /Action/i.test(row.cast) ? 'action' : 'special';
    const spell = {
      id: row.id, name: { ru: row.name, en: row.name },
      description: { ru: `Заклинание ${row.level === 0 ? 'заговор' : `${row.level} уровня`} школы ${row.school}. Время: ${row.cast}; дистанция: ${row.range}; длительность: ${row.duration}. Подробные правила — в официальном источнике.`, en: `${row.level === 0 ? 'Cantrip' : `Level ${row.level}`} ${row.school}. Casting time: ${row.cast}; range: ${row.range}; duration: ${row.duration}. See the official source for full rules.` },
      source: row.url, level: row.level, school: row.school, spell_types: ['unclassified'],
      casting_time: { unit: activation_type }, activation_type,
      duration: { unit, ...(Number.isInteger(amount) && unit !== 'instantaneous' ? { amount } : {}) },
      concentration: row.concentration, ritual: row.ritual,
      class_ids: [...new Set(row.class_ids)].sort(),
      components: { verbal: /\bV\b/.test(row.components), somatic: /\bS\b/.test(row.components) },
      automation_mode: 'manual',
    };
    writeFileSync(path, `${JSON.stringify(spell, null, 2)}\n`);
  }
  for (const list of lists) {
    const id = `spell_list.${list.className}_public`;
    const card = {
      id, name: { ru: `Заклинания ${list.className} — официальный открытый список`, en: `${list.className} spells — official public list` },
      description: { ru: `Открыто видимые актуальные записи официальной страницы класса, без пометки Legacy.${list.capped ? ' Страница выдала ровно 500 строк; список может быть обрезан.' : ''}`, en: `Visible current entries on the official class page, excluding Legacy.${list.capped ? ' The page returned exactly 500 rows and might be truncated.' : ''}` },
      source: list.source, class_ids: [`class.${list.className}`], spell_ids: list.ids,
    };
    writeFileSync(join(root, 'catalog', 'spell_lists', `${list.className}_public.json`), `${JSON.stringify(card, null, 2)}\n`);
    const classPath = join(root, 'catalog', 'classes', `${list.className}.json`);
    const characterClass = JSON.parse(readFileSync(classPath, 'utf8'));
    characterClass.spell_list_ids = [...new Set([...(characterClass.spell_list_ids ?? []), id])];
    characterClass.spellcasting.spell_list_ids = [...new Set([...(characterClass.spellcasting.spell_list_ids ?? []), id])];
    writeFileSync(classPath, `${JSON.stringify(characterClass, null, 2)}\n`);
  }
  console.log(`Created ${created} additional spell cards`);
}
