"""Launch only test bundles with Launch Services' explicit background option."""
import os
import plistlib
import selectors
import subprocess
import tempfile
from pathlib import Path


def build_fixture(name: str, source: str) -> Path:
    bundle = Path(".build", name + ".app").resolve()
    contents = bundle / "Contents"
    binary = contents / "MacOS" / name
    binary.parent.mkdir(parents=True, exist_ok=True)
    (contents / "Info.plist").write_bytes(plistlib.dumps({
        "CFBundleExecutable": name, "CFBundlePackageType": "APPL",
        "CFBundleIdentifier": "dev.ferro.tests." + name.lower(), "LSUIElement": True,
    }))
    subprocess.run(["swiftc", "-parse-as-library", "-strict-concurrency=complete",
                    "-warnings-as-errors", "tests/fixtures/Channel.swift", source,
                    "-o", str(binary)], check=True)
    return bundle


class Fixture:
    def __init__(self, bundle: Path, *arguments: str) -> None:
        self.directory = tempfile.TemporaryDirectory(dir=".build")
        pipe = Path(self.directory.name, "events").resolve()
        self.lease = pipe.with_name("lease")
        self.lease.touch()
        os.mkfifo(pipe, mode=0o600)
        self.stdout = os.fdopen(os.open(pipe, os.O_RDWR), "r")
        self.launch = subprocess.Popen(["open", "-g", "-n", "-W", str(bundle),
                                        "--args", str(pipe), str(self.lease), *arguments])
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(self.stdout, selectors.EVENT_READ)
                if not selector.select(6):
                    raise AssertionError("Fixture did not start")
            header = bytearray()
            while len(header) < 16:
                byte = os.read(self.stdout.fileno(), 1)
                if byte == b"\n":
                    break
                header.extend(byte)
            self.pid = int(header)
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        self.lease.unlink(missing_ok=True)
        self.launch.wait(timeout=5)
        self.stdout.close()
        self.directory.cleanup()
