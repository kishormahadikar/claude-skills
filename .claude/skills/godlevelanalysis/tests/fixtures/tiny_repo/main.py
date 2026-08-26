"""Entry point for the calculator CLI."""

import sys
from calculator import Calculator
from formatter import format_number, format_currency


def run_demo():
    calc = Calculator()

    print("Calculator Demo")
    print("=" * 30)

    a, b = 42.5, 7.3
    print(f"  {a} + {b} = {format_number(calc.add(a, b))}")
    print(f"  {a} - {b} = {format_number(calc.subtract(a, b))}")
    print(f"  {a} * {b} = {format_number(calc.multiply(a, b))}")
    print(f"  {a} / {b} = {format_number(calc.divide(a, b))}")

    print()
    print("Currency example:")
    total = calc.add(100.0, 23.5)
    print(f"  Total: {format_currency(total)}")

    print()
    print(f"Last result: {format_number(calc.last_result())}")
    calc.clear_history()
    print(f"After clear, last result: {calc.last_result()}")


def main():
    run_demo()
    return 0


if __name__ == "__main__":
    sys.exit(main())
