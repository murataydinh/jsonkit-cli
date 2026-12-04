"""JSON type names for parsed Python values."""

from __future__ import annotations

from typing import Any

TYPE_NAMES = ("object", "array", "string", "number", "boolean", "null")


def type_name(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):  # bool is a subclass of int: check it first
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    raise TypeError(f"not a JSON value: {type(value).__name__}")
