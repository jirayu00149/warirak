#!/bin/bash
# Rebuild the Warirak camera + AI on a freshly installed Raspberry Pi OS, then make it start at every boot.
# Run on the Pi AFTER the device token is configured (python3 ~/warirak-monitor/monitor_agent.py configure):
#   curl -fsSL https://raw.githubusercontent.com/jirayu00149/warirak/main/hardware/pi/pi_rebuild_camera.sh | bash
# Asks for the sudo password. Never prints or reads the device token.
set -eu
RAW=https://raw.githubusercontent.com/jirayu00149/warirak/main/hardware/pi
KIT="$HOME/Warirak_Pi5_Kit"
MON="$HOME/warirak-monitor"
[ -f "$HOME/.config/warirak/device.json" ] || { echo "ERROR: device token not configured yet. Run first:"; echo "  mkdir -p ~/warirak-monitor && cd ~/warirak-monitor && curl -fsSL $RAW/monitor_agent.py -o monitor_agent.py && python3 monitor_agent.py configure"; exit 1; }

echo "== 1/6 system packages (sudo password may be asked)"
sudo apt-get update -qq
sudo apt-get install -y git unzip python3-venv libgl1 >/dev/null
sudo apt-get install -y libglib2.0-0t64 >/dev/null 2>&1 || sudo apt-get install -y libglib2.0-0 >/dev/null

echo "== 2/6 project kit -> $KIT"
if [ -d "$KIT/.git" ]; then git -C "$KIT" pull --ff-only -q; else git clone --depth 1 -q https://github.com/jirayu00149/warirak "$KIT"; fi
cd "$KIT/frontend/assets/models"
[ -d warirak-yolo26n-public-v4_ncnn_model ] || unzip -oq warirak-yolo26n-public-v4-ncnn.zip
[ -f warirak-yolo26n-public-v4_ncnn_model/model.ncnn.bin ] || { echo "ERROR: NCNN model not found after unzip"; exit 1; }

echo "== 3/6 Python environment (first time takes 10-20 minutes on a Pi)"
FREE_MB=$(df -Pm "$HOME" | awk 'NR==2{print $4}')
echo "free space in home: ${FREE_MB} MB"
[ "$FREE_MB" -ge 3000 ] || { echo "ERROR: need at least 3000 MB free on the SD card (have ${FREE_MB} MB). Free space or use a bigger card, then run again."; df -h / /tmp; exit 1; }
export TMPDIR="$HOME/.cache/warirak-pip-tmp"; mkdir -p "$TMPDIR"   # /tmp is a small RAM disk on new Pi OS
export PIP_NO_CACHE_DIR=1
[ -x "$KIT/.venv/bin/python" ] || python3 -m venv "$KIT/.venv"
"$KIT/.venv/bin/python" -m pip install -q --upgrade pip
"$KIT/.venv/bin/python" -m pip install -q -r "$KIT/hardware/pi/requirements.txt"
"$KIT/.venv/bin/python" -c 'import cv2, ncnn, ultralytics; print("AI dependencies OK")'
rm -rf "$TMPDIR"

echo "== 4/6 camera sender files -> $MON"
mkdir -p "$MON"
for f in phone_camera.py detection_frame.py monitor_agent.py; do cp "$KIT/hardware/pi/$f" "$MON/$f"; done

echo "== 5/6 find camera + test (pi_camera_setup.sh)"
curl -fsSL "$RAW/pi_camera_setup.sh" | bash
grep -q source "$HOME/.config/warirak/phone-camera.json" 2>/dev/null || { echo "ERROR: no camera found; plug the USB camera into the Pi and run this again"; exit 1; }

echo "== 6/6 start camera at every boot"
curl -fsSL "$RAW/install_camera_service.sh" | bash
