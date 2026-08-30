from dataclasses import dataclass, field
from typing import Any


@dataclass
class StateChange:
    name: str
    old_value: Any
    new_value: Any
    scope: str = "local"


@dataclass
class TraceEvent:
    event_type: str  # "line", "call", "return", "exception", "define"
    line_no: int
    source_line: str
    changes: list[StateChange] = field(default_factory=list)
    call_name: str = ""
    call_args: dict[str, Any] = field(default_factory=dict)
    return_value: Any = None
    return_inline: bool = False
    exception: BaseException | None = None
    exception_type: str = ""
    stdout_output: str = ""
    scope: str = "local"
