"""Statistics about the shape of a JSON document."""

from __future__ import annotations

from typing import Any

from .types import TYPE_NAMES, type_name


def collect(document: Any) -> dict[str, Any]:
    """Count keys, containers, value types and nesting depth.

    ``max_depth`` is the number of nested containers: a scalar has depth 0,
    ``[]`` has depth 1 and ``{"a": []}`` has depth 2.
    """
    types = {name: 0 for name in TYPE_NAMES}
    keys = 0
    unique: set[str] = set()
    max_depth = 0
    stack: list[tuple[Any, int]] = [(document, 0)]
    while stack:
        value, depth = stack.pop()
        kind = type_name(value)
        types[kind] += 1
        if kind in ("object", "array"):
            depth += 1
            max_depth = max(max_depth, depth)
            if kind == "object":
                keys += len(value)
                unique.update(value)
                children = value.values()
            else:
                children = value
            stack.extend((child, depth) for child in children)
    return {
        "root_type": type_name(document),
        "keys": keys,
        "unique_keys": len(unique),
        "objects": types["object"],
        "arrays": types["array"],
        "max_depth": max_depth,
        "values": sum(types.values()),
        "types": types,
    }
