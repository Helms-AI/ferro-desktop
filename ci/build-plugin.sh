#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ "$(uname -sm)" != "Darwin arm64" ]; then
    echo "Assembling the universal plugin requires macOS arm64." >&2
    exit 1
fi
mkdir -p .build/release plugin/runtime
archive=ferro-v0.2.0-macos-arm64.tar.gz
digest=5fac3d3c0a88bba51ad91268bd02183be1607415c17e079d470855089118b10f
if [ ! -f ".build/release/$archive" ]; then
    curl --fail --silent --show-error --location --retry 3 --proto '=https' --proto-redir '=https' \
        "https://github.com/Helms-AI/ferro/releases/download/v0.2.0/$archive" -o ".build/release/$archive"
fi
printf '%s  %s\n' "$digest" ".build/release/$archive" | shasum -a 256 -c -
tar xzf ".build/release/$archive" -C .build/release ferro
.build/release/ferro check --plugger plugger.lock src
.build/release/ferro build --plugger plugger.lock src -o plugin/runtime/ferro-desktop-macos-arm64
if [ ! -f .build/linux-artifact/ferro-desktop-linux-aarch64 ] || [ "${GITHUB_ACTIONS:-}" != true ]; then
    sh ci/linux-package.sh
fi
install -m 755 .build/linux-artifact/ferro-desktop-linux-aarch64 plugin/runtime/ferro-desktop-linux-aarch64
install -m 755 ci/launch.sh plugin/runtime/ferro-desktop
python3 -B ci/build_library.py
mkdir -p plugin/include
cp embedded/agent_desktop.h embedded/cua_driver_abi.h plugin/include/
cp .build/libferro_desktop.dylib plugin/runtime/
