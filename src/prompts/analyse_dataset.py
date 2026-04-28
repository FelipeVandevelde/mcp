from typing import Annotated

from fastmcp import prompts

@prompts.prompt(name="analyse_dataset")
def analyse_dataset(
    description: Annotated[str, "A short description of the dataset"],
) -> str:
    """Generate a prompt that asks the LLM to perform a full analysis of a dataset."""
    return (
        f"I have a dataset described as: {description}\n\n"
        "Please:\n"
        "1. Use `parse_csv` or `flatten_json` to load the data.\n"
        "2. Run `summarise_csv` or `compute_stats` to understand distributions.\n"
        "3. Identify any outliers or anomalies.\n"
        "4. Suggest 3 actionable insights based on the summary statistics.\n"
        "5. Offer to export the results in the format the user prefers."
    )
