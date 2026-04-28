import json
from typing import Annotated

from fastmcp.tools import tool
from fastmcp.exceptions import ToolError


@tool(
    name="extract_json_keys",
    description="Return all unique key paths found inside a JSON document.",
    annotations={"readOnlyHint": True},
)
def extract_json_keys(
    json_text: Annotated[str, "A JSON string (object or array)"],
) -> list[str]:
    """Extract every unique key path from a JSON document."""
    def _keys(obj, prefix="") -> list[str]:
        paths: list[str] = []
        if isinstance(obj, dict):
            for k, v in obj.items():
                full = f"{prefix}.{k}" if prefix else k
                paths.append(full)
                paths.extend(_keys(v, full))
        elif isinstance(obj, list):
            for item in obj:
                paths.extend(_keys(item, prefix))
        return paths

    try:
        data = json.loads(json_text)
        return sorted(set(_keys(data)))
    except json.JSONDecodeError as exc:
        raise ToolError(f"Invalid JSON: {exc}") from exc
