import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from jsonkit.diff import Change, diff
from jsonkit.io import JSONKitError, parse
from jsonkit.stats import collect

ROOT = Path(__file__).resolve().parent.parent


def run(*args, stdin=""):
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    return subprocess.run(
        [sys.executable, "-m", "jsonkit", *args],
        input=stdin.encode("utf-8"),
        capture_output=True,
        env=env,
    )


class TempDirTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.dir = Path(directory.name)

    def write(self, name, text):
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return str(path)


class FormatTests(TempDirTest):
    def test_default_indent_from_stdin(self):
        result = run("format", stdin='{"b":1,"a":[2]}')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.decode(), '{\n  "b": 1,\n  "a": [\n    2\n  ]\n}\n')

    def test_indent_tab_compact_and_sort(self):
        source = '{"b": 1, "a": 2}'
        self.assertIn(b'\n    "b"', run("format", "--indent", "4", stdin=source).stdout)
        self.assertIn(b'\n\t"b"', run("format", "--tab", stdin=source).stdout)
        self.assertEqual(run("format", "-c", "-s", "-", stdin=source).stdout, b'{"a":2,"b":1}\n')

    def test_pretty(self):
        self.assertEqual(run("pretty", stdin="[1]").stdout, b"[\n  1\n]\n")

    def test_unicode_and_lone_surrogate(self):
        self.assertEqual(run("format", "-c", stdin='"çğ"').stdout.decode(), '"çğ"\n')
        self.assertEqual(run("format", "-c", stdin='"\\ud800"').stdout, b'"\\ud800"\n')

    def test_output_and_in_place(self):
        path = self.write("a.json", '{"a":1}')
        out = str(self.dir / "out.json")
        self.assertEqual(run("format", path, "-o", out).returncode, 0)
        self.assertEqual(Path(out).read_text(), '{\n  "a": 1\n}\n')
        self.assertEqual(run("format", path, "--in-place", "-c").returncode, 0)
        self.assertEqual(Path(path).read_text(), '{"a":1}\n')

    def test_in_place_leaves_invalid_file_untouched(self):
        path = self.write("bad.json", "{oops")
        self.assertEqual(run("format", "-i", path).returncode, 2)
        self.assertEqual(Path(path).read_text(), "{oops")

    def test_usage_errors(self):
        for args in (["format", "-i"], ["format", "--indent", "-1"], []):
            result = run(*args, stdin="{}")
            self.assertEqual(result.returncode, 2, args)
            self.assertTrue(result.stderr)

    def test_missing_file(self):
        result = run("format", str(self.dir / "nope.json"))
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"nope.json", result.stderr)


class ValidateTests(TempDirTest):
    def test_valid_with_bom(self):
        result = run("validate", self.write("a.json", "\ufeff{}"))
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"valid JSON", result.stdout)

    def test_reports_line_and_column(self):
        result = run("validate", stdin='{\n  "a": 1,\n}\n')
        self.assertEqual(result.returncode, 1)
        self.assertRegex(result.stderr.decode(), r"<stdin>: line \d+, column \d+")
        with self.assertRaisesRegex(JSONKitError, "line 2, column 8"):
            parse('{\n  "a": x}')

    def test_continues_after_a_failure(self):
        bad = self.write("bad.json", "[")
        good = self.write("good.json", "[]")
        result = run("validate", bad, good)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"good.json: valid JSON", result.stdout)

    def test_strictness(self):
        for text in ("NaN", "-Infinity", "1e999", '{"a":1,"a":2}', "", "[" * 100000):
            with self.assertRaises(JSONKitError, msg=text[:20]):
                parse(text)

    def test_not_utf8(self):
        path = self.dir / "latin.json"
        path.write_bytes(b'"\xff"')
        result = run("validate", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"UTF-8", result.stderr)


class DiffTests(TempDirTest):
    def test_changes(self):
        old = {"a": 1, "b": [1, 2], "gone": None}
        new = {"a": True, "b": [1], "new key": {}}
        self.assertEqual(
            diff(old, new),
            [
                Change("changed", "$.a", 1, True),
                Change("removed", "$.b[1]", 2, None),
                Change("removed", "$.gone", None, None),
                Change("added", '$["new key"]', None, {}),
            ],
        )

    def test_key_order_and_number_form_are_ignored(self):
        self.assertEqual(diff({"a": 1, "b": 2}, {"b": 2.0, "a": 1}), [])

    def test_cli_exit_codes_and_output(self):
        old = self.write("old.json", '{"v": 1}')
        new = self.write("new.json", '{"v": 2}')
        self.assertEqual(run("diff", old, old).returncode, 0)
        result = run("diff", old, new)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"~ $.v: 1 -> 2", result.stdout)
        self.assertEqual(run("diff", "-q", old, new).stdout, b"")
        records = json.loads(run("diff", "--json", old, "-", stdin='{"v":2}').stdout)
        self.assertEqual(records, [{"kind": "changed", "path": "$.v", "old": 1, "new": 2}])

    def test_errors(self):
        self.assertEqual(run("diff", "-", "-").returncode, 2)
        self.assertEqual(run("diff", self.write("a.json", "{"), "-", stdin="{}").returncode, 2)


class StatsTests(unittest.TestCase):
    def test_collect(self):
        stats = collect({"a": [1, "x", True, None], "b": {"a": 2.5}})
        self.assertEqual(
            (stats["keys"], stats["unique_keys"], stats["objects"], stats["arrays"]),
            (3, 2, 2, 1),
        )
        self.assertEqual(stats["max_depth"], 2)
        self.assertEqual(stats["values"], 8)
        self.assertEqual(
            stats["types"],
            {"object": 2, "array": 1, "string": 1, "number": 2, "boolean": 1, "null": 1},
        )

    def test_scalar_depth(self):
        self.assertEqual(collect(1)["max_depth"], 0)

    def test_cli(self):
        self.assertIn(b"Max depth     2", run("stats", stdin='{"a":[]}').stdout)
        self.assertEqual(json.loads(run("stats", "--json", stdin="[]").stdout)["arrays"], 1)


class HelpTests(unittest.TestCase):
    def test_help_and_version(self):
        self.assertIn(b"validate", run("--help").stdout)
        self.assertIn(b"0.1.0", run("--version").stdout)


if __name__ == "__main__":
    unittest.main()
