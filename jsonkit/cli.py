"""Command-line interface.

Exit codes: 0 success; 1 invalid input (validate) or differences found
(diff); 2 usage, input or output error.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Any

from . import __version__
from .diff import Change, diff
from .io import STDIN, JSONKitError, dumps, load, write_file, write_stdout
from .redact import redact_document
from .stats import collect

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_ERROR = 2

_MAX_VALUE_WIDTH = 60


def _indent_width(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        value = -1
    if not 0 <= value <= 16:
        raise argparse.ArgumentTypeError(f"expected a number from 0 to 16, got {text!r}")
    return value


def _cmd_format(args: argparse.Namespace) -> int:
    if args.in_place and args.file == STDIN:
        raise JSONKitError("--in-place needs a file, not stdin")
    if args.compact:
        indent: Any = None
    elif args.tab:
        indent = "\t"
    else:
        indent = args.indent
    text = dumps(load(args.file), indent=indent, sort_keys=args.sort_keys) + "\n"
    destination = args.file if args.in_place else args.output
    if destination:
        write_file(destination, text)
    else:
        write_stdout(text)
    return EXIT_OK


def _cmd_validate(args: argparse.Namespace) -> int:
    status = EXIT_OK
    for source in args.files or [STDIN]:
        name = "<stdin>" if source == STDIN else source
        try:
            load(source)
        except JSONKitError as exc:
            print(f"invalid: {exc}", file=sys.stderr)
            status = EXIT_FAILED
        else:
            if not args.quiet:
                write_stdout(f"{name}: valid JSON\n")
    return status


def _preview(value: Any) -> str:
    text = dumps(value, indent=None)
    if len(text) > _MAX_VALUE_WIDTH:
        text = text[: _MAX_VALUE_WIDTH - 3] + "..."
    return text


def _describe(change: Change) -> str:
    if change.kind == "added":
        return f"+ {change.path}: {_preview(change.new)}"
    if change.kind == "removed":
        return f"- {change.path}: {_preview(change.old)}"
    return f"~ {change.path}: {_preview(change.old)} -> {_preview(change.new)}"


def _change_record(change: Change) -> dict[str, Any]:
    record: dict[str, Any] = {"kind": change.kind, "path": change.path}
    if change.kind != "added":
        record["old"] = change.old
    if change.kind != "removed":
        record["new"] = change.new
    return record


def _cmd_diff(args: argparse.Namespace) -> int:
    if args.old == STDIN and args.new == STDIN:
        raise JSONKitError("only one side of a diff can be read from stdin")
    changes = diff(load(args.old), load(args.new))
    if args.json:
        write_stdout(dumps([_change_record(c) for c in changes]) + "\n")
    elif not args.quiet:
        if changes:
            counts = {k: sum(c.kind == k for c in changes) for k in ("added", "removed", "changed")}
            summary = ", ".join(f"{n} {kind}" for kind, n in counts.items())
            lines = [_describe(c) for c in changes] + ["", summary]
            write_stdout("\n".join(lines) + "\n")
        else:
            write_stdout("No differences.\n")
    return EXIT_FAILED if changes else EXIT_OK


def _cmd_stats(args: argparse.Namespace) -> int:
    stats = collect(load(args.file))
    if args.json:
        write_stdout(dumps(stats) + "\n")
        return EXIT_OK
    rows = [
        ("Root type", stats["root_type"]),
        ("Keys", stats["keys"]),
        ("Unique keys", stats["unique_keys"]),
        ("Objects", stats["objects"]),
        ("Arrays", stats["arrays"]),
        ("Max depth", stats["max_depth"]),
        ("Total values", stats["values"]),
    ]
    lines = [f"{label:<14}{value}" for label, value in rows]
    lines.append("Data types")
    lines += [f"  {name:<12}{count}" for name, count in stats["types"].items()]
    write_stdout("\n".join(lines) + "\n")
    return EXIT_OK


def _cmd_redact(args: argparse.Namespace) -> int:
    # Redaction deliberately has no in-place mode. Refuse an aliased output
    # path before reading or writing so the original file remains untouched.
    if args.output and args.file != STDIN:
        if os.path.realpath(args.output) == os.path.realpath(args.file):
            raise JSONKitError("output path must be different from input; redact never overwrites the source")
    document = load(args.file)
    extra_keys = [item.strip() for item in args.keys.split(",") if item.strip()]
    redacted = redact_document(
        document,
        replacement=args.replacement,
        extra_keys=extra_keys,
    )
    output = dumps(redacted, indent=args.indent, sort_keys=args.sort_keys) + "\n"
    if args.output:
        write_file(args.output, output)
    else:
        write_stdout(output)
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jsonkit",
        description="Format, validate, compare and inspect JSON. Use '-' to read stdin.",
        epilog="Run 'jsonkit COMMAND --help' for the options of a command.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", metavar="COMMAND", required=True)

    def add(name: str, handler: Any, help_text: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=help_text, description=help_text)
        sub.set_defaults(handler=handler)
        return sub

    def add_output(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("file", nargs="?", default=STDIN, help="input file (default: stdin)")
        target = sub.add_mutually_exclusive_group()
        target.add_argument("-o", "--output", help="write to this file instead of stdout")
        target.add_argument("-i", "--in-place", action="store_true", help="rewrite the input file")
        sub.add_argument("-s", "--sort-keys", action="store_true", help="sort object keys")

    fmt = add("format", _cmd_format, "Reformat JSON with a chosen indentation.")
    add_output(fmt)
    style = fmt.add_mutually_exclusive_group()
    style.add_argument("--indent", type=_indent_width, default=2, help="spaces per level (default: 2)")
    style.add_argument("--tab", action="store_true", help="indent with tabs")
    style.add_argument("-c", "--compact", action="store_true", help="minify onto one line")

    pretty = add("pretty", _cmd_format, "Pretty-print JSON with 2-space indentation.")
    add_output(pretty)
    pretty.set_defaults(indent=2, tab=False, compact=False)

    validate = add("validate", _cmd_validate, "Check that files contain strict, valid JSON.")
    validate.add_argument("files", nargs="*", help="files to check (default: stdin)")
    validate.add_argument("-q", "--quiet", action="store_true", help="only report failures")

    compare = add("diff", _cmd_diff, "Show the differences between two JSON documents.")
    compare.add_argument("old", help="original file")
    compare.add_argument("new", help="changed file")
    output = compare.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="print changes as JSON")
    output.add_argument("-q", "--quiet", action="store_true", help="only set the exit code")

    stats = add("stats", _cmd_stats, "Show keys, containers, depth and data types.")
    stats.add_argument("file", nargs="?", default=STDIN, help="input file (default: stdin)")
    stats.add_argument("--json", action="store_true", help="print statistics as JSON")

    redact = add("redact", _cmd_redact, "Mask likely secrets in a JSON document by key name.")
    redact.add_argument("file", nargs="?", default=STDIN, help="input file (default: stdin)")
    redact.add_argument("-o", "--output", help="write the redacted result to a new file")
    redact.add_argument("--replacement", default="[REDACTED]", help="replacement text (default: [REDACTED])")
    redact.add_argument("--keys", default="", help="additional comma-separated sensitive key names")
    redact.add_argument("--indent", type=_indent_width, default=2, help="spaces per level (default: 2)")
    redact.add_argument("-s", "--sort-keys", action="store_true", help="sort object keys")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except JSONKitError as exc:
        print(f"jsonkit: error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    except BrokenPipeError:
        # The reader went away (e.g. | head); silence the flush at shutdown.
        sys.stdout = None
        return EXIT_OK
    except KeyboardInterrupt:
        return 130
