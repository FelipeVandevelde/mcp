import json

from fastmcp import resources

@resources.resource(
    "examples://json",
    name="JSON Example",
    description="A sample nested JSON document you can paste into any JSON tool.",
    mime_type="application/json",
)
def json_example() -> str:
    return json.dumps(
        [
            {
                "id": 1,
                "name": "Alice",
                "address": {"city": "Berlin", "zip": "10115"},
                "scores": [88, 92, 79],
            },
            {
                "id": 2,
                "name": "Bob",
                "address": {"city": "Paris", "zip": "75001"},
                "scores": [70, 85, 91],
            },
        ],
        indent=2,
    )
