#!/bin/sh
# Build for this Mac and run every test that needs no desktop permission.
set -eu
cd "$(dirname "$0")/.."
if [ "$(uname -sm)" != "Darwin arm64" ]; then
    echo "These tests need a Mac with Apple silicon." >&2
    exit 1
fi
mkdir -p .build/release plugin/include
# The tests and ci/build_library.py start the compiler from here.
ln -sf "$(command -v "${FERRO_BIN:-ferro}")" .build/release/ferro
ferro=.build/release/ferro
for test in clipboard window_spaces app_inventory browser_snapshot browser_binding; do python3 -B "ci/test_$test.py"; done
for file in src/capture_timing src/highlight_timing src/tree_reads src/style_ranges embedded/ref_layout; do "$ferro" test "$file.ferro"; done
"$ferro" check --plugger plugger.lock src
"$ferro" build --plugger plugger.lock src -o .build/ferro-desktop
python3 -B ci/test_browser_prepare.py
python3 -B ci/build_library.py
cp .build/ferro-desktop plugin/runtime/ferro-desktop-macos-arm64
cp .build/libferro_desktop.dylib plugin/runtime/
cp embedded/agent_desktop.h embedded/cua_driver_abi.h plugin/include/
python3 -B ci/test_plugin.py
python3 -B ci/test_embedded_inventory.py -k test_arguments
python3 -B ci/test_inventory.py
python3 -B ci/test_display_capture.py
python3 -B ci/test_cua_sdk.py
python3 -B ci/test_status.py -k test_client
python3 -B ci/test_status_denied.py
python3 -B ci/test_snapshot_abi.py -k test_arguments
python3 -B ci/test_wait_abi.py -k test_arguments
python3 -B ci/test_action_abi.py -k test_arguments
python3 -B ci/test_surface_inventory.py -k test_arguments
part() { file=$1; shift; python3 -B -m unittest discover -s tests -p "$file" "$@"; }
part test_conditions.py -k WaitProtocol
part test_interop.py -k test_wait_duration_and_schema -k test_wait_invalid_combinations
part test_snapshot_surfaces.py -k SnapshotSurfaceProtocol
part test_surfaces.py -k SurfaceProtocol
part test_status.py -k test_health
part test_shapes.py -k ShapeProtocol
part test_help.py
part test_disclosure.py -k DisclosureProtocol
part test_feedback.py -k requires_host_opt_in
part test_interop.py -k version -k empty_window_scope -k discovery -k requests -k routing -k choice_tools -k cua_window
