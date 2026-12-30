#!/bin/bash
# Downloads Crate into ~/Crate and installs it. Run again to update.
set -e
command -v curl >/dev/null || { sudo apt update && sudo apt install -y curl; }
mkdir -p "$HOME/Crate"
curl -fL https://github.com/SmielTig/Crate/archive/refs/heads/main.tar.gz -o /tmp/crate.tar.gz
tar -xzf /tmp/crate.tar.gz -C "$HOME/Crate" --strip-components=1
bash "$HOME/Crate/build-linux.sh"
