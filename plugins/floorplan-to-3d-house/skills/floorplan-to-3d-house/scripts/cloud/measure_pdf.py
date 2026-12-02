"""Measure a vector plan PDF: dimension texts (cotas), room labels with their written areas, and wall thicknesses.

Usage:
    python3 measure_pdf.py plan.pdf <scale> <out.json> [--origin OX OY | --site site3d/site.json] [--page N]
                           [--wall-fill "0.6,0.6,0.6"] [--box x0 y0 x1 y1]

- Coordinates are scene metres (x east = right of the sheet, z south = down the sheet) from the origin in PDF points
  (bottom-up, the same origin as extract3d.py / site.meta.origin_pt). Without an origin: the sheet's bottom-left corner.
- `dims`: every number with two decimals (1.10, 3.60, 27.30) with its position and direction ('h' or 'v').
  Numbers >= 20 are flagged `level` (floor levels such as 32.00), three decimals are spot heights and are skipped.
- `rooms`: a NAME (upper case) paired with the area written under it (`10.80m²`) -> use as `rooms[].area_ref`.
- `totals`: label/value pairs from the legend (Habitação 190,85 m², Passeios 63 m², Alpendres 40,55 m²) -> `meta.ref_areas`.
- `wall_thickness`: thickness peaks measured on the wall poché (filled polygons), from run lengths across the fill on a
  1 cm grid, per fill colour. The dimension texts that repeat a peak (0.35) confirm it. -> `meta.wall_t`.
Also writes <out>.md, a short readable summary. Measures; never invents: anything missing stays missing."""
import sys, json, math, re, collections, os
import pdfplumber
import numpy as np
from PIL import Image, ImageDraw

a = sys.argv[1:]
if len(a) < 3: sys.exit(__doc__)
SRC, SCALE, OUT = a[0], float(str(a[1]).split(':')[-1]), a[2]
opt = lambda k, n=1: a[a.index(k) + 1: a.index(k) + 1 + n] if k in a else None
K = 25.4 / 72 * SCALE / 1000                      # pt -> m
page = pdfplumber.open(SRC).pages[int((opt('--page') or ['1'])[0]) - 1]
PH = float(page.height)
if opt('--origin', 2): OX, OY = map(float, opt('--origin', 2))
elif opt('--site'): OX, OY = json.load(open(opt('--site')[0]))['meta']['origin_pt']
else: OX, OY = 0.0, 0.0
BOX = list(map(float, opt('--box', 4))) if opt('--box', 4) else None    # pt, bottom-up: only measure inside
M = lambda x, y: (round((x - OX) * K, 3), round(-(y - OY) * K, 3))
inbox = lambda x, y: BOX is None or (BOX[0] <= x <= BOX[2] and BOX[1] <= y <= BOX[3])

# ---------- text runs (rotated text included: group chars by direction and baseline) ----------
chars = []
for c in page.chars:
    m = c.get('matrix') or (1, 0, 0, 1, 0, 0)
    ang = round(math.degrees(math.atan2(m[1], m[0])) / 5) * 5 % 360
    chars.append(dict(t=c['text'], x0=c['x0'], x1=c['x1'], y0=PH - c['bottom'], y1=PH - c['top'], ang=ang,
                      x=(c['x0'] + c['x1']) / 2, y=PH - (c['top'] + c['bottom']) / 2))
words, by_ang = [], collections.defaultdict(list)
for c in chars: by_ang[c['ang']].append(c)
for ang, cs in by_ang.items():
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang)); nx, ny = -uy, ux
    for c in cs:
        us = [x * ux + y * uy for x in (c['x0'], c['x1']) for y in (c['y0'], c['y1'])]
        vs = [x * nx + y * ny for x in (c['x0'], c['x1']) for y in (c['y0'], c['y1'])]
        c['u0'], c['u1'], c['v0'], c['v1'] = min(us), max(us), min(vs), max(vs); c['h'] = max(c['v1'] - c['v0'], 0.3)
    cs.sort(key=lambda c: (c['v0'] + c['v1']) / 2)
    lines = []                                        # same baseline band
    for c in cs:
        vm = (c['v0'] + c['v1']) / 2
        for ln in lines:
            if abs(ln['v'] - vm) < 0.3 * max(ln['h'], c['h']) and abs(ln['h'] - c['h']) < 0.35 * max(ln['h'], c['h']): ln['cs'].append(c); break
        else: lines.append(dict(v=vm, h=c['h'], cs=[c]))
    for ln in lines:
        cs2 = sorted(ln['cs'], key=lambda c: c['u0']); grp = [cs2[0]]
        for p, c in zip(cs2, cs2[1:]):
            if c['u0'] - p['u1'] > 0.45 * ln['h']: words.append((ang, grp)); grp = []
            grp.append(c)
        words.append((ang, grp))
for ang, cs in words:
    for c in cs: c['size'] = c['h']
W = []
for ang, cs in words:
    t = ''.join(c['t'] for c in cs).strip()
    if not t: continue
    x = sum(c['x'] for c in cs) / len(cs); y = sum(c['y'] for c in cs) / len(cs)
    if not inbox(x, y): continue
    W.append(dict(text=t, x=x, y=y, ang=ang, size=cs[0]['size'], dir='h' if ang in (0, 180) else 'v' if ang in (90, 270) else 'r'))

# ---------- dimensions ----------
dims = []
for w in W:
    if re.fullmatch(r'\d{1,3}[.,]\d{2}', w['text']):
        v = float(w['text'].replace(',', '.'))
        x, z = M(w['x'], w['y'])
        dims.append(dict(value=v, x=x, z=z, dir=w['dir'], level=v >= 20, pt=[round(w['x'], 1), round(w['y'], 1)]))

# ---------- rooms: NAME above an area ----------
AREA = re.compile(r'^(\d+[.,]\d{1,2})\s*m[²2]$')
num_m2 = lambda s: float(s.replace(' ', '').replace('.', '').replace(',', '.')) if (',' in s or re.search(r'\.\d{3}$', s)) else float(s)
areas = []
for w in W:
    m_ = AREA.match(w['text'])
    if not m_ and re.fullmatch(r'\d+[.,]\d{2}', w['text']) and any(o['text'] in ('m²', 'm2') and abs(o['y'] - w['y']) < 0.6 * w['size'] and 0 < o['x'] - w['x'] < 4 * w['size'] for o in W):
        m_ = re.match(r'(.*)', w['text'])
    if m_: areas.append((float(m_.group(1).replace(',', '.')), w))
NAME = re.compile(r"[A-ZÁÀÂÃÉÊÍÓÔÕÚÇ][A-ZÁÀÂÃÉÊÍÓÔÕÚÇ.\s+/&-]{1,40}")
names = [w for w in W if w['dir'] == 'h' and NAME.fullmatch(w['text']) and not re.search(r'\d', w['text'])]
rooms, used = [], set()
for v, w in sorted(areas, key=lambda t: -t[1]['y']):
    cand = [n for n in names if id(n) not in used and 0 < n['y'] - w['y'] < 3.0 * w['size'] and abs(n['x'] - w['x']) < 5 * w['size']]
    if not cand: rooms.append(dict(name='?', area_ref=v, x=M(w['x'], w['y'])[0], z=M(w['x'], w['y'])[1], note='no name found above the area')); continue
    best = min(cand, key=lambda n: (n['y'] - w['y']) + 2 * abs(n['x'] - w['x']))
    used.add(id(best)); x, z = M(w['x'], w['y'])
    rooms.append(dict(name=re.sub(r'\s+', ' ', best['text']).strip(), area_ref=v, x=x, z=z))

# ---------- legend totals: "<value> m²" with a label to its right on the same line ----------
totals = []
TOT = re.compile(r'^(\d{1,3}(?:[.\s]\d{3})*(?:,\d{1,2})?|\d+[.,]\d{1,2}|\d+)\s*m[²2]$')
for w in W:
    m_ = TOT.match(w['text'])
    if w['dir'] != 'h' or not m_: continue
    lab = sorted([o for o in W if o['dir'] == 'h' and abs(o['y'] - w['y']) < w['size'] * 0.6 and 0 < o['x'] - w['x'] < w['size'] * 15
                  and re.search(r'[A-Za-zÀ-ú]{3}', o['text'])], key=lambda o: o['x'])
    if not lab: continue
    totals.append(dict(label=re.sub(r'(?<=\w) (?=\w\b)|(?<=\b\w) (?=\w)', '', lab[0]['text']), value=num_m2(m_.group(1))))

# ---------- wall thickness from the poché ----------
R = 0.01                                             # m per pixel
def rgb(c):
    c = tuple(c or (0,))
    if len(c) == 1: c = c * 3
    return tuple(round(v, 2) for v in c[:3])
fills = collections.defaultdict(list)
for o in page.layout._objs if hasattr(page.layout, '_objs') else []:
    if not getattr(o, 'fill', False): continue
    col = rgb(getattr(o, 'non_stroking_color', None))
    pts = getattr(o, 'pts', None)
    if not pts or len(pts) < 3: continue
    P_ = [(x, y) for x, y in ((p[0], PH - p[1]) for p in pts)]           # pdfminer pts are top-down in pdfplumber
    if not all(inbox(*p) for p in P_): continue
    fills[col].append(P_)
want = opt('--wall-fill')
want = tuple(round(float(v), 2) for v in want[0].split(',')) if want else None
thick = {}
for col, polys in fills.items():
    if col in ((1.0, 1.0, 1.0),) or (want and col != want) or len(polys) < 4: continue
    xs = [p[0] for q in polys for p in q]; ys = [p[1] for q in polys for p in q]
    x0, y0 = min(xs), min(ys); wpx = int((max(xs) - x0) * K / R) + 2; hpx = int((max(ys) - y0) * K / R) + 2
    if wpx * hpx > 60_000_000 or wpx * hpx < 100: continue
    im = Image.new('1', (wpx, hpx), 0); d = ImageDraw.Draw(im)
    for q in polys: d.polygon([((x - x0) * K / R, (max(ys) - y) * K / R) for x, y in q], fill=1)
    A = np.array(im, dtype=np.uint8)
    hist = collections.Counter()
    for arr in (A, A.T):
        for row in arr:
            if not row.any(): continue
            dif = np.diff(np.concatenate(([0], row, [0])).astype(np.int8))
            st, en = np.where(dif == 1)[0], np.where(dif == -1)[0]
            for L_ in (en - st):
                if 4 <= L_ <= 60: hist[int(L_)] += 1                     # 4–60 cm runs across a wall
    if not hist: continue
    tot = sum(hist.values()); peaks = []
    for L_, n in sorted(hist.items()):  # peaks; t_est removes the ~1 px the raster adds
        if n >= 0.08 * tot and n >= max(hist.get(L_ - 1, 0), hist.get(L_ + 1, 0)) and n >= 0.25 * max(hist.values()):
            peaks.append(dict(t=round(L_ * R, 2), share=round(n / tot, 2)))
    for pk in peaks:                                 # the 1 cm raster adds about a pixel: snap to a written dimension
        near = [d['value'] for d in dims if not d['level'] and abs(d['value'] - pk['t']) <= 0.015]
        pk['t_est'] = round(round((pk['t'] - R) / 0.005) * 0.005, 3)
        near = [d['value'] for d in dims if not d['level'] and abs(d['value'] - pk['t_est']) <= 0.01]
        if near: pk['t_cota'] = near[0]
    if peaks: thick[str(col)] = dict(polygons=len(polys), peaks=peaks)
rooms = [r for r in rooms if not (r['name'] == '?' and any(abs(t['value'] - r['area_ref']) < 0.005 for t in totals))]   # legend values
small = collections.Counter(d['value'] for d in dims if d['value'] <= 0.5 and not d['level'])

res = dict(source=os.path.basename(SRC), scale=f'1:{SCALE:g}', origin_pt=[OX, OY], units='m, scene axes x right/east, z down/south',
           dims=dims, rooms=rooms, totals=totals, wall_thickness=thick,
           small_dims=sorted(([v, n] for v, n in small.items()), key=lambda t: -t[1]))
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
md = [f'# Measurements — {res["source"]} ({res["scale"]})', '',
      f'- Dimension texts: {sum(not d["level"] for d in dims)} (+ {sum(d["level"] for d in dims)} levels)',
      '- Small dimensions (wall thickness candidates): ' + ', '.join(f'{v:.2f} ×{n}' for v, n in res['small_dims'][:6]),
      '- Wall poché thickness peaks: ' + ('; '.join(f'fill {c} ({v["polygons"]} polygons): ' + ', '.join(f'{p["t_est"]:.3f} m ({p["share"]:.0%})' + (f' = cota {p["t_cota"]:.2f}' if 't_cota' in p else '') for p in v['peaks']) for c, v in thick.items()) or 'none found (raster or unfilled walls: read the dimensions)'),
      '', '| Room (drawing) | Area written (m²) |', '|---|---|'] + [f'| {r["name"]} | {r["area_ref"]:.2f} |' for r in rooms]
if totals: md += ['', '| Legend total | m² |', '|---|---|'] + [f'| {t["label"]} | {t["value"]:.2f} |' for t in totals]
open(os.path.splitext(OUT)[0] + '.md', 'w', encoding='utf-8').write('\n'.join(md) + '\n')
print(json.dumps(dict(dims=len(dims), rooms=len(rooms), totals=len(totals), wall_thickness=thick, small_dims=res['small_dims'][:6]), ensure_ascii=False))
