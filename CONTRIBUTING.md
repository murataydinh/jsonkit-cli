# Contributing

Issues and pull requests are welcome.

## Setup

```bash
git clone https://github.com/murataydinh/jsonkit-cli
cd jsonkit-cli
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
python -m unittest -v
```

## Guidelines

- Standard library only: no runtime or test dependencies.
- Support Python 3.10 and newer.
- Add tests for every behaviour change.
- Keep exit codes stable (see the README).
- Update `CHANGELOG.md` for user-visible changes.
- Keep pull requests focused; open an issue first for large changes.

## Reporting bugs

Include the command, a minimal input (without private data), the output you got
and expected, and your Python version.
