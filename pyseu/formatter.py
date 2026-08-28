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
        return f"{indent}DEFINE {event.call_name}"

    def _format_call(self, event: TraceEvent) -> str:
        self._call_depth += 1
        args_str = ", ".join(
            f"{k}={v}" for k, v in event.call_args.items()
        )
        indent = "  " * (self._call_depth - 1)
        return f"{indent}CALL {event.call_name}({args_str})"

    def _format_line(self, event: TraceEvent) -> str:
        indent = "  " * self._call_depth
        lines = [f"{indent}[{event.line_no}] {event.source_line}"]
        for change in event.changes:
            lines.append(
                f"{indent}    {change.name}: {change.old_value} → {change.new_value}"
            )
        return "\n".join(lines)

    def _format_return(self, event: TraceEvent) -> str:
        indent = "  " * max(0, self._call_depth - 1)
        self._call_depth = max(0, self._call_depth - 1)
        return f"{indent}RETURN {event.call_name} → {event.return_value}"

    def _format_exception(self, event: TraceEvent) -> str:
        indent = "  " * self._call_depth
        return (
            f"{indent}[{event.line_no}] {event.source_line}\n"
            f"{indent}EXECUTION ERROR\n"
            f"{indent}{event.exception_type}: {event.exception}\n"
            f"{indent}Line: {event.line_no}\n"
            f"{indent}Execution failed."
        )

    def format_stdout(self, text: str) -> str:
        return f"    PROGRAM OUTPUT: {text}"
