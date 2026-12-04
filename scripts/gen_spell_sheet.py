import json, re
from pathlib import Path
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics, ttfonts
from reportlab.lib.utils import simpleSplit

ROOT = Path(r'C:\Users\Savva\Projects\DND-BofA-Rules-API')
TEMPLATE = r'C:\Users\Savva\Downloads\dnd-bofa-spells.pdf'
OUT = ROOT / 'dist' / 'dnd-bofa-spell-sheet-ru.pdf'

pdfmetrics.registerFont(ttfonts.TTFont('Arial', r'C:\Windows\Fonts\arial.ttf'))
pdfmetrics.registerFont(ttfonts.TTFont('ArialBold', r'C:\Windows\Fonts\arialbd.ttf'))

def load_table(name):
    d = json.loads((ROOT / 'ruleset' / f'{name}.json').read_text(encoding='utf-8'))
    return {e['id']: e['name']['ru'] for e in d['entries']}

schools = load_table('spell_schools')
action_types = load_table('action_types')
attrs = load_table('attributes')
area_shapes = load_table('area_shapes')

DUR_UNITS = {'instantaneous': 'Мгновенно', 'rounds': 'раунд', 'seconds': 'сек.', 'minutes': 'мин.',
             'hours': 'ч', 'days': 'дн.', 'short_rest': 'короткий отдых', 'long_rest': 'долгий отдых',
             'condition': 'до снятия', 'permanent': 'постоянно'}

def fmt_duration(dur):
    if not dur:
        return 'Мгновенно'
    u = dur['unit']
    a = dur.get('amount')
    if u == 'instantaneous':
        return 'Мгновенно'
    if u in ('short_rest', 'long_rest', 'condition', 'permanent'):
        return DUR_UNITS[u]
    return f"{a} {DUR_UNITS[u]}" if a else DUR_UNITS[u]

def fmt_field(kind, spell):
    d = spell['data']; act = d.get('action', {}); tgt = act.get('target') or {}
    if kind == 'name':
        return spell['name']['ru']
    if kind == 'level':
        return '0' if d['level'] == 0 else str(d['level'])
    if kind == 'school':
        return schools.get(d['school'], d['school'])
    if kind == 'casting_time':
        ct = d.get('casting_time')
        if ct and ct.get('unit') != 'instantaneous':
            return fmt_duration(ct)
        return action_types.get(act.get('type', 'action'), act.get('type', 'action'))
    if kind == 'range':
        r = tgt.get('range')
        if r is None:
            return '—'
        return (f"{r:g} м" if r == int(r) else f"{r:g} м")
    if kind == 'duration':
        base = fmt_duration(act.get('duration'))
        flags = []
        if d.get('concentration'):
            flags.append('конц.')
        if d.get('ritual'):
            flags.append('ритуал')
        return base + (' · ' + ', '.join(flags)) if flags else base
    if kind == 'target':
        if not tgt:
            return '—'
        area = tgt.get('area')
        if area:
            return f"{area_shapes.get(area['shape'], area['shape'])} {area['size']:g} м"
        return {'self': 'Себя', 'creature': 'Существо', 'object': 'Предмет', 'area': 'Область'}.get(tgt.get('kind'), tgt.get('kind', ''))
    if kind == 'check':
        if 'attack' in act:
            return 'Атака'
        st = act.get('saving_throw')
        if st:
            return f"Спасбросок {attrs.get(st['attribute'], st['attribute'])}"
        return '—'
    return ''

def fit_single(c, text, rect, font, size, bold=False):
    f = 'ArialBold' if bold else 'Arial'
    w = rect[2] - rect[0]
    while size > 4 and pdfmetrics.stringWidth(text, f, size) > w:
        size -= 0.5
    h = rect[3] - rect[1]
    y = rect[1] + (h - size) / 2 + size * 0.72
    c.setFont(f, size)
    c.drawString(rect[0] + 1, y, text)

def draw_short(c, text, rect):
    w = rect[2] - rect[0] - 2
    lines = simpleSplit(text, 'Arial', 7.8, w)
    if len(lines) > 4:
        lines = lines[:4]
        lines[-1] = lines[-1].rstrip() + '…'
    top = rect[3]
    leading = 10.4
    c.setFont('Arial', 7.8)
    for i, ln in enumerate(lines):
        c.drawString(rect[0] + 1, top - leading * (i + 1) + 1, ln)

# ---- extract field rects from template ----
reader = PdfReader(TEMPLATE)
tpage = reader.pages[0]
pw, ph = float(tpage.mediabox.width), float(tpage.mediabox.height)
rects = {}
for a in tpage.get('/Annots'):
    a = a.get_object()
    t = str(a.get('/T'))
    m = re.match(r'spell_(\d+)_(\w+)', t)
    if m:
        rects.setdefault(int(m.group(1)), {})[m.group(2)] = [float(x) for x in a.get('/Rect')]

# ---- load spells sorted by level then name ----
spells = []
for f in sorted((ROOT / 'catalog' / 'spells').glob('*.json')):
    s = json.loads(f.read_text(encoding='utf-8'))
    spells.append(s)
spells.sort(key=lambda s: (s['data']['level'], s['name']['ru']))

CARDS = 12
pages = [spells[i:i + CARDS] for i in range(0, len(spells), CARDS)]

overlay_path = ROOT / '_overlay.pdf'
c = canvas.Canvas(str(overlay_path), pagesize=(pw, ph))
for pi, chunk in enumerate(pages):
    for ci, spell in enumerate(chunk):
        card = ci + 1
        r = rects[card]
        for kind in ['name', 'level', 'school', 'casting_time', 'range', 'duration', 'target', 'check']:
            fit_single(c, fmt_field(kind, spell), r[kind], 'Arial', 8.5 if kind == 'name' else 7.0, bold=(kind == 'name'))
        draw_short(c, spell['data']['short_description']['ru'], r['short_description'])
    if pi < len(pages) - 1:
        c.showPage()
c.save()

# ---- merge overlays onto template copies ----
writer = PdfWriter()
overlay_reader = PdfReader(str(overlay_path))
for i in range(len(pages)):
    tmp = PdfWriter(clone_from=TEMPLATE)
    tmp.pages[0].merge_page(overlay_reader.pages[i])
    writer.add_page(tmp.pages[0])
with open(OUT, 'wb') as f:
    writer.write(f)
overlay_path.unlink()
print(f"wrote {OUT}: {len(pages)} pages for {len(spells)} spells")
