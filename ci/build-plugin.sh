#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ "$(uname -sm)" != "Darwin arm64" ]; then
    echo "Assembling the universal plugin requires macOS arm64." >&2
    exit 1
fi
mkdir -p .build/release plugin/runtime
sh ci/ferro-macos.sh
python3 -B ci/test_clipboard.py
python3 -B ci/test_window_spaces.py
python3 -B ci/test_app_inventory.py
python3 -B ci/test_browser_snapshot.py
python3 -B ci/test_browser_binding.py
.build/release/ferro test src/capture_timing.ferro
.build/release/ferro test src/highlight_timing.ferro
.build/release/ferro test src/tree_reads.ferro
.build/release/ferro test src/style_ranges.ferro
.build/release/ferro test embedded/ref_layout.ferro
.build/release/ferro check --plugger plugger.lock src
.build/release/ferro build --plugger plugger.lock src -o plugin/runtime/ferro-desktop-macos-arm64
FERRO_TEST_RUNTIME=plugin/runtime/ferro-desktop-macos-arm64 python3 -B ci/test_browser_prepare.py
if [ ! -f .build/linux-artifact/ferro-desktop-linux-aarch64 ] || [ "${GITHUB_ACTIONS:-}" != true ]; then
    sh ci/linux-package.sh
fi
install -m 755 .build/linux-artifact/ferro-desktop-linux-aarch64 plugin/runtime/ferro-desktop-linux-aarch64
windows=ferro-desktop-windows-x86_64.exe
if [ -f ".build/windows-artifact/$windows" ]; then
    install -m 755 ".build/windows-artifact/$windows" "plugin/runtime/$windows"
elif [ "${GITHUB_ACTIONS:-}" = true ]; then
    echo "Missing tested Windows x64 artifact" >&2
    exit 1
else
    rm -f "plugin/runtime/$windows"
    echo "Windows x64 omitted from local build. Supply the matching Windows CI artifact for universal packaging." >&2
fi
install -m 755 ci/launch.sh plugin/runtime/ferro-desktop
python3 -B ci/build_library.py
mkdir -p plugin/include
cp embedded/agent_desktop.h embedded/cua_driver_abi.h plugin/include/
cp .build/libferro_desktop.dylib plugin/runtime/
