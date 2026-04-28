import csv
import io
import statistics
from typing import Annotated

from fastmcp.tools import tool
from fastmcp.exceptions import ToolError


@tool(
    name="summarise_csv",
    description=(
        "Parse a CSV string and return a statistical summary "
        "(count, min, max, mean, median, stdev) for every numeric column."
    ),
    annotations={"readOnlyHint": True},
)
def summarise_csv(
    csv_text: Annotated[str, "Raw CSV content (including header row)"],
    delimiter: Annotated[str, "Column delimiter, default ','"] = ",",
) -> dict:
    """Compute descriptive statistics for each numeric column in a CSV."""
    try:
        reader = csv.DictReader(io.StringIO(csv_text.strip()), delimiter=delimiter)
        rows = list(reader)
        if not rows:
            raise ToolError("CSV contained no data rows.")

        numeric: dict[str, list[float]] = {}
        for row in rows:
            for col, val in row.items():
                try:
                    numeric.setdefault(col, []).append(float(val))
                except (ValueError, TypeError):
                    pass

        summary: dict[str, dict] = {
            "__meta__": {"total_rows": len(rows), "total_columns": len(rows[0])}
        }
        for col, values in numeric.items():
            summary[col] = {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "mean": round(statistics.mean(values), 6),
                "median": statistics.median(values),
                "stdev": round(statistics.stdev(values), 6) if len(values) > 1 else 0.0,
            }
        return summary
    except ToolError:
        raise
    except Exception as exc:
        raise ToolError(f"Failed to summarise CSV: {exc}") from exc
