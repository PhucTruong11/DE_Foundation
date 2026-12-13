import io
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.reconcile import main


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.expected = Path(folder.name) / "expected.csv"
        self.actual = Path(folder.name) / "actual.csv"
        self.header = "day,channel,net\n"
        self.expected.write_text(self.header + "1,web,80\n1,app,100\n", encoding="utf-8")

    def check(self, content, code, message, header=None):
        self.actual.write_text((self.header if header is None else header) + content,
                               encoding="utf-8")
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            result = main([str(self.expected), str(self.actual),
                           "--key", "day", "channel", "--value", "net"])
        self.assertEqual(result, code, output.getvalue())
        self.assertIn(message, output.getvalue())
        self.assertNotIn("private-id", output.getvalue())

    def test_order_and_utf8_bom(self):
        self.check("1,app,100\n1,web,80\n", 0, "PASS", "\ufeff" + self.header)

    def test_equal_totals_hide_misallocation(self):
        self.check("1,web,100\n1,app,80\n", 1, "missing=0 extra=0 changed=2")

    def test_wrong_day_cannot_cancel(self):
        self.check("2,web,80\n1,app,100\n", 1, "missing=1 extra=1 changed=0")

    def test_signed_integer(self):
        self.check("1,private-id,-20\n", 1, "total=-20")

    def test_invalid_rows(self):
        for rows, error in [
            ("", "empty extract"),
            ("1,web,80\n1,web,80\n", "duplicate key"),
            ("1, ,80\n", "empty key"),
            ("1,private-id,1.01\n", "expected integer"),
            ("1,web,80,90\n", "column count"),
            ("1,web\n", "column count"),
        ]:
            with self.subTest(rows=rows):
                self.check(rows, 2, error)

    def test_bad_headers(self):
        self.check("", 2, "duplicate header", "day,net,net\n")
        self.check("", 2, "required column missing", "day,net\n")

    def test_invalid_reference_also_blocks(self):
        self.expected.write_text(self.header, encoding="utf-8")
        self.check("1,app,0\n", 2, "ERROR: expected")
