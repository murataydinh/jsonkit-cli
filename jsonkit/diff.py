"""Structural comparison of two parsed JSON documents."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from .types import type_name

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


@dataclass(frozen=True)
class Change:
    """One difference. ``kind`` is ``added``, ``removed`` or ``changed``."""

    kind: str
    path: str
    old: Any = None
    new: Any = None


def child_path(path: str, key: str | int) -> str:
    if isinstance(key, int):
        return f"{path}[{key}]"
    if _IDENTIFIER.fullmatch(key):
        return f"{path}.{key}"
    return f"{path}[{json.dumps(key)}]"


def diff(old: Any, new: Any) -> list[Change]:
    """Return the changes that turn ``old`` into ``new``.

    Object key order is ignored; arrays are compared by index. ``1`` and ``1.0``
    are equal, while ``1`` and ``true`` are not.
    """
    changes: list[Change] = []
    stack: list[tuple[str, str, Any, Any]] = [("compare", "$", old, new)]
    while stack:
        action, path, left, right = stack.pop()
        if action != "compare":
            changes.append(Change(action, path, left, right))
            continue
        kind = type_name(left)
        if kind != type_name(right):
            changes.append(Change("changed", path, left, right))
            continue
        pending: list[tuple[str, str, Any, Any]] = []
        if kind == "object":
            for key in left:
                where = child_path(path, key)
                if key in right:
                    pending.append(("compare", where, left[key], right[key]))
                else:
                    pending.append(("removed", where, left[key], None))
            for key in right:
                if key not in left:
                    pending.append(("added", child_path(path, key), None, right[key]))
        elif kind == "array":
            for index in range(max(len(left), len(right))):
                where = child_path(path, index)
                if index >= len(right):
                    pending.append(("removed", where, left[index], None))
                elif index >= len(left):
                    pending.append(("added", where, None, right[index]))
                else:
                    pending.append(("compare", where, left[index], right[index]))
        elif left != right:
            changes.append(Change("changed", path, left, right))
        stack.extend(reversed(pending))
    return changes
