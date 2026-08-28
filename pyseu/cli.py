import sys
from importlib.metadata import version, PackageNotFoundError

from pyseu.runner import Runner


def _get_version() -> str:
    try:
        return version("pyseu")
    except PackageNotFoundError:
        from pyseu import __version__
        return __version__


def main():
    if len(sys.argv) >= 2:
        arg = sys.argv[1]
        if arg == "--version":
            print(f"pyseu {_get_version()}")
            return
        if arg in ("-h", "--help"):
            print("Usage: pyseu <program.py>")
            print("  pyseu executes a Python file and traces its execution state.")
            print()
            print("Options:")
            print("  -h, --help     Show this help message and exit.")
            print("  --version      Show the version and exit.")
            return

    if len(sys.argv) < 2:
        print("Usage: pyseu <program.py>")
        print("  pyseu executes a Python file and traces its execution state.")
        sys.exit(1)

    filepath = sys.argv[1]
    runner = Runner()
    exit_code = runner.run(filepath)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
