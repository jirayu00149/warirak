"""Warirak controller PCB v1: geometry -> Gerber/Excellon + raster DRC + previews.
Coords in mm, origin top-left, y down. Gerber flips y."""
import math, os, zipfile
W, H = 80.0, 60.0
CLR_POUR = 0.30          # pour-to-copper clearance
SIG, PWR = 0.30, 0.60    # trace widths

pads, traces, vias, silk, texts, npth, parts = [], [], [], [], [], [], []
P0805 = (1.03, 1.40)  # KiCad R_0805_2012Metric pad, centres +-0.915

def pad(ref, pin, x, y, net, d=1.7, drill=1.0, shape='C', w=None, h=None, slot=None, smd=False):
    pads.append(dict(ref=ref, pin=pin, x=x, y=y, net=net, shape=shape, w=w or d, h=h or d, drill=None if smd else drill, slot=slot, smd=smd))

def smd2(ref, mid, vertical, n1, n2, val, lcsc, rot=None, lab=None):
    x, y = mid; o = 0.915; w, h = (P0805[1], P0805[0]) if vertical else P0805
    p1, p2 = ((x, y - o), (x, y + o)) if vertical else ((x - o, y), (x + o, y))
    pad(ref, 1, *p1, n1, shape='R', w=w, h=h, smd=True); pad(ref, 2, *p2, n2, shape='R', w=w, h=h, smd=True)
    parts.append((ref, val, '0805', lcsc, x, y, (90 if vertical else 0) if rot is None else rot))
    if lab: text(f'{ref} {val}', *lab, 0.85)

def tr(net, layer, pts, w=SIG): traces.append(dict(net=net, layer=layer, pts=pts, w=w))
def via(x, y, net='GND'): vias.append(dict(x=x, y=y, net=net, d=0.8, drill=0.4))
def text(s, x, y, h=1.0, anchor='l'): texts.append((s, x, y, h, anchor))
def line(*pts): silk.append(('line', pts))
def circ(x, y, r): silk.append(('circ', (x, y, r)))

def header(ref, x, y, nets, labels, dx=0, dy=2.54, lab_side=+1):
    for i, (n, l) in enumerate(zip(nets, labels)):
        px, py = x + dx * i, y + dy * i
        pad(ref, i + 1, px, py, n, shape='R' if i == 0 else 'C')
        if l: text(l, px + lab_side * 1.25, py, 0.85, 'l' if lab_side > 0 else 'r')

LCSC = {'100': 'C17408', '1k': 'C17513', '10k': 'C17414', '2k': 'C17604'}
def res(ref, a, b, na, nb, val, lab=None):
    # same spots as the v1 through-hole part: 0805 sits on the midpoint, old trace ends land on its pads
    vertical = abs(a[0] - b[0]) < 0.01; sgn = (b[1] - a[1]) if vertical else (b[0] - a[0])
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    n1, n2 = (na, nb) if sgn > 0 else (nb, na)
    smd2(ref, mid, vertical, n1, n2, val + ('R' if val == '100' else ''), LCSC[val], lab=lab)

# ---------------- ESP32 DOIT DevKit V1 30-pin, plated slots fit 22.86 and 25.40 row spacing
L = ['EN','VP','VN','D34','D35','D32','D33','D25','D26','D27','D14','D12','D13','GND','VIN']
R = ['D23','D22','TX0','RX0','D21','D19','D18','D5','TX2','RX2','D4','D2','D15','GND','3V3']
LN = {5:'ESP_D32',6:'ESP_D33',7:'ESP_D25',8:'ESP_D26',12:'ESP_D13',13:'GND'}
RN = {0:'ESP_D23',5:'ECHO_19',6:'TRIG',10:'ARM',13:'GND',14:'3V3'}
Y0 = 16.44
ey = lambda i: Y0 + 2.54 * i
for i in range(15):
    pad('U1', f'L{i}', 27.935, ey(i), LN.get(i, f'NC_L{i}'), shape='O', w=3.07, h=1.8, drill=1.0, slot=(27.30, 28.57))
    pad('U1', f'R{i}', 52.065, ey(i), RN.get(i, f'NC_R{i}'), shape='O', w=3.07, h=1.8, drill=1.0, slot=(51.43, 52.70))
    if i in LN: text(L[i], 30.0, ey(i), 0.9, 'l')
    if i in RN: text(R[i], 50.0, ey(i), 0.9, 'r')
line((25.6, 9.6), (54.4, 9.6)); line((25.6, 9.6), (25.6, 14.6)); line((54.4, 9.6), (54.4, 14.6))
text('ESP32 DEVKIT V1 30P', 40, 11.3, 1.0, 'c'); text('USB', 40, 55.2, 1.0, 'c'); line((40, 56.4), (40, 57.6)); line((39.3, 56.9), (40, 57.6), (40.7, 56.9))

# ---------------- left: motor drivers
header('J2', 4, 21.0, ['R_RPWM','R_LPWM','ARM','ARM','3V3','GND'], ['RPWM','LPWM','R_EN','L_EN','3V3','GND'])
header('J1', 4, 38.0, ['L_RPWM','L_LPWM','ARM','ARM','3V3','GND'], ['RPWM','LPWM','R_EN','L_EN','3V3','GND'])
text('J2 BTS-R', 1.6, 18.6, 1.0); text('J1 BTS-L', 1.6, 35.6, 1.0)
res('R3', (22.0, 29.14), (19.46, 29.14), 'ESP_D32', 'R_RPWM', '100')
res('R4', (24.0, 31.68), (21.46, 31.68), 'ESP_D33', 'R_LPWM', '100')
res('R1', (22.0, 34.22), (19.46, 34.22), 'ESP_D25', 'L_RPWM', '100')
res('R2', (24.0, 36.76), (21.46, 36.76), 'ESP_D26', 'L_LPWM', '100')
res('R5', (22.0, 46.92), (19.46, 46.92), 'ESP_D13', 'BELT', '100')
text('R1-R5 100R', 15.6, 26.4, 0.85)
header('J3', 17.0, 56.0, ['BELT','GND'], [None, None], dx=2.54, dy=0)
text('J3 MOSFET', 21.3, 56.0, 0.9); text('PWM G', 16.0, 53.9, 0.75)

tr('R_RPWM','F', [(19.46,29.14),(14,29.14),(14,21.0),(4,21.0)])
tr('R_LPWM','F', [(21.46,31.68),(12,31.68),(12,23.54),(4,23.54)])
tr('L_RPWM','F', [(19.46,34.22),(12,34.22),(12,38.0),(4,38.0)])
tr('L_LPWM','F', [(21.46,36.76),(14,36.76),(14,40.54),(4,40.54)])
tr('BELT','F',   [(19.46,46.92),(17,46.92),(17,56)])
for a, n in [((27.3,29.14),'ESP_D32'),((27.3,31.68),'ESP_D33'),((27.3,34.22),'ESP_D25'),((27.3,36.76),'ESP_D26'),((27.3,46.92),'ESP_D13')]:
    tr(n, 'F', [a, (22.0 if a[1] in (29.14,34.22,46.92) else 24.0, a[1])])
tr('ARM','F', [(4,26.08),(4,28.62)]); tr('ARM','F', [(4,43.08),(4,45.62)])
tr('3V3','F', [(4,31.16),(10.5,31.16)], PWR*0.8); tr('3V3','F', [(4,48.16),(10.5,48.16)], PWR*0.8)
via(10.5, 31.16, '3V3'); via(10.5, 48.16, '3V3')
tr('ARM','B', [(4,26.08),(8,26.08),(8,43.08),(4,43.08)])
tr('ARM','B', [(8,26.08),(8,11.5),(55,11.5),(55,41.84),(52.7,41.84)])
tr('3V3','B', [(10.5,31.16),(10.5,58.2),(52.0,58.2),(52.0,52.0)], PWR*0.8)

# ---------------- right: peripherals
header('J5', 76, 10.0,  ['5V','RELAY_IN','GND'], ['5V','IN','G'])
header('J4', 76, 21.0,  ['GND','ECHO_RAW','TRIG','5V'], ['G','EC','TR','5V'])
header('J6', 76, 34.0,  ['5V_PI','GND'], ['5V','G'])
header('J8', 76, 42.0,  ['W_NO','GND','PI11'], ['NO','G','P11'])
text('J5 RELAY', 75.4, 7.4, 0.9, 'r'); text('J4 SONAR', 70.0, 19.1, 0.9, 'l')
text('J6 5V IN', 75.4, 31.6, 0.85, 'r'); text('J8 W1209', 75.4, 39.6, 0.9, 'r')
res('R11', (57.0,16.44), (59.54,16.44), 'ESP_D23', 'Q1B', '1k', (56.0, 19.3))
pad('Q1', 1, 64.49, 13.68, 'Q1B', shape='R', w=0.6, h=1.325, smd=True); pad('Q1', 2, 62.59, 13.68, 'GND', shape='R', w=0.6, h=1.325, smd=True); pad('Q1', 3, 63.54, 11.40, 'RELAY_IN', shape='R', w=0.6, h=1.325, smd=True)
parts.append(('Q1', 'MMBT3904', 'SOT-23', 'C20526', 63.54, 12.54, 90))
text('Q1', 60.9, 11.4, 0.85, 'r')
res('R12', (68.5,16.44), (68.5,18.98), 'Q1B', 'GND', '10k', (70.1, 17.7))
tr('ESP_D23','F', [(52.7,16.44),(57.0,16.44)])
tr('Q1B','F', [(59.54,16.44),(68.5,16.44)]); tr('Q1B','F', [(64.49,16.44),(64.49,13.68)])
tr('RELAY_IN','F', [(63.54,11.40),(67.5,11.40),(67.5,12.54),(76,12.54)])

res('R9', (71.0,23.54), (68.46,23.54), 'ECHO_RAW', 'ECHO_19', '1k', (66.6, 21.4))
res('R10', (64.0,23.54), (64.0,21.0), 'ECHO_19', 'GND', '2k', (58.6, 21.2))
tr('ECHO_RAW','F', [(76,23.54),(71,23.54)])
tr('ECHO_19','F', [(68.46,23.54),(58,23.54),(58,29.14),(52.7,29.14)])
tr('TRIG','F', [(52.7,31.68),(61,31.68),(61,26.08),(76,26.08)])

smd2('C1', (71.0, 35.27), True, '5V_PI', 'GND', '10uF 25V', 'C15850')
text('C1', 69.9, 36.6, 0.8, 'r')
smd2('F1', (65.0, 31.46), True, '5V', '5V_PI', 'PTC 0.5A', 'C207022')
tr('5V_PI','F', [(65,34),(65,32.375)], PWR); tr('5V','F', [(65,30.545),(65,28.92)], PWR); via(65, 28.92, '5V')
text('F1 PTC 0.5A', 64.0, 31.5, 0.8, 'r')
tr('5V_PI','F', [(76,34),(65,34)], PWR)
tr('5V','B', [(65,28.92),(73.5,28.92),(73.5,10),(76,10)], PWR); tr('5V','B', [(73.5,28.62),(76,28.62)], PWR)

res('R6', (56.0,41.84), (56.0,44.38), 'ARM', 'GND', '10k', (54.4, 46.6))
res('R7', (59.0,41.84), (61.54,41.84), 'ARM', 'LED_A', '1k', (58.4, 44.4))
pad('D1', 'K', 66.185, 41.84, 'GND', shape='R', w=1.03, h=1.40, smd=True); pad('D1', 'A', 64.355, 41.84, 'LED_A', shape='R', w=1.03, h=1.40, smd=True)
parts.append(('D1', 'LED red', '0805', 'C84256', 65.27, 41.84, 180))
text('A', 63.2, 40.2, 0.7, 'c'); text('K', 67.4, 40.2, 0.7, 'c'); text('ARM LED', 65.3, 45.2, 0.8, 'c')
tr('ARM','F', [(52.7,41.84),(59.0,41.84)]); tr('LED_A','F', [(61.54,41.84),(64.0,41.84)])
res('R8', (71.0,42.0), (71.0,44.54), 'W_NO', 'PI11', '1k', (66.2, 48.3))
tr('W_NO','F', [(76,42),(71,42)]); tr('PI11','F', [(71,44.54),(71,47.08),(76,47.08)])

for i, x in enumerate((64.0, 69.08)): pad('J7', i + 1, x, 55.5, 'GND', d=2.6, drill=1.3, shape='R' if i == 0 else 'C')
line((61.4, 52.2), (71.7, 52.2), (71.7, 58.9), (61.4, 58.9), (61.4, 52.2)); text('J7 GND TO BATT STAR', 66.55, 50.9, 0.8, 'c')

text('WARIRAK CTRL v2 SMD', 40, 4.3, 1.3, 'c'); text('Thaksin Univ. 2026', 40, 6.6, 0.85, 'c')
text('EC=ECHO  TR=TRIG', 1.6, 9.0, 0.75); text('P11=Pi pin11  G=GND', 1.6, 10.4, 0.75)
for x, y in [(20,6),(45,6),(40,24),(40,36),(40,48),(7,52),(30,56.4),(60,6)]: via(x, y)
for x, y in [(3.5,3.5),(76.5,3.5),(3.5,56.5),(76.5,56.5)]: npth.append((x, y, 3.2))
