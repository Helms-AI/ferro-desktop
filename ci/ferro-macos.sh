#!/bin/sh
set -eu
mkdir -p .build/release
archive=ferro-v0.5.2-macos-arm64.tar.gz
digest=bd1bb454c0fdebdf4651c066c2cc9b89df9672d561aef3d0a84e5ef3afb3217e
if [ ! -f ".build/release/$archive" ]; then
    curl --fail --silent --show-error --location --retry 3 --proto '=https' --proto-redir '=https' \
        "https://github.com/Helms-AI/ferro/releases/download/v0.5.2/$archive" -o ".build/release/$archive"
fi
printf '%s  %s\n' "$digest" ".build/release/$archive" | shasum -a 256 -c -
tar xzf ".build/release/$archive" -C .build/release ferro
