import csv
import io
import json
from typing import Annotated

from fastmcp.tools import tool
from fastmcp.exceptions import ToolError


@tool(
    name="csv_to_json",
    description="Convert a CSV string to a JSON array string.",
    annotations={"readOnlyHint": True},
)
def csv_to_json(
    csv_text: Annotated[str, "Raw CSV content"],
    delimiter: Annotated[str, "Column delimiter, default ','"] = ",",
    indent: Annotated[int, "JSON indentation spaces (0 = compact)"] = 2,
) -> str:
    """Convert CSV to a pretty-printed JSON array."""
    try:
        reader = csv.DictReader(io.StringIO(csv_text.strip()), delimiter=delimiter)
        rows = [dict(row) for row in reader]
        return json.dumps(rows, indent=indent or None, ensure_ascii=False)
    except Exception as exc:
        raise ToolError(f"Failed to convert CSV to JSON: {exc}") from exc
