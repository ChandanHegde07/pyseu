import sys
import linecache
from types import FrameType
from typing import Any, Callable

from pyseu.events import TraceEvent
from pyseu.state import compute_diff, _safe_repr, _deep_copy_state


class PyseTracer:
    def __init__(
        self,
        trace_callback: Callable[[TraceEvent], None],
    ):
        self.trace_callback = trace_callback
        self.target_file: str = ""
        self.frame_states: dict[int, dict[str, Any]] = {}
        self.frame_call_names: dict[int, str] = {}
        self.call_stack: list[int] = []
        self._active = False
        self._pending: dict[int, TraceEvent] = {}
        self._frame_exception: dict[int, bool] = {}
        self._class_body_frames: set[int] = set()

    def start(self, target_file: str):
        self._active = True
        self.target_file = target_file
        self.frame_states = {}
        self.frame_call_names = {}
        self.call_stack = []
        self._pending = {}
        self._frame_exception = {}
        self._class_body_frames = set()
        sys.settrace(self._dispatch)
        linecache.checkcache(target_file)

    def stop(self):
        self._active = False
        for frame_id in list(self._pending.keys()):
            self.trace_callback(self._pending.pop(frame_id))
        sys.settrace(None)

    def _should_trace(self, frame: FrameType) -> bool:
        return frame.f_code.co_filename == self.target_file

    def _get_source_line(self, frame: FrameType) -> str:
        line = linecache.getline(frame.f_code.co_filename, frame.f_lineno)
        return line.rstrip("\n").rstrip("\r")

    def _capture_locals(self, frame: FrameType) -> dict[str, Any]:
        return {
            k: v
            for k, v in frame.f_locals.items()
            if not k.startswith("__") and k != "self"
        }

    def _dispatch(self, frame: FrameType, event: str, arg: Any):
        if not self._active:
            return None
        if not self._should_trace(frame):
            return None

        if event == "call":
            return self._on_call(frame)
        elif event == "line":
            return self._on_line(frame)
        elif event == "return":
            return self._on_return(frame, arg)
        elif event == "exception":
            return self._on_exception(frame, arg)

        return self._dispatch

    def _is_class_definition(self, source_line: str) -> bool:
        stripped = source_line.lstrip()
        return stripped.startswith("class ") and stripped.endswith(":")

    def _extract_class_name(self, source_line: str) -> str:
        stripped = source_line.lstrip()
        return stripped[6:].split("(")[0].split(":")[0].strip()

    def _on_call(self, frame: FrameType):
        frame_id = id(frame)
        source_line = self._get_source_line(frame)

        if self._is_class_definition(source_line):
            class_name = self._extract_class_name(source_line)

            event = TraceEvent(
                event_type="define",
                line_no=frame.f_lineno,
                source_line=source_line,
                call_name=class_name,
                scope="local",
            )
            self.trace_callback(event)

            self._class_body_frames.add(frame_id)
            current_locals = self._capture_locals(frame)
            self.frame_states[frame_id] = _deep_copy_state(current_locals)
            return self._dispatch

        func_name = frame.f_code.co_name

        args_info: dict[str, str] = {}
        argcount = frame.f_code.co_argcount
        varnames = frame.f_code.co_varnames
        for i in range(argcount):
            name = varnames[i]
            if name != "self" and name in frame.f_locals:
                args_info[name] = _safe_repr(frame.f_locals[name])

        self.frame_call_names[frame_id] = func_name
        self.call_stack.append(frame_id)
        self._frame_exception[frame_id] = False

        if func_name != "<module>":
            event = TraceEvent(
                event_type="call",
                line_no=frame.f_lineno,
                source_line=source_line,
                call_name=func_name,
                call_args=args_info,
                scope="local",
            )
            self.trace_callback(event)

        current_locals = self._capture_locals(frame)
        self.frame_states[frame_id] = _deep_copy_state(current_locals)

        return self._dispatch

    def _on_line(self, frame: FrameType):
        frame_id = id(frame)
        source_line = self._get_source_line(frame)

        if frame_id in self._class_body_frames:
            current_locals = self._capture_locals(frame)
            self.frame_states[frame_id] = _deep_copy_state(current_locals)
            return self._dispatch

        if self._is_class_definition(source_line):
            current_locals = self._capture_locals(frame)
            self.frame_states[frame_id] = _deep_copy_state(current_locals)
            return self._dispatch

        current_locals = self._capture_locals(frame)
        old_state = self.frame_states.get(frame_id, {})

        changes = compute_diff(old_state, current_locals, scope="local")
        self.frame_states[frame_id] = _deep_copy_state(current_locals)

        if frame_id in self._pending:
            self._pending[frame_id].changes = changes
            self.trace_callback(self._pending[frame_id])
            del self._pending[frame_id]

        self._pending[frame_id] = TraceEvent(
            event_type="line",
            line_no=frame.f_lineno,
            source_line=source_line,
            changes=[],
            scope="local",
        )

        return self._dispatch

    def _on_return(self, frame: FrameType, return_value: Any):
        frame_id = id(frame)

        if frame_id in self._class_body_frames:
            self._class_body_frames.discard(frame_id)
            self._pending.pop(frame_id, None)
            self.frame_states.pop(frame_id, None)
            self.frame_call_names.pop(frame_id, None)
            self._frame_exception.pop(frame_id, None)
            if self.call_stack and self.call_stack[-1] == frame_id:
                self.call_stack.pop()
            return self._dispatch

        func_name = self.frame_call_names.get(frame_id, frame.f_code.co_name)
        ret_str = _safe_repr(return_value)

        if frame_id in self._pending:
            current_locals = self._capture_locals(frame)
            old_state = self.frame_states.get(frame_id, {})
            changes = compute_diff(old_state, current_locals, scope="local")
            self._pending[frame_id].changes = changes

            pending = self._pending[frame_id]
            if pending.source_line.strip().startswith("return "):
                pending.return_value = ret_str
                pending.return_inline = True

            self.trace_callback(self._pending.pop(frame_id))

        if self._frame_exception.get(frame_id, False):
            self._frame_exception.pop(frame_id, None)
            self.frame_states.pop(frame_id, None)
            self.frame_call_names.pop(frame_id, None)
            if self.call_stack and self.call_stack[-1] == frame_id:
                self.call_stack.pop()
            return self._dispatch

        if func_name != "<module>":
            event = TraceEvent(
                event_type="return",
                line_no=frame.f_lineno,
                source_line=self._get_source_line(frame),
                return_value=ret_str,
                call_name=func_name,
                scope="local",
            )
            self.trace_callback(event)

        self.frame_states.pop(frame_id, None)
        self.frame_call_names.pop(frame_id, None)
        self._frame_exception.pop(frame_id, None)
        if self.call_stack and self.call_stack[-1] == frame_id:
            self.call_stack.pop()

        return self._dispatch

    def _on_exception(self, frame: FrameType, exc_info: tuple):
        frame_id = id(frame)
        self._frame_exception[frame_id] = True
        return self._dispatch
