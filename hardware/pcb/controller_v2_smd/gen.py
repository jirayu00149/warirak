import math, os, zipfile, numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
exec(open('board.py').read())
OUT = 'out'; os.makedirs(OUT, exist_ok=True)
gy = lambda y: H - y
f = lambda v: f'{int(round(v * 1e6))}'

# ---------- text -> polygons (with even-odd nesting)
FP = FontProperties(family='DejaVu Sans', weight='bold')
def text_polys(s, x, y, h, anchor):
    tp = TextPath((0, 0), s, size=1.0, prop=FP)
    polys = [p for p in tp.to_polygons(closed_only=True) if len(p) > 2]
    if not polys: return []
    allp = np.vstack(polys); xmin, xmax = allp[:,0].min(), allp[:,0].max()
    cap = 0.73  # cap height of DejaVu at size 1
    k = h / cap; wid = (xmax - xmin) * k
    ox = {'l': x, 'r': x - wid, 'c': x - wid / 2}[anchor] - xmin * k
    res = []
    for p in polys:
        q = [(ox + px * k, y + h / 2 - py * k) for px, py in p]
        res.append(q)
    return res
def pip(pt, poly):
    x, y = pt; c = False
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
def nest(polys):  # returns list of (poly, depth)
    out = []
    for i, p in enumerate(polys):
        d = sum(pip(p[0], q) for j, q in enumerate(polys) if j != i)
        out.append((p, d))
    return out

# ---------- Gerber writer
class G:
    def __init__(s, name, fn):
        s.fn, s.ap, s.body, s.cur = fn, {}, [], None
        s.hdr = ['G04 Warirak CTRL v2*', '%FSLAX46Y46*%', '%MOMM*%', f'G04 {name}*', '%LPD*%']
    def a(s, kind, *dims):
        key = (kind,) + tuple(round(d, 4) for d in dims)
        if key not in s.ap:
            n = 10 + len(s.ap); s.ap[key] = n
            s.hdr.append(f'%ADD{n}{kind},' + 'X'.join(f'{d:.4f}' for d in dims) + '*%')
        n = s.ap[key]
        if s.cur != n: s.body.append(f'D{n}*'); s.cur = n
    def pol(s, dark): s.body.append('%LPD*%' if dark else '%LPC*%')
    def flash(s, x, y): s.body.append(f'X{f(x)}Y{f(gy(y))}D03*')
    def path(s, pts, w):
        s.a('C', w); s.body.append(f'X{f(pts[0][0])}Y{f(gy(pts[0][1]))}D02*')
        for x, y in pts[1:]: s.body.append(f'X{f(x)}Y{f(gy(y))}D01*')
    def region(s, pts):
        s.body += ['G36*', f'X{f(pts[0][0])}Y{f(gy(pts[0][1]))}D02*'] + [f'X{f(x)}Y{f(gy(y))}D01*' for x, y in pts[1:]] + [f'X{f(pts[0][0])}Y{f(gy(pts[0][1]))}D01*', 'G37*']
    def save(s): open(os.path.join(OUT, s.fn), 'w').write('\n'.join(s.hdr + ['G01*'] + s.body + ['M02*']) + '\n')

def pad_prim(g, p, grow=0.0):
    w, h = p['w'] + 2 * grow, p['h'] + 2 * grow
    if p['shape'] == 'C': g.a('C', w)
    elif p['shape'] == 'R': g.a('R', w, h)
    else: g.a('O', w, h)
    g.flash(p['x'], p['y'])

def copper(layer, fn):
    g = G(f'copper {layer}', fn)
    e = 0.6; g.region([(e, e), (W - e, e), (W - e, H - e), (e, H - e)])       # GND pour
    g.pol(False)
    for x, y, d in npth: g.a('C', 6.4); g.flash(x, y)                          # washer keepout
    lp = [p for p in pads if not p['smd'] or layer == 'F']
    for p in lp:
        if p['net'] != 'GND': pad_prim(g, p, CLR_POUR)
    for v in vias:
        if v['net'] != 'GND': g.a('C', v['d'] + 2 * CLR_POUR); g.flash(v['x'], v['y'])
    for t in traces:
        if t['layer'] == layer and t['net'] != 'GND': g.path(t['pts'], t['w'] + 2 * CLR_POUR)
    g.pol(True)
    for p in lp: pad_prim(g, p)
    for v in vias: g.a('C', v['d']); g.flash(v['x'], v['y'])
    for t in traces:
        if t['layer'] == layer: g.path(t['pts'], t['w'])
    g.save()

def mask(fn, top=True, grow=0.05):
    g = G('mask', fn)
    for p in pads:
        if top or not p['smd']: pad_prim(g, p, grow)
    g.save()

def silkscreen(fn):
    g = G('silk', fn)
    for kind, d in silk:
        if kind == 'line': g.path(list(d), 0.15)
        else:
            x, y, r = d; g.path([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 49)], 0.15)
    for s, x, y, h, an in texts:
        polys = nest(text_polys(s, x, y, h, an))
        for p, dep in sorted(polys, key=lambda t: t[1]):
            g.pol(dep % 2 == 0); g.region(p)
        g.pol(True)
    for p in pads:
        if p['pin'] in (1, 'A', '+') and p['shape'] == 'R' and p['ref'].startswith('J'):
            pass
    g.save()

def outline(fn):
    g = G('outline', fn); g.path([(0, 0), (W, 0), (W, H), (0, H), (0, 0)], 0.1); g.save()

def drills():
    pth = {}
    for p in pads:
        if p['drill']: pth.setdefault(p['drill'], []).append(p)
    for v in vias: pth.setdefault(v['drill'], []).append(v)
    L = ['M48', 'METRIC,TZ', 'FMAT,2']
    tools = sorted(pth); L += [f'T{i+1}C{d:.3f}' for i, d in enumerate(tools)] + ['%', 'G90', 'G05']
    for i, d in enumerate(tools):
        L.append(f'T{i+1}')
        for p in pth[d]:
            if p.get('slot'):
                x1, x2 = p['slot']; L.append(f'X{x1:.3f}Y{gy(p["y"]):.3f}G85X{x2:.3f}Y{gy(p["y"]):.3f}')
            else: L.append(f'X{p["x"]:.3f}Y{gy(p["y"]):.3f}')
    L.append('M30'); open(os.path.join(OUT, 'Warirak_CTRL-PTH.drl'), 'w').write('\n'.join(L) + '\n')
    L = ['M48', 'METRIC,TZ', 'FMAT,2', 'T1C3.200', '%', 'G90', 'G05', 'T1'] + [f'X{x:.3f}Y{gy(y):.3f}' for x, y, d in npth] + ['M30']
    open(os.path.join(OUT, 'Warirak_CTRL-NPTH.drl'), 'w').write('\n'.join(L) + '\n')

copper('F', 'Warirak_CTRL-F_Cu.gtl'); copper('B', 'Warirak_CTRL-B_Cu.gbl')
mask('Warirak_CTRL-F_Mask.gts'); mask('Warirak_CTRL-B_Mask.gbs', top=False)
g = G('paste', 'Warirak_CTRL-F_Paste.gtp')
for p in pads:
    if p['smd']: pad_prim(g, p)
g.save()
silkscreen('Warirak_CTRL-F_Silkscreen.gto'); outline('Warirak_CTRL-Edge_Cuts.gm1'); drills()
with zipfile.ZipFile('Warirak_CTRL_v2_SMD_Gerber.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for fn in sorted(os.listdir(OUT)): z.write(os.path.join(OUT, fn), fn)
print('gerbers written', sorted(os.listdir(OUT)))

import csv
groups = {}
for ref, val, fp, lcsc, x, y, rot in parts: groups.setdefault((val, fp, lcsc), []).append(ref)
with open('Warirak_CTRL_v2_BOM.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for (val, fp, lcsc), refs in groups.items(): w.writerow([val, ','.join(sorted(refs, key=lambda r: (r[0], int(r[1:])))), fp, lcsc])
with open('Warirak_CTRL_v2_CPL.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for ref, val, fp, lcsc, x, y, rot in parts: w.writerow([ref, f'{x:.3f}mm', f'{H - y:.3f}mm', 'Top', rot])
assert len({p[0] for p in parts}) == len(parts) == 16, len(parts)
print('BOM/CPL parts:', len(parts))
