#!/bin/sh
# Offline X11 fixture. Only an explicit second argument adds the pinned CLI.
set -eu
cd "$(dirname "$0")/.."
runtime=${1:?Give the folder that holds the Linux program}
docker build --platform linux/arm64 -t ferro-firefox:local - <ci/firefox.Dockerfile
stage=$(mktemp -d .build/firefox.XXXXXX)
trap 'rm -rf "$stage"' EXIT
export COPYFILE_DISABLE=1
cp "$runtime/ferro-desktop-linux-aarch64" "$stage/"
install -m 755 plugin/runtime/ferro-desktop "$stage/ferro-desktop"
if [ -n "${2:-}" ]; then cp "$2" "$stage/agent-desktop"; fi
tar -cf "$stage/input.tar" ci/test_firefox.py tests/fixtures/firefox.html -C "$stage" ferro-desktop ferro-desktop-linux-aarch64 ${2:+agent-desktop}
docker run --rm -i --platform linux/arm64 --network none --cap-drop ALL --read-only --user 1000:1000 \
    --tmpfs /tmp:rw,exec,size=512m --shm-size=256m -e HOME=/tmp -w /tmp ferro-firefox:local sh -ec '
    tar --warning=no-unknown-keyword -xf -
    export DO_NOT_TRACK=1 AGENT_DESKTOP_HOME=/tmp/agent GTK_MODULES=gail:atk-bridge
    dbus-run-session -- xvfb-run -a sh -ec "openbox >/dev/null 2>&1 & sleep .35; python3 -B ci/test_firefox.py -v"
' <"$stage/input.tar"
