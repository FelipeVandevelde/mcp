import statistics
from typing import Annotated

from fastmcp.tools import tool
from fastmcp.exceptions import ToolError


@tool(
    name="compute_stats",
    description=(
        "Compute descriptive statistics (min, max, mean, median, stdev, sum) "
        "for a list of numbers."
    ),
    annotations={"readOnlyHint": True, "idempotentHint": True},
)
def compute_stats(
    numbers: Annotated[list[float], "List of numeric values to analyse"],
) -> dict:
    """Descriptive statistics for a numeric list."""
    if not numbers:
        raise ToolError("The numbers list must not be empty.")
    return {
        "count": len(numbers),
        "sum": sum(numbers),
        "min": min(numbers),
        "max": max(numbers),
        "mean": round(statistics.mean(numbers), 6),
        "median": statistics.median(numbers),
        "stdev": round(statistics.stdev(numbers), 6) if len(numbers) > 1 else 0.0,
        "variance": round(statistics.variance(numbers), 6) if len(numbers) > 1 else 0.0,
    }
