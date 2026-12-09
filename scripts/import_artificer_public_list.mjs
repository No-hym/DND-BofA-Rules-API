import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const source = 'https://www.dndbeyond.com/spells/class/252717-artificer';
const response = await fetch(source);
if (!response.ok) throw new Error(`Official Artificer list returned HTTP ${response.status}`);
const html = await response.text();
const decode = value => value.replace(/&#x27;|&#39;|&apos;/g, "'").replace(/&amp;/g, '&').replace(/&nbsp;/g, ' ').trim();
const plain = value => decode(value.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' '));
const slug = name => name.normalize('NFKD').replace(/['’]/g, '').replace(/[^a-zA-Z0-9]+/g, '_').replace(/^_|_$/g, '').toLowerCase();
const chunks = html.split('<div class="info" data-isopen="false"').slice(1);
const rows = [];
for (const chunk of chunks) {
  const head = chunk.slice(0, chunk.indexOf('row spell-cast-time'));
  if (/class="badge-label"[^>]*>\s*Legacy/.test(head)) continue;
  const link = /<a href="(\/spells\/[^\"]+)" class="link">([^<]+)<\/a>/.exec(head);
  const levelText = /<div class="row spell-level">\s*<span>([^<]+)<\/span>/.exec(head)?.[1];
  const school = /<div class="school ([a-z]+)"/.exec(head)?.[1];
  const field = label => plain(new RegExp(`<div class="row spell-${label}">([\\s\\S]*?)<\\/div>`).exec(chunk)?.[1] ?? '');
  if (!link || !levelText || !school) throw new Error('Unrecognized spell in Artificer listing');
  const name = decode(link[2]);
  const level = levelText === 'Cantrip' ? 0 : Number.parseInt(levelText, 10);
  if (!Number.isInteger(level) || level > 5) throw new Error(`Unexpected Artificer spell level: ${name}: ${levelText}`);
  rows.push({ name, id: `spell.${slug(name)}`, level, school, url: `https://www.dndbeyond.com${link[1]}`, cast: field('cast-time'), duration: field('duration'), range: field('range'), ritual: /class="i-ritual"/.test(head), concentration: /i-concentration/.test(head), components: plain(head.slice(head.indexOf('</a>'))).match(/\b[VSM](?:,\s*[VSM])*\b/)?.[0] ?? '' });
}
if (rows.length < 100 || new Set(rows.map(row => row.id)).size !== rows.length) throw new Error(`Unexpected Artificer list: ${rows.length} entries or duplicate IDs`);
console.log(`Parsed ${rows.length} current Artificer spells; excluded ${chunks.length - rows.length} Legacy entries`);
if (process.argv.includes('--write')) {
  const ids = [];
  let created = 0;
  for (const row of rows) {
    ids.push(row.id);
    const path = join(root, 'catalog', 'spells', `${row.id.slice(6)}.json`);
    if (existsSync(path)) {
      const current = JSON.parse(readFileSync(path, 'utf8'));
      if (current.id !== row.id) throw new Error(`Spell ID collision: ${row.name}`);
      current.class_ids = [...new Set([...(current.class_ids ?? []), 'class.artificer'])];
      if (current.source === row.url) current.concentration = row.concentration;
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
      class_ids: ['class.artificer'],
      components: { verbal: /\bV\b/.test(row.components), somatic: /\bS\b/.test(row.components) },
      automation_mode: 'manual',
    };
    writeFileSync(path, `${JSON.stringify(spell, null, 2)}\n`);
  }
  const list = {
    id: 'spell_list.artificer_public', name: { ru: 'Заклинания Изобретателя — официальный открытый список', en: 'Artificer spells — official public list' },
    description: { ru: 'Текущие записи официального списка класса без пометки Legacy; страница может включать заклинания из разных книг.', en: 'Current entries on the official class list, excluding Legacy; the page may include spells from multiple books.' },
    source, class_ids: ['class.artificer'], spell_ids: ids,
  };
  writeFileSync(join(root, 'catalog', 'spell_lists', 'artificer_public.json'), `${JSON.stringify(list, null, 2)}\n`);
  const classPath = join(root, 'catalog', 'classes', 'artificer.json');
  const artificer = JSON.parse(readFileSync(classPath, 'utf8'));
  artificer.spell_list_ids = [list.id];
  artificer.spellcasting.spell_list_ids = [list.id];
  writeFileSync(classPath, `${JSON.stringify(artificer, null, 2)}\n`);
  console.log(`Created ${created} additional spell cards`);
}
