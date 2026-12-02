"""Fidelity example (schema v3): a small wing authored from the cotas of a drawing, in faithful mode.
Shows: measured wall thicknesses (0.35 exterior, 0.15 interior), room polygons on the inside wall faces with the
areas written on the drawing (area_ref), doors with hinge jamb + swing side, a double door, a pocket door and a
bi-parting pocket glass slider, a porch, a path and an outdoor stair, and the drawing's totals (ref_areas).
Run from this folder: python3 make_fidelity_example.py  -> layout.json (site parts reused from ../layout.json)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
base = json.load(open(os.path.join(HERE, '..', 'layout.json')))
TE, TI = 0.35, 0.15                       # measured on the drawing (cotas 0.35; poché 0.15)
X0, Z0 = -8.0, -4.0                       # inside corner (north-west) of the wing
QW, IW, EW, RD, CD = 3.60, 1.90, 3.40, 3.00, 1.10   # cotas: quarto, I.S., escritório widths; room depth; corridor
IX = QW + TI + IW + TI + EW               # 9.20 inside length
IZ = RD + TI + CD                         # 4.25 inside depth
xw, xe, zn, zs = X0 - TE / 2, X0 + IX + TE / 2, Z0 - TE / 2, Z0 + IZ + TE / 2   # exterior centrelines
zc = Z0 + RD + TI / 2                     # rooms / corridor wall centreline
x1 = X0 + QW + TI / 2; x2 = x1 + TI / 2 + IW + TI / 2
H = 2.9
W = lambda a, b, t, ops, tag, mat='render': dict(a=a, b=b, t=t, y0=0.0, h=H, mat=mat if t > 0.2 else 'render_in', ops=ops, tag=tag)
walls = [
    W([xw, zn], [xe, zn], TE, [dict(o=0.175 + 2.2, w=1.2, kind='window', sill=0.9, head=2.2), dict(o=QW + 0.6, w=0.8, kind='window', sill=1.5, head=2.1),
                               dict(o=QW + TI + IW + 0.6, w=1.6, kind='window', sill=0.9, head=2.2)], 'north'),
    W([xw, zs], [xe, zs], TE, [dict(o=4.0, w=1.2, kind='window', sill=1.1, head=2.2)], 'south'),
    # west: front door into the corridor, hinge on the south jamb, opens inwards (east)
    W([xw, zn], [xw, zs], TE, [dict(o=RD + TI + 0.175 + 0.10, w=0.90, kind='front', sill=0, head=2.2, hinge='s', side='e')], 'west (entrance)'),
    # east: bi-parting glass slider of the office, both leaves into the wall
    W([xe, zn], [xe, zs], TE, [dict(o=0.95, w=1.60, kind='slide', sill=0, head=2.2, pocket='both')], 'east'),
    # corridor wall: quarto door (hinge east jamb, opens north into the room), I.S. pocket door sliding west, office double door
    W([xw, zc], [xe, zc], TI, [dict(o=0.175 + 2.55, w=0.80, kind='door', sill=0, head=2.1, hinge='e', side='n'),
                               dict(o=0.175 + QW + TI + 1.0, w=0.70, kind='pocket', sill=0, head=2.1, pocket='w'),
                               dict(o=0.175 + QW + TI + IW + TI + 1.0, w=1.40, kind='door', sill=0, head=2.1, leaves=2, side='n')], 'corridor'),
    W([x1, zn], [x1, zc], TI, [], 'quarto | I.S.'),
    W([x2, zn], [x2, zc], TI, [], 'I.S. | escritório'),
]
R = lambda a, b, c, d: [[a, b], [c, b], [c, d], [a, d]]
rooms = [
    dict(name='QUARTO', poly=R(X0, Z0, X0 + QW, Z0 + RD), level=32.0, area_ref=10.80, dims_ref=[QW, RD]),
    dict(name='I.S.', poly=R(X0 + QW + TI, Z0, X0 + QW + TI + IW, Z0 + RD), level=32.0, area_ref=5.70, dims_ref=[IW, RD]),
    dict(name='ESCRITÓRIO', poly=R(X0 + IX - EW, Z0, X0 + IX, Z0 + RD), level=32.0, area_ref=10.20, dims_ref=[EW, RD]),
    dict(name='CORREDOR', poly=R(X0, Z0 + RD + TI, X0 + IX, Z0 + IZ), level=32.0, area_ref=10.12, dims_ref=[IX, CD]),
]
bx = [X0 - TE, Z0 - TE, X0 + IX + TE, Z0 + IZ + TE]
blocks = {'wing': dict(name='Habitação', rect=bx, level=32.0, area=round((bx[2] - bx[0]) * (bx[3] - bx[1]), 2))}
porch = R(bx[0] - 2.0, Z0 + RD - 0.4, bx[0], bx[3] + 0.2)
path = R(bx[0] - 2.0, bx[3] + 0.2, X0 + 5.0, bx[3] + 1.3)
L = {k: base[k] for k in ('plot', 'ceded', 'grading', 'retaining', 'garden_steps', 'gate', 'ped_gate', 'zones', 'trees')}
L['trees'] = [t for t in L['trees'] if not (bx[0] - 4 < t['x'] < bx[2] + 4 and bx[1] - 4 < t['z'] < bx[3] + 4)]
L['garden_steps'] = []
L.update(
    meta=dict(base['meta'], mode='faithful', wall_t={'ext': TE, 'int': [TI]}, area_total=blocks['wing']['area'],
              ref_areas={'Habitação': dict(value=blocks['wing']['area'], of='blocks:wing'), 'Alpendres': dict(value=4.90, of='porches'),
                         'Passeios': dict(value=0, of='paths')}),
    blocks=blocks, walls=walls, columns=[dict(x=bx[0] - 1.85, z=porch[0][1] + 0.15, y0=0, h=2.75, s=0.2), dict(x=bx[0] - 1.85, z=porch[2][1] - 0.15, y0=0, h=2.75, s=0.2)],
    roofs=[dict(rect=bx, eave=H, name='wing'), dict(rect=[porch[0][0], porch[0][1], bx[0], porch[2][1]], eave=2.75, name='porch')],
    floors=[dict(poly=R(*bx), y=0.0, mat='oak', name='wing')], stairs=[], rooms=rooms,
    porches=[dict(poly=porch, y=-0.02, name='ALPENDRE', area_ref=4.90)],
    paths=[dict(poly=path, y=-0.02, name='Passeio')],
    ext_stairs=[dict(rect=[X0 + 5.0, path[0][1], X0 + 6.5, path[2][1]], up='w', ybot=-0.53, ytop=-0.02, n=3, name='Escada exterior')],
    furniture=[dict(b=[X0 + 0.2, Z0 + 0.0, X0 + 1.8, Z0 + 2.0], y0=0, h=0.5, mat='white', name='bed', head='n'),
               dict(b=[X0 + IX - EW + 0.1, Z0 + 1.2, X0 + IX - EW + 1.5, Z0 + 1.9], y0=0, h=0.75, mat='wood', name='desk')],
    slats=[], room_lights=[])
L['meta']['ref_areas']['Alpendres']['value'] = round((porch[1][0] - porch[0][0]) * (porch[2][1] - porch[0][1]), 2)
L['meta']['ref_areas']['Passeios']['value'] = round((path[1][0] - path[0][0]) * (path[2][1] - path[0][1]), 2)
L['porches'][0]['area_ref'] = L['meta']['ref_areas']['Alpendres']['value']
json.dump(L, open(os.path.join(HERE, 'layout.json'), 'w'), indent=1, ensure_ascii=False)
print('ok', blocks['wing']['area'], L['meta']['ref_areas'])
