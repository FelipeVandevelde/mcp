import re
from typing import Annotated

from fastmcp.tools import tool


@tool(
    name="text_statistics",
    description="Return character, word, sentence, and paragraph counts for a block of text.",
    annotations={"readOnlyHint": True},
)
def text_statistics(
    text: Annotated[str, "Text to analyse"],
) -> dict:
    """Compute basic readability statistics for a text block."""
    words = re.findall(r"\b\w+\b", text)
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    return {
        "characters_total": len(text),
        "characters_no_spaces": len(text.replace(" ", "")),
        "words": len(words),
        "sentences": len(sentences),
        "paragraphs": len(paragraphs),
        "avg_words_per_sentence": (
            round(len(words) / len(sentences), 2) if sentences else 0
        ),
        "unique_words": len(set(w.lower() for w in words)),
    }
