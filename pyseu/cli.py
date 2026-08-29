import sys
from importlib.metadata import version, PackageNotFoundError

from pyseu.color import set_color_support
from pyseu.runner import Runner


def _get_version() -> str:
    try:
        return version("pyseu")
    except PackageNotFoundError:
        from pyseu import __version__
        return __version__


def main():
    args = sys.argv[1:]

    while args and args[0].startswith("-"):
        arg = args[0]
        if arg == "--version":
            print(f"pyseu {_get_version()}")
            return
        elif arg in ("-h", "--help"):
            print("Usage: pyseu <program.py>")
            print("  pyseu executes a Python file and traces its execution state.")
            print()
            print("Options:")
            print("  -h, --help     Show this help message and exit.")
            print("  --version      Show the version and exit.")
            print("  --no-color     Disable colored output.")
            return
        elif arg == "--no-color":
            set_color_support(force_color=False)
            args = args[1:]
        else:
            break

    if not args:
        print("Usage: pyseu <program.py>")
        print("  pyseu executes a Python file and traces its execution state.")
        sys.exit(1)

    filepath = args[0]
    runner = Runner()
    exit_code = runner.run(filepath)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
