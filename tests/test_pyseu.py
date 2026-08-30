import subprocess
import sys
import tempfile
import os
from pathlib import Path


def run_pyseu(source: str, no_color: bool = False) -> tuple[int, str, str]:
    """Run pyseu on a source file and return (exit_code, stdout, stderr)."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(source)
        f.flush()
        fname = f.name

    try:
        cmd = [sys.executable, "-m", "pyseu"]
        if no_color:
            cmd.append("--no-color")
        cmd.append(fname)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.returncode, result.stdout, result.stderr
    finally:
        os.unlink(fname)


class TestBasic:
    def test_simple_assignment(self):
        code, out, err = run_pyseu("x = 10\n")
        assert code == 0
        assert "[1] x = 10" in out
        assert "x   10" in out
        assert "Execution completed successfully" in out

    def test_arithmetic(self):
        code, out, err = run_pyseu("x = 10\ny = 20\nz = x + y\n")
        assert code == 0
        assert "x   10" in out
        assert "y   20" in out
        assert "z   30" in out

    def test_stdout_capture(self):
        code, out, err = run_pyseu("print(42)\n")
        assert code == 0
        assert "OUTPUT" in out
        assert "42" in out

    def test_no_state_changes(self):
        code, out, err = run_pyseu("x = 1\n")
        assert code == 0
        assert "Execution completed successfully" in out


class TestConditionals:
    def test_if_true(self):
        code, out, err = run_pyseu("x = 15\nif x > 10:\n    result = 'big'\n")
        assert code == 0
        assert "result" in out
        assert "'big'" in out

    def test_if_false(self):
        code, out, err = run_pyseu("x = 5\nif x > 10:\n    result = 'big'\nelse:\n    result = 'small'\n")
        assert code == 0
        assert "result" in out
        assert "'small'" in out


class TestLoops:
    def test_for_loop(self):
        code, out, err = run_pyseu("total = 0\nfor i in range(3):\n    total += i\n")
        assert code == 0
        assert "total   0 → 1" in out
        assert "total   1 → 3" in out

    def test_while_loop(self):
        code, out, err = run_pyseu("count = 0\nwhile count < 3:\n    count += 1\n")
        assert code == 0
        assert "count   0 → 1" in out
        assert "count   2 → 3" in out

    def test_nested_loops(self):
        code, out, err = run_pyseu(
            "total = 0\nfor i in range(2):\n    for j in range(2):\n        total += 1\n"
        )
        assert code == 0
        assert "total   0 → 1" in out


class TestFunctions:
    def test_simple_function(self):
        code, out, err = run_pyseu("def add(a, b):\n    return a + b\nresult = add(1, 2)\n")
        assert code == 0
        assert "CALL  add" in out
        assert "RETURN  add → 3" in out
        assert "result   3" in out

    def test_recursion(self):
        code, out, err = run_pyseu(
            "def fact(n):\n    if n <= 1:\n        return 1\n    return n * fact(n-1)\nresult = fact(3)\n"
        )
        assert code == 0
        assert "CALL  fact" in out
        assert "RETURN  fact → 6" in out

    def test_nested_functions(self):
        code, out, err = run_pyseu(
            "def outer():\n    def inner():\n        return 42\n    return inner()\nresult = outer()\n"
        )
        assert code == 0
        assert "result   42" in out


class TestMutableState:
    def test_list_append(self):
        code, out, err = run_pyseu("items = [1, 2]\nitems.append(3)\n")
        assert code == 0
        assert "items   [1, 2] → [1, 2, 3]" in out

    def test_list_index_assign(self):
        code, out, err = run_pyseu("items = [1, 2, 3]\nitems[0] = 10\n")
        assert code == 0
        assert "items   [1, 2, 3] → [10, 2, 3]" in out

    def test_dict_mutation(self):
        code, out, err = run_pyseu("d = {}\nd['key'] = 'value'\n")
        assert code == 0
        assert "'key'" in out


class TestExceptions:
    def test_unhandled_exception(self):
        code, out, err = run_pyseu("x = 10 / 0\n")
        assert code != 0
        assert "EXECUTION ERROR" in out
        assert "ZeroDivisionError" in out
        assert "Execution failed" in out

    def test_try_except(self):
        code, out, err = run_pyseu(
            "try:\n    x = 10 / 0\nexcept ZeroDivisionError:\n    x = 'caught'\n"
        )
        assert code == 0
        assert "x" in out
        assert "'caught'" in out

    def test_exception_in_function(self):
        code, out, err = run_pyseu(
            "def bad():\n    return 1 / 0\ntry:\n    bad()\nexcept ZeroDivisionError:\n    pass\n"
        )
        assert code == 0
        assert "ZeroDivisionError" in out


class TestGlobalVariables:
    def test_global_modification(self):
        code, out, err = run_pyseu(
            "g = 1\ndef modify():\n    global g\n    g = 2\nmodify()\n"
        )
        assert code == 0
        assert "g   1 → 2" in out


class TestStdout:
    def test_multiple_prints(self):
        code, out, err = run_pyseu("print('a')\nprint('b')\n")
        assert code == 0
        assert "a" in out
        assert "b" in out

    def test_print_in_function(self):
        code, out, err = run_pyseu("def greet():\n    print('hello')\ngreet()\n")
        assert code == 0
        assert "hello" in out


class TestUnicode:
    def test_unicode_source(self):
        code, out, err = run_pyseu("# café\nx = 'café'\n")
        assert code == 0
        assert "x" in out
        assert "'café'" in out


class TestStandardLibrary:
    def test_import(self):
        code, out, err = run_pyseu("import math\nx = math.sqrt(4)\n")
        assert code == 0
        assert "x   2.0" in out


class TestEdgeCases:
    def test_empty_file(self):
        code, out, err = run_pyseu("")
        assert code == 0
        assert "Execution completed successfully" in out

    def test_only_comments(self):
        code, out, err = run_pyseu("# just a comment\n")
        assert code == 0
        assert "Execution completed successfully" in out

    def test_file_not_found(self):
        result = subprocess.run(
            [sys.executable, "-m", "pyseu", "/nonexistent/file.py"],
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0
        assert "file not found" in result.stdout


class TestCLI:
    def test_version(self):
        result = subprocess.run(
            [sys.executable, "-m", "pyseu", "--version"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "pyseu 0.1.4" in result.stdout

    def test_help(self):
        result = subprocess.run(
            [sys.executable, "-m", "pyseu", "-h"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "Usage: pyseu" in result.stdout
        assert "--no-color" in result.stdout

    def test_help_long(self):
        result = subprocess.run(
            [sys.executable, "-m", "pyseu", "--help"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "Usage: pyseu" in result.stdout

    def test_no_color_flag(self):
        result = subprocess.run(
            [sys.executable, "-m", "pyseu", "--no-color", "--version"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "pyseu 0.1.4" in result.stdout


class TestCleanRepresentations:
    def test_function_no_memory_address(self):
        code, out, err = run_pyseu(
            "def foo():\n    pass\nx = foo\n"
        )
        assert code == 0
        assert " at 0x" not in out
        assert "<function foo>" in out

    def test_class_instance_no_memory_address(self):
        code, out, err = run_pyseu(
            "class MyClass:\n    pass\nobj = MyClass()\n"
        )
        assert code == 0
        assert " at 0x" not in out
        assert "<MyClass>" in out

    def test_class_definition_define(self):
        code, out, err = run_pyseu(
            "class Solution:\n    pass\n"
        )
        assert code == 0
        assert "DEFINE  Solution" in out

    def test_class_with_method(self):
        code, out, err = run_pyseu(
            "class Solution:\n    def maxProfit(self):\n        return 1\nobj = Solution()\nresult = obj.maxProfit()\n"
        )
        assert code == 0
        assert "DEFINE  Solution" in out
        assert "result   1" in out
        assert "CALL  maxProfit" in out
        assert "RETURN  maxProfit → 1" in out

    def test_nested_class(self):
        code, out, err = run_pyseu(
            "class Outer:\n    class Inner:\n        pass\n"
        )
        assert code == 0
        assert "DEFINE  Outer" in out
        assert "DEFINE  Inner" in out


class TestDictionaries:
    def test_dict_creation(self):
        code, out, err = run_pyseu("d = {'a': 1, 'b': 2}\n")
        assert code == 0
        assert "d" in out
        assert "{'a': 1, 'b': 2}" in out

    def test_dict_modification(self):
        code, out, err = run_pyseu("d = {}\nd['key'] = 'value'\n")
        assert code == 0
        assert "'key'" in out

    def test_dict_update(self):
        code, out, err = run_pyseu("d = {'a': 1}\nd['a'] = 2\n")
        assert code == 0


class TestReturnValues:
    def test_function_return_none(self):
        code, out, err = run_pyseu("def foo():\n    pass\nresult = foo()\n")
        assert code == 0
        assert "RETURN  foo → None" in out

    def test_function_return_string(self):
        code, out, err = run_pyseu("def greet():\n    return 'hello'\nresult = greet()\n")
        assert code == 0
        assert "RETURN  greet → 'hello'" in out
        assert "result   'hello'" in out


class TestColorOutput:
    """Tests for terminal color support."""

    def test_no_color_flag(self):
        code, out, err = run_pyseu("x = 10\n", no_color=True)
        assert code == 0
        assert "\033[" not in out
        assert "[1] x = 10" in out
        assert "x   10" in out

    def test_no_color_new_variable(self):
        code, out, err = run_pyseu("x = 10\n", no_color=True)
        assert code == 0
        assert "\033[" not in out
        assert "x   10" in out

    def test_no_color_changed_variable(self):
        code, out, err = run_pyseu("x = 1\nx = 2\n", no_color=True)
        assert code == 0
        assert "\033[" not in out
        assert "x   1 → 2" in out

    def test_no_color_function_call(self):
        code, out, err = run_pyseu("def foo():\n    pass\nfoo()\n", no_color=True)
        assert code == 0
        assert "\033[" not in out
        assert "CALL  foo" in out

    def test_no_color_exception(self):
        code, out, err = run_pyseu("x = 10 / 0\n", no_color=True)
        assert code != 0
        assert "\033[" not in out
        assert "EXECUTION ERROR" in out
        assert "ZeroDivisionError" in out

    def test_redirected_output_no_ansi(self):
        code, out, err = run_pyseu("x = 10\ny = 20\n")
        assert code == 0
        assert "\033[" not in out

    def test_no_color_with_classes(self):
        code, out, err = run_pyseu(
            "class Foo:\n    pass\nobj = Foo()\n", no_color=True
        )
        assert code == 0
        assert "\033[" not in out
        assert "DEFINE  Foo" in out

    def test_no_color_with_loops(self):
        code, out, err = run_pyseu(
            "total = 0\nfor i in range(3):\n    total += i\n", no_color=True
        )
        assert code == 0
        assert "\033[" not in out
        assert "total   0 → 1" in out


class TestColorModule:
    """Tests for the color module directly."""

    def test_colorize_when_enabled(self):
        from pyseu.color import ColorSupport, Colors

        cs = ColorSupport(force_color=True)
        result = cs.colorize("test", Colors.GREEN)
        assert "\033[32m" in result
        assert "test" in result
        assert "\033[0m" in result

    def test_colorize_when_disabled(self):
        from pyseu.color import ColorSupport, Colors

        cs = ColorSupport(force_color=False)
        result = cs.colorize("test", Colors.GREEN)
        assert result == "test"

    def test_colorize_disabled_no_ansi(self):
        from pyseu.color import ColorSupport, Colors

        cs = ColorSupport(force_color=False)
        result = cs.colorize("hello", Colors.RED)
        assert "\033[" not in result

    def test_enabled_property(self):
        from pyseu.color import ColorSupport

        cs_on = ColorSupport(force_color=True)
        assert cs_on.enabled is True

        cs_off = ColorSupport(force_color=False)
        assert cs_off.enabled is False


class TestHeader:
    """Tests for the new header format."""

    def test_header_present(self):
        code, out, err = run_pyseu("x = 1\n")
        assert code == 0
        assert "Pyseu — Python Execution State Explorer" in out
        assert "────────────────────────────────────────" in out

    def test_success_message(self):
        code, out, err = run_pyseu("x = 1\n")
        assert code == 0
        assert "Execution completed successfully." in out


class TestLongValues:
    """Tests for long value truncation."""

    def test_long_list(self):
        code, out, err = run_pyseu("x = list(range(100))\n")
        assert code == 0
        assert "..." in out
        assert "more" in out

    def test_short_list_no_truncation(self):
        code, out, err = run_pyseu("x = [1, 2, 3]\n")
        assert code == 0
        assert "[1, 2, 3]" in out
        assert "..." not in out


class TestNestedExecution:
    """Tests for nested function call formatting."""

    def test_nested_calls_indentation(self):
        code, out, err = run_pyseu(
            "def outer():\n    def inner():\n        return 42\n    return inner()\nresult = outer()\n"
        )
        assert code == 0
        assert "CALL  outer" in out
        assert "CALL  inner" in out
        assert "RETURN  inner → 42" in out
        assert "RETURN  outer → 42" in out

    def test_recursion_indentation(self):
        code, out, err = run_pyseu(
            "def fact(n):\n    if n <= 1:\n        return 1\n    return n * fact(n-1)\nresult = fact(3)\n"
        )
        assert code == 0
        assert "RETURN  fact → 6" in out
