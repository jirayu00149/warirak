"""Grid maze router (2 layers, orthogonal, Dijkstra with bend + via cost). Writes routes.py."""
import heapq, math, random, sys
import numpy as np
exec(open('board.py').read())
g = G0; NX, NY = int(round(W / g)) + 1, int(round(H / g)) + 1
cx = lambda i: i * g; cy = lambda j: j * g
INF_T, INF_V = TW / 2 + 0.25, 0.4 + 0.25      # keep-out radius for a trace centre / a via centre
nets = sorted({p['net'] for p in pads if not p['net'].startswith('NC_')})
nid = {n: k + 1 for k, n in enumerate(nets)}; BLK = -1

def dist(shape, x, y):
    k = shape[0]
    if k == 'disc': _, X, Y, r = shape; return math.hypot(x - X, y - Y) - r
    if k == 'rect':
        _, X, Y, w, h = shape; dx = max(abs(x - X) - w / 2, 0); dy = max(abs(y - Y) - h / 2, 0); return math.hypot(dx, dy)
    _, (x1, y1), (x2, y2), hw = shape
    vx, vy = x2 - x1, y2 - y1; L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((x - x1) * vx + (y - y1) * vy) / L))
    return math.hypot(x - x1 - t * vx, y - y1 - t * vy) - hw

def fresh():
    return {L: (np.zeros((NX, NY), int), np.zeros((NX, NY), int)) for L in 'FB'}
K = fresh()
def mark(layer, shape, net):
    n = nid.get(net, BLK) if not net.startswith('NC_') else BLK
    xs = [shape[1], shape[2]] if shape[0] != 'seg' else [shape[1][0], shape[2][0]]
    ys = [shape[2], shape[2]] if shape[0] != 'seg' else [shape[1][1], shape[2][1]]
    if shape[0] != 'seg': xs, ys = [shape[1]], [shape[2]]
    R = 4.0
    i0, i1 = max(0, int((min(xs) - R) / g)), min(NX - 1, int((max(xs) + R) / g) + 1)
    j0, j1 = max(0, int((min(ys) - R) / g)), min(NY - 1, int((max(ys) + R) / g) + 1)
    for li in ([layer] if layer != '*' else 'FB'):
        kt, kv = K[li]
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                d = dist(shape, cx(i), cy(j))
                for arr, lim in ((kt, INF_T), (kv, INF_V)):
                    if d < lim - 1e-9:
                        if arr[i, j] == 0: arr[i, j] = n
                        elif arr[i, j] != n: arr[i, j] = BLK

def pshape(p): return ('disc', p['x'], p['y'], p['w'] / 2) if p['shape'] == 'C' else ('rect', p['x'], p['y'], p['w'], p['h'])
for p in pads: mark('F' if p['smd'] else '*', pshape(p), p['net'])
for x, y, d in npth: mark('*', ('disc', x, y, 3.2), 'NC_hole')
for L in 'FB':                                       # board edge
    for arr in K[L]:
        for i in range(NX):
            for j in range(NY):
                if min(cx(i), cy(j), W - cx(i), H - cy(j)) < 1.0: arr[i, j] = BLK
# module footprint keeps the USB end clear on both layers below the last pin (nothing else to avoid)

def pad_cells(p):
    out = []
    for i in range(int((p['x'] - 2) / g), int((p['x'] + 2) / g) + 2):
        for j in range(int((p['y'] - 2) / g), int((p['y'] + 2) / g) + 2):
            if 0 <= i < NX and 0 <= j < NY and dist(pshape(p), cx(i), cy(j)) <= 1e-9:
                for L in (['F'] if p['smd'] else ['F', 'B']): out.append((L, i, j))
    return out

D4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
def search(n, starts, goal, layers='FB'):
    """Dijkstra from starts to any state in goal (set of (L,i,j))."""
    pq, best, prev = [], {}, {}
    for s in starts:
        for d in range(4):
            st = s + (d,); best[st] = 0; heapq.heappush(pq, (0, st))
    while pq:
        c, st = heapq.heappop(pq)
        if best.get(st, 1e18) < c: continue
        L, i, j, d = st
        if (L, i, j) in goal:
            path = [st]
            while path[-1] in prev: path.append(prev[path[-1]])
            return [(a, b, e) for a, b, e, _ in path[::-1]]
        kt, kv = K[L]
        for nd, (di, dj) in enumerate(D4):
            a, b = i + di, j + dj
            if not (0 <= a < NX and 0 <= b < NY) or kt[a, b] not in (0, n): continue
            step = 1.0 if (L == 'F') == (dj == 0) else 1.6
            nc = c + step + (0.6 if nd != d else 0)
            ns = (L, a, b, nd)
            if nc < best.get(ns, 1e18): best[ns] = nc; prev[ns] = st; heapq.heappush(pq, (nc, ns))
        if len(layers) == 2 and K['F'][1][i, j] in (0, n) and K['B'][1][i, j] in (0, n):
            O = 'B' if L == 'F' else 'F'; ns = (O, i, j, d); nc = c + 12
            if nc < best.get(ns, 1e18): best[ns] = nc; prev[ns] = st; heapq.heappush(pq, (nc, ns))
    return None

TR, VI = [], []
def commit(net, path):
    n = nid[net]; segs = []; cur = [path[0]]
    for a, b in zip(path, path[1:]):
        if a[0] != b[0]:
            VI.append((cx(a[1]), cy(a[2]), net)); mark('*', ('disc', cx(a[1]), cy(a[2]), 0.4), net)
            segs.append(cur); cur = [b]
        else: cur.append(b)
    segs.append(cur)
    for s in segs:
        if len(s) < 2: continue
        pts = [s[0]]
        for k in range(1, len(s) - 1):     # drop collinear points
            p0, p1, p2 = s[k - 1], s[k], s[k + 1]
            if (p1[1] - p0[1], p1[2] - p0[2]) != (p2[1] - p1[1], p2[2] - p1[2]): pts.append(p1)
        pts.append(s[-1])
        xy = [(cx(p[1]), cy(p[2])) for p in pts]
        TR.append((net, s[0][0], xy))
        for q1, q2 in zip(xy, xy[1:]): mark(s[0][0], ('seg', q1, q2, TW / 2), net)

def route_net(net):
    n = nid[net]; ps = [p for p in pads if p['net'] == net]
    tree = set(pad_cells(ps[0])); done = [ps[0]]; rest = ps[1:]
    while rest:
        rest.sort(key=lambda p: min(math.hypot(p['x'] - q['x'], p['y'] - q['y']) for q in done))
        p = rest.pop(0); st = pad_cells(p)
        if set(st) & tree: done.append(p); continue
        path = search(n, st, tree)
        if path is None: return f'{net}: {p["ref"]}.{p["pin"]}'
        commit(net, path); tree |= set(path) | set(st); done.append(p)
    return None

ORDER = sys.argv[1].split(',') if len(sys.argv) > 1 else []
sig = [n for n in nets if n != 'GND']
sig.sort(key=lambda n: (ORDER.index(n) if n in ORDER else 99, -max(abs(p['x'] - q['x']) + abs(p['y'] - q['y']) for p in pads if p['net'] == n for q in pads if q['net'] == n)))
fails = [f for f in (route_net(n) for n in sig) if f]
# GND: every SMD GND pad gets a short F trace to a via into the B pour
for p in [p for p in pads if p['net'] == 'GND' and p['smd']]:
    n = nid['GND']; goal = {('F', i, j) for i in range(NX) for j in range(NY)
                            if K['F'][1][i, j] in (0, n) and K['B'][1][i, j] in (0, n) and math.hypot(cx(i) - p['x'], cy(j) - p['y']) < 4}
    path = search(n, pad_cells(p), goal, layers='F')
    if path is None: fails.append(f'GND via {p["ref"]}'); continue
    if len(path) > 1: commit('GND', path)
    i, j = path[-1][1], path[-1][2]; VI.append((cx(i), cy(j), 'GND')); mark('*', ('disc', cx(i), cy(j), 0.4), 'GND')
# stitching vias
n = nid['GND']
for i in range(3, NX - 3, 5):
    for j in range(3, NY - 3, 5):
        if K['F'][1][i, j] == 0 and K['B'][1][i, j] == 0:
            VI.append((cx(i), cy(j), 'GND')); mark('*', ('disc', cx(i), cy(j), 0.4), 'GND')
with open('routes.py', 'w') as fh:
    for net, L, xy in TR: fh.write(f"traces.append(dict(net={net!r}, layer={L!r}, pts={[(round(x,4),round(y,4)) for x,y in xy]}, w=TW))\n")
    for x, y, net in VI: fh.write(f"vias.append(dict(x={x:.4f}, y={y:.4f}, net={net!r}, d=0.8, drill=0.4))\n")
print('traces', len(TR), 'vias', len(VI), 'FAILS:', fails)
