"""Warirak CTRL v3 (Rev P): ESP32-S3-DevKitC-1 carrier. Placement by hand, routing by grid maze router (route.py).
Coords mm, origin top-left, y down."""
import math, os, zipfile
NAME, TITLE = 'Warirak_CTRL_v3', 'WARIRAK CTRL v3.1 ESP32-S3 2S'
G0 = 0.635
W, H = 100.33, 71.12
CLR_POUR = 0.30
TW = 0.35                                  # every routed trace
pads, traces, vias, silk, texts, npth, parts = [], [], [], [], [], [], []

def pad(ref, pin, x, y, net, d=1.7, drill=1.0, shape='C', w=None, h=None, slot=None, smd=False):
    pads.append(dict(ref=ref, pin=pin, x=x, y=y, net=net, shape=shape, w=w or d, h=h or d, drill=None if smd else drill, slot=slot, smd=smd))
def text(s, x, y, h=1.0, anchor='l'): texts.append((s, x, y, h, anchor))
def line(*pts): silk.append(('line', pts))

def header(ref, x, y, nets, labels, dx=0.0, dy=2.54, side='r', big=False):
    for i, (n, l) in enumerate(zip(nets, labels)):
        px, py = x + dx * i, y + dy * i
        if big: pad(ref, i + 1, px, py, n, d=2.6, drill=1.3, shape='R' if i == 0 else 'C')
        else: pad(ref, i + 1, px, py, n, shape='R' if i == 0 else 'C')
        if l:
            o = 2.0 if big else 1.25
            if side == 'r': text(l, px + o, py, 0.8, 'l')
            elif side == 'l': text(l, px - o, py, 0.8, 'r')
            elif side == 'd': text(l, px, py + o + 0.3, 0.75, 'c')
            else: text(l, px, py - o - 0.3, 0.75, 'c')

P0805 = (1.03, 1.40)
def r0805(ref, x, y, n1, n2, val, lcsc, vertical=False):
    """pad1 at -0.915 (left/top), pad2 at +0.915."""
    o = 0.915; w, h = (P0805[1], P0805[0]) if vertical else P0805
    p1, p2 = ((x, y - o), (x, y + o)) if vertical else ((x - o, y), (x + o, y))
    pad(ref, 1, *p1, n1, shape='R', w=w, h=h, smd=True); pad(ref, 2, *p2, n2, shape='R', w=w, h=h, smd=True)
    parts.append((ref, val, '0805', lcsc, x, y, 90 if vertical else 0))
LC = {'100R': 'C17408', '1k': 'C17513', '10k': 'C17414', '2k': 'C17604'}
def res(ref, x, y, n1, n2, val, vertical=False, lab=None):
    r0805(ref, x, y, n1, n2, val, LC[val], vertical)
    if lab: text(f'{ref} {val}', *lab, 0.7)

# ---------------- ESP32-S3-DevKitC-1, 2x22, slots fit 22.86 and 25.40 mm row spacing, USB end overhangs bottom edge
JL = ['3V3','3V3','RST','4','5','6','7','15','16','17','18','8','3','46','9','10','11','12','13','14','5V','GND']
JR = ['GND','TX','RX','1','2','42','41','40','39','38','37','36','35','0','45','48','47','21','20','19','GND','GND']
LN = {0:'3V3',1:'3V3',3:'G4',4:'G5',5:'G6',6:'G7',7:'ARM',8:'G16',9:'G17',10:'ELRS_RX',11:'SDA',12:'SOL_SENSE',14:'SCL',
      15:'NTC',16:'LEAK',17:'G12',18:'G13',19:'ESTOP',20:'5V_ESP',21:'GND'}
RN = {0:'GND',3:'IS_L',4:'IS_R',5:'G42',6:'G41',16:'ECHO',17:'TRIG',20:'GND',21:'GND'}
XL, XR, Y0 = 38.1, 62.23, 13.97
ey = lambda i: Y0 + 2.54 * i
for i in range(22):
    pad('U1', f'L{i}', XL, ey(i), LN.get(i, f'NC_L{i}'), shape='O', w=3.07, h=1.8, slot=(XL - 0.635, XL + 0.635))
    pad('U1', f'R{i}', XR, ey(i), RN.get(i, f'NC_R{i}'), shape='O', w=3.07, h=1.8, slot=(XR - 0.635, XR + 0.635))
    text(JL[i], XL + 2.0, ey(i), 0.8, 'l'); text(JR[i], XR - 2.0, ey(i), 0.8, 'r')
line((35.6, 8.0), (64.7, 8.0)); line((35.6, 8.0), (35.6, 12.0)); line((64.7, 8.0), (64.7, 12.0))
text('ESP32-S3-DevKitC-1', 50.165, 9.6, 1.0, 'c'); text('ANTENNA UP', 50.165, 11.4, 0.7, 'c')
text('USB', 50.165, 69.6, 1.0, 'c')

# ---------------- left edge: motor drivers + MOSFET modules
LBL8 = ['RPWM','LPWM','R_EN','L_EN','R_IS','L_IS','VCC','GND']
header('J1', 5.08, 10.16, ['L_RPWM','L_LPWM','ARM','ARM','IS_L','IS_L','3V3','GND'], LBL8)
header('J2', 5.08, 33.02, ['R_RPWM','R_LPWM','ARM','ARM','IS_R','IS_R','3V3','GND'], LBL8)
header('J3', 5.08, 53.34, ['BELT','GND'], ['J3 BELT PWM','GND']); header('J4', 5.08, 59.69, ['PUMP','GND'], ['J4 PUMP PWM','GND'])
text('J1 BTS7960 LEFT', 1.3, 8.0, 0.85); text('J2 BTS7960 RIGHT', 1.3, 30.9, 0.85)

# ---------------- top edge (clear of the module antenna)
header('J5', 12.7, 5.08, ['5V_IN','GND','ELRS_RX'], ['5V','G','TX'], dx=2.54, dy=0, side='d')
header('J6', 22.86, 5.08, ['3V3','GND','SDA','SCL'], ['3V3','G','SDA','SCL'], dx=2.54, dy=0, side='d')
header('J7', 68.58, 5.08, ['3V3','GND','SDA','SCL'], ['3V3','G','SDA','SCL'], dx=2.54, dy=0, side='d')
header('J8', 80.01, 5.08, ['5V_IN','LED_DIN','GND'], ['5V','DIN','G'], dx=2.54, dy=0, side='d')
text('J5 ELRS', 12.7, 2.3, 0.8); text('J6 I2C', 22.86, 2.3, 0.8); text('J7 I2C', 68.58, 2.3, 0.8); text('J8 WS2812', 80.01, 2.3, 0.8)

# ---------------- right edge
header('J9', 95.25, 10.16, ['5V_IN','TRIG','ECHO_RAW','GND'], ['5V','TR','EC','G'], side='l')
header('J10', 95.25, 22.86, ['NTC','GND'], ['NTC','G'], side='l')
header('J11', 95.25, 30.48, ['3V3','LEAK','GND'], ['3V3','SIG','G'], side='l')
header('J12', 95.25, 40.64, ['MBUS','GND'], ['MBUS','G'], side='l')
header('J13', 92.71, 50.8, ['12V','GND','5V_IN'], ['BAT+','GND','5V'], dy=5.08, side='l', big=True)
text('J9 SONAR', 99.0, 8.0, 0.8, 'r'); text('J10 NTC BATT', 99.0, 20.75, 0.8, 'r'); text('J11 LEAK', 99.0, 28.4, 0.8, 'r')
text('J12 E-STOP SENSE', 99.0, 38.55, 0.75, 'r'); text('J13 POWER IN', 99.0, 47.6, 0.8, 'r')
# bottom-left: siren terminal
header('J14', 15.24, 66.675, ['12V','SIREN_N'], ['BAT+','SIREN-'], dx=5.08, dy=0, side='u', big=True)
text('J14 SIREN', 26.0, 66.675, 0.8)

# ---------------- passives on the ESP escape rows (pad2 faces the ESP)
RX = 33.02
for ref, i, out, gp in [('R1',3,'L_RPWM','G4'),('R2',4,'L_LPWM','G5'),('R3',5,'R_RPWM','G6'),('R4',6,'R_LPWM','G7'),
                        ('R5',8,'BELT','G16'),('R6',9,'PUMP','G17'),('R12',17,'SIREN_G','G12'),('R13x',18,'LED_DIN','G13')]:
    res(ref.replace('x',''), RX, ey(i), out, gp, '100R')
res('R7', RX, ey(7), 'GND', 'ARM', '10k')
res('R15', RX, ey(15), '3V3', 'NTC', '10k')
res('R16', RX, ey(16), '3V3', 'LEAK', '10k')
res('R18', RX, ey(19), 'GND', 'ESTOP', '2k')
text('R1-R6 R12 R13 100R', 27.0, 18.6, 0.7, 'c'); text('R7 10k', 28.5, ey(7), 0.7, 'r')
text('R15 R16 10k', 28.5, ey(15.5), 0.7, 'r'); text('R18 2k', 28.5, ey(19), 0.7, 'r')
res('R8', 67.31, ey(3), 'IS_L', 'GND', '1k'); res('R9', 67.31, ey(4), 'IS_R', 'GND', '1k')
text('R8 R9 1k IS', 70.0, ey(3.5), 0.7)
res('R10', 67.31, ey(16), 'ECHO', 'ECHO_RAW', '1k'); res('R11', 67.31, ey(15), 'ECHO', 'GND', '2k')
text('R10 1k R11 2k', 70.0, ey(15.5), 0.7)
res('R14', 27.94, ey(17), 'GND', 'SIREN_G', '10k', lab=(27.94, ey(17) - 1.6))
res('R17', 88.9, 40.64, 'ESTOP', 'MBUS', '10k', lab=None); text('R17 10k', 86.6, 40.64, 0.7, 'r')
# Q1 AO3400A SOT-23 (KiCad orientation): 1=G 2=S 3=D
qx, qy = 22.225, ey(17) + 0.0
pad('Q1', 1, qx - 1.1, qy - 0.95, 'SIREN_G', shape='R', w=1.325, h=0.8, smd=True)
pad('Q1', 2, qx - 1.1, qy + 0.95, 'GND', shape='R', w=1.325, h=0.8, smd=True)
pad('Q1', 3, qx + 1.1, qy, 'SIREN_N', shape='R', w=1.325, h=0.8, smd=True)
parts.append(('Q1', 'AO3400A', 'SOT-23', 'C20917', qx, qy, 0)); text('Q1', qx, qy - 2.2, 0.8, 'c')
# D1 SS34 flyback across siren (K=+12V), D2 SS34 5V_IN -> ESP 5V (K toward ESP)
def sma(ref, x, y, k_net, a_net, k_right):
    kx, ax = (x + 2.0, x - 2.0) if k_right else (x - 2.0, x + 2.0)
    pad(ref, 1, kx, y, k_net, shape='R', w=2.5, h=1.7, smd=True); pad(ref, 2, ax, y, a_net, shape='R', w=2.5, h=1.7, smd=True)
    parts.append((ref, 'SS34', 'SMA', 'C8678', x, y, 180 if k_right else 0))
    line((kx - 0.5 if k_right else kx + 0.5, y - 1.3), (kx - 0.5 if k_right else kx + 0.5, y + 1.3))
sma('D1', 20.32, 62.23, '12V', 'SIREN_N', False); text('D1', 20.32, 60.6, 0.8, 'c')
sma('D2', 31.75, ey(20), '5V_ESP', '5V_IN', True); text('D2', 27.4, ey(20), 0.8, 'r')
r0805('C1', 86.36, 60.96, '5V_IN', 'GND', '10uF 25V', 'C15850'); text('C1', 86.36, 62.7, 0.7, 'c')
r0805('C2', 86.36, 50.8, '12V', 'GND', '10uF 25V', 'C15850'); text('C2', 86.36, 52.5, 0.7, 'c')

# ---------------- v3.1: grow the board 12.7 mm at the top for lights + solar sense (USB end stays on the bottom edge)
DY = 12.7; H += DY
for p in pads: p['y'] += DY
texts[:] = [(s, x, y + DY, h, a) for s, x, y, h, a in texts]
silk[:] = [(k, tuple((x, y + DY) for x, y in d)) for k, d in silk]
parts[:] = [(r, v, f, l, x, y + DY, rot) for r, v, f, l, x, y, rot in parts]
eY = lambda i: ey(i) + DY
for x, y in [(3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5)]: npth.append((x, y, 3.2))
text(TITLE, 44.0, 3.6, 1.1, 'c'); text('Thaksin Univ. 2026 Rev P', 44.0, 5.6, 0.8, 'c')
# lights: low-side AO3400, + side is the battery (net 12V = BAT+)
header('J15', 66.04, 7.62, ['12V','HEAD_N'], ['BAT+','LED-'], dx=5.08, dy=0, side='d', big=True)
header('J16', 81.28, 7.62, ['12V','NAV_N'], ['BAT+','LED-'], dx=5.08, dy=0, side='d', big=True)
text('J15 HEADLIGHT', 68.58, 3.6, 0.75, 'c'); text('J16 NAV LIGHTS', 83.82, 3.6, 0.75, 'c')
def sot(ref, x, y, g, d):
    pad(ref, 1, x - 1.1, y - 0.95, g, shape='R', w=1.325, h=0.8, smd=True)
    pad(ref, 2, x - 1.1, y + 0.95, 'GND', shape='R', w=1.325, h=0.8, smd=True)
    pad(ref, 3, x + 1.1, y, d, shape='R', w=1.325, h=0.8, smd=True)
    parts.append((ref, 'AO3400A', 'SOT-23', 'C20917', x, y, 0)); text(ref, x - 3.0, y, 0.75, 'r')
sot('Q2', 73.66, 12.7, 'HEAD_G', 'HEAD_N'); sot('Q3', 88.9, 12.7, 'NAV_G', 'NAV_N')
res('R21', 67.31, eY(5), 'G42', 'HEAD_G', '100R'); res('R22', 67.31, eY(6), 'G41', 'NAV_G', '100R')
res('R23', 77.47, 12.7, 'HEAD_G', 'GND', '10k'); res('R24', 92.71, 12.7, 'NAV_G', 'GND', '10k')
text('R21 R22 100R', 70.0, eY(5.5), 0.7)
# solar panel voltage -> GPIO3 (10k/1k: 22 V Voc -> 2.0 V). Dark panel = night.
header('J17', 15.24, 7.62, ['SOLAR_V', 'GND'], ['SOL+', 'G'], dx=2.54, dy=0, side='d')
text('J17 SOLAR SENSE', 19.5, 7.62, 0.75)
res('R19', RX, eY(12), 'SOLAR_V', 'SOL_SENSE', '10k'); res('R20', RX, eY(13), 'GND', 'SOL_SENSE', '1k')
text('R19 10k R20 1k', 28.5, eY(12.5), 0.7, 'r')

if os.path.exists('routes.py'): exec(open('routes.py').read())
