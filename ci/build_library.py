"""Publish checked C aliases from the Ferro 0.2 LLVM module on macOS arm64."""
from pathlib import Path
import platform
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
EXPORTS: dict[str, str] = {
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
    "ad_version": "i32 (ptr)",
    "ad_free_string": "void (ptr)",
    "ad_list_displays": "i32 (ptr, ptr)",
    "ad_display_list_count": "i32 (ptr)",
    "ad_display_list_get": "ptr (ptr, i32)",
    "ad_display_list_free": "void (ptr)",
    "ad_last_error_code": "i32 ()",
    "ad_last_error_message": "ptr ()",
}


def link_exports(module: str) -> str:
    aliases: list[str] = []
    for name, expected in EXPORTS.items():
        matches = re.findall(r"^define internal (\w+) (@fn_\d+_" + name + r")\(([^)]*)\) nounwind \{", module, re.M)
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one Ferro definition for {name}")
        result, symbol, args = matches[0]
        signature = result + " (" + re.sub(r" %p_\d+", "", args) + ")"
        if signature != expected:
            raise ValueError(f"ABI change for {name}: {signature}")
        aliases.append(f"@{name} = alias {signature}, ptr {symbol}")
    return module + "\n" + "\n".join(aliases) + "\n"


def build() -> None:
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        raise RuntimeError("The display ABI requires macOS arm64")
    with tempfile.TemporaryDirectory(dir=BUILD) as directory:
        stage = Path(directory)
        module = stage / "desktop.ll"
        subprocess.run([BUILD / "release/ferro", "build", "--plugger", "plugger.lock", "src",
                        "--emit-llvm", module, "-o", stage / "desktop"], cwd=ROOT, check=True)
        module.write_text(link_exports(module.read_text()))
        exports = stage / "exports"
        exports.write_text("".join(f"_{name}\n" for name in EXPORTS))
        name = "libferro_desktop.dylib"
        subprocess.run(["clang", "-target", "arm64-apple-macosx15.0.0", "-dynamiclib", "-O2",
                        "-Wl,-dead_strip", "-Wl,-exported_symbols_list," + str(exports),
                        "-install_name", "@rpath/" + name, module, "-framework", "CoreGraphics",
                        "-framework", "CoreFoundation", "-framework", "AppKit", "-framework",
                        "ApplicationServices", "-framework", "ImageIO", "-lsqlite3", "-o", stage / name], check=True)
        (stage / name).replace(BUILD / name)


if __name__ == "__main__":
    build()
