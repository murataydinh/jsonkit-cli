"""Reading, strictly parsing and writing JSON documents."""

from __future__ import annotations

import json
import math
import os
import stat
import sys
import tempfile
from typing import Any

STDIN = "-"


class JSONKitError(Exception):
    """A user-facing error: bad input, unreadable file, and so on."""


def display_name(source: str) -> str:
    return "<stdin>" if source == STDIN else source


def read_text(source: str) -> str:
    """Read UTF-8 text (an optional BOM is dropped) from a path or stdin."""
    name = display_name(source)
    try:
        if source == STDIN:
            stream = getattr(sys.stdin, "buffer", sys.stdin)
            data = stream.read()
        else:
            with open(source, "rb") as handle:
                data = handle.read()
        return data.decode("utf-8-sig") if isinstance(data, bytes) else data
    except UnicodeDecodeError as exc:
        raise JSONKitError(f"{name}: not valid UTF-8 (byte offset {exc.start})") from exc
    except OSError as exc:
        raise JSONKitError(f"{name}: {exc.strerror or exc}") from exc


def _reject_constant(value: str) -> Any:
    raise ValueError(f"{value} is not allowed in JSON")


def _parse_float(text: str) -> float:
    number = float(text)
    if math.isinf(number):
        raise ValueError(f"number out of range: {text}")
    return number


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate object key {json.dumps(key)}")
        result[key] = value
    return result


def parse(text: str, name: str = "<string>") -> Any:
    """Parse strict JSON.

    NaN, Infinity, overflowing numbers and duplicate keys are rejected, because
    accepting them would silently produce invalid JSON or lose data.
    """
    try:
        return json.loads(
            text,
            parse_constant=_reject_constant,
            parse_float=_parse_float,
            object_pairs_hook=_unique_object,
        )
    except json.JSONDecodeError as exc:
        lines = text.split("\n")
        line = lines[exc.lineno - 1].rstrip("\r")
        # Show a window around the error so that minified files stay readable.
        start = max(0, exc.colno - 40)
        excerpt = line[start : start + 80].replace("\t", " ")
        pointer = " " * (exc.colno - 1 - start) + "^"
        raise JSONKitError(
            f"{name}: line {exc.lineno}, column {exc.colno}: {exc.msg}\n"
            f"  {excerpt}\n  {pointer}"
        ) from exc
    except RecursionError as exc:
        raise JSONKitError(f"{name}: document is nested too deeply") from exc
    except ValueError as exc:
        raise JSONKitError(f"{name}: {exc}") from exc


def load(source: str) -> Any:
    return parse(read_text(source), display_name(source))


def dumps(value: Any, indent: int | str | None = 2, sort_keys: bool = False) -> str:
    """Serialize ``value``; ``indent=None`` produces compact output."""
    options: dict[str, Any] = {
        "indent": indent,
        "sort_keys": sort_keys,
        "separators": (",", ":") if indent is None else (",", ": "),
    }
    try:
        text = json.dumps(value, ensure_ascii=False, **options)
        try:
            text.encode("utf-8")
        except UnicodeEncodeError:
            # Lone surrogates can only be written as \uXXXX escapes.
            text = json.dumps(value, ensure_ascii=True, **options)
    except RecursionError as exc:
        raise JSONKitError("document is nested too deeply") from exc
    return text


def write_stdout(text: str) -> None:
    """Write UTF-8 to stdout regardless of the locale's encoding."""
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is None:
        sys.stdout.write(text)
    else:
        sys.stdout.flush()
        buffer.write(text.encode("utf-8", "backslashreplace"))
        buffer.flush()


def write_file(path: str, text: str) -> None:
    """Atomically replace ``path``, keeping the permissions of an existing file."""
    target = os.path.realpath(path)
    temp_path = None
    try:
        try:
            mode = stat.S_IMODE(os.stat(target).st_mode)
        except FileNotFoundError:
            umask = os.umask(0)
            os.umask(umask)
            mode = 0o666 & ~umask
        fd, temp_path = tempfile.mkstemp(dir=os.path.dirname(target), suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.chmod(temp_path, mode)
        os.replace(temp_path, target)
        temp_path = None
    except OSError as exc:
        raise JSONKitError(f"{path}: {exc.strerror or exc}") from exc
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
