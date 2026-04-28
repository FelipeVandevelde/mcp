import csv
import io
from typing import Annotated

from fastmcp.tools import tool
from fastmcp.exceptions import ToolError


@tool(
    name="filter_csv_rows",
    description="Return only the CSV rows where a given column equals a given value.",
    annotations={"readOnlyHint": True},
)
def filter_csv_rows(
    csv_text: Annotated[str, "Raw CSV content"],
    column: Annotated[str, "Column name to filter on"],
    value: Annotated[str, "Value the column must equal (string comparison)"],
    delimiter: Annotated[str, "Column delimiter, default ','"] = ",",
) -> list[dict]:
    """Filter CSV rows by column value."""
    try:
        reader = csv.DictReader(io.StringIO(csv_text.strip()), delimiter=delimiter)
        return [dict(row) for row in reader if row.get(column) == value]
    except Exception as exc:
        raise ToolError(f"Failed to filter CSV: {exc}") from exc
