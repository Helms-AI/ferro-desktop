#!/bin/sh
# Build the same ELF and exercise it in a private session with no host display.
set -eu
cd "$(dirname "$0")/.."
mkdir -p .build/linux-release .build/linux-artifact
archive=ferro-v0.5.1-linux-aarch64.tar.gz
digest=c70dec65cecc15d502856bcbe6cbccdfffa5f667924313e710b26c8c89ecd1cc
if [ ! -f ".build/linux-release/$archive" ]; then
    curl -fsSL --retry 3 --proto '=https' --proto-redir '=https' \
        "https://github.com/Helms-AI/ferro/releases/download/v0.5.1/$archive" -o ".build/linux-release/$archive"
fi
printf '%s  %s\n' "$digest" ".build/linux-release/$archive" | shasum -a 256 -c -
tar xzf ".build/linux-release/$archive" -C .build/linux-release ferro
docker build --platform linux/arm64 -t ferro-desktop-test:local - <ci/linux.Dockerfile
stage=$(mktemp -d .build/linux-test.XXXXXX)
trap 'rm -rf "$stage"' EXIT
export COPYFILE_DISABLE=1
tar -cf "$stage/input.tar" src providers/linux providers/common plugger.lock ci/test_linux.py ci/build-linux.sh ci/launch.sh \
    tests/fixtures/atspi_app.py tests/fixtures/event_read_failure.c ci/test_event_faults.py .build/linux-release/ferro
docker run --rm -i --platform linux/arm64 --network none --cap-drop ALL --read-only --user 1000:1000 \
    --tmpfs /tmp:rw,exec,size=256m -e HOME=/tmp -w /tmp ferro-desktop-test:local sh -ec '
    tar --warning=no-unknown-keyword -xf -
    export PATH=/tmp/.build/linux-release:$PATH
    export FERRO_TEST_RUNTIME="/tmp/Plugin Space/ferro-desktop"
    sh ci/build-linux.sh "$FERRO_TEST_RUNTIME-linux-aarch64" >&2
    install -m 755 ci/launch.sh "$FERRO_TEST_RUNTIME"
    FERRO_TEST_WM=1 FERRO_PRIVATE_XVFB=1 dbus-run-session -- xvfb-run -a sh -ec "openbox >/dev/null 2>&1 & sleep .35; python3 -B ci/test_linux.py -v" >&2
    FERRO_PRIVATE_XVFB=1 dbus-run-session -- xvfb-run -a python3 -B ci/test_linux.py -v LinuxDesktop.test_windows_cua LinuxDesktop.test_windows_frame LinuxDesktop.test_windows_activation >&2
    dbus-run-session -- xvfb-run -a python3 -B ci/test_event_faults.py -v >&2
    cat "$FERRO_TEST_RUNTIME-linux-aarch64"
' <"$stage/input.tar" >"$stage/elf"
chmod 755 "$stage/elf"
mv "$stage/elf" .build/linux-artifact/ferro-desktop-linux-aarch64
