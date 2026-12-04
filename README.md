# jsonkit-cli

[![tests](https://github.com/murataydinh/jsonkit-cli/actions/workflows/tests.yml/badge.svg)](https://github.com/murataydinh/jsonkit-cli/actions/workflows/tests.yml)

A lightweight command-line toolkit for JSON: format, validate, compare and
inspect. Pure Python standard library, no dependencies. Requires Python 3.10+.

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

Every command reads stdin when the file is omitted (or is `-`; `diff` needs
both arguments and accepts `-` for one of them).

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
jsonkit format --indent 4 data.json          # 4 spaces
jsonkit format --tab data.json               # tabs
jsonkit format --compact --sort-keys data.json
jsonkit format data.json -o formatted.json
jsonkit format --in-place data.json          # rewrite the file atomically
```

### Validate

```console
$ printf '{\n  "port": 80,\n}\n' | jsonkit validate
invalid: <stdin>: line 3, column 1: Expecting property name enclosed in double quotes
  }
  ^
```

The exact message and position of a syntax error come from Python's `json`
module and can differ slightly between Python versions.

```bash
jsonkit validate config.json package.json
jsonkit validate --quiet *.json              # print failures only
```

Validation is strict: `NaN`, `Infinity`, numbers too large for a float and
duplicate object keys are rejected. The other commands apply the same rules, so
formatting never silently drops data. Syntax errors include line and column;
errors about duplicate keys or out-of-range values name the offender instead.

### Compare

Given `old.json` `{"version": 1, "debug": true}` and `new.json`
`{"version": 2, "name": "app"}`:

```console
$ jsonkit diff old.json new.json
~ $.version: 1 -> 2
- $.debug: true
+ $.name: "app"

1 added, 1 removed, 1 changed
```

Key order is ignored, arrays are compared by index, and `1` equals `1.0`.
Use `--json` for machine-readable output or `--quiet` for the exit code only.

### Statistics

```console
$ echo '{"users":[{"id":1,"active":true}],"next":null}' | jsonkit stats
Root type     object
Keys          4
Unique keys   4
Objects       2
Arrays        1
Max depth     3
Total values  6
Data types
  object      2
  array       1
  string      0
  number      1
  boolean     1
  null        1
```

Add `--json` to get the same figures as JSON.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success; `diff` found no differences |
| 1 | `validate` found invalid input; `diff` found differences |
| 2 | Usage, input or output error |

## Limitations

- Documents are loaded fully into memory.
- Floating-point numbers use Python floats, so formatting can shorten digits
  beyond double precision (and rewrites `1e2` as `100.0`).
- Extremely deep nesting is rejected with an error.

## Development

```bash
python -m unittest -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under the [MIT License](LICENSE).
