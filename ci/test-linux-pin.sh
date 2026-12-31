#!/bin/sh
# Compare the packaged runtime with the exact agent-desktop v1.3.1 ARM64 release.
set -eu
cd "$(dirname "$0")/.."
mkdir -p .build/linux-pin
runtime=${1:-plugin/runtime}
archive=agent-desktop-v1.3.1-aarch64-unknown-linux-gnu.tar.gz
digest=438990a703fbeb19775596c341c3701435e80adbfa1b2f64b82ff17567d5573b
if [ ! -f ".build/linux-pin/$archive" ]; then
    curl -fsSL --retry 3 --proto '=https' --proto-redir '=https' \
        "https://github.com/vercel-labs/agent-desktop/releases/download/v1.3.1/$archive" -o ".build/linux-pin/$archive"
fi
printf '%s  %s\n' "$digest" ".build/linux-pin/$archive" | shasum -a 256 -c -
tar xzf ".build/linux-pin/$archive" -C .build/linux-pin agent-desktop
docker build --platform linux/arm64 -t ferro-desktop-test:local - <ci/linux.Dockerfile
stage=$(mktemp -d .build/paired.XXXXXX)
trap 'rm -rf "$stage"' EXIT
export COPYFILE_DISABLE=1
tar -cf "$stage/payload.tar" .build/linux-pin/agent-desktop ci/test_linux.py ci/test_randr.py tests/fixtures/atspi_app.py \
    -C "$runtime" ferro-desktop ferro-desktop-linux-aarch64
docker run --rm -i --platform linux/arm64 --network none --cap-drop ALL --read-only --user 1000:1000 \
    --tmpfs /tmp:rw,exec,size=256m -e HOME=/tmp -w /tmp ferro-desktop-test:local sh -ec '
    tar --warning=no-unknown-keyword -xf -
    export FERRO_TEST_RUNTIME=/tmp/ferro-desktop
    export AGENT_DESKTOP_LINUX=/tmp/.build/linux-pin/agent-desktop
    FERRO_PRIVATE_XVFB=1 xvfb-run -a python3 -B ci/test_randr.py -v
    FERRO_PRIVATE_XVFB=1 dbus-run-session -- xvfb-run -a python3 -B ci/test_linux.py -v LinuxDesktop.test_inventory_unmanaged
    FERRO_TEST_WM=1 FERRO_PRIVATE_XVFB=1 dbus-run-session -- xvfb-run -a sh -ec "openbox >/dev/null 2>&1 & sleep .35; python3 -B ci/test_linux.py -v"
' <"$stage/payload.tar"
