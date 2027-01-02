#!/bin/sh
# Exercise the finished Linux program in a private session with no host display.
# FERRO_BUILT is a folder that ferro-kit build made with --preview, so it also holds the test program.
set -eu
cd "$(dirname "$0")/.."
runtime=${FERRO_BUILT:?Run: ferro-kit build --preview --platform linux-aarch64, then set FERRO_BUILT to its output folder}/plugin/runtime
mkdir -p .build
docker build --platform linux/arm64 -t ferro-desktop-test:local - <ci/linux.Dockerfile
data=$(sed -n 's/.*"data_folder":"\([^"]*\)".*/\1/p' "$FERRO_BUILT/build.json")
stage=$(mktemp -d .build/linux-test.XXXXXX)
trap 'rm -rf "$stage"' EXIT
export COPYFILE_DISABLE=1
cp "$runtime/ferro-desktop" "$runtime/ferro-desktop-linux-aarch64" "$FERRO_BUILT/tests/ferro-desktop-event-faults" "$stage/"
chmod 755 "$stage"/ferro-desktop*
tar -cf "$stage/input.tar" ci/test_linux.py ci/test_event_faults.py tests/fixtures/atspi_app.py \
    -C "$stage" ferro-desktop ferro-desktop-linux-aarch64 ferro-desktop-event-faults
docker run --rm -i --platform linux/arm64 -e FERRO_DATA_FOLDER="$data" --network none --cap-drop ALL --read-only --user 1000:1000 \
    --tmpfs /tmp:rw,exec,size=256m -e HOME=/tmp -w /tmp ferro-desktop-test:local sh -ec '
    tar --warning=no-unknown-keyword -xf -
    mkdir "/tmp/Plugin Space"
    mv ferro-desktop ferro-desktop-linux-aarch64 "/tmp/Plugin Space/"
    export FERRO_TEST_RUNTIME="/tmp/Plugin Space/ferro-desktop"
    export FERRO_FAULT_PROBE=/tmp/ferro-desktop-event-faults
    FERRO_TEST_WM=1 FERRO_PRIVATE_XVFB=1 dbus-run-session -- xvfb-run -a sh -ec "openbox >/dev/null 2>&1 & sleep .35; python3 -B ci/test_linux.py -v"
    FERRO_PRIVATE_XVFB=1 dbus-run-session -- xvfb-run -a python3 -B ci/test_linux.py -v LinuxDesktop.test_windows_cua LinuxDesktop.test_windows_frame LinuxDesktop.test_windows_activation
    dbus-run-session -- xvfb-run -a python3 -B ci/test_event_faults.py -v
' <"$stage/input.tar"
sh ci/test-firefox.sh "$runtime"
