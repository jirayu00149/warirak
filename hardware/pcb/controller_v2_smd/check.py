"""Independent check: re-render the Gerber/drill FILES, then test shorts, opens and clearance."""
import re, numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw
exec(open('board.py').read())
S = 40  # px per mm
PX = lambda x, y: (x * S, y * S)

def render(fn):
    img = Image.new('L', (int(W * S), int(H * S)), 0); d = ImageDraw.Draw(img)
    ap, cur, pos, dark, region = {}, None, (0, 0), 255, None
    for line in open(fn).read().split('\n'):
        m = re.match(r'%ADD(\d+)([CRO]),([\d.X]+)\*%', line)
        if m: ap[int(m[1])] = (m[2], [float(v) for v in m[3].split('X')]); continue
        if line == '%LPD*%': dark = 255; continue
        if line == '%LPC*%': dark = 0; continue
        if line == 'G36*': region = []; continue
        if line == 'G37*': d.polygon([PX(*p) for p in region], fill=dark); region = None; continue
        m = re.match(r'D(\d+)\*', line)
        if m and int(m[1]) >= 10: cur = int(m[1]); continue
        m = re.match(r'X(-?\d+)Y(-?\d+)D0([123])\*', line)
        if not m: continue
        x, y, op = int(m[1]) / 1e6, H - int(m[2]) / 1e6, int(m[3])
        if region is not None:
            region.append((x, y)); pos = (x, y); continue
        k, dims = ap[cur]
        if op == 1:
            w = dims[0] * S; d.line([PX(*pos), PX(x, y)], fill=dark, width=max(1, int(round(w))))
            for p in (pos, (x, y)): d.ellipse([p[0]*S - w/2, p[1]*S - w/2, p[0]*S + w/2, p[1]*S + w/2], fill=dark)
        elif op == 3:
            if k == 'C': r = dims[0] / 2; d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=dark)
            elif k == 'R': a, b = dims[0] / 2, dims[1] / 2; d.rectangle([(x - a) * S, (y - b) * S, (x + a) * S, (y + b) * S], fill=dark)
            else:
                a, b = dims[0] / 2, dims[1] / 2; r = min(a, b)
                d.rounded_rectangle([(x - a) * S, (y - b) * S, (x + a) * S, (y + b) * S], radius=r * S, fill=dark)
        pos = (x, y)
    return np.array(img) > 127

def drillmask():
    img = Image.new('L', (int(W * S), int(H * S)), 0); d = ImageDraw.Draw(img); tools = {}
    for fn in ('out/Warirak_CTRL-PTH.drl', 'out/Warirak_CTRL-NPTH.drl'):
        t = None
        for line in open(fn):
            m = re.match(r'T(\d+)C([\d.]+)', line)
            if m: tools[(fn, m[1])] = float(m[2]); continue
            m = re.match(r'T(\d+)$', line.strip())
            if m: t = tools[(fn, m[1])]; continue
            m = re.match(r'X([\d.]+)Y([\d.]+)(?:G85X([\d.]+)Y([\d.]+))?', line)
            if m and t:
                x1, y1 = float(m[1]), H - float(m[2]); x2, y2 = (float(m[3]), H - float(m[4])) if m[3] else (x1, y1)
                r = t / 2 * S; d.line([PX(x1, y1), PX(x2, y2)], fill=255, width=int(t * S))
                for x, y in ((x1, y1), (x2, y2)): d.ellipse([x*S - r, y*S - r, x*S + r, y*S + r], fill=255)
    return np.array(img) > 127

F = render('out/Warirak_CTRL-F_Cu.gtl'); B = render('out/Warirak_CTRL-B_Cu.gbl'); D = drillmask()
F &= ~D; B &= ~D   # holes remove copper (annular rings remain)
lf, nf = ndimage.label(F); lb, nb = ndimage.label(B)
# conductors linking layers: THT pads and vias -> union-find over (layer, label)
parent = {}
def find(a):
    while parent.setdefault(a, a) != a: a = parent[a]
    return a
def union(a, b): parent[find(a)] = find(b)
def comp(lab, x, y, layer):
    # sample ring just outside the drill to find the copper label
    for r in np.linspace(0.45, 1.0, 12):
        for ang in np.linspace(0, 2 * np.pi, 16, endpoint=False):
            px, py = int((x + r * np.cos(ang)) * S), int((y + r * np.sin(ang)) * S)
            if 0 <= py < lab.shape[0] and 0 <= px < lab.shape[1] and lab[py, px]: return (layer, lab[py, px])
    return None
nodes = []
for p in pads + vias:
    if p.get('smd'):
        v = lf[int(p['y'] * S), int(p['x'] * S)]; a, b = (('F', v) if v else None), None
    else: a, b = comp(lf, p['x'], p['y'], 'F'), comp(lb, p['x'], p['y'], 'B')
    if a and b: union(a, b)
    nodes.append((p.get('ref', 'via'), p.get('pin', ''), p['net'], a, b))
# traces: their middle sample point belongs to the net
for t in traces:
    (x1, y1), (x2, y2) = t['pts'][0], t['pts'][1]
    lab = lf if t['layer'] == 'F' else lb
    c = 0
    for fr in (0.5, 0.3, 0.7, 0.2, 0.8):
        c = lab[int((y1 + fr * (y2 - y1)) * S), int((x1 + fr * (x2 - x1)) * S)]
        if c: break
    nodes.append(('trace', '', t['net'], (t['layer'], c) if c else None, None))
groups, errors = {}, []
for ref, pin, net, a, b in nodes:
    if a is None and b is None: errors.append(f'NO COPPER at {ref}.{pin} ({net})'); continue
    root = find(a or b); groups.setdefault(root, set()).add(net)
for root, nets in groups.items():
    real = {n for n in nets if not n.startswith('NC_')}
    if len(real) > 1: errors.append(f'SHORT between {sorted(real)}')
netroots = {}
for ref, pin, net, a, b in nodes:
    if net.startswith('NC_') or (a is None and b is None): continue
    netroots.setdefault(net, set()).add(find(a or b))
for net, roots in netroots.items():
    if len(roots) > 1: errors.append(f'OPEN: net {net} split into {len(roots)} pieces')
# clearance: grow every component by 0.1 mm; different-net components must not touch (=> >=0.2 mm gap)
labelnet = {}
for root, nets in groups.items():
    labelnet[root] = next(iter(nets))
def clearance(lab, n, layer, mm=0.2):
    k = int(round(mm / 2 * S)); st = ndimage.generate_binary_structure(2, 1)
    bad = 0; owner = np.zeros(lab.shape, np.int32); netid = {}
    for i in range(1, n + 1):
        net = labelnet.get(find((layer, i)), f'?{layer}{i}')
        netid.setdefault(net, len(netid) + 1)
    grown = {}
    for i in range(1, n + 1):
        net = labelnet.get(find((layer, i)), f'?{layer}{i}')
        m = ndimage.binary_dilation(lab == i, st, iterations=k)
        clash = m & (owner > 0) & (owner != netid[net])
        if clash.any():
            ys, xs = np.nonzero(clash); bad += 1
            inv = {v: q for q, v in netid.items()}
            errors.append(f'CLEARANCE <{mm}mm on {layer} near ({xs[0]/S:.2f},{ys[0]/S:.2f}) {net} vs {inv[owner[ys[0], xs[0]]]}')
        owner[m & (owner == 0)] = netid[net]
    return bad
clearance(lf, nf, 'F'); clearance(lb, nb, 'B')
floating = [r for r, nets in groups.items()]
iso = sum(1 for i in range(1, nf + 1) if find(('F', i)) not in groups) + sum(1 for i in range(1, nb + 1) if find(('B', i)) not in groups)
print(f'components F={nf} B={nb}; copper islands with no pad/trace (floating pour) = {iso}')
print('\n'.join(errors) if errors else 'DRC OK: no shorts, no opens, clearance >= 0.2 mm')
np.save('/tmp/F.npy', F); np.save('/tmp/B.npy', B); np.save('/tmp/D.npy', D)
