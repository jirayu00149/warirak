# Warirak controller PCB v1 (ESP32 DOIT DevKit V1, 30 pin)

80 x 60 mm, 2 layers, 1.6 mm, 1 oz, all through-hole. Order `Warirak_CTRL_v1_Gerber.zip` at JLCPCB.

- `board.py` geometry (single source of truth), `gen.py` writes Gerber/Excellon,
  `check.py` re-reads the files and checks shorts, opens and 0.2 mm clearance, `preview.py` renders PNGs.
- ESP32 socket holes are plated slots so both 22.86 mm and 25.40 mm row spacing fit.
- Relay: GPIO23 HIGH = pump ON (NPN Q1). ARM: GPIO4 with 10k pull-down. BTS VCC = ESP 3V3.
