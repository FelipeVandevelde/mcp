import re
from typing import Annotated

from fastmcp.tools import tool
from fastmcp.exceptions import ToolError


@tool(
    name="word_frequency",
    description="Count word frequencies in plain text and return the top N words.",
    annotations={"readOnlyHint": True},
)
def word_frequency(
    text: Annotated[str, "Plain text to analyse"],
    top_n: Annotated[int, "Number of top words to return (1–200)"] = 20,
    ignore_case: Annotated[bool, "Treat words case-insensitively"] = True,
    min_length: Annotated[int, "Minimum word length to include"] = 1,
) -> list[dict]:
    """Return the top-N most frequent words in the supplied text."""
    if not 1 <= top_n <= 200:
        raise ToolError("top_n must be between 1 and 200.")

    words = re.findall(r"\b[a-zA-Z']+\b", text)
    if ignore_case:
        words = [w.lower() for w in words]
    words = [w for w in words if len(w) >= min_length]

    freq: dict[str, int] = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1

    sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
    return [{"word": w, "count": c} for w, c in sorted_words[:top_n]]
