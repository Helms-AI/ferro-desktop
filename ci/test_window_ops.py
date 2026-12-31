"""Compare exact window operations on a disposable two-window fixture."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from test_embedded_inventory import BUILD, PIN, LIBRARY, REFERENCE, ROOT, Fixture, build_fixture, read_event


class WindowOperations(unittest.TestCase):
    def exercise(self, library: Path, header: Path) -> None:
        with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
            client = Path(tmp,"window")
            subprocess.run(["clang", "-std=c11", "-framework", "ApplicationServices", "-Wall", "-Wextra", "-Werror", "-I", header,
                            ROOT / "tests/fixtures/window_ops.c", library, "-Wl,-rpath," + str(library.parent),
                            "-o", client], check=True)
            fixture = Fixture(build_fixture("FerroWindowOperationFixture","tests/fixtures/Windows.swift"),"--window-ops","--close-first")
            try:
                self.assertEqual(read_event(fixture),"ready")
                trigger = str(fixture.lease) + ".hide"
                subprocess.run([client,str(fixture.pid),trigger],timeout=20,check=True)
                self.assertEqual(read_event(fixture),"hidden")
            finally:
                fixture.close()

    def test_geometry_and_focus(self) -> None:
        for library, header in ((REFERENCE,PIN),(LIBRARY,PIN),(LIBRARY,ROOT/"embedded")):
            with self.subTest(library=library.name, header=header.name):
                if not header.exists() or (library == REFERENCE and not library.exists()):
                    self.skipTest("Install the reference library and header to run the pinned comparison")
                self.exercise(library,header)


if __name__ == "__main__":
    unittest.main()
