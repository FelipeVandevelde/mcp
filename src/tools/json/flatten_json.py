import json
from typing import Annotated

from fastmcp.tools import tool
from fastmcp.exceptions import ToolError


@tool(
    name="flatten_json",
    description=(
        "Flatten a nested JSON object into a single-level dict using "
        "dot-notation keys (e.g. address.city)."
    ),
    annotations={"readOnlyHint": True},
)
def flatten_json(
    json_text: Annotated[str, "A JSON object string to flatten"],
    separator: Annotated[str, "Key separator, default '.'"] = ".",
) -> dict:
    """Recursively flatten a nested JSON object."""
    def _flatten(obj, prefix=""):
        items: dict = {}
        if isinstance(obj, dict):
            for k, v in obj.items():
                new_key = f"{prefix}{separator}{k}" if prefix else k
                items.update(_flatten(v, new_key))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                new_key = f"{prefix}{separator}{i}" if prefix else str(i)
                items.update(_flatten(v, new_key))
        else:
            items[prefix] = obj
        return items

    try:
        data = json.loads(json_text)
        return _flatten(data)
    except json.JSONDecodeError as exc:
        raise ToolError(f"Invalid JSON: {exc}") from exc
