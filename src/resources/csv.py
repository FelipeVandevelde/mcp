from fastmcp import resources

@resources.resource(
    "examples://csv",
    name="CSV Example",
    description="A sample CSV string you can paste directly into any CSV tool.",
    mime_type="text/plain",
)
def csv_example() -> str:
    return (
        "name,age,department,salary\n"
        "Alice,30,Engineering,95000\n"
        "Bob,25,Marketing,65000\n"
        "Carol,35,Engineering,110000\n"
        "Dave,28,HR,58000\n"
        "Eve,42,Engineering,130000\n"
    )
