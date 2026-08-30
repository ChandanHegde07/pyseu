import io
import sys
from pathlib import Path
from typing import Any

from pyseu.events import TraceEvent
from pyseu.formatter import Formatter
from pyseu.tracer import PyseTracer


class _StdoutCapture:
    def __init__(self, on_output):
        self.on_output = on_output
        self._buffer = ""
        self._active = True

    def write(self, text: str):
        if not self._active:
            return
        self._buffer += text
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            if line:
                self.on_output(line)

    def flush(self):
        if self._buffer and self._active:
            self.on_output(self._buffer)
            self._buffer = ""

    def isatty(self) -> bool:
        return False

    def fileno(self) -> int:
        raise io.UnsupportedOperation("fileno")

    def deactivate(self):
        self._active = False


class Runner:
    def __init__(self):
        self.formatter = Formatter()
        self.tracer = PyseTracer(self._on_trace_event)
        self._failed = False
        self._original_stdout = None
        self._capture = None

    def run(self, filepath: str) -> int:
        path = Path(filepath)
        if not path.exists():
            print(f"Error: file not found: {filepath}")
            return 1
        if not path.suffix == ".py":
            print(f"Error: not a Python file: {filepath}")
            return 1

        source = path.read_text(encoding="utf-8")

        try:
            code = compile(source, str(path), "exec")
        except SyntaxError as e:
            print(f"SyntaxError: {e}")
            print(f"Line: {e.lineno}")
            return 1

        self.formatter.reset()
        self._failed = False

        self._original_stdout = sys.__stdout__
        self._capture = _StdoutCapture(self._on_stdout)
        sys.stdout = self._capture

        self._pyse_print(self.formatter.format_header())

        self.tracer.start(str(path))

        try:
            exec(code, {"__name__": "__main__", "__file__": str(path)})
        except SystemExit:
            pass
        except BaseException:
            self._failed = True
            self._report_exception()
        finally:
            self.tracer.stop()
            sys.stdout = self._original_stdout
            if self._capture._buffer:
                self._on_stdout(self._capture._buffer)
            self._capture.deactivate()

        if self._failed:
            return 1
        self._pyse_print(self.formatter.format_success())
        return 0

    def _pyse_print(self, text: str):
        self._original_stdout.write(text + "\n")
        self._original_stdout.flush()

    def _on_trace_event(self, event: TraceEvent):
        output = self.formatter.format_event(event)
        if output:
            self._pyse_print(output)

    def _on_stdout(self, line: str):
        formatted = self.formatter.format_stdout(line)
        self._pyse_print(formatted)

    def _report_exception(self):
        exc_type, exc_value, tb = sys.exc_info()
        while tb.tb_next:
            tb = tb.tb_next
        lineno = tb.tb_lineno
        self._pyse_print("────────────────────────────────────────")
        self._pyse_print("EXECUTION ERROR")
        self._pyse_print("")
        self._pyse_print(f"{exc_type.__name__}: {exc_value}")
        self._pyse_print(f"Line: {lineno}")
        self._pyse_print("")
        self._pyse_print("Execution failed.")
        self._pyse_print("────────────────────────────────────────")
