import re
from typing import Annotated

from fastmcp.tools import tool


@tool(
    name="find_and_replace",
    description="Find all occurrences of a substring and replace them in the given text.",
)
def find_and_replace(
    text: Annotated[str, "Source text"],
    find: Annotated[str, "Substring to search for"],
    replace: Annotated[str, "Replacement string"],
    case_sensitive: Annotated[bool, "Whether the search is case-sensitive"] = True,
) -> dict:
    """Replace substrings and report how many substitutions were made."""
    if not case_sensitive:
        result = re.sub(re.escape(find), replace, text, flags=re.IGNORECASE)
        count = len(re.findall(re.escape(find), text, flags=re.IGNORECASE))
    else:
        count = text.count(find)
        result = text.replace(find, replace)
    return {"result": result, "replacements_made": count}
