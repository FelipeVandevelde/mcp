import csv
import io
import json
from typing import Annotated

from fastmcp.tools import tool
from fastmcp.exceptions import ToolError


@tool(
    name="json_to_csv",
    description="Convert a JSON array of objects to CSV text.",
    annotations={"readOnlyHint": True},
)
def json_to_csv(
    json_text: Annotated[str, "A JSON array of objects"],
    delimiter: Annotated[str, "CSV delimiter, default ','"] = ",",
) -> str:
    """Convert a JSON array of flat objects to CSV format."""
    try:
        data = json.loads(json_text)
        if not isinstance(data, list):
            raise ToolError("Input must be a JSON array of objects.")
        if not data:
            raise ToolError("JSON array is empty.")
        if not isinstance(data[0], dict):
            raise ToolError("Array elements must be JSON objects (dicts).")

        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=list(data[0].keys()),
            delimiter=delimiter,
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(data)
        return output.getvalue()
    except ToolError:
        raise
    except Exception as exc:
        raise ToolError(f"Failed to convert JSON to CSV: {exc}") from exc
