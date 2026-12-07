#!/usr/bin/env node
// Import the user-provided Russian feat index without inventing rules text.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const source = path.join(root, 'research', 'DND_FEATS_MASTER_CATALOG.md');
const dest = path.join(root, 'catalog', 'feats');
const categories = {
  'Черта происхождения': 'origin', 'Расовая черта': 'racial',
  'Общая черта': 'general', 'Эпический дар': 'epic_boon',
  'Боевой стиль': 'fighting_style', 'Драконья метка': 'dragonmark',
  'Тёмный дар': 'dark_gift', 'Планарный договор': 'planar_pact',
};
const slug = name => name.normalize('NFKD').replace(/[^\x00-\x7F]/g, '')
  .toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const present = text => text !== '—' && text !== '-' && text !== '';

const expected = new Map();
const rows = [];
let category = null;
for (const [index, line] of fs.readFileSync(source, 'utf8').replace(/^\uFEFF/, '').split(/\r?\n/).entries()) {
  const heading = /^## (.+?) \((\d+)\)$/.exec(line);
  if (heading) {
    category = categories[heading[1]];
    if (!category) throw new Error(`Unknown category at line ${index + 1}`);
    expected.set(category, Number(heading[2]));
    continue;
  }
  if (!category || !line.startsWith('| ') || line.startsWith('| Название')) continue;
  const cells = line.split(/(?<!\\)\|/).slice(1, -1).map(x => x.trim().replaceAll('\\|', '|'));
  if (cells.length !== 9) throw new Error(`Expected 9 columns at line ${index + 1}: ${cells.length}`);
  const [ru, en, summary, edition, level, species, prerequisites, sourceName, link] = cells;
  const url = /^\[[^\]]+\]\((https:\/\/[^)]+)\)$/.exec(link)?.[1];
  if (!url || !['2014', '2024'].includes(edition)) throw new Error(`Invalid source at line ${index + 1}`);
  rows.push({ ru, en, summary, edition: Number(edition), level, species,
    prerequisites, sourceName, url, category });
}
const actual = new Map([...expected.keys()].map(cat => [cat, rows.filter(row => row.category === cat).length]));
if (rows.length !== 269 || [...expected].some(([cat, count]) => actual.get(cat) !== count)) {
  throw new Error(`Catalog counts differ: ${JSON.stringify([...actual])}`);
}
if (new Set(rows.map(row => row.en.toLowerCase())).size !== rows.length) throw new Error('Duplicate names');

const existing = new Map();
for (const name of fs.readdirSync(dest).filter(name => name.endsWith('.json'))) {
  const file = path.join(dest, name);
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  const key = data.name.en.toLowerCase();
  if (existing.has(key)) throw new Error(`Duplicate existing feat: ${key}`);
  existing.set(key, { file, data });
}
const used = new Set();
for (const row of rows) {
  const old = existing.get(row.en.toLowerCase());
  const file = old?.file ?? path.join(dest, `${slug(row.en)}.json`);
  if (used.has(file)) throw new Error(`Filename collision: ${file}`);
  used.add(file);
  const data = old?.data ?? {
    id: `feat.${slug(row.en).replaceAll('-', '_')}`,
    name: { ru: row.ru, en: row.en },
    category: row.category,
    requirements: [],
    tags: [`source_category:${row.category}`],
    automation_mode: 'manual',
    is_homebrew: false,
    is_active: true,
  };
  data.name.ru = row.ru;
  if (data.category !== row.category && !data.tags?.includes(`theme:${data.category}`)) {
    data.tags = [...(data.tags ?? []), `theme:${data.category}`];
  }
  data.category = row.category;
  if (!data.description) delete data.repeatable;
  data.source_category = row.category;
  data.edition = row.edition;
  if (present(row.level)) {
    data.source_minimum_level = Number(row.level);
    if (!old) {
      const epic = row.category === 'epic_boon';
      data.requirements.push({ requirement_type: epic ? 'class_level' : 'character_level',
        ...(epic ? { target: 'any' } : {}), operator: '>=', value: epic ? 20 : Number(row.level) });
    }
  }
  if (present(row.species)) data.species_prerequisite_text = row.species;
  if (present(row.prerequisites)) data.prerequisite_text = row.prerequisites;
  data.catalog_summary_ru = row.summary.replace(/\s*†$/, '');
  data.summary_needs_source_check = row.summary.includes('†');
  data.source_url = row.url;
  data.catalog_source = row.sourceName;
  if (!old) data.source = `${row.sourceName}: ${row.url}`;
  fs.writeFileSync(file, JSON.stringify(data, null, 2) + '\n', 'utf8');
}
if (used.size !== 269) throw new Error('Missing imported feats');
console.log(`Imported ${used.size} feats (${existing.size} existing records preserved).`);
