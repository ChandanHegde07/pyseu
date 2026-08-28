import copy
import json
import re
from typing import Any

from pyseu.events import StateChange


def _safe_repr(value: Any) -> str:
    try:
        r = repr(value)

        if r.startswith("<function ") and " at 0x" in r:
            r = re.sub(r" at 0x[0-9a-fA-F]+", "", r)

        if " object at 0x" in r:
            match = re.match(r"<([a-zA-Z_][a-zA-Z0-9_.]+) object at 0x", r)
            if match:
                class_path = match.group(1)
                class_name = class_path.split(".")[-1]
                r = f"<{class_name} instance>"

        if len(r) > 200:
            r = r[:197] + "..."
        return r
    except Exception:
        return "<unrepr-able>"


def _make_snapshot(value: Any) -> Any:
    if isinstance(value, (int, float, str, bool, type(None))):
        return value
    if isinstance(value, (list, dict, set, tuple)):
        try:
            return json.loads(json.dumps(value, default=str))
        except Exception:
            return _safe_repr(value)
    return _safe_repr(value)


def _values_different(old: Any, new: Any) -> bool:
    if type(old) is not type(new):
        return True
    if isinstance(old, float) and isinstance(new, float):
        if old != old and new != new:
            return False
    try:
        if old == new:
            return False
    except Exception:
        pass
    return True


def _deep_copy_state(state: dict[str, Any]) -> dict[str, Any]:
    return {k: _make_snapshot(v) for k, v in state.items()}


def compute_diff(
    old_state: dict[str, Any],
    new_state: dict[str, Any],
    scope: str = "local",
) -> list[StateChange]:
    changes: list[StateChange] = []
    all_keys = set(old_state.keys()) | set(new_state.keys())
    for name in sorted(all_keys):
        if name not in old_state:
            changes.append(StateChange(name, None, _safe_repr(new_state[name]), scope))
        elif name not in new_state:
            pass
        else:
            old_snap = _make_snapshot(old_state[name])
            new_snap = _make_snapshot(new_state[name])
            if _values_different(old_snap, new_snap):
                changes.append(StateChange(name, old_snap, new_snap, scope))
    return changes
