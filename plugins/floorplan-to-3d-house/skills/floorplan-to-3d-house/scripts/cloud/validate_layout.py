"""Design QA for layout.json, run before showing the 2D plan and again before the 3D build.

Usage (from the project work dir):  python3 validate_layout.py project.json [site3d/layout.json] [--md report.md]
Fidelity checks (schema v3, section 8): wall thicknesses, room areas and dimensions, door hinge / swing side,
pocket sliders, outdoor paths, porches and stairs. They are ERRORS in faithful mode (project.json "mode": "faithful"
or layout meta.mode) and warnings in a redesign.
Exit code 1 if any ERROR. Thresholds are generic good practice, NOT a building-code check: override them in
project.json "qa" and always tell the user that local rules (zoning plan, building code) decide.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fidelity as FD

argv = sys.argv[1:]
flag_vals = {argv[i + 1] for i, a in enumerate(argv[:-1]) if a == '--md'}
args = [a for a in argv if not a.startswith('--') and a not in flag_vals]
P = json.load(open(args[0], encoding='utf-8'))
L = json.load(open(args[1] if len(args) > 1 else 'site3d/layout.json', encoding='utf-8'))
md_out = sys.argv[sys.argv.index('--md') + 1] if '--md' in sys.argv else None
Q = dict(setback_min=P.get('setback_min', 3.0), area_limit=P.get('area_limit'), riser_max=0.18, going_min=0.27,
         blondel=(0.60, 0.66), stair_width_min=0.90, door_min=0.70, front_door_min=0.90, garage_door_min=2.40,
         corridor_min=0.90, bedroom_min_area=9.0, bedroom_min_side=2.40, wc_min_area=2.5, landing_min=0.90,
         headroom_min=2.0, guard_h=1.0, upper_sill_min=0.9,
         room_area_tol=0.05, room_area_tol_pct=0.5, dim_tol=0.01, face_tol=0.02, ref_total_tol_pct=1.0, pocket_wall_min=0.10)
Q.update(P.get('qa', {}))
ERR, WARN, OK = [], [], []


def seg_proj(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]; l2 = dx * dx + dz * dz
    u = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / l2
    return u, (a[0] + u * dx, a[1] + u * dz)


def area(poly):
    return 0.5 * abs(sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly))))


def bbox(poly):
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    return min(xs), min(zs), max(xs), max(zs)


# 1) floor area
tot = sum(b['area'] for b in L['blocks'].values())
if Q['area_limit']:
    (ERR if tot > Q['area_limit'] * 1.005 else OK).append(f'Total floor area {tot:.2f} m² vs limit {Q["area_limit"]} m²')
else:
    OK.append(f'Total floor area {tot:.2f} m² (no limit set)')

# 2) setbacks: nearest building corner to each plot edge
plot = L['plot']
corners = [(x, z) for b in L['blocks'].values() for x, z in ((b['rect'][0], b['rect'][1]), (b['rect'][2], b['rect'][1]), (b['rect'][2], b['rect'][3]), (b['rect'][0], b['rect'][3]))]
for i in range(len(plot)):
    a, b = plot[i - 1], plot[i]
    if math.dist(a, b) < 3: continue
    best = None
    for c in corners:
        u, f = seg_proj(c, a, b)
        if 0.05 < u < 0.95:
            d = math.dist(c, f)
            if best is None or d < best[0]: best = (d, c)
    if best and best[0] < 25:
        (ERR if best[0] < Q['setback_min'] else OK).append(f'Setback {best[0]:.2f} m from corner {best[1]} to plot edge {i} (min {Q["setback_min"]} m)')

# 3) stairs: riser, going, Blondel (2R + G), width, arrival space at the top
for k, st in enumerate(L.get('stairs', [])):
    n = st['n']; rise = abs(st['ytop'] - st['ybot']) / n; run = abs(st['x1'] - st['x0']) / n; w = abs(st['z1'] - st['z0'])
    bl = 2 * rise + run
    (ERR if rise > Q['riser_max'] + 0.01 else OK).append(f'Stair {k}: riser {rise * 100:.1f} cm (max {Q["riser_max"] * 100:.0f})')
    (ERR if run < Q['going_min'] else OK).append(f'Stair {k}: going {run * 100:.1f} cm (min {Q["going_min"] * 100:.0f})')
    (WARN if not Q['blondel'][0] <= bl <= Q['blondel'][1] else OK).append(f'Stair {k}: 2R+G = {bl * 100:.1f} cm (comfort {Q["blondel"][0] * 100:.0f}-{Q["blondel"][1] * 100:.0f})')
    (ERR if w < Q['stair_width_min'] else OK).append(f'Stair {k}: width {w:.2f} m (min {Q["stair_width_min"]})')
    top_x = st['x0'] if st['ytop'] >= st['ybot'] else st['x1']
    land = [f for f in L.get('floors', []) if abs(f['y'] - max(st['ytop'], st['ybot'])) < 0.05
            and bbox(f['poly'])[0] <= top_x - Q['landing_min'] and bbox(f['poly'])[2] >= top_x - 0.01
            and bbox(f['poly'])[1] <= st['z0'] + 0.01 and bbox(f['poly'])[3] >= st['z1'] - 0.01]
    (OK if land else WARN).append(f'Stair {k}: level floor of at least {Q["landing_min"]} m in front of the top step ' + ('found' if land else 'NOT found (check walls at the top)'))

# 4) openings
for w in L['walls']:
    for o in w.get('ops', []):
        k = o['kind']; mn = {'door': Q['door_min'], 'front': Q['front_door_min'], 'garage': Q['garage_door_min']}.get(k)
        if mn and o['w'] < mn - 1e-6:
            ERR.append(f'{k} opening {o["w"]:.2f} m < {mn} m in wall {w.get("tag") or w["a"]}')

# 5) rooms: area / narrowest side by type (names in EN or PT)
def kind(name):
    n = name.lower()
    if any(t in n for t in ('closet', 'roupeiro')): return 'closet'
    if any(t in n for t in ('wc', 'i.s', 'bath', 'banho')): return 'wc'
    if any(t in n for t in ('corr', 'hall', 'landing', 'patamar')): return 'corridor'
    if any(t in n for t in ('bed', 'quarto', 'suite')): return 'bedroom'
    return 'other'
for r in L.get('rooms', []):
    x0, z0, x1, z1 = bbox(r['poly']); side = min(x1 - x0, z1 - z0); a = area(r['poly']); kd = kind(r['name'])
    if kd == 'bedroom':
        (ERR if a < Q['bedroom_min_area'] else OK).append(f'{r["name"]}: {a:.1f} m² (min {Q["bedroom_min_area"]})')
        if side < Q['bedroom_min_side']: WARN.append(f'{r["name"]}: narrowest side {side:.2f} m (< {Q["bedroom_min_side"]})')
    elif kd == 'wc' and a < Q['wc_min_area']:
        ERR.append(f'{r["name"]}: {a:.1f} m² (min {Q["wc_min_area"]})')
    elif kd == 'corridor' and side < Q['corridor_min']:
        ERR.append(f'{r["name"]}: width {side:.2f} m (min {Q["corridor_min"]})')

# 6) trees inside buildings
for t in L.get('trees', []):
    for b in L['blocks'].values():
        x0, z0, x1, z1 = b['rect']
        if x0 - 0.5 < t['x'] < x1 + 0.5 and z0 - 0.5 < t['z'] < z1 + 0.5:
            ERR.append(f'Tree at ({t["x"]}, {t["z"]}) stands in/against "{b["name"]}": move or mark as removed')

# 7) storeys: headroom over stairs, guards at voids / upper terraces, low glazing on upper floors
def in_poly(x, z, poly):
    ins = False
    for i in range(len(poly)):
        (xi, zi), (xj, zj) = poly[i], poly[i - 1]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi: ins = not ins
    return ins


def solid_at(x, z, f):
    return in_poly(x, z, f['poly']) and not any(in_poly(x, z, h) for h in f.get('holes', []))


FLOORS = L.get('floors', [])
for k, st in enumerate(L.get('stairs', [])):
    n = st['n']; rise = (st['ytop'] - st['ybot']) / n; run = (st['x1'] - st['x0']) / n; worst = None
    for i in range(1, n + 1):
        x, top = st['x0'] + (i - 0.5) * run, st['ytop'] - i * rise
        for zc in (st['z0'] + 0.1, (st['z0'] + st['z1']) / 2, st['z1'] - 0.1):
            for f in FLOORS:
                under = f['y'] - 0.35
                if under > top + 0.05 and solid_at(x, zc, f):
                    worst = under - top if worst is None else min(worst, under - top)
    if worst is not None:
        (ERR if worst < Q['headroom_min'] else OK).append(f'Stair {k}: headroom {worst:.2f} m under the slab above (min {Q["headroom_min"]})' + (': enlarge the void or move the stair' if worst < Q['headroom_min'] else ''))


def guarded(x, z, y, walls=True):
    for r in L.get('railings', []):
        if abs(r['y'] - y) < 0.3 and r.get('h', 1.0) >= Q['guard_h'] - 1e-6:
            u, f = seg_proj((x, z), r['a'], r['b'])
            if -0.02 <= u <= 1.02 and math.dist((x, z), f) < 0.3: return True
    for w in (L['walls'] if walls else []):
        if w['y0'] <= y + 0.1 and w['y0'] + w['h'] >= y + Q['guard_h']:
            u, f = seg_proj((x, z), w['a'], w['b'])
            if -0.02 <= u <= 1.02 and math.dist((x, z), f) < w['t'] / 2 + 0.3: return True
    for st in L.get('stairs', []):                    # arrival edge of a stair that tops out on this floor
        if abs(st['ytop'] - y) < 0.05 and st['z0'] - 0.05 <= z <= st['z1'] + 0.05 and abs(x - st['x0']) < 0.3: return True
    return False


def edge_check(poly, y, what):
    bad = 0.0
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]; Ln = math.dist(a, b); m = max(1, int(Ln / 0.25))
        for j in range(m):
            t = (j + 0.5) / m; x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if not guarded(x, z, y): bad += Ln / m
    (WARN if bad > 0.3 else OK).append(f'{what}: ' + (f'{bad:.1f} m of edge without a {Q["guard_h"]:.1f} m guard (add "railings")' if bad > 0.3 else 'edges guarded'))


for f in FLOORS:
    for h in f.get('holes', []):
        edge_check(h, f['y'], f'Void in floor "{f.get("name", "")}" at y {f["y"]:+.2f}')
    if f.get('storey', 0) >= 1 and f.get('mat') == 'terrace':
        edge_check(f['poly'], f['y'], f'Upper terrace "{f.get("name", "")}"')
for w in L['walls']:
    if w.get('storey', 0) < 1: continue
    (ax, az), (bx, bz) = w['a'], w['b']; Ln = math.dist(w['a'], w['b']) or 1; ux, uz = (bx - ax) / Ln, (bz - az) / Ln
    for o in w.get('ops', []):
        cx, cz = ax + ux * (o['o'] + o['w'] / 2), az + uz * (o['o'] + o['w'] / 2)
        both = all(any(abs(f['y'] - w['y0']) < 0.05 and solid_at(cx + s * -uz * 0.6, cz + s * ux * 0.6, f) for f in FLOORS) for s in (1, -1))
        if both: continue                               # opens onto a floor (balcony / terrace) on both sides
        low = o['kind'] in ('slide', 'door_glass', 'door', 'front', 'open') or (o['kind'] == 'window' and o.get('sill', 0) < Q['upper_sill_min'])
        if low and not any(guarded(cx + sx * -uz * 0.2, cz + sx * ux * 0.2, w['y0'], walls=False) for sx in (1, -1)):   # a railing in front or behind
            WARN.append(f'Upper-floor {o["kind"]} {o["w"]:.2f} m in wall {w.get("tag") or w["a"]}: sill {o.get("sill", 0):.2f} m, no balcony floor or railing (needs ≥ {Q["upper_sill_min"]} m sill or a guard)')


# 8) fidelity to the drawing (schema v3)
FAITHFUL = (P.get('mode') or L.get('meta', {}).get('mode')) == 'faithful'
FERR = ERR if FAITHFUL else WARN
meta = L.get('meta', {})
OK.append('Mode: ' + ('faithful (fidelity checks are errors)' if FAITHFUL else 'redesign (fidelity checks are warnings)'))
# 8a) wall thickness: every wall uses a thickness measured on the drawing
wt = meta.get('wall_t')
if wt:
    allowed = sorted({float(v) for k, v in wt.items() if not isinstance(v, list)} | {float(x) for v in wt.values() if isinstance(v, list) for x in v})
    bad = [w for w in L['walls'] if not any(abs(w['t'] - a) <= 0.005 for a in allowed)]
    for w in bad[:12]: FERR.append(f'Wall {w.get("tag") or [w["a"], w["b"]]}: thickness {w["t"]:.3f} m is not one measured on the drawing {allowed}')
    if len(bad) > 12: FERR.append(f'... and {len(bad) - 12} more walls with an unmeasured thickness')
    if not bad: OK.append(f'Wall thickness: all {len(L["walls"])} walls use the measured thicknesses {allowed}')
elif FAITHFUL:
    FERR.append('meta.wall_t missing: measure the wall thicknesses on the drawing (scripts/cloud/measure_pdf.py, the cotas) and set e.g. {"ext": 0.35, "int": [0.15]}')

# 8b) rooms: area and dimensions as written on the drawing; edges on wall faces (inside dimensions)
def face_hit(a, b):
    """True if segment a-b lies on a wall face (centreline +- t/2) or along an 'open' opening / open edge."""
    mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; ln = math.dist(a, b)
    for w in L['walls']:
        A, U, N, Lw = FD.frame(w)
        if abs(abs(U[0] * (b[0] - a[0]) + U[1] * (b[1] - a[1])) - ln) > 0.01: continue        # not parallel
        u = (mx - A[0]) * U[0] + (mz - A[1]) * U[1]; v = (mx - A[0]) * N[0] + (mz - A[1]) * N[1]
        if -0.02 <= u <= Lw + 0.02 and abs(abs(v) - w['t'] / 2) <= Q['face_tol']: return True
    return False
for r in L.get('rooms', []):
    pa = FD.area(r['poly']); ref = r.get('area_ref'); nm = r['name']
    x0, z0, x1, z1 = FD.bbox(r['poly'])
    if r.get('area') is not None and abs(r['area'] - pa) > 0.005:
        FERR.append(f'{nm}: typed area {r["area"]:.2f} m² ≠ polygon {pa:.2f} m² — the label must come from the geometry (drop "area" or fix the polygon)')
    if ref is None:
        if FAITHFUL and not r.get('no_ref'): FERR.append(f'{nm}: no area_ref (area written on the drawing); polygon gives {pa:.2f} m²')
    else:
        tol = max(Q['room_area_tol'], ref * Q['room_area_tol_pct'] / 100)
        (FERR if abs(pa - ref) > tol else OK).append(f'{nm}: polygon {pa:.2f} m² vs drawing {ref:.2f} m² (Δ {pa - ref:+.2f}, tolerance ±{tol:.2f})' +
            (f' — inside {x1 - x0:.2f} × {z1 - z0:.2f} m: re-read the cotas (wall faces, thickness, recesses)' if abs(pa - ref) > tol else ''))
    if r.get('dims_ref'):
        dw, dd = r['dims_ref']; got = sorted((round(x1 - x0, 3), round(z1 - z0, 3))); want = sorted((dw, dd))
        (FERR if any(abs(g - w_) > Q['dim_tol'] for g, w_ in zip(got, want)) else OK).append(f'{nm}: inside {got[0]:.2f} × {got[1]:.2f} m vs cotas {want[0]:.2f} × {want[1]:.2f} m')
    off = []
    for i in range(len(r['poly']) if FAITHFUL else 0):
        a, b = r['poly'][i - 1], r['poly'][i]
        if math.dist(a, b) < 0.05 or i in r.get('open_edges', []): continue
        if not face_hit(a, b): off.append(f'({a[0]:.2f}, {a[1]:.2f})→({b[0]:.2f}, {b[1]:.2f})')
    if off: FERR.append(f'{nm}: edge(s) {", ".join(off)} not on a wall face — room polygons follow the inside faces (centreline ± t/2); mark open-plan edges with "open_edges" (edge i = poly[i-1]→poly[i])')
# 8c) doors: hinge jamb and swing side as drawn; pocket sliders fit in a solid stretch of wall
nd = npk = 0; _guess = []
for w in L['walls']:
    _, _, _, Lw = FD.frame(w); tag = w.get('tag') or [w['a'], w['b']]
    ops = sorted(w.get('ops', []), key=lambda o: o['o'])
    for o in ops:
        if o['kind'] in ('door', 'front') or (o['kind'] == 'door_glass' and ('hinge' in o or 'side' in o)):
            g = FD.door_geom(w, o); nd += 1
            if not g['ok'] and (FAITHFUL or not g['err'].startswith('missing')): FERR.append(f'{o["kind"]} {o["w"]:.2f} m at o={o["o"]:.2f} in wall {tag}: {g["err"]} (read the arc on the drawing)')
            elif not g['ok']: _guess.append(o)
        if o['kind'] in FD.POCKET_KINDS or 'pocket' in o:
            g = FD.pocket_geom(w, o); npk += 1
            if not g['ok']: FERR.append(f'{o["kind"]} at o={o["o"]:.2f} in wall {tag}: {g["err"]}'); continue
            for c0, c1 in g['cavities']:
                clash = [p for p in ops if p is not o and p['o'] < c1 - 0.01 and p['o'] + p['w'] > c0 + 0.01]
                if c0 < -0.01 or c1 > Lw + 0.01 or clash:
                    FERR.append(f'Pocket {o["kind"]} {o["w"]:.2f} m in wall {tag}: the leaf needs {c1 - c0:.2f} m of solid wall at {c0:.2f}–{c1:.2f} m, ' + ('beyond the wall end' if not clash else f'which overlaps the {clash[0]["kind"]} at {clash[0]["o"]:.2f}'))
            if w['t'] < Q['pocket_wall_min']: FERR.append(f'Pocket {o["kind"]} in wall {tag}: wall {w["t"]:.2f} m is thinner than a pocket frame ({Q["pocket_wall_min"]} m)')
if _guess: WARN.append(f'{len(_guess)} door(s) without hinge/side: the plan guesses the swing (room side, hinge at the start); set them to fix the swing')
if nd - len(_guess): OK.append(f'Doors: {nd - len(_guess)} hinged leaves with a hinge jamb and swing side')
if npk: OK.append(f'Pocket sliders: {npk} checked for wall space')
# 8d) outdoor elements and the drawing's totals
for k, st in enumerate(L.get('ext_stairs', [])):
    d_ = FD.stair_dims(st); nm = st.get('name', f'outdoor stair {k}')
    if st.get('up') not in FD.COMPASS: FERR.append(f'{nm}: "up" must be n, s, e or w'); continue
    (ERR if d_['rise'] > Q['riser_max'] + 0.01 else OK).append(f'{nm}: riser {d_["rise"] * 100:.1f} cm (max {Q["riser_max"] * 100:.0f})')
    (ERR if d_['going'] < Q['going_min'] else OK).append(f'{nm}: going {d_["going"] * 100:.1f} cm (min {Q["going_min"] * 100:.0f})')
for p in L.get('porches', []):
    if p.get('area_ref') is not None:
        pa = FD.area(p['poly']); tol = max(Q['room_area_tol'], p['area_ref'] * Q['room_area_tol_pct'] / 100)
        (FERR if abs(pa - p['area_ref']) > tol else OK).append(f'Porch "{p.get("name", "")}": {pa:.2f} m² vs drawing {p["area_ref"]:.2f} m²')
def _sum(of):
    if of == 'paths': return sum(FD.area(p['poly']) for p in L.get('paths', []))
    if of == 'porches': return sum(FD.area(p['poly']) for p in L.get('porches', []))
    if of == 'ext_stairs': return sum((s['rect'][2] - s['rect'][0]) * (s['rect'][3] - s['rect'][1]) for s in L.get('ext_stairs', []))
    if of == 'blocks': return sum(b['area'] for b in L['blocks'].values())
    if of.startswith('blocks:'): return sum(L['blocks'][i]['area'] for i in of[7:].split(',') if i in L['blocks'])
    if of.startswith('zones:'): return sum(FD.area(q) for z in of[6:].split(',') for q in L.get('zones', {}).get(z, []))
    return None
for lab, ref in (meta.get('ref_areas') or {}).items():
    v, of = (ref['value'], ref.get('of')) if isinstance(ref, dict) else (ref, None)
    got = _sum(of) if of else None
    if got is None: WARN.append(f'Drawing total "{lab}" {v} m²: no "of" to compare with (paths, porches, ext_stairs, blocks[:ids], zones:<name>)'); continue
    tol = v * Q['ref_total_tol_pct'] / 100
    (FERR if abs(got - v) > max(tol, 0.05) else OK).append(f'Drawing total "{lab}": model {got:.2f} m² vs drawing {v:.2f} m² ({of})')
if FAITHFUL:
    for key, what in (('paths', 'passeios / paths'), ('porches', 'alpendres / porches'), ('ext_stairs', 'outdoor stairs')):
        if not L.get(key) and not meta.get('absent', {}).get(key):
            WARN.append(f'No {what} in the layout: draw every one on the drawing, or set meta.absent.{key} = true if there are none')

# furniture: nothing in a door swing, in front of a low window / sliding door / front door, or blocking an opening
def _block_at(x, z):
    for b in L.get('blocks', {}).values():
        x0, z0, x1, z1 = b['rect']
        if x0 - 0.05 <= x <= x1 + 0.05 and z0 - 0.05 <= z <= z1 + 0.05: return b
_zones = []
for w in L['walls']:
    (ax, az), (bx, bz) = w['a'], w['b']; Lw = math.dist(w['a'], w['b'])
    if Lw < 1e-6: continue
    ux, uz = (bx - ax) / Lw, (bz - az) / Lw; nx, nz = -uz, ux; t = w.get('t', 0.2)
    for o in w.get('ops', []):
        s0, e0, k = o['o'], o['o'] + o['w'], o['kind']; mid = s0 + o['w'] / 2
        sides = [sg for sg in (1, -1) if (lambda b: b and not any(k in b['name'].lower() for k in ('alpendre', 'porch', 'terrace', 'terraço')))(_block_at(ax + ux * mid + nx * sg * 0.6, az + uz * mid + nz * sg * 0.6))]
        g = FD.door_geom(w, o) if k in ('door', 'front') else None
        if g and g['ok'] and k == 'door': depth, use, what = g['leaf'], [g['side']], 'in a door swing'
        elif k == 'door': depth, use, what = o['w'], [1 if 1 in sides or not sides else -1], 'in a door swing'
        elif k in ('window', 'slide', 'door_glass', 'front'):
            if o.get('sill', 0) >= 1.4: continue
            depth, use, what = (1.1, [g['side']] if g and g['ok'] else sides or [1], 'in the front-door swing') if k == 'front' else (0.5, sides or [1], 'in front of a ' + ('window' if k == 'window' else 'glazed door'))
        elif k == 'open': depth, use, what = 0.6, [1, -1], 'in an opening'
        else: continue
        for sg in use:
            pts = [(ax + ux * u + nx * sg * v, az + uz * u + nz * sg * v) for u in (s0, e0) for v in (t / 2, t / 2 + depth)]
            _zones.append(((min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)), w.get('y0', 0), k, o, what))
_bad = 0
for fu in L.get('furniture', []):
    if fu.get('mat') == 'rug' or fu.get('h', 0) < 0.06: continue
    fb = fu['b']
    for (r, y0, k, o, what) in _zones:
        if abs(fu.get('y0', 0) - y0) > 0.35: continue
        if not (fb[0] < r[2] - 0.02 and r[0] < fb[2] - 0.02 and fb[1] < r[3] - 0.02 and r[1] < fb[3] - 0.02): continue
        if k == 'window' and fu.get('h', 0) <= o.get('sill', 0) - 0.1 and any(n in fu.get('name', '').lower() for n in ('bancada', 'counter', 'máquinas', 'sink')): continue
        _bad += 1; WARN.append(f'Furniture "{fu.get("name") or fu.get("mat")}" {fu["b"]} is {what} ({o["kind"]} {o["w"]} m)')
if L.get('furniture') and not _bad: OK.append('Furniture: clear of door swings and low windows')

lines = [f'# Layout QA — {P.get("name", "")}', '', f'{len(ERR)} error(s), {len(WARN)} warning(s), {len(OK)} check(s) passed.',
         '', '_Generic good-practice thresholds, not a building-code check._', '']
for title, items in (('Errors', ERR), ('Warnings', WARN), ('Passed', OK)):
    if items: lines += [f'## {title}'] + [f'- {x}' for x in items] + ['']
report = '\n'.join(lines)
print(report)
if md_out: open(md_out, 'w', encoding='utf-8').write(report)
sys.exit(1 if ERR else 0)
