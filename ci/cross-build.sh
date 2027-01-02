#!/bin/sh
# Build the Linux or Windows program on any computer that has Ferro and Zig.
# The system libraries are not here, so each is replaced by a stub that holds only the names this program uses.
set -eu
cd "$(dirname "$0")/.."
platform=$1
target=$2
# A test program swaps one file for a fixture that fails on purpose: event-faults on Linux,
# negative-cursor, unavailable-state or interrupted-styles on Windows.
variant=${3:-}
ferro=${FERRO_BIN:-ferro}
zig=${FERRO_ZIG:-zig}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$(dirname "$target")"

# Names that an object file needs from elsewhere and that start with a prefix.
names() { nm -u "$1" | awk '{ print $NF }' | grep "^$2" | sort -u; }

case "$platform" in
linux-aarch64)
    "$ferro" build --target linux-aarch64 --emit obj --plugger plugger.lock providers/linux -o "$work/desktop.o"
    names "$work/desktop.o" . >"$work/needed"
    stub() {
        grep -E "$2" "$work/needed" | grep -vE "${3:-^$}" | sed 's/.*/void &(void) {}/' >"$work/stub.c" || true
        test -s "$work/stub.c" || { echo "$1: the program uses nothing from it" >&2; exit 1; }
        "$zig" cc -target aarch64-linux-gnu.2.39 -shared -nostdlib -fno-builtin -w -Wl,-soname,"$1" "$work/stub.c" -o "$work/$1"
    }
    stub libatspi.so.0 '^atspi_'
    stub libsqlite3.so.0 '^sqlite3_'
    stub libcairo.so.2 '^cairo_'
    stub libz.so.1 '^(inflate|crc32|zlibVersion)'
    stub libxcb.so.1 '^xcb_'
    stub libXrandr.so.2 '^XRR'
    stub libXtst.so.6 '^XTest'
    stub libXext.so.6 '^XShape'
    stub libX11.so.6 '^X' '^(XRR|XTest|XShape)'
    stub libgobject-2.0.so.0 '^g_object_'
    stub libglib-2.0.so.0 '^g_' '^g_object_'
    case "$variant" in
    "") set -- "$work/desktop.o" ;;
    event-faults)
        "$zig" cc -target aarch64-linux-gnu.2.39 -std=c11 -Wall -Wextra -Werror -c tests/fixtures/event_read_failure.c -o "$work/faults.o"
        set -- "$work/desktop.o" "$work/faults.o" -Wl,--wrap=atspi_accessible_get_role_name -Wl,--wrap=atspi_text_get_attribute_run -Wl,--wrap=g_get_monotonic_time
        ;;
    *) echo "Unknown Linux test program: $variant" >&2; exit 2 ;;
    esac
    "$zig" cc -target aarch64-linux-gnu.2.39 -s "$@" "$work"/lib*.so.* -o "$target"
    ;;
windows-x86_64)
    "$ferro" build --target windows-x86_64 --plugger plugger.lock providers/windows -o "$work/desktop.obj"
    uia=providers/windows/uia_abi.cpp
    cursor=
    case "$variant" in
    "") ;;
    negative-cursor)
        cursor="$work/cursor.obj"
        "$zig" cc -target x86_64-windows-gnu -O2 -Wall -Wextra -Werror -c tests/fixtures/negative_cursor.c -o "$cursor"
        ;;
    unavailable-state) uia=tests/fixtures/UnavailableState.cpp ;;
    interrupted-styles) uia=tests/fixtures/InterruptedStyles.cpp ;;
    *) echo "Unknown Windows test program: $variant" >&2; exit 2 ;;
    esac
    "$zig" c++ -target x86_64-windows-gnu -O2 -Wall -Wextra -Werror -c "$uia" -o "$work/uia.obj"
    # Ferro's Windows runtime already declares CloseHandle, so the provider uses another name for it.
    printf '%s\n' '#include <windows.h>' 'int _fltused = 0;' 'BOOL win_close(HANDLE h) { return CloseHandle(h); }' >"$work/names.c"
    "$zig" cc -target x86_64-windows-gnu -O2 -c "$work/names.c" -o "$work/names.obj"
    { echo 'LIBRARY winsqlite3.dll'; echo EXPORTS; names "$work/desktop.obj" sqlite3_; } >"$work/winsqlite3.def"
    "$zig" dlltool -m i386:x86-64 -d "$work/winsqlite3.def" -l "$work/libwinsqlite3.a"
    cp providers/windows/utf8.manifest "$work/app.manifest"
    echo '1 24 "app.manifest"' >"$work/app.rc"
    (cd "$work" && "$zig" rc /:auto-includes none app.rc app.res)
    "$zig" c++ -target x86_64-windows-gnu -static -O2 -s ${cursor:+"$cursor"} "$work/desktop.obj" "$work/uia.obj" "$work/names.obj" "$work/app.res" -L"$work" \
        -lole32 -loleaut32 -luiautomationcore -luuid -luser32 -lshcore -ldwmapi -lwinsqlite3 -ladvapi32 -lbcrypt -lcrypt32 -o "$work/program.exe"
    cp "$work/program.exe" "$target"
    ;;
*) echo "Use linux-aarch64 or windows-x86_64." >&2; exit 2 ;;
esac
