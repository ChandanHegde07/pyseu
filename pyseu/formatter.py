import re

from pyseu.color import Colors, get_color_support
from pyseu.events import TraceEvent, StateChange


class Formatter:
    def __init__(self):
        self._call_depth = 0
        self._stdout_buffer: list[str] = []

    def reset(self):
        self._call_depth = 0
        self._stdout_buffer = []

    def format_event(self, event: TraceEvent) -> str | None:
        if event.event_type == "define":
            return self._format_define(event)
        elif event.event_type == "call":
            return self._format_call(event)
        elif event.event_type == "line":
            return self._format_line(event)
        elif event.event_type == "return":
            return self._format_return(event)
        elif event.event_type == "exception":
            return self._format_exception(event)
        return None

    def _format_define(self, event: TraceEvent) -> str:
        indent = "  " * self._call_depth
        colors = get_color_support()
        name = colors.colorize(event.call_name, Colors.CYAN)
        return f"{indent}DEFINE {name}"

    def _format_call(self, event: TraceEvent) -> str:
        self._call_depth += 1
        args_str = ", ".join(
            f"{k}={v}" for k, v in event.call_args.items()
        )
        indent = "  " * (self._call_depth - 1)
        colors = get_color_support()
        name = colors.colorize(event.call_name, Colors.CYAN)
        return f"{indent}CALL {name}({args_str})"

    def _format_line(self, event: TraceEvent) -> str:
        indent = "  " * self._call_depth
        colors = get_color_support()
        lines = [f"{indent}[{event.line_no}] {event.source_line}"]
        for change in event.changes:
            change_line = self._format_change(change, indent, colors)
            lines.append(change_line)
        return "\n".join(lines)

    def _format_change(self, change: StateChange, indent: str, colors) -> str:
        name = change.name
        old_val = str(change.old_value)
        new_val = str(change.new_value)

        if change.old_value is None:
            new_colored = colors.colorize(new_val, Colors.GREEN)
            return f"{indent}    {name}: None → {new_colored}"
        else:
            new_colored = colors.colorize(new_val, Colors.YELLOW)
            return f"{indent}    {name}: {old_val} → {new_colored}"

    def _format_return(self, event: TraceEvent) -> str:
        indent = "  " * max(0, self._call_depth - 1)
        self._call_depth = max(0, self._call_depth - 1)
        colors = get_color_support()
        name = colors.colorize(event.call_name, Colors.CYAN)
        return f"{indent}RETURN {name} → {event.return_value}"

    def _format_exception(self, event: TraceEvent) -> str:
        indent = "  " * self._call_depth
        colors = get_color_support()
        error_header = colors.colorize("EXECUTION ERROR", Colors.RED)
        error_type = colors.colorize(f"{event.exception_type}: {event.exception}", Colors.RED)
        return (
            f"{indent}[{event.line_no}] {event.source_line}\n"
            f"{indent}{error_header}\n"
            f"{indent}{error_type}\n"
            f"{indent}Line: {event.line_no}\n"
            f"{indent}Execution failed."
        )

    def format_stdout(self, text: str) -> str:
        return f"    PROGRAM OUTPUT: {text}"
