# Pyseu — Python Execution State Explorer

Pyseu is a lightweight, local Python developer utility that helps you understand what Python actually executed and how program state changed during execution.

Pyseu works alongside Python's existing interpreter. It observes runtime execution and presents the execution flow and state changes in a clean terminal format.

## Install

Install Pyseu directly from PyPI:

```bash
pip install pyseu
```

Or install the project from source:

```bash
git clone <repository-url>
cd pyseu
pip install -e .
```

## Usage

Run any Python program with:

```bash
pyseu program.py
```

Show the version:

```bash
pyseu --version
```

Show help:

```bash
pyseu -h
```

Disable colored output:

```bash
pyseu --no-color program.py
```

## Example

Given `example.py`:

```python
x = 10
y = 20
z = x + y
print(z)
```

Run:

```bash
pyseu example.py
```

Output:

```
Pyseu — Python Execution State Explorer
────────────────────────────────────────
[1] x = 10
    x   10
[2] y = 20
    y   20
[3] z = x + y
    z   30
    OUTPUT    30
[4] print(z)
────────────────────────────────────────
Execution completed successfully.
────────────────────────────────────────
```

### Class Example

Given `stock.py`:

```python
class Solution:
    def maxProfit(self, prices):
        min_price = prices[0]
        max_profit = 0
        for price in prices:
            if price < min_price:
                min_price = price
            profit = price - min_price
            if profit > max_profit:
                max_profit = profit
        return max_profit

prices = [7, 1, 5, 3, 6, 4]
solution = Solution()
result = solution.maxProfit(prices)
print(result)
```

Output:

```
Pyseu — Python Execution State Explorer
────────────────────────────────────────
DEFINE  Solution
[18] prices = [7, 1, 5, 3, 6, 4]
    prices   [7, 1, 5, 3, 6, 4]
[20] solution = Solution()
    solution   <Solution>
CALL  maxProfit
      prices = [7, 1, 5, 3, 6, 4]
  [3] min_price = prices[0]
      min_price   7
  [4] max_profit = 0
      max_profit   0
  [6] for price in prices:
      price   7
  [7] if price < min_price:
  [10] profit = price - min_price
      profit   0
  [12] if profit > max_profit:
  ...
  [15] return max_profit
       RETURN   5
RETURN  maxProfit → 5
[21] result = solution.maxProfit(prices)
    result   5
    OUTPUT    5
[23] print(result)
────────────────────────────────────────
Execution completed successfully.
────────────────────────────────────────
```

## What Pyseu Does

Pyseu observes the execution of your Python program and shows:

* Which source lines were executed
* Which variables were created or changed
* Previous and current variable values
* Program output
* Function and recursive execution
* Loop and conditional execution
* Runtime exceptions and execution failures
* Changes to mutable objects such as lists and dictionaries

## Design

Pyseu is an execution observer, not a replacement Python interpreter.

The Python interpreter executes the program while Pyseu observes runtime execution:

```
Python Program
      ↓
Python Interpreter
      ↓
Runtime Trace
      ↓
Pyseu
      ↓
Execution + State Changes
      ↓
Formatter
      ↓
Terminal Output
```

Pyseu uses Python's runtime tracing capabilities and standard library rather than implementing its own Python interpreter.

## Features

* Runtime line-by-line execution tracing
* Runtime variable state tracking
* Variable change detection
* Program stdout capture
* Function and recursion tracing
* Loop and conditional tracing
* Mutable object state tracking
* Clear exception reporting
* Semantic terminal colors (auto-detected, disable with `--no-color`)
* Clean aligned output formatting
* Fully local execution
* No web service required
* No third-party runtime dependencies

## Color Scheme

Pyseu uses semantic colors to make execution traces easier to read:

| Color | Meaning |
|-------|---------|
| Green | New variables, successful output, completion |
| Yellow | Changed variable values |
| Cyan | Function calls and returns |
| Red | Exceptions and errors |
| Default | Source lines and informational text |

Colors are automatically disabled when output is redirected to a file.

## Requirements

* Python 3.10+
* No third-party runtime dependencies

## Development

Clone the repository and install it in editable mode:

```bash
pip install -e .
```

Run the test suite:

```bash
python3 -m pytest
```

Build the package:

```bash
python3 -m build
```

Check the package:

```bash
python3 -m twine check dist/*
```

## Project Status

Current release: v0.1.4

Pyseu v0.1.4 is a terminal UX and formatting release that transforms the execution trace into a cleaner, more readable experience with aligned output, better visual structure, and improved semantic colors.

The project intentionally keeps its scope small. Future development will be driven by real usage and practical developer needs.

## License

MIT License

Copyright (c) 2026 Pyseu Contributors
