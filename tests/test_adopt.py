from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ENTRY = ("AGENTS.md", "CLAUDE.md", "GEMINI.md",
         ".github/copilot-instructions.md", ".cursor/rules/de-foundation.mdc")


class AdoptionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.target = Path(temp.name) / "repo with spaces"
        self.target.mkdir()

    def run_tool(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tools/adopt.py"), str(self.target), *args],
            capture_output=True, cwd=self.target)
        self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
        return result

    def test_windows_checkout_preserves_custom_edits(self):
        self.run_tool("--apply")
        path = self.target / ".de-foundation/rules/core.md"
        crlf = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        path.write_bytes(crlf)
        self.run_tool("--check")
        self.assertEqual(path.read_bytes(), crlf)
        path.write_bytes(crlf + b"custom edit")
        self.run_tool("--check", expected=2)

    @unittest.skipUnless(shutil.which("git"), "Git not installed")
    def test_git_ignored_files_are_reported_without_changing_policy(self):
        subprocess.run(["git", "init", "-q"], cwd=self.target, check=True)
        ignore = self.target / ".gitignore"
        policy = b"*.csv\n/AGENTS.md\n"
        ignore.write_bytes(policy)
        self.run_tool("--apply")
        result = self.run_tool("--check")
        self.assertIn(b"AGENTS.md", result.stderr)
        self.assertIn(b"events.csv", result.stderr)
        self.assertNotIn(b"core.md", result.stderr)
        self.assertEqual(ignore.read_bytes(), policy)
        self.assertEqual(subprocess.check_output(["git", "ls-files"], cwd=self.target), b"")

    def test_preview_and_repeated_install(self):
        old = "Quy tắc riêng\r\n".encode()
        agents = self.target / "AGENTS.md"
        agents.write_bytes(old)
        self.run_tool()
        self.assertEqual(list(self.target.iterdir()), [agents])
        self.assertEqual(agents.read_bytes(), old)
        self.run_tool("--check", expected=1)
        self.run_tool("--apply")
        self.assertTrue(agents.read_bytes().startswith(old))
        for name in ENTRY:
            self.assertIn(".de-foundation/rules/core.md",
                          (self.target / name).read_text(encoding="utf-8"))
        snapshot = {p: p.read_bytes() for p in self.target.rglob("*") if p.is_file()}
        self.run_tool("--apply")
        self.run_tool("--check")
        self.assertEqual(snapshot, {p: p.read_bytes() for p in self.target.rglob("*")
                                    if p.is_file()})
        pack = self.target / ".de-foundation"
        self.assertTrue((pack / "skills/de-git/SKILL.md").is_file())
        self.assertTrue((pack / "templates/spec.md").is_file())
        self.assertFalse(any(p.suffix == ".pdf" or p.name in {".env", ".git", "tmp"}
                             for p in pack.rglob("*")))

    def test_local_edit_blocks_all_writes(self):
        custom = self.target / ".de-foundation/rules/core.md"
        custom.parent.mkdir(parents=True)
        custom.write_bytes(b"local version")
        self.run_tool("--apply", expected=2)
        self.assertEqual(custom.read_bytes(), b"local version")
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_only_requested_entry(self):
        self.run_tool("--agent", "claude", "--apply")
        self.assertTrue((self.target / "CLAUDE.md").is_file())
        self.assertFalse((self.target / "AGENTS.md").exists())
        self.run_tool("--agent", "claude", "--check")
        self.run_tool("--check", expected=1)

    def test_existing_cursor_rule_not_overwritten(self):
        rule = self.target / ENTRY[-1]
        rule.parent.mkdir(parents=True)
        rule.write_bytes(b"custom rule")
        self.run_tool("--apply", expected=2)
        self.assertEqual(rule.read_bytes(), b"custom rule")
        self.assertFalse((self.target / ".de-foundation").exists())

    def test_blocked_parent_rejected_before_install(self):
        blocker = self.target / ".github"
        blocker.write_bytes(b"file, not a directory")
        self.run_tool("--apply", expected=2)
        self.assertEqual(list(self.target.iterdir()), [blocker])

    def test_instructions_drift_kept(self):
        self.run_tool("--apply")
        agents = self.target / "AGENTS.md"
        changed = agents.read_bytes().replace(b"rules/core.md", b"custom.md")
        agents.write_bytes(changed)
        self.run_tool("--apply", expected=2)
        self.assertEqual(agents.read_bytes(), changed)

    def test_exported_exercise_runs_without_source_repo(self):
        self.run_tool("--apply")
        result = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
            cwd=self.target / ".de-foundation", capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(b"Ran 0 tests", result.stderr)
