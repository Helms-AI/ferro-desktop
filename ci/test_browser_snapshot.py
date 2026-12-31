"""Render Chrome AX responses without opening or attaching to a browser."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from build_library import BUILD, ROOT


class BrowserSnapshot(unittest.TestCase):
    driver: Path

    @classmethod
    def setUpClass(cls) -> None:
        scratch = tempfile.TemporaryDirectory(dir=BUILD)
        cls.addClassCleanup(scratch.cleanup)
        stage = Path(scratch.name)
        cls.driver = stage / "snapshot"
        source = shutil.copytree(ROOT / "src", stage / "src")
        entry = source / "main.ferro"
        entry.write_text(entry.read_text().replace("pub fn main()", "pub fn desktop_main()") + """
pub fn main() -> u8 {
    let pool: Ptr = objc_autoreleasePoolPush()
    let view: str = if std.sys.Env.raw_argc() > 3u64 { std.sys.Env.raw_arg(3u64) } else { "" }
    let result: BrowserTree = browser_snapshot(std.sys.Env.raw_arg(1u64),view,std.sys.Env.raw_arg(2u64))
    std.sys.Stdio.write_out(result.text)
    objc_autoreleasePoolPop(pool)
    if result.failed { return 1u8 }
    0u8
}
""")
        subprocess.run([BUILD / "release/ferro", "build", "--plugger", "plugger.lock",
                        source, "-o", cls.driver], cwd=ROOT, check=True)

    def render(self, query: str = "", description: str = " Edition 12 ") -> str:
        nodes = [
            {"nodeId":"1","role":{"value":"RootWebArea"},"childIds":["2","4","5"]},
            {"nodeId":"3","role":{"value":"StaticText"},"name":{"value":"Yesterday"},"parentId":"2"},
            {"nodeId":"2","role":{"value":"generic"},"description":{"value":description},"backendDOMNodeId":22},
            {"nodeId":"4","role":{"value":"button"},"name":{"value":"Open"},"description":{"value":"Preview edition"}},
            {"nodeId":"5","role":{"value":"button"},"name":{"value":"Close"},"description":{"value":" Close "}},
        ]
        return subprocess.check_output([self.driver,json.dumps({"nodes":nodes}),query], text=True,timeout=5)

    def test_tree(self) -> None:
        self.assertEqual(self.render(), '[0] RootWebArea ""\n  [1] generic "" description="Edition 12" backendDOMNodeId=22\n    [2] StaticText "Yesterday"\n  [3] button "Open" description="Preview edition"\n  [4] button "Close"')

    def test_context(self) -> None:
        for query in ("other | EDITION 12", "yesterday"):
            self.assertEqual(self.render(query), '[0] generic "" description="Edition 12" backendDOMNodeId=22\n  [1] StaticText "Yesterday"')
        self.assertEqual(self.render("preview"), '[0] button "Open" description="Preview edition"')
        self.assertEqual(self.render("unmatched"), "")
        self.assertEqual(self.render("yesterday"," "), '[0] StaticText "Yesterday"')

    def test_limits(self) -> None:
        self.assertIn('description="' + '🌕'*256 + '"', self.render("", "🌕"*257))
        self.assertIn('description="A \\"quote\\""', self.render("", 'A "quote"'))

    def test_escaped_line_breaks(self) -> None:
        self.assertIn('description="line 1\\nline 2"',self.render("", "line 1\nline 2"))

    def test_hidden_wrappers_and_output_budget(self) -> None:
        nodes = [{"nodeId":str(i),"parentId":str(i-1),"role":{"value":"button"},
                  "name":{"value":"x"*240}} for i in range(160)]
        nodes[0]["ignored"] = True
        nodes[1]["role"] = {"value":"InlineTextBox"}
        text = subprocess.check_output([self.driver,json.dumps({"nodes":nodes})," | "],text=True,timeout=5)
        self.assertTrue(text.startswith('[0] button "'))
        self.assertTrue(text.endswith("… refine with query"))
        self.assertEqual(max(len(line)-len(line.lstrip()) for line in text.splitlines()),24)

    def test_unique_bounds(self) -> None:
        node = {"nodeId":"1","role":{"value":"button"},"name":{"value":"Save"}}
        twin = dict(node,nodeId="2")
        rect = {"role":"button","name":"Save","rect":[1,2,30,14],"ref":"#save"}
        for nodes, bounds, expected in (
            ([node],[rect],'[0] button "Save" bounds=[1,2,30,14] ref="#save"'),
            ([node],[rect,rect],'[0] button "Save"'),
            ([node,twin],[rect],'[0] button "Save"\n[1] button "Save"'),
            ([node,dict(twin,ignored=True)],[rect],'[0] button "Save" bounds=[1,2,30,14] ref="#save"'),
        ):
            self.assertEqual(subprocess.check_output(
                [self.driver,json.dumps({"nodes":nodes}),"",json.dumps({"bounds":bounds})],
                text=True,timeout=5),expected)

    def test_invalid_tree(self) -> None:
        for tree in ('{"nodes":[{"nodeId":"1","parentId":"2"},{"nodeId":"2","parentId":"1"}]}','{}','{"nodes":false}','{"nodes":[null]}','{"nodes":[{"nodeId":"a"},{"nodeId":"a"}]}'):
            result = subprocess.run([self.driver,tree,""], capture_output=True, timeout=5)
            self.assertEqual((result.returncode,result.stdout),(1,b""))


if __name__ == "__main__":
    unittest.main()
