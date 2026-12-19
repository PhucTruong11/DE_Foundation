from pathlib import Path
import unittest

from tools import team


ROOT = Path(__file__).resolve().parents[1]
BOARD = (ROOT / "examples/team/tasks.md").read_text(encoding="utf8")


class TeamTests(unittest.TestCase):
    def test_parallel_and_barrier(self):
        self.assertEqual(team.check(BOARD)["ready"], ["T002", "T003"])
        partial = BOARD.replace("[ ] T002", "[X] T002")
        self.assertEqual(team.check(partial)["ready"], ["T003"])
        self.assertEqual(team.check(partial.replace("[ ] T003", "[x] T003"))["ready"], ["T004"])
        self.assertEqual(team.check(BOARD.replace("[ ]", "[x]"))["ready"], [])

    def test_conflicts_block(self):
        for replacement in ["src/Load.py", "src", r"src\load.py", "@db/state", "@db/state/utc"]:
            with self.subTest(replacement=replacement), self.assertRaisesRegex(ValueError, "T002.*T003"):
                team.check(BOARD.replace("tests/check.py", replacement))
        with self.assertRaises(ValueError):
            team.check(BOARD.replace("owner=qa", "owner=dev"))

    def test_reject_ambiguous_or_impossible_board(self):
        for before, after in [("T003", "T002"), ("[ ] T004", "[x] T004"),
                              ("tests/check.py", "../file"), ("owner=qa", "agent=qa"),
                              ("[ ] T003", "[~] T003"), ("tests/check.py", "src/*"),
                              ("- [ ] T003", "3. [ ] T003"), ("ac=AC1,AC2", "ac=-")]:
            with self.subTest(after=after), self.assertRaises(ValueError):
                team.check(BOARD.replace(before, after))
        with self.assertRaises(ValueError):
            team.check("- [ ] T001 [P] Configure linting")
