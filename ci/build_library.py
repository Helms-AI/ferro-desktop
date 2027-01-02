"""Publish checked C entry points from the Ferro 0.2 LLVM module on macOS arm64."""
from pathlib import Path
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
EXPORTS: dict[str, str] = {
    "cua_driver_session_create_v1": "i32 (ptr, ptr, i64, ptr, ptr)",
    "cua_driver_session_destroy_v1": "void (ptr)",
    "cua_driver_session_invoke_v1": "i32 (ptr, ptr, i64, ptr, i64, ptr, ptr, ptr, ptr)",
    "cua_driver_invoke_v1": "i32 (ptr, ptr, i64, ptr, i64, ptr, ptr, ptr, ptr)",
    "cua_driver_shutdown_v1": "i32 (ptr, ptr, ptr, ptr, ptr)",
    "cua_driver_operation_cancel_v1": "void (ptr)",
    "cua_driver_operation_release_v1": "void (ptr)",
    "cua_driver_abi_version_v1": "i32 (ptr)",
    "cua_driver_abi_is_compatible_v1": "i1 (i16, i16)",
    "cua_driver_buffer_free_v1": "void (ptr)",
    "cua_driver_create_v1": "i32 (ptr, i64, ptr, ptr)",
    "cua_driver_destroy_v1": "void (ptr)",
    "cua_driver_is_available_v1": "i32 (ptr, ptr, ptr)",
    "cua_driver_metadata_json_v1": "i32 (ptr, ptr, ptr)",
    "cua_driver_list_tools_json_v1": "i32 (ptr, ptr, ptr)",
    "ad_abi_version": "i32 ()",
    "ad_focus_window_exact": "i32 (ptr, ptr)",
    "ad_window_op_exact": "i32 (ptr, ptr, ptr)",
    "ad_get_tree_exact": "i32 (ptr, ptr, ptr, ptr)",
    "ad_free_tree": "void (ptr)",
    "ad_find_exact": "i32 (ptr, ptr, ptr, ptr)",
    "ad_get": "i32 (ptr, ptr, ptr, ptr)",
    "ad_free_handle": "i32 (ptr, ptr)",
    "ad_is_exact": "i32 (ptr, ptr, ptr, ptr, ptr)",
    "ad_init": "i32 (i32)",
    "ad_close_app": "i32 (ptr, ptr, i1)",
    "ad_launch_app_exact": "i32 (ptr, ptr, i64, ptr)",
    "ad_release_exact_window_fields": "void (ptr)",
    "ad_list_apps": "i32 (ptr, ptr)",
    "ad_app_list_count": "i32 (ptr)",
    "ad_app_list_get": "ptr (ptr, i32)",
    "ad_app_list_free": "void (ptr)",
    "ad_list_windows_exact": "i32 (ptr, ptr, i1, ptr)",
    "ad_exact_window_list_count": "i32 (ptr)",
    "ad_exact_window_list_get": "ptr (ptr, i32)",
    "ad_exact_window_list_free": "void (ptr)",
    "ad_get_clipboard": "i32 (ptr, ptr)",
    "ad_set_clipboard": "i32 (ptr, ptr)",
    "ad_clear_clipboard": "i32 (ptr)",
    "ad_adapter_create": "ptr ()",
    "ad_adapter_create_with_session": "ptr (ptr)",
    "ad_adapter_destroy": "void (ptr)",
    "ad_screenshot": "i32 (ptr, ptr, ptr)",
    "ad_screenshot_window_exact": "i32 (ptr, ptr, ptr)",
    "ad_image_buffer_data": "ptr (ptr)",
    "ad_image_buffer_size": "i64 (ptr)",
    "ad_image_buffer_width": "i32 (ptr)",
    "ad_image_buffer_height": "i32 (ptr)",
    "ad_image_buffer_format": "i32 (ptr)",
    "ad_image_buffer_scale_factor": "double (ptr)",
    "ad_image_buffer_free": "void (ptr)",
    "ad_exact_surface_info_size": "i64 ()",
    "ad_list_surfaces_exact": "i32 (ptr, i32, ptr)",
    "ad_exact_surface_list_count": "i32 (ptr)",
    "ad_exact_surface_list_get": "ptr (ptr, i32)",
    "ad_exact_surface_list_free": "void (ptr)",
    "ad_execute_action": "i32 (ptr, ptr, ptr, ptr)",
    "ad_execute_action_with_policy": "i32 (ptr, ptr, ptr, i32, ptr)",
    "ad_free_action_result": "void (ptr)",
    "ad_execute_by_ref": "i32 (ptr, ptr, ptr, i32, ptr)",
    "ad_execute_by_ref_timeout": "i32 (ptr, ptr, ptr, i32, i64, ptr)",
    "ad_action_size": "i64 ()",
    "ad_resolve_element_exact": "i32 (ptr, ptr, ptr)",
    "ad_execute_ref_action_exact_with_policy": "i32 (ptr, ptr, ptr, i32, ptr)",
    "ad_ref_entry_size": "i64 ()",
    "ad_exact_ref_entry_size": "i64 ()",
    "ad_drag_params_size": "i64 ()",
    "ad_element_state_size": "i64 ()",
    "ad_action_step_size": "i64 ()",
    "ad_action_result_size": "i64 ()",
    "ad_wait": "i32 (ptr, ptr, ptr)",
    "ad_wait_args_size": "i64 ()",
    "ad_snapshot": "i32 (ptr, ptr, i32, i8, i1, i1, ptr)",
    "ad_trace_export": "i32 (ptr, i32, ptr, ptr)",
    "ad_mouse_wheel": "i32 (ptr, double, double, double, double, i32)",
    "ad_drag": "i32 (ptr, ptr)",
    "ad_dismiss_notification": "i32 (ptr, i32, ptr, ptr, ptr)",
    "ad_dismiss_all_notifications": "i32 (ptr, ptr, ptr, ptr)",
    "ad_dismiss_all_notifications_free": "void (ptr, ptr)",
    "ad_notification_action": "i32 (ptr, ptr, ptr)",
    "ad_list_notifications": "i32 (ptr, ptr, ptr)",
    "ad_notification_list_count": "i32 (ptr)",
    "ad_notification_list_get": "ptr (ptr, i32)",
    "ad_notification_list_free": "void (ptr)",
    "ad_mouse_event": "i32 (ptr, ptr)",
    "ad_mouse_event_with_modifiers": "i32 (ptr, ptr, ptr, i32)",
    "ad_set_log_callback": "i32 (ptr)",
    "ad_trace_show": "i32 (ptr, i32, ptr, ptr)",
    "ad_status": "i32 (ptr, ptr)",
    "ad_check_permissions": "i32 (ptr)",
    "ad_exact_window_info_size": "i64 ()",
    "ad_display_info_size": "i64 ()",
    "ad_last_error_suggestion": "ptr ()",
    "ad_last_error_details": "ptr ()",
    "ad_last_error_platform_detail": "ptr ()",
    "ad_last_error_delivery_semantics": "i32 (ptr)",
    "ad_version": "i32 (ptr)",
    "ad_free_string": "void (ptr)",
    "ad_list_displays": "i32 (ptr, ptr)",
    "ad_display_list_count": "i32 (ptr)",
    "ad_display_list_get": "ptr (ptr, i32)",
    "ad_display_list_free": "void (ptr)",
    "ad_last_error_code": "i32 ()",
    "ad_last_error_message": "ptr ()",
}


def scope_strings(module: str) -> str:
    # The pinned runtime has no string destructor. Keep its growth copy
    # path, retaining the previous storage until the C entry point returns.
    for name in ("sh_str_lit", "sh_str_push_bytes"):
        pattern = rf"^define internal [^\n]+ @{name}\(.*?^}}"
        matches = re.findall(pattern, module, re.M | re.S)
        if len(matches) != 1 or matches[0].count("@malloc(") != 1 or "@free(" in matches[0]:
            raise ValueError(f"Unexpected Ferro allocation contract in {name}")
        source = matches[0]
        body = source.replace("@malloc(", "@fd_allocate(")
        if name == "sh_str_push_bytes":
            branch = "br i1 %is_cow, label %cow_bb, label %do_realloc"
            if body.count(branch) != 1 or body.count("@realloc(") != 1:
                raise ValueError("Unexpected Ferro string growth contract")
            body = body.replace(branch, "br label %cow_bb")
        module = module.replace(source, body)
    return module + "\n" + (ROOT / "embedded/scratch.ll").read_text()


def link_exports(module: str) -> str:
    wrappers: list[str] = []
    for name, expected in {**EXPORTS, "fd_worker": "void (ptr)"}.items():
        matches = re.findall(r"^define internal (\w+) (@fn_\d+_" + name + r")\(([^)]*)\) nounwind \{", module, re.M)
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one Ferro definition for {name}")
        result, symbol, args = matches[0]
        signature = result + " (" + re.sub(r" %p_\d+", "", args) + ")"
        if signature != expected:
            raise ValueError(f"ABI change for {name}: {signature}")
        assign = "" if result == "void" else "%value = "
        returned = "void" if result == "void" else f"{result} %value"
        wrappers.append(f"""define {result} @{name}({args}) nounwind {{
  %pool = call ptr @objc_autoreleasePoolPush()\n  %boundary = load ptr, ptr @fd_buffers, align 8
  {assign}call {result} {symbol}({args})
  call void @fd_restore(ptr %boundary)
  call void @objc_autoreleasePoolPop(ptr %pool)\n  ret {returned}
}}""")
    for declaration in ("declare void @fd_set_logger(ptr)", "declare ptr @fd_logger()",
                        "declare void @fd_log_call(ptr, i32, ptr)", "declare void @fd_queue(ptr)", "declare void @fd_complete(ptr, ptr, i32, ptr, ptr)"):
        if declaration not in module:
            raise ValueError(f"Unexpected callback ABI for {declaration}")
        module = module.replace(declaration, "")
    module += (ROOT / "embedded/async.ll").read_text()
    return scope_strings(module) + "\n" + "\n".join(wrappers) + "\n"


def build(target: Path) -> None:
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise RuntimeError("The embedded ABI requires macOS arm64")
    BUILD.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as directory:
        stage = Path(directory)
        module = stage / "desktop.ll"
        subprocess.run([os.environ.get("FERRO_BIN", "ferro"), "build", "--plugger", "plugger.lock", "src",
                        "--emit-llvm", module, "-o", stage / "desktop"], cwd=ROOT, check=True)
        module.write_text(link_exports(module.read_text()))
        exports = stage / "exports"
        exports.write_text("".join(f"_{name}\n" for name in EXPORTS))
        name = "libferro_desktop.dylib"
        subprocess.run(["clang", "-target", "arm64-apple-macosx15.0.0", "-dynamiclib", "-O2",
                        "-Wl,-dead_strip", "-Wl,-exported_symbols_list," + str(exports),
                        "-install_name", "@rpath/" + name, module, ROOT / "providers/macos/ax_timeout.ll",
                        ROOT / "providers/macos/window_server.ll", "-framework", "CoreGraphics",
                        "-framework", "CoreFoundation", "-framework", "AppKit", "-framework",
                        "ApplicationServices", "-framework", "Carbon", "-framework", "ImageIO", "-framework", "CoreText", "-lsqlite3", "-lz", "-o", stage / name], check=True)
        shutil.copy(stage / name, target)


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else BUILD / "libferro_desktop.dylib")
