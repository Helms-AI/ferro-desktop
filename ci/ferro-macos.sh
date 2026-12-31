#!/bin/sh
set -eu
mkdir -p .build/release
archive=ferro-v0.5.1-macos-arm64.tar.gz
digest=301fc41980438f91aef5bef01dde56388a0009c85b1c2d23e0612752f2563bf8
if [ ! -f ".build/release/$archive" ]; then
    curl --fail --silent --show-error --location --retry 3 --proto '=https' --proto-redir '=https' \
        "https://github.com/Helms-AI/ferro/releases/download/v0.5.1/$archive" -o ".build/release/$archive"
fi
printf '%s  %s\n' "$digest" ".build/release/$archive" | shasum -a 256 -c -
tar xzf ".build/release/$archive" -C .build/release ferro
