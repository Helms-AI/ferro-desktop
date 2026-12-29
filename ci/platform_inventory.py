"""Locate explicit Rust platform trait methods in the two pinned references."""
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess

OS_NAMES = ("macos","linux","windows")
IMPLEMENTATION = re.compile(r"^impl (\w+) for (\w+) \{$")
METHOD = re.compile(r"^    (?:async )?fn (\w+)")


@dataclass(frozen=True)
class Reference:
    name: str
    checkout: str
    remote: str
    platform_path: str
    traits: tuple[str,...]


REFERENCES = (
    Reference("agent-desktop","agent-desktop","vercel-labs/agent-desktop","crates/{os}/src",
              ("ObservationOps","ActionOps","InputOps","SystemOps")),
    Reference("Cua Driver","cuda-drivers","trycua/cua","libs/cua-driver/rust/crates/platform-{os}/src",
              ("Os","BrowserPlatform","ClipboardBackend","EvidenceSource","HealthCheckProvider",
               "VideoBackend","PointerShapeBackend")),
)


def git(*args: str) -> str:
    return subprocess.check_output(["git",*args],text=True).strip()


def locations(ref: Reference, root: Path, pin: str, system: str) -> dict[str,str]:
    result: dict[str,str] = {}
    base = root/ref.platform_path.format(os=system)
    files = sorted(base.rglob("*.rs"))
    for path in files:
        if "test" in path.stem or "tests" in path.parts:
            continue
        trait = ""
        source = path.read_text().splitlines()
        for number,line in enumerate(source,1):
            block = IMPLEMENTATION.match(line)
            if block:
                trait = block[1] if block[1] in ref.traits else ""
                if ref.name=="agent-desktop" and block[2] not in ("LinuxAdapter","WindowsAdapter","MacOSAdapter"):
                    trait = ""
            if line=="}":
                trait = ""
            method = METHOD.match(line)
            if trait and method:
                if number>1 and source[number-2].strip()==f'#[cfg(not(target_os = "{system}"))]':
                    continue
                key = f"{trait}.{method[1]}"
                url = f"https://github.com/{ref.remote}/blob/{pin}/{path.relative_to(root)}#L{number}"
                link = f"[{path.relative_to(base)} L{number}]({url})"
                result[key] = result[key]+" · "+link if key in result else link
    if not result:
        raise ValueError(f"No native methods for {system} in {root}")
    return result


def report() -> str:
    lines = ["# Native method inventory","",
             "Each link points to a concrete method on the pinned platform adapter. A dash means no explicit implementation was found in the selected traits. Shared defaults, macros, indirect helpers and actual runtime availability require separate checks.","",
             "Regenerate with `python3 -B ci/platform_inventory.py` from a clean checkout with the pinned submodules initialized."]
    for ref in REFERENCES:
        root = Path("deps")/ref.checkout
        pin = git("rev-parse",f"HEAD:{root}")
        if git("-C",str(root),"rev-parse","HEAD")!=pin or git("-C",str(root),"status","--porcelain"):
            raise ValueError(f"Expected clean {root} at {pin}")
        tables = [locations(ref,root,pin,system) for system in OS_NAMES]
        keys = sorted({key for table in tables for key in table})
        lines += ["",f"## {ref.name}","","| Method | macOS | Linux | Windows |","|---|---|---|---|"]
        for key in keys:
            lines.append(f"| `{key}` | "+" | ".join(table.get(key,"—") for table in tables)+" |")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    print(report(),end="")
