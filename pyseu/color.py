import sys
from typing import Optional


class Colors:
    """ANSI color codes for terminal output."""

    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    CYAN = "\033[36m"
    RED = "\033[31m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


class ColorSupport:
    """Detect and manage terminal color support."""

    def __init__(self, force_color: Optional[bool] = None):
        if force_color is not None:
            self._enabled = force_color
        else:
            self._enabled = self._detect()

    @staticmethod
    def _detect() -> bool:
        if not hasattr(sys.stdout, "isatty"):
            return False
        if not sys.stdout.isatty():
            return False
        if sys.platform == "win32":
            return "ANSICON" in __import__("os").environ or "WT_SESSION" in __import__("os").environ
        return True

    @property
    def enabled(self) -> bool:
        return self._enabled

    def colorize(self, text: str, color: str) -> str:
        if not self._enabled:
            return text
        return f"{color}{text}{Colors.RESET}"


_color_support = ColorSupport()


def get_color_support() -> ColorSupport:
    return _color_support


def set_color_support(force_color: Optional[bool] = None) -> None:
    global _color_support
    _color_support = ColorSupport(force_color=force_color)
