"""Number formatting utilities."""

from typing import Optional


def format_number(value: float, precision: int = 2) -> str:
    """Format a number to a string with given decimal precision."""
    return f"{value:.{precision}f}"


def format_currency(value: float, symbol: str = "$") -> str:
    """Format a number as currency."""
    formatted = format_number(abs(value), 2)
    if value < 0:
        return f"-{symbol}{formatted}"
    return f"{symbol}{formatted}"


def format_percentage(value: float, total: float) -> str:
    """Express value as percentage of total."""
    if total == 0:
        return "0.00%"
    pct = (value / total) * 100.0
    return f"{pct:.2f}%"


def parse_number(text: str) -> Optional[float]:
    """Parse a numeric string, returning None on failure."""
    try:
        return float(text.strip().replace(",", ""))
    except ValueError:
        return None
