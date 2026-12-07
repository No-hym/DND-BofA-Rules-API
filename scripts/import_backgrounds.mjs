#!/usr/bin/env node
// Import the concise background index supplied as a Markdown file.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const input = process.argv[2] ?? path.join(root, 'research', 'DND_BACKGROUNDS_MASTER_CATALOG.md');
const content = fs.readFileSync(input, 'utf8');
const output = path.join(root, 'catalog', 'backgrounds');
const attributes = new Map([
  ['Сила', 'str'], ['Ловкость', 'dex'], ['Телосложение', 'con'],
  ['Интеллект', 'int'], ['Мудрость', 'wis'], ['Харизма', 'cha'],
]);
const normalize = value => value.toLowerCase().replace(/[’‘]/g, "'").replace(/[^a-z0-9]+/g, ' ').trim();
const feats = new Map();
for (const file of fs.readdirSync(path.join(root, 'catalog', 'feats'))) {
  if (!file.endsWith('.json')) continue;
  const feat = JSON.parse(fs.readFileSync(path.join(root, 'catalog', 'feats', file), 'utf8'));
  feats.set(normalize(feat.name.en), feat.id);
}
const sections = [...content.matchAll(/^### \[([^\]]+)\]\((https:\/\/[^)]+)\)\s*\n([\s\S]*?)(?=^### |^## |$(?![\s\S]))/gm)];
if (sections.length !== 133) throw new Error(`Expected 133 backgrounds, found ${sections.length}`);
const unmatched = [];
const seen = new Set();
fs.mkdirSync(output, { recursive: true });
for (const [, name, sourceUrl, body] of sections) {
  const line = label => {
    const escaped = label.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return body.match(new RegExp(`^- \\*\\*${escaped}:\\*\\* (.+)$`, 'm'))?.[1]?.trim();
  };
  const summary = body.split(/\n/).map(s => s.trim()).find(s => s && !s.startsWith('- **'));
  const abilityText = line('Повышаемые характеристики');
  const featText = line('Черта');
  const book = line('Источник');
  if (!summary || !abilityText || !featText || !book) throw new Error(`Incomplete entry: ${name}`);
  const slug = normalize(name).replace(/ /g, '_');
  if (seen.has(slug)) throw new Error(`Duplicate background: ${name}`);
  seen.add(slug);
  const legacy = line('Особенность исходной редакции');
  const old = Boolean(legacy);
  const background = {
    id: `background.${slug}`,
    name: { ru: name, en: name },
    summary_ru: summary,
    source: book,
    source_url: sourceUrl,
    edition: old ? 2014 : 2024,
    ability_score_any: old,
    ability_score_increase_rule: 'two_plus_one_or_three_ones',
    feat_rule_ru: featText,
    automation_mode: 'manual',
  };
  if (old) background.legacy_feature = legacy;
  else {
    background.ability_score_options = abilityText.split(',').map(s => {
      const value = attributes.get(s.trim());
      if (!value) throw new Error(`Unknown ability ${s} for ${name}`);
      return value;
    });
    if (background.ability_score_options.length !== 3) throw new Error(`Expected three abilities for ${name}`);
  }
  if (/Любая черта происхождения/.test(featText)) background.feat_choice_category = 'origin';
  else if (/^любая черта Тёмного дара/i.test(featText)) background.feat_choice_category = 'dark_gift';
  else if (/Любая черта Планарного договора/.test(featText)) background.feat_choice_category = 'planar_pact';
  else {
    const english = featText.match(/\((.+)\)$/)?.[1];
    if (!english) throw new Error(`Cannot parse feat for ${name}: ${featText}`);
    let candidates = english.split(/\s+\/\s+|\s+or\s+/i).map(s => s.trim());
    if (candidates.some(s => /Dark Gift feat of your choice/i.test(s))) {
      background.feat_choice_category = 'dark_gift';
      candidates = candidates.filter(s => !/Dark Gift feat of your choice/i.test(s));
    }
    const ids = candidates.map(candidate => {
      const base = candidate.replace(/\s*\([^()]*\)$/, '');
      const id = feats.get(normalize(base));
      if (!id) unmatched.push(`${name}: ${candidate}`);
      return id;
    }).filter(Boolean);
    if (ids.length === 1 && !background.feat_choice_category) background.feat_id = ids[0];
    else if (ids.length) background.feat_options = [...new Set(ids)];
  }
  fs.writeFileSync(path.join(output, `${slug}.json`), JSON.stringify(background, null, 2) + '\n', 'utf8');
}
console.log(`Imported ${sections.length} backgrounds (${sections.filter(s => s[3].includes('Особенность исходной редакции')).length} legacy).`);
if (unmatched.length) console.log(`Unmatched feats:\n${unmatched.join('\n')}`);
