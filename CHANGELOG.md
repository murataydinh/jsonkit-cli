# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `redact` command to mask likely sensitive values by JSON object key name.
- Recursive handling of nested objects and arrays, custom key names, custom
  replacement text, and output to a separate file.
- Redaction tests and documentation describing the feature's limitations.

## [0.1.0] - 2026-12-04

### Added

- `format` and `pretty` commands with indentation, tab, compact, key sorting,
  output file and in-place options.
- `validate` command with line and column error reporting.
- `diff` command with text and JSON output.
- `stats` command with text and JSON output.
- stdin/stdout piping.
