#!/bin/bash
# Installs Crate for the current user and adds it to the app menu (Ubuntu/Debian)
set -e
cd "$(dirname "$0")"
DIR="$PWD"
sudo apt update
sudo apt install -y python3-venv python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1 \
  gstreamer1.0-libav gstreamer1.0-plugins-good
python3 -m venv --system-site-packages .venv-linux
.venv-linux/bin/python -m pip install -U -r requirements.txt
mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/crate.desktop <<DESKTOP
[Desktop Entry]
Type=Application
Name=Crate
Exec="$DIR/.venv-linux/bin/python" "$DIR/app.py"
Icon=$DIR/icon.png
Categories=AudioVideo;Audio;
DESKTOP
echo "Done. Open Crate from your app menu. Keep this folder where it is."
if ! command -v deno >/dev/null && [ ! -x "$HOME/.deno/bin/deno" ]; then
  echo "One more step: install Deno from https://deno.com so YouTube downloads work."
fi
