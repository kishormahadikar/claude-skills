"""Simple calculator module."""


class Calculator:
    """Basic arithmetic calculator."""

    def __init__(self):
        self.history = []

    def add(self, a: float, b: float) -> float:
        result = a + b
        self.history.append(("add", a, b, result))
        return result

    def subtract(self, a: float, b: float) -> float:
        result = a - b
        self.history.append(("subtract", a, b, result))
        return result

    def multiply(self, a: float, b: float) -> float:
        result = a * b
        self.history.append(("multiply", a, b, result))
        return result

    def divide(self, a: float, b: float) -> float:
        if b == 0:
            raise ValueError("Cannot divide by zero")
        result = a / b
        self.history.append(("divide", a, b, result))
        return result

    def clear_history(self) -> None:
        self.history = []

    def last_result(self) -> float | None:
        if not self.history:
            return None
        return self.history[-1][3]
