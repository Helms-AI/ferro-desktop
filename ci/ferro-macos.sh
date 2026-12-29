#!/bin/sh
set -eu
mkdir -p .build/release
archive=ferro-v0.2.0-macos-arm64.tar.gz
digest=5fac3d3c0a88bba51ad91268bd02183be1607415c17e079d470855089118b10f
if [ ! -f ".build/release/$archive" ]; then
    curl --fail --silent --show-error --location --retry 3 --proto '=https' --proto-redir '=https' \
        "https://github.com/Helms-AI/ferro/releases/download/v0.2.0/$archive" -o ".build/release/$archive"
fi
printf '%s  %s\n' "$digest" ".build/release/$archive" | shasum -a 256 -c -
tar xzf ".build/release/$archive" -C .build/release ferro
