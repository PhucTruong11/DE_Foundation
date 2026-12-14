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
        (ROOT / "tmp").mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=ROOT / "tmp")
        self.addCleanup(temp.cleanup)
        self.target = Path(temp.name) / "repo with spaces"
        self.target.mkdir()

    def run_tool(self, *args, expected=0, mode="copy"):
        options = ["--mode", mode] if mode else []
        result = subprocess.run(
            [sys.executable, str(ROOT / "tools/adopt.py"), str(self.target), *options, *args],
            capture_output=True, cwd=self.target)
        self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
        return result

    def test_default_references_shared_repo_and_preserves_existing_instructions(self):
        project = self.target / "AGENTS.md"
        old = "Giữ hướng dẫn riêng.\r\n".encode()
        project.write_bytes(old)
        self.run_tool("--agent", "agents", mode=None)
        self.assertEqual(project.read_bytes(), old)
        self.run_tool("--agent", "agents", "--apply", mode=None)
        first = project.read_bytes()
        self.assertTrue(first.startswith(old))
        self.assertEqual(list(self.target.iterdir()), [project])
        ref = first.decode().split("`")[1]
        self.assertEqual((self.target / ref).resolve(), ROOT / "rules/core.md")
        self.run_tool("--agent", "agents", "--apply", mode=None)
        self.run_tool("--agent", "agents", "--check", mode=None)
        self.assertEqual(first, project.read_bytes())

    def test_new_link_defaults_to_one_file_and_expands_only_on_request(self):
        self.run_tool("--check", mode=None, expected=1)
        self.assertEqual(list(self.target.iterdir()), [])
        self.run_tool("--apply", mode=None)
        self.assertEqual(list(self.target.iterdir()), [self.target / "AGENTS.md"])
        self.run_tool("--check", mode="link")
        self.run_tool("--agent", "claude", "--apply", mode="link")
        self.run_tool("--check", mode=None)
        self.assertEqual({p.name for p in self.target.iterdir()}, set(ENTRY[:2]))
        self.run_tool("--all-agents", "--apply", mode="link")
        self.run_tool("--check", mode=None)
        self.assertTrue(all((self.target / path).is_file() for path in ENTRY))
        self.assertFalse((self.target / ".de-foundation").exists())

    def test_link_check_catches_drift_in_existing_secondary_adapter(self):
        self.run_tool("--agent", "agents", "--agent", "gemini", "--apply", mode="link")
        path = self.target / "GEMINI.md"
        path.write_bytes(path.read_bytes().replace(b"rules/core.md", b"custom.md"))
        self.run_tool("--check", mode=None, expected=2)

    def test_copy_migration_preserves_user_text_and_leaves_files_for_review(self):
        self.run_tool("--apply")
        self.run_tool("--check", mode=None)
        project = self.target / "AGENTS.md"
        user_text = b"\r\nKeep this local rule.\r\n"
        project.write_bytes(project.read_bytes() + user_text)
        self.run_tool("--check", mode="link", expected=1)
        self.run_tool("--apply", mode="link")
        self.run_tool("--check", mode="link")
        self.run_tool("--check", mode=None)
        self.assertTrue(project.read_bytes().endswith(user_text))
        self.assertEqual(project.read_bytes().count(b"<!-- de-foundation -->"), 1)
        self.assertTrue((self.target / ".de-foundation/rules/core.md").exists())
        for name in ENTRY:
            self.assertNotIn(".de-foundation/rules", (self.target / name).read_text("utf-8"))
        self.run_tool("--apply", mode="copy")
        self.run_tool("--check", mode="copy")
        self.assertTrue(project.read_bytes().endswith(user_text))
        self.assertIn(b".de-foundation/rules", project.read_bytes())

    def test_new_agent_follows_active_link_after_copy_migration(self):
        self.run_tool("--agent", "agents", "--apply", mode="copy")
        self.run_tool("--agent", "agents", "--apply", mode="link")
        saved = self.target / ".de-foundation/rules/core.md"
        saved.write_bytes(b"archived local changes")
        self.run_tool("--agent", "claude", "--apply", mode=None)
        self.run_tool("--check", mode=None)
        self.assertEqual((self.target / "CLAUDE.md").read_bytes(),
                         (self.target / "AGENTS.md").read_bytes())
        self.assertEqual(saved.read_bytes(), b"archived local changes")

    def test_migration_does_not_replace_customized_block(self):
        self.run_tool("--apply")
        project = self.target / "AGENTS.md"
        custom = project.read_bytes().replace(b"rules/core.md", b"custom.md")
        project.write_bytes(custom)
        self.run_tool("--apply", mode="link", expected=2)
        self.assertEqual(project.read_bytes(), custom)

    def test_mixed_modes_require_an_explicit_choice(self):
        self.run_tool("--apply")
        self.run_tool("--apply", "--agent", "agents", mode="link")
        before = [(self.target / name).read_bytes() for name in ENTRY]
        self.run_tool("--apply", mode=None, expected=2)
        self.assertEqual(before, [(self.target / name).read_bytes() for name in ENTRY])
        self.run_tool("--check", "--agent", "agents", mode="link")
        self.run_tool("--check", "--agent", "claude", mode="copy")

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
