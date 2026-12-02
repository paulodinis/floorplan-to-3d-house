"""Shared geometry for the fidelity rules (layout schema v3): door hinge and swing side, pocket (into-the-wall) sliders,
outdoor paths / porches / outdoor stairs, room areas. Used by validate_layout.py, plan2d.py, plan2d_simple.py and
build_page.py (which expands the outdoor elements into floor slabs for the 3D page, the GLB and Blender).

Compass letters are SCENE / SHEET directions (n = up the sheet = -z, s = +z, e = +x, w = -x), not true north."""
import copy, math

COMPASS = {'n': (0.0, -1.0), 's': (0.0, 1.0), 'e': (1.0, 0.0), 'w': (-1.0, 0.0)}
HINGED = ('door', 'front', 'door_glass')          # leaves that swing (need hinge + side)
POCKET_KINDS = ('pocket',)                        # opaque leaf that slides into the wall
SLIDERS = ('slide', 'window', 'door_glass', 'pocket')   # kinds that may carry `pocket`


def area(poly):
    return 0.5 * abs(sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly))))


def bbox(poly):
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    return min(xs), min(zs), max(xs), max(zs)


def frame(w):
    """wall axis: a, unit U along a->b, left normal N = (-uz, ux), length."""
    (ax, az), (bx, bz) = w['a'], w['b']; Lw = math.hypot(bx - ax, bz - az) or 1e-9
    ux, uz = (bx - ax) / Lw, (bz - az) / Lw
    return (ax, az), (ux, uz), (-uz, ux), Lw


def _dot(a, b): return a[0] * b[0] + a[1] * b[1]


def door_geom(w, o):
    """-> dict(hinges=[u, ...] along the wall, side=+1/-1 along N, leaf=width of one leaf, ok=bool, err=str|None).
    `hinge`: compass letter of the jamb holding the hinges (along the wall axis); `side`: compass letter of the side the
    leaf opens into (across the wall). `leaves: 2` = double door, hinges on both jambs (then `hinge` may be omitted)."""
    _, U, N, _ = frame(w); s, e = o['o'], o['o'] + o['w']; n = int(o.get('leaves', 1))
    side, hinge = o.get('side'), o.get('hinge')
    if side is None or (hinge is None and n == 1):
        return dict(ok=False, err='missing ' + ' and '.join(k for k, v in (('hinge', hinge if n == 1 else 1), ('side', side)) if v is None))
    if side not in COMPASS or (hinge is not None and hinge not in COMPASS):
        return dict(ok=False, err=f'hinge/side must be n, s, e or w (got {hinge!r}, {side!r})')
    sd = _dot(COMPASS[side], N)
    if abs(sd) < 0.5: return dict(ok=False, err=f'side "{side}" runs along the wall: it must point across it')
    if n == 2: return dict(ok=True, err=None, hinges=[s, e], side=1 if sd > 0 else -1, leaf=(e - s) / 2, leaves=2)
    hd = _dot(COMPASS[hinge], U)
    if abs(hd) < 0.5: return dict(ok=False, err=f'hinge "{hinge}" points across the wall: it must name one end of the opening')
    return dict(ok=True, err=None, hinges=[e if hd > 0 else s], side=1 if sd > 0 else -1, leaf=e - s, leaves=1)


def pocket_geom(w, o):
    """-> dict(cavities=[(u0, u1)], leaf=..., ok, err). `pocket`: compass letter the leaf slides towards (into the wall
    beyond that jamb), or 'both' for a bi-parting pair (half the width into each side). Kind 'pocket' requires it."""
    p = o.get('pocket')
    if p is None: return dict(ok=o['kind'] not in POCKET_KINDS, err='kind "pocket" needs "pocket": n|s|e|w|both', cavities=[])
    _, U, N, Lw = frame(w); s, e = o['o'], o['o'] + o['w']
    if p == 'both': cav = [(s - o['w'] / 2, s), (e, e + o['w'] / 2)]; leaf = o['w'] / 2
    elif p in COMPASS:
        d = _dot(COMPASS[p], U)
        if abs(d) < 0.5: return dict(ok=False, err=f'pocket "{p}" points across the wall', cavities=[])
        cav = [(e, e + o['w'])] if d > 0 else [(s - o['w'], s)]; leaf = o['w']
    else: return dict(ok=False, err=f'pocket must be n, s, e, w or both (got {p!r})', cavities=[])
    return dict(ok=True, err=None, cavities=cav, leaf=leaf, wall_len=Lw)


def stair_treads(st):
    """outdoor stair {rect, up, ybot, ytop, n} -> [(x0, z0, x1, z1, y_top_of_tread)], lowest first. The rect is split
    into n equal treads along `up`; tread i (1..n) has its top at ybot + i * riser, the last one at ytop."""
    x0, z0, x1, z1 = st['rect']; n = int(st['n']); up = st['up']; out = []
    for i in range(n):
        f0, f1 = i / n, (i + 1) / n; y = st['ybot'] + (st['ytop'] - st['ybot']) * (i + 1) / n
        if up == 'e': r = (x0 + (x1 - x0) * f0, z0, x0 + (x1 - x0) * f1, z1)
        elif up == 'w': r = (x1 - (x1 - x0) * f1, z0, x1 - (x1 - x0) * f0, z1)
        elif up == 's': r = (x0, z0 + (z1 - z0) * f0, x1, z0 + (z1 - z0) * f1)
        else: r = (x0, z1 - (z1 - z0) * f1, x1, z1 - (z1 - z0) * f0)
        out.append((*r, y))
    return out


def stair_dims(st):
    x0, z0, x1, z1 = st['rect']; along = (x1 - x0) if st['up'] in ('e', 'w') else (z1 - z0); width = (z1 - z0) if st['up'] in ('e', 'w') else (x1 - x0)
    n = int(st['n']); return dict(rise=abs(st['ytop'] - st['ybot']) / n, going=along / n, width=width)


def rect_poly(r): return [[r[0], r[1]], [r[2], r[1]], [r[2], r[3]], [r[0], r[3]]]


def expand(L):
    """copy of the layout with paths, porches and outdoor stairs turned into floor slabs (3D page, GLB, Blender)."""
    X = copy.deepcopy(L); X.setdefault('floors', [])
    for p in L.get('paths', []):
        X['floors'].append(dict(poly=p['poly'], y=p['y'], mat=p.get('mat', 'stone_floor'), name=p.get('name', 'path'), storey=p.get('storey', 0), outdoor=True))
    for p in L.get('porches', []):
        X['floors'].append(dict(poly=p['poly'], y=p['y'], mat=p.get('mat', 'terrace'), name=p.get('name', 'porch'), storey=p.get('storey', 0), outdoor=True))
    for k, st in enumerate(L.get('ext_stairs', [])):
        for i, (a, b, c, d, y) in enumerate(stair_treads(st)):
            X['floors'].append(dict(poly=rect_poly((a, b, c, d)), y=round(y, 4), mat=st.get('mat', 'stone_floor'), name=f'{st.get("name", "stair")} {i + 1}', storey=st.get('storey', 0), outdoor=True, step=True))
    return X


def wall_ends(L):
    """[(ext_a, ext_b)] per wall: at an L corner (two walls ending on the same point) the centreline-to-centreline walls
    leave the corner square empty; the first of the two walls (in file order) is lengthened by the other's half
    thickness so the poché is closed (only one, so no faces overlap in 3D). T-junctions need nothing."""
    walls = L.get('walls', []); out = [[0.0, 0.0] for _ in walls]; done = set()
    for i, w in enumerate(walls):
        for k, p in enumerate((w['a'], w['b'])):
            for j, v in enumerate(walls):
                if j == i or abs(v.get('y0', 0) - w.get('y0', 0)) > 0.05 or int(v.get('storey', 0)) != int(w.get('storey', 0)): continue
                for kk, q in enumerate((v['a'], v['b'])):
                    if math.dist(p, q) < 0.01 and frozenset(((i, k), (j, kk))) not in done:
                        _, U, _, _ = frame(w); _, V, _, _ = frame(v)
                        if abs(U[0] * V[0] + U[1] * V[1]) > 0.1: continue      # collinear continuation: no corner
                        done.add(frozenset(((i, k), (j, kk))))
                        out[i][k] = max(out[i][k], v['t'] / 2)                  # i < j: the first wall closes the corner
    return [tuple(e) for e in out]


def door_world(w, o):
    """world hinge point(s) and a point 2 m out on the swing side, or None (no hinge/side in the layout)."""
    g = door_geom(w, o)
    if not g.get('ok'): return None
    A, U, N, _ = frame(w); sg = g['side']; c = o['o'] + o['w'] / 2
    P_ = lambda u, v: [round(A[0] + U[0] * u + N[0] * v, 3), round(A[1] + U[1] * u + N[1] * v, 3)]
    return dict(hinges=[P_(h, sg * w['t'] / 2) for h in g['hinges']], toward=P_(c, sg * 2.0), leaves=g['leaves'])
