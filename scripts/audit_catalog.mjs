import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const root = new URL('../catalog/', import.meta.url).pathname.replace(/^\/(?:[A-Za-z]:)/, match => match.slice(1));
const objects = [];
for (const kind of readdirSync(root)) {
  const directory = join(root, kind);
  try {
    for (const file of readdirSync(directory).filter(name => name.endsWith('.json'))) {
      const path = join(directory, file);
      objects.push({ path, kind, value: JSON.parse(readFileSync(path, 'utf8')) });
    }
  } catch { /* non-directory entries */ }
}
const ids = new Map(objects.map(row => [row.value.id, row]));
const duplicates = objects.filter(row => objects.filter(other => other.value.id === row.value.id).length > 1).map(row => row.path);
const missing = [];
const incoming = new Map();
function references(value, owner, key = '') {
  if (Array.isArray(value)) return value.forEach(entry => references(entry, owner, key));
  if (value && typeof value === 'object') return Object.entries(value).forEach(([name, entry]) => references(entry, owner, name));
  if (typeof value !== 'string' || !/^([a-z_]+)\.[a-z0-9_.-]+$/.test(value) || !/_id(s)?$/.test(key)) return;
  if (!ids.has(value)) missing.push({ owner, key, target: value });
  else incoming.set(value, [...(incoming.get(value) ?? []), owner]);
}
for (const row of objects) references(row.value, row.value.id);
const counts = Object.fromEntries([...new Set(objects.map(row => row.kind))].sort().map(kind => [kind, objects.filter(row => row.kind === kind).length]));
const legacyWithReplacement = objects.filter(row => row.kind === 'species' && /_2014$/.test(row.value.id) && ids.has(row.value.id.replace(/_2014$/, ''))).map(row => ({ id: row.value.id, replacement: row.value.id.replace(/_2014$/, ''), incoming: incoming.get(row.value.id) ?? [] }));
console.log(JSON.stringify({ counts, duplicates, missing, legacyWithReplacement }, null, 2));
