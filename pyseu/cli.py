import sys

from pyseu.runner import Runner


def main():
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
