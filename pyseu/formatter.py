from pyseu.color import Colors, get_color_support
from pyseu.events import TraceEvent, StateChange

_SEPARATOR = "────────────────────────────────────────"
_HEADER = "Pyseu — Python Execution State Explorer"


class Formatter:
    def __init__(self):
        self._call_depth = 0
        self._stdout_buffer: list[str] = []
        self._var_name_width = 0
        self._pending_changes: list[StateChange] = []

    def reset(self):
        self._call_depth = 0
        self._stdout_buffer = []
        self._var_name_width = 0
        self._pending_changes = []

    def format_header(self) -> str:
        colors = get_color_support()
        title = colors.colorize(_HEADER, Colors.BOLD)
        separator = colors.colorize(_SEPARATOR, Colors.BOLD)
        return f"{title}\n{separator}"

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
        return f"{indent}DEFINE  {name}"

    def _format_call(self, event: TraceEvent) -> str:
        self._call_depth += 1
        indent = "  " * (self._call_depth - 1)
        colors = get_color_support()
        name = colors.colorize(event.call_name, Colors.CYAN)

        lines = [f"{indent}CALL  {name}"]
        if event.call_args:
            args_indent = "  " * self._call_depth
            for k, v in event.call_args.items():
                lines.append(f"{args_indent}{k} = {v}")

        return "\n".join(lines)

    def _format_line(self, event: TraceEvent) -> str:
        indent = "  " * self._call_depth
        colors = get_color_support()

        source = event.source_line.strip()
        lines = [f"{indent}[{event.line_no}] {source}"]

        if event.changes:
            max_name_len = max(len(c.name) for c in event.changes)
            for change in event.changes:
                change_line = self._format_change_aligned(change, indent, max_name_len, colors)
                lines.append(change_line)

        if event.return_inline and event.return_value is not None:
            ret_colored = colors.colorize("RETURN", Colors.CYAN)
            val_colored = colors.colorize(str(event.return_value), Colors.CYAN)
            lines.append(f"{indent}     {ret_colored}   {val_colored}")

        return "\n".join(lines)

    def _format_change_aligned(self, change: StateChange, indent: str, name_width: int, colors) -> str:
        name = change.name
        old_val = str(change.old_value) if change.old_value is not None else None
        new_val = str(change.new_value)

        if old_val is None:
            new_colored = colors.colorize(new_val, Colors.GREEN)
            return f"{indent}    {name:<{name_width}}   {new_colored}"
        else:
            new_colored = colors.colorize(new_val, Colors.YELLOW)
            return f"{indent}    {name:<{name_width}}   {old_val} → {new_colored}"

    def _format_return(self, event: TraceEvent) -> str:
        self._call_depth = max(0, self._call_depth - 1)
        indent = "  " * self._call_depth
        colors = get_color_support()
        name = colors.colorize(event.call_name, Colors.CYAN)
        return f"{indent}RETURN  {name} → {event.return_value}"

    def _format_exception(self, event: TraceEvent) -> str:
        indent = "  " * self._call_depth
        colors = get_color_support()
        sep = colors.colorize(_SEPARATOR, Colors.RED)
        error_header = colors.colorize("EXECUTION ERROR", Colors.RED)
        error_type = colors.colorize(f"{event.exception_type}: {event.exception}", Colors.RED)
        return (
            f"{indent}{sep}\n"
            f"{indent}{error_header}\n"
            f"{indent}\n"
            f"{indent}{error_type}\n"
            f"{indent}Line: {event.line_no}\n"
            f"{indent}\n"
            f"{indent}Execution failed.\n"
            f"{indent}{sep}"
        )

    def format_stdout(self, text: str) -> str:
        colors = get_color_support()
        output_label = colors.colorize("OUTPUT", Colors.GREEN)
        output_value = colors.colorize(text, Colors.GREEN)
        return f"    {output_label}    {output_value}"

    def format_success(self) -> str:
        colors = get_color_support()
        sep = colors.colorize(_SEPARATOR, Colors.GREEN)
        msg = colors.colorize("Execution completed successfully.", Colors.GREEN)
        return f"{sep}\n{msg}\n{sep}"
