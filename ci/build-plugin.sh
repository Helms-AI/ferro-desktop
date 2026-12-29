#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ "$(uname -sm)" != "Darwin arm64" ]; then
    echo "Assembling the universal plugin requires macOS arm64." >&2
    exit 1
fi
mkdir -p .build/release plugin/runtime
sh ci/ferro-macos.sh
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
