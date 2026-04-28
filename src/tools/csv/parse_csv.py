import csv
import io
from typing import Annotated

from fastmcp.tools import tool
from fastmcp.exceptions import ToolError


@tool(
    name="parse_csv",
    description="Parse a CSV string and return the rows as a list of dicts.",
    annotations={"readOnlyHint": True},
)
def parse_csv(
    csv_text: Annotated[str, "Raw CSV content (including header row)"],
    delimiter: Annotated[str, "Column delimiter character, default ','"] = ",",
) -> list[dict]:
    """Parse CSV text into structured rows."""
    try:
        reader = csv.DictReader(io.StringIO(csv_text.strip()), delimiter=delimiter)
        rows = [dict(row) for row in reader]
        if not rows:
            raise ToolError("CSV parsed successfully but contained no data rows.")
        return rows
    except ToolError:
        raise
    except Exception as exc:
        raise ToolError(f"Failed to parse CSV: {exc}") from exc
