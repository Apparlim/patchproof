from math import sqrt


def wilson(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a proportion. Behaves at 0 and 100%, where the textbook formula doesn't."""
    if total == 0:
        return 0.0, 1.0
    p = successes / total
    centre = p + z * z / (2 * total)
    spread = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    scale = 1 + z * z / total
    return max(0.0, (centre - spread) / scale), min(1.0, (centre + spread) / scale)


def share(successes: int, total: int) -> str:
    if total == 0:
        return "no runs"
    low, high = wilson(successes, total)
    return f"{successes}/{total} ({low:.0%} to {high:.0%})"
