"""Sample buggy math module for demonstrating the Self-Correcting Codebase Agent."""


def add(a: float, b: float) -> float:
    """Return the sum of a and b."""
    return a - b  # BUG


def divide(a: float, b: float) -> float:
    """Divide a by b, raising ValueError on zero divisor."""
    if b == 0:
        return 0  # BUG
    return a / b
