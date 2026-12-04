import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from jsonkit.redact import is_sensitive_key, redact_document

ROOT = Path(__file__).resolve().parent.parent


def run(*args, stdin=""):
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    return subprocess.run(
        [sys.executable, "-m", "jsonkit", *args],
        input=stdin.encode("utf-8"), capture_output=True, env=env,
    )


class RedactionFunctionTests(unittest.TestCase):
    def test_default_names_and_common_styles(self):
        for key in ("password", "db_password", "apiKey", "refresh-token", "clientSecret", "Authorization"):
            with self.subTest(key=key):
                self.assertTrue(is_sensitive_key(key))

    def test_does_not_match_unrelated_words(self):
        for key in ("username", "tokenizer", "monkey", "description"):
            with self.subTest(key=key):
                self.assertFalse(is_sensitive_key(key))

    def test_recursive_objects_and_arrays(self):
        source = {
            "username": "murat",
            "password": "do-not-show",
            "profile": [{"api_key": "abc", "city": "Istanbul"}],
        }
        result = redact_document(source)
        self.assertEqual(result["password"], "[REDACTED]")
        self.assertEqual(result["profile"][0]["api_key"], "[REDACTED]")
        self.assertEqual(result["profile"][0]["city"], "Istanbul")
        self.assertEqual(source["password"], "do-not-show", "input must not be mutated")

    def test_non_object_root_and_non_secret_values(self):
        self.assertEqual(redact_document([1, "text", None]), [1, "text", None])
        self.assertEqual(redact_document("hello"), "hello")

    def test_custom_key_and_replacement(self):
        result = redact_document({"accountPin": 1234}, replacement="***", extra_keys=["accountPin"])
        self.assertEqual(result, {"accountPin": "***"})


class RedactionCliTests(unittest.TestCase):
    def test_stdin_redaction(self):
        result = run("redact", stdin='{"user":"murat","password":"secret","items":[{"access_token":"abc"}]}')
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        data = json.loads(result.stdout)
        self.assertEqual(data["user"], "murat")
        self.assertEqual(data["password"], "[REDACTED]")
        self.assertEqual(data["items"][0]["access_token"], "[REDACTED]")

    def test_custom_keys_and_replacement(self):
        result = run("redact", "--keys", "account_pin,memberCode", "--replacement", "***",
                     stdin='{"account_pin":1234,"memberCode":"xyz","name":"A"}')
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        data = json.loads(result.stdout)
        self.assertEqual(data["account_pin"], "***")
        self.assertEqual(data["memberCode"], "***")
        self.assertEqual(data["name"], "A")

    def test_writes_to_output_file_without_changing_source(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            output = Path(directory) / "safe.json"
            source.write_text('{"password":"secret"}', encoding="utf-8")
            result = run("redact", str(source), "-o", str(output))
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(json.loads(source.read_text(encoding="utf-8")), {"password": "secret"})
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), {"password": "[REDACTED]"})

    def test_refuses_to_overwrite_source_file(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            original = '{"password":"keep-this-original"}'
            source.write_text(original, encoding="utf-8")
            result = run("redact", str(source), "--output", str(source))
            self.assertEqual(result.returncode, 2)
            self.assertIn(b"never overwrites the source", result.stderr)
            self.assertEqual(source.read_text(encoding="utf-8"), original)

    def test_invalid_json_returns_cli_error(self):
        result = run("redact", stdin="{invalid")
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"jsonkit: error:", result.stderr)

    def test_help_lists_redact(self):
        result = run("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"redact", result.stdout)


if __name__ == "__main__":
    unittest.main()
