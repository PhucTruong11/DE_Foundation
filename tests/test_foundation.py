"""Check the instructions an agent can actually follow in both delivery modes."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from tools import adopt


ROOT = adopt.ROOT


class FoundationTests(unittest.TestCase):
    def check_links(self, root, files):
        for path in files:
            text = path.read_text(encoding="utf-8")
            for ref in re.findall(r"\]\(([^)]+)\)", text):
                if ref.startswith(("https://", "http://")):
                    continue
                with self.subTest(file=path, ref=ref):
                    name, _, anchor = ref.partition("#")
                    target = (path.parent / name).resolve() if name else path
                    self.assertTrue(target.is_relative_to(root) and target.exists(), target)
                    if anchor:
                        titles = re.findall(r"^#{1,6} +(.+)$", target.read_text(encoding="utf-8"), re.M)
                        self.assertIn(anchor, [title.lower().replace(" ", "-") for title in titles])

    def test_tracked_markdown_links(self):
        paths = subprocess.check_output(["git", "ls-files", "-z", "*.md"], cwd=ROOT)
        self.assertTrue(paths)
        self.check_links(ROOT, (ROOT / p for p in paths.decode().split("\0") if p))

    def test_skill_routes_and_adapter_entrypoints(self):
        routes = (ROOT / "rules/core.md").read_text(encoding="utf-8")
        skills = set((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(skills, {ROOT / f"skills/de-{name}/SKILL.md" for name in adopt.SKILLS})
        for path in skills:
            name = path.parent.name
            self.assertIn(f"../skills/{name}/SKILL.md", routes)
            self.assertRegex(path.read_text(encoding="utf-8"),
                             rf"^---\nname: {re.escape(name)}\ndescription: .+\n---\n")
        for entry in adopt.ENTRIES.values():
            self.assertIn("rules/core.md", (ROOT / entry).read_text(encoding="utf-8"))

    def test_portable_instructions_resolve_without_the_source_checkout(self):
        (ROOT / "tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp") as tmp:
            project = Path(tmp).resolve()
            subprocess.run([sys.executable, str(ROOT / "tools/adopt.py"), str(project),
                            "--mode", "copy", "--apply"], check=True, capture_output=True)
            pack = project / ".de-foundation"
            self.check_links(pack, pack.rglob("*.md"))
            for entry in adopt.ENTRIES.values():
                self.assertIn(".de-foundation/rules/core.md", (project / entry).read_text(encoding="utf-8"))
