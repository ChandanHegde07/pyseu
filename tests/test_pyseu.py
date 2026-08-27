import subprocess
import sys
import tempfile
import os
from pathlib import Path


def run_pyseu(source: str) -> tuple[int, str, str]:
    """Run pyseu on a source file and return (exit_code, stdout, stderr)."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(source)
        f.flush()
        fname = f.name

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pyseu", fname],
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
        assert "x: None → 10" in out
        assert "Execution completed successfully" in out

    def test_arithmetic(self):
        code, out, err = run_pyseu("x = 10\ny = 20\nz = x + y\n")
        assert code == 0
        assert "x: None → 10" in out
        assert "y: None → 20" in out
        assert "z: None → 30" in out

    def test_stdout_capture(self):
        code, out, err = run_pyseu("print(42)\n")
        assert code == 0
        assert "PROGRAM OUTPUT: 42" in out

    def test_no_state_changes(self):
        code, out, err = run_pyseu("x = 1\n")
        assert code == 0
        assert "Execution completed successfully" in out


class TestConditionals:
    def test_if_true(self):
        code, out, err = run_pyseu("x = 15\nif x > 10:\n    result = 'big'\n")
        assert code == 0
        assert "result: None → 'big'" in out

    def test_if_false(self):
        code, out, err = run_pyseu("x = 5\nif x > 10:\n    result = 'big'\nelse:\n    result = 'small'\n")
        assert code == 0
        assert "result: None → 'small'" in out


class TestLoops:
    def test_for_loop(self):
        code, out, err = run_pyseu("total = 0\nfor i in range(3):\n    total += i\n")
        assert code == 0
        assert "total: 0 → 1" in out
        assert "total: 1 → 3" in out

    def test_while_loop(self):
        code, out, err = run_pyseu("count = 0\nwhile count < 3:\n    count += 1\n")
        assert code == 0
        assert "count: 0 → 1" in out
        assert "count: 2 → 3" in out

    def test_nested_loops(self):
        code, out, err = run_pyseu(
            "total = 0\nfor i in range(2):\n    for j in range(2):\n        total += 1\n"
        )
        assert code == 0
        assert "total: 0 → 1" in out


class TestFunctions:
    def test_simple_function(self):
        code, out, err = run_pyseu("def add(a, b):\n    return a + b\nresult = add(1, 2)\n")
        assert code == 0
        assert "CALL add(a=1, b=2)" in out
        assert "RETURN add → 3" in out
        assert "result: None → 3" in out

    def test_recursion(self):
        code, out, err = run_pyseu(
            "def fact(n):\n    if n <= 1:\n        return 1\n    return n * fact(n-1)\nresult = fact(3)\n"
        )
        assert code == 0
        assert "CALL fact(n=3)" in out
        assert "RETURN fact → 6" in out

    def test_nested_functions(self):
        code, out, err = run_pyseu(
            "def outer():\n    def inner():\n        return 42\n    return inner()\nresult = outer()\n"
        )
        assert code == 0
        assert "result: None → 42" in out


class TestMutableState:
    def test_list_append(self):
        code, out, err = run_pyseu("items = [1, 2]\nitems.append(3)\n")
        assert code == 0
        assert "items: [1, 2] → [1, 2, 3]" in out

    def test_list_index_assign(self):
        code, out, err = run_pyseu("items = [1, 2, 3]\nitems[0] = 10\n")
        assert code == 0
        assert "items: [1, 2, 3] → [10, 2, 3]" in out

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
        assert "x: None → 'caught'" in out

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
        assert "g: 1 → 2" in out


class TestStdout:
    def test_multiple_prints(self):
        code, out, err = run_pyseu("print('a')\nprint('b')\n")
        assert code == 0
        assert "PROGRAM OUTPUT: a" in out
        assert "PROGRAM OUTPUT: b" in out

    def test_print_in_function(self):
        code, out, err = run_pyseu("def greet():\n    print('hello')\ngreet()\n")
        assert code == 0
        assert "PROGRAM OUTPUT: hello" in out


class TestUnicode:
    def test_unicode_source(self):
        code, out, err = run_pyseu("# café\nx = 'café'\n")
        assert code == 0
        assert "x: None → 'café'" in out


class TestStandardLibrary:
    def test_import(self):
        code, out, err = run_pyseu("import math\nx = math.sqrt(4)\n")
        assert code == 0
        assert "x: None → 2.0" in out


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
