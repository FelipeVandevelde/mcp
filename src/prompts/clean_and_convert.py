from typing import Annotated

from fastmcp import prompts

@prompts.prompt(name="clean_and_convert")
def clean_and_convert(
    source_format: Annotated[str, "Source format: csv or json"],
    target_format: Annotated[str, "Target format: csv or json"],
) -> str:
    """Generate a prompt to clean data and convert between formats."""
    return (
        f"I need to convert data from {source_format.upper()} to "
        f"{target_format.upper()}.\n\n"
        "Steps:\n"
        f"1. Parse the input using the appropriate {source_format} tool.\n"
        "2. Check for missing or malformed values.\n"
        "3. Apply any necessary cleaning (trim whitespace, normalise casing, etc.).\n"
        f"4. Convert and return the result in {target_format.upper()} format.\n"
        "5. Report how many rows were processed and whether any rows were skipped."
    )
