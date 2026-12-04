"""Redact likely secrets from JSON documents using object key names.

This is a convenience safeguard, not a secrets scanner or a guarantee that a
document contains no sensitive information. Values are never inspected.
"""

from __future__ import annotations

import re
from typing import Any, Iterable

DEFAULT_SENSITIVE_WORDS = frozenset({
    "password", "passwd", "secret", "token", "apikey", "authorization",
    "cookie", "privatekey",
})

_WORD_BOUNDARIES = re.compile(r"[A-Z]+(?=[A-Z][a-z]|[^a-zA-Z]|$)|[A-Z]?[a-z]+|[0-9]+")


def _words(key: str) -> tuple[str, ...]:
    """Split snake_case, kebab-case and camelCase key names into words."""
    return tuple(part.lower() for part in _WORD_BOUNDARIES.findall(key))


def is_sensitive_key(key: str, extra_keys: Iterable[str] = ()) -> bool:
    """Return whether a key name looks like it refers to a secret.

    Matching is case-insensitive and supports snake_case, kebab-case and
    camelCase. Custom names are matched as complete normalized key names.
    """
    words = _words(key)
    normalized = "".join(words)
    if DEFAULT_SENSITIVE_WORDS.intersection(words) or normalized in DEFAULT_SENSITIVE_WORDS:
        return True
    custom = {"".join(_words(item)) for item in extra_keys if item.strip()}
    return normalized in custom


def redact_document(
    document: Any,
    *,
    replacement: str = "[REDACTED]",
    extra_keys: Iterable[str] = (),
) -> Any:
    """Return a recursively redacted copy of a parsed JSON value.

    Dictionaries and arrays are traversed recursively. The input object is not
    modified. Any value whose dictionary key is sensitive is replaced as a
    whole, regardless of its original JSON type.
    """
    custom_keys = tuple(extra_keys)

    def visit(value: Any) -> Any:
        if isinstance(value, dict):
            result = {}
            for key, child in value.items():
                if is_sensitive_key(key, custom_keys):
                    result[key] = replacement
                else:
                    result[key] = visit(child)
            return result
        if isinstance(value, list):
            return [visit(item) for item in value]
        return value

    return visit(document)
