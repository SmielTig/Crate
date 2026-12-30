#!/bin/bash
# Downloads Crate into ~/Crate and builds it. Run again to update.
set -e
mkdir -p "$HOME/Crate"
curl -fL https://github.com/SmielTig/Crate/archive/refs/heads/main.tar.gz -o /tmp/crate.tar.gz
tar -xzf /tmp/crate.tar.gz -C "$HOME/Crate" --strip-components=1
bash "$HOME/Crate/build-mac.sh"
open "$HOME/Crate/dist"
