import { writeFileSync, existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const source = 'https://www.dndbeyond.com/sources/dnd/br-2024/spell-descriptions';
const response = await fetch(source);
if (!response.ok) throw new Error(`Official source returned HTTP ${response.status}`);
const html = await response.text();
const clean = value => value.replace(/<[^>]*>/g, '').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&#39;/g, "'").trim();
const pattern = /<h3 class="compendium-hr[^>]* id="([^"]+)"[^>]*>([\s\S]*?)<\/h3>\s*<p[^>]*><em>([\s\S]*?)<\/em><\/p>\s*<div class="spell-components"[^>]*>([\s\S]*?)<\/div>/g;
const classes = new Set(['Artificer', 'Bard', 'Cleric', 'Druid', 'Paladin', 'Ranger', 'Sorcerer', 'Warlock', 'Wizard']);
const rows = [];
for (const match of html.matchAll(pattern)) {
  const name = clean(match[2]);
  const metadata = clean(match[3]);
  const cantrip = /^(\w+) Cantrip(?: \(([^)]+)\))?/.exec(metadata);
  const ranked = /^Level (\d+) (\w+)(?: \(([^)]+)\))?/.exec(metadata);
  if (!cantrip && !ranked) throw new Error(`Unrecognized spell metadata: ${name}: ${metadata}`);
  const school = (cantrip?.[1] ?? ranked[2]).toLowerCase();
  const level = cantrip ? 0 : Number(ranked[1]);
  const class_ids = (cantrip?.[2] ?? ranked?.[3] ?? '').split(',').map(value => value.trim()).filter(value => classes.has(value)).map(value => `class.${value.toLowerCase()}`);
  const line = label => clean(new RegExp(`<strong>${label}:<\\/strong>([\\s\\S]*?)<\\/p>`).exec(match[4])?.[1] ?? '');
  const cast = line('Casting Time');
  const durationText = line('Duration');
  const rangeText = line('Range');
  const componentsText = line('Components');
  const slug = name.normalize('NFKD').replace(/['’]/g, '').replace(/[^a-zA-Z0-9]+/g, '_').replace(/^_|_$/g, '').toLowerCase();
  const unit = /Instantaneous/i.test(durationText) ? 'instantaneous' : /Minute/i.test(durationText) ? 'minute' : /Hour/i.test(durationText) ? 'hour' : /Day/i.test(durationText) ? 'day' : /Round/i.test(durationText) ? 'round' : 'special';
  const amount = Number.parseInt(durationText, 10);
  const activation_type = /Bonus Action/i.test(cast) ? 'bonus_action' : /Reaction/i.test(cast) ? 'reaction' : /Action/i.test(cast) ? 'action' : 'special';
  const summary = `Заклинание ${level === 0 ? 'заговор' : `${level} уровня`} школы ${school}. Время: ${cast}; дистанция: ${rangeText}; длительность: ${durationText}. Подробные правила — в официальном источнике.`;
  const item = {
    id: `spell.${slug}`, name: { ru: name, en: name },
    description: { ru: summary, en: `${metadata}. Casting time: ${cast}; range: ${rangeText}; duration: ${durationText}. See the official source for full rules.` },
    source: `${source}#${match[1]}`, level, school, spell_types: ['unclassified'],
    casting_time: { unit: activation_type === 'special' ? 'special' : activation_type }, activation_type,
    duration: { unit, ...(Number.isInteger(amount) && unit !== 'instantaneous' ? { amount } : {}) },
    concentration: /Concentration/i.test(durationText), ritual: /Ritual/i.test(metadata) || /Ritual/i.test(cast), class_ids,
    components: { verbal: /\bV\b/.test(componentsText), somatic: /\bS\b/.test(componentsText) },
    automation_mode: 'manual',
  };
  rows.push(item);
}
if (rows.length < 300) throw new Error(`Expected at least 300 spells, parsed ${rows.length}`);
const ids = new Set(rows.map(row => row.id));
if (ids.size !== rows.length) throw new Error('Duplicate spell IDs in official source');
console.log(`Parsed ${rows.length} official Free Rules spells`);
if (process.argv.includes('--write')) {
  for (const row of rows) {
    const path = join(root, 'catalog', 'spells', `${row.id.slice(6)}.json`);
    if (existsSync(path)) {
      const current = JSON.parse(readFileSync(path, 'utf8'));
      if (['spell.tashas_hideous_laughter', 'spell.flaming_sphere', 'spell.mind_spike'].includes(row.id) && current.source?.startsWith('https://www.dndbeyond.com/spells/')) continue;
      if (current.id !== row.id || !current.source?.startsWith(source)) throw new Error(`Refusing to overwrite ${path}`);
      row.class_ids = [...new Set([...row.class_ids, ...(current.class_ids ?? [])])];
    }
    writeFileSync(path, `${JSON.stringify(row, null, 2)}\n`);
  }
}
process.exit(0);
