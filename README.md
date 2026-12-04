# jsonkit-cli

[![tests](https://github.com/murataydinh/jsonkit-cli/actions/workflows/tests.yml/badge.svg)](https://github.com/murataydinh/jsonkit-cli/actions/workflows/tests.yml)

A lightweight, dependency-free command-line toolkit for JSON: format, validate,
compare, inspect, and redact JSON using the Python standard library. Requires
Python 3.10+.

## Installation

```bash
pipx install git+https://github.com/murataydinh/jsonkit-cli
```

Or inside a virtual environment:

```bash
pip install git+https://github.com/murataydinh/jsonkit-cli
```

From a clone, `python -m jsonkit --help` works without installing.

## Usage

Commands read standard input when the input file is omitted or is `-`.

### Format and pretty-print

```console
$ echo '{"name":"demo","tags":["a","b"]}' | jsonkit pretty
{
  "name": "demo",
  "tags": [
    "a",
    "b"
  ]
}
```

```bash
jsonkit format --indent 4 data.json
jsonkit format --tab data.json
jsonkit format --compact --sort-keys data.json
jsonkit format data.json -o formatted.json
jsonkit format --in-place data.json
```

### Validate

```bash
jsonkit validate config.json package.json
jsonkit validate --quiet *.json
```

Validation is strict: `NaN`, `Infinity`, floating-point overflow and duplicate
object keys are rejected. Syntax errors include line and column information.

### Compare

```bash
jsonkit diff old.json new.json
jsonkit diff old.json new.json --json
```

Object key order is ignored, arrays are compared by index, and `1` equals `1.0`.
Use `--quiet` to return only the exit code.

### Statistics

```bash
jsonkit stats data.json
jsonkit stats data.json --json
```

Statistics include key counts, object/array counts, nesting depth and JSON value
types.

### Redact likely secrets

The `redact` command masks values when their **object key names** look sensitive.
It traverses nested objects and arrays and leaves the input data unchanged.

```console
$ echo '{"username":"murat","password":"secret","profile":{"apiKey":"abc123"}}' | jsonkit redact
{
  "username": "murat",
  "password": "[REDACTED]",
  "profile": {
    "apiKey": "[REDACTED]"
  }
}
```

Built-in matching is case-insensitive and recognizes common snake_case,
kebab-case and camelCase names containing terms such as `password`, `passwd`,
`secret`, `token`, `apiKey`, `authorization`, `cookie` and `privateKey`.

```bash
# Add your own comma-separated key names
jsonkit redact settings.json --keys "accountPin,customerCode"

# Change the replacement marker
jsonkit redact settings.json --replacement "***"

# Save to a separate file; the original is not overwritten
jsonkit redact settings.json --output settings.safe.json
```

**Security note:** `redact` is a convenience safeguard, not a complete secrets
scanner. It only checks object key names; it does not inspect values, detect
secrets stored under ordinary names, or guarantee that a document is safe to
publish. Review the output before sharing it, and never use real credentials in
public examples or tests. The command intentionally has no in-place option.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success; `diff` found no differences |
| 1 | `validate` found invalid input; `diff` found differences |
| 2 | Usage, input or output error |

## Limitations

- Documents are loaded fully into memory.
- Floating-point numbers use Python floats, so formatting can shorten digits
  beyond double precision (for example, `1e2` becomes `100.0`).
- Extremely deep nesting is rejected with an error.
- Redaction is key-name based and cannot prove a document contains no secrets.

## Development

```bash
python -m unittest -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).
Licensed under the [MIT License](LICENSE).
