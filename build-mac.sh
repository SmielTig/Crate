#!/bin/bash
set -e
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "Install Python 3.12 from python.org first."; exit 1; }
if ! command -v deno >/dev/null; then
  command -v brew >/dev/null || { echo "Install Deno (https://deno.com) or Homebrew, then run this again."; exit 1; }
  brew install deno
fi
python3 -m venv .venv-mac
source .venv-mac/bin/activate
python -m pip install -U -r requirements.txt pillow
pyinstaller --noconfirm --windowed --name Crate --icon icon.png --add-data "static:static" \
  --collect-all yt_dlp --collect-all yt_dlp_ejs app.py
echo "Done. Drag dist/Crate.app into your Applications folder."
