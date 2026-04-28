"""
Data Processing MCP Server — built with FastMCP 3.0

Tools live in tools/<category>/<tool_name>.py and are auto-registered here.

STATELESS CONTRACT (MCP architectural requirement)
---------------------------------------------------
This server runs with stateless_http=True and may be scaled to multiple
Uvicorn workers. Every tool, resource, and prompt registered here MUST be
fully stateless:
  - No module-level mutable state.
  - No in-process caches that are expected to survive across requests.
  - No worker-local data stores (SQLite in-memory, etc.).
Any persistent state must live in an external store (Redis, PostgreSQL, etc.)
that all worker processes can reach.
"""

import logging
from datetime import datetime, timezone

from fastmcp import FastMCP
from pydantic_settings import BaseSettings
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from tools import ALL_TOOLS
from resources import ALL_RESOURCES
from prompts import ALL_PROMPTS

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Settings (loaded from environment / .env file at startup)
# ---------------------------------------------------------------------------

class Settings(BaseSettings):
    """
    Runtime configuration.

    Required in production:
      API_KEY  — Bearer token that clients must present in the
                 Authorization header. If left empty the server starts in
                 development mode and logs a loud warning; every request is
                 allowed through. Set a strong random value for any
                 internet-facing deployment.

    Optional:
      PORT     — TCP port Uvicorn listens on (default: 8000).
    """

    api_key: str = ""
    port: int = 8000

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()


# ---------------------------------------------------------------------------
# Authentication middleware
# ---------------------------------------------------------------------------

# Paths that are always reachable without a token so that load-balancers and
# orchestrators can probe liveness without needing a secret.
_PUBLIC_PATHS: frozenset[str] = frozenset({"/health"})


class BearerTokenMiddleware(BaseHTTPMiddleware):
    """
    Validates the Authorization: Bearer <token> header on every request
    that is not in _PUBLIC_PATHS.

    Dev-mode bypass: if API_KEY is empty the middleware passes all traffic
    through and emits a startup warning. This makes local development
    convenient while ensuring the insecure default is impossible to miss.
    """

    async def dispatch(self, request: Request, call_next):
        if request.url.path in _PUBLIC_PATHS:
            return await call_next(request)

        if not settings.api_key:
            # Dev-mode: no key configured — allow but warn on every call so
            # developers never forget to set the key before shipping.
            logger.warning(
                "DEV MODE — API_KEY is not set. Request to %s is unauthenticated. "
                "Set API_KEY in the environment before deploying to production.",
                request.url.path,
            )
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                {"error": "Unauthorized", "detail": "Missing Bearer token."},
                status_code=401,
            )

        token = auth_header[len("Bearer "):]
        if token != settings.api_key:
            return JSONResponse(
                {"error": "Unauthorized", "detail": "Invalid Bearer token."},
                status_code=401,
            )

        return await call_next(request)


# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

mcp = FastMCP(
    name="Data Processing Server",
    instructions=(
        "A server that provides tools for processing, analyzing, and "
        "transforming structured data (CSV, JSON, plain text). "
        "Use the available tools to parse, summarise, filter, and convert data."
    ),
)


# Register every tool from the tools/ package in one loop.
# Any ImportError in a submodule surfaces here rather than silently reducing
# the available tool set at runtime.
for _tool in ALL_TOOLS:
    mcp.add_tool(_tool)
    logger.info("Registered tool      : %s", getattr(_tool, "__name__", str(_tool)))

for _resource in ALL_RESOURCES:
    mcp.add_resource(_resource)
    logger.info("Registered resource  : %s", getattr(_resource, "__name__", str(_resource)))

for _prompt in ALL_PROMPTS:
    mcp.add_prompt(_prompt)
    logger.info("Registered prompt    : %s", getattr(_prompt, "__name__", str(_prompt)))

logger.info(
    "Server ready — %d tool(s), %d resource(s), %d prompt(s)",
    len(ALL_TOOLS),
    len(ALL_RESOURCES),
    len(ALL_PROMPTS),
)


# ---------------------------------------------------------------------------
# Health-check route (always unauthenticated — see _PUBLIC_PATHS)
# ---------------------------------------------------------------------------

@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    return JSONResponse(
        {
            "status": "healthy",
            "server": "Data Processing MCP",
            "tools": len(ALL_TOOLS),
            # Use timezone-aware UTC datetime (datetime.utcnow() is deprecated
            # in Python 3.12 and will be removed in a future release).
            "time": datetime.now(timezone.utc).isoformat(),
        }
    )


# ===========================================================================
# Entry points
# ===========================================================================

def create_app():
    """
    ASGI factory for Uvicorn --factory / Docker multi-worker deployments.

    stateless_http=True is mandatory when running more than one worker
    process — it disables the in-process session store that FastMCP would
    otherwise use, ensuring no state is silently lost when a request lands
    on a different worker.
    """
    if not settings.api_key:
        logger.warning(
            "========================================================\n"
            "  WARNING: API_KEY is not configured.\n"
            "  The server is running in UNAUTHENTICATED dev mode.\n"
            "  Set API_KEY=<strong-random-value> before deploying.\n"
            "========================================================"
        )

    app = mcp.http_app(stateless_http=True)
    app.add_middleware(BearerTokenMiddleware)
    return app


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "server:create_app",
        factory=True,
        host="0.0.0.0",
        port=settings.port,
        log_level="info",
    )