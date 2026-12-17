"""Check the instructions an agent can actually follow in both delivery modes."""
import csv
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from tools import adopt, route


ROOT = adopt.ROOT


class FoundationTests(unittest.TestCase):
    def find_link_issues(self, root, files):
        issues = []
        for path in files:
            text = path.read_text(encoding="utf-8")
            for ref in re.findall(r"\]\(([^)]+)\)", text):
                if ref.startswith(("https://", "http://")):
                    continue
                name, _, anchor = ref.partition("#")
                target = (path.parent / name).resolve() if name else path
                if not (target.is_relative_to(root) and target.exists()):
                    issues.append((path, ref, "missing", target))
                    continue
                if anchor:
                    titles = re.findall(r"^#{1,6} +(.+)$", target.read_text(encoding="utf-8"), re.M)
                    slugs = [title.lower().replace(" ", "-") for title in titles]
                    if anchor not in slugs:
                        issues.append((path, ref, "anchor", anchor))
        return issues

    def check_links(self, root, files):
        for path, ref, kind, detail in self.find_link_issues(root, files):
            with self.subTest(file=path, ref=ref):
                self.fail(f"{kind}: {detail}")

    def test_tracked_markdown_links(self):
        paths = subprocess.check_output(["git", "ls-files", "-z", "*.md"], cwd=ROOT)
        self.assertTrue(paths)
        self.check_links(ROOT, (ROOT / p for p in paths.decode().split("\0") if p))

    def test_router_documentation(self):
        guide = (ROOT / "tools/README.md").read_text(encoding="utf-8")
        core = (ROOT / "rules/core.md").read_text(encoding="utf-8")
        help_text = subprocess.check_output(
            [sys.executable, "tools/route.py", "--help"], cwd=ROOT, encoding="utf-8",
            env={**os.environ, "PYTHONUTF8": "1"},
        )
        for flag in ("--topic", "--kind", "--mode", "--observed", "--json"):
            self.assertIn(flag, help_text)
            self.assertIn(flag, guide)
        for label, codes in (("fast -> critical", route.OBSERVED_HIGH),
                             ("fast -> standard", route.OBSERVED_MEDIUM),
                             ("standard -> fast", route.OBSERVED_LOW)):
            match = re.search(rf"^\| {label} \| (.+) \|$", guide, re.M)
            self.assertIsNotNone(match, label)
            self.assertEqual(set(re.findall(r"`(\w+)`", match[1])), codes)
        levels = {"low": "Thấp", "medium": "Trung bình", "high": "Cao"}
        for complexity, title in levels.items():
            modes = [route.MATRIX[complexity, risk].title() for risk in levels]
            self.assertIn("| " + " | ".join([title, *modes]) + " |", core)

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

    def test_workflow_regression_cases(self):
        for name in ("route_workflow.csv", "route_transfer.csv"):
            with (ROOT / "docs/validation" / name).open(encoding="utf8", newline="") as stream:
                for case in csv.DictReader(stream):
                    with self.subTest(case=case["id"]):
                        r = route.route(case["task"])
                        self.assertEqual(r["mode"], case["mode"])
                        self.assertEqual(r["skill"], f"skills/de-{case['skill']}/SKILL.md")
                        self.assertEqual(r["workflow"], case["workflow"].split(">"))
                        self.assertEqual(r["read_only"], "code" not in r["workflow"])
                        if case["domain"]:
                            self.assertIn(case["domain"], r["domains"])
                        if r["read_only"]:
                            self.assertIn("Chỉ đọc", r["prompt"])
                            self.assertNotIn("test đỏ, sửa", r["prompt"])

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

    def test_internal_link_cases_valid_missing_anchor_and_same_name_targets(self):
        # AC-C: Kiểm đủ 4 tình huống: link đúng, file thiếu, anchor sai, hai đích cùng tên.
        (ROOT / "tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp") as tmp:
            box = Path(tmp).resolve()
            (box / "docs/a").mkdir(parents=True)
            (box / "docs/b").mkdir(parents=True)
            (box / "docs/a/guide.md").write_text("# Huong dan A\n\n## Muc tieu\n", encoding="utf-8")
            (box / "docs/b/guide.md").write_text("# Huong dan B\n\n## Phan quyen\n", encoding="utf-8")

            good = box / "README.md"
            good.write_text(
                "[A](docs/a/guide.md#muc-tieu)\n[B](docs/b/guide.md#phan-quyen)\n[Plain](docs/a/guide.md)\n",
                encoding="utf-8",
            )
            self.assertEqual(self.find_link_issues(box, [good]), [])

            missing = box / "MISSING.md"
            missing.write_text("[Broken](docs/a/guide.mdd)\n", encoding="utf-8")
            miss_issues = self.find_link_issues(box, [missing])
            self.assertEqual(len(miss_issues), 1)
            self.assertEqual(miss_issues[0][2], "missing")

            bad_anchor = box / "ANCHOR.md"
            bad_anchor.write_text("[Wrong](docs/a/guide.md#khong-ton-tai)\n", encoding="utf-8")
            anchor_issues = self.find_link_issues(box, [bad_anchor])
            self.assertEqual(len(anchor_issues), 1)
            self.assertEqual(anchor_issues[0][2], "anchor")
