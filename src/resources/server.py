import json

from fastmcp import resources

@resources.resource(
    "info://server",
    name="Server Info",
    description="Metadata about this MCP server and its capabilities.",
    mime_type="application/json",
    annotations={"readOnlyHint": True, "idempotentHint": True},
)
def server_info() -> str:
    """Return a JSON description of this server's capabilities."""
    return json.dumps(
        {
            "name": "Data Processing MCP Server",
            "version": "1.0.0",
            "built_with": "FastMCP 3.0",
            "transport": "HTTP (StreamableHTTP)",
            "capabilities": {
                "csv": ["parse_csv", "summarise_csv", "filter_csv_rows", "csv_to_json"],
                "json": ["flatten_json", "json_to_csv", "extract_json_keys"],
                "text": ["word_frequency", "text_statistics", "find_and_replace"],
                "numeric": ["compute_stats"],
            },
        },
        indent=2,
    )
