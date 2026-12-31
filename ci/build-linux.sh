#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
target=${1:-.build/ferro-desktop}
mkdir -p "$(dirname "$target")"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
ferro build --target linux-aarch64 --emit obj --plugger plugger.lock providers/linux -o "$stage/desktop.o"
clang "$stage/desktop.o" -latspi -l:libsqlite3.so.0 -l:libcairo.so.2 -l:libz.so.1 -l:libxcb.so.1 -l:libXrandr.so.2 -l:libX11.so.6 -l:libXtst.so.6 -l:libXext.so.6 -lgobject-2.0 -lglib-2.0 -o "$target"
