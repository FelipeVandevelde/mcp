# Data Processing MCP Server

A production-ready [Model Context Protocol](https://modelcontextprotocol.io/) server built with **FastMCP 3.0** and **Uvicorn**. It exposes a curated set of data-processing tools (CSV, JSON, text, numeric) over HTTP with Bearer-token authentication, health checks, and Docker-first deployment.

---

## Table of Contents

- [Quick Start](#quick-start)
- [Run the Server](#run-the-server)
- [Architecture](#architecture)
- [Tools, Resources & Prompts](#tools-resources--prompts)
- [Production](#production)
- [Connect from a Client](#connect-from-a-client)

---

## Quick Start

Get the server running locally in three commands:

```bash
# 1. Clone and enter the project
git clone <repo-url> && cd mcp_py

# 2. Create a virtual environment and install dependencies
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt

# 3. Start the server (unauthenticated dev mode)
python src/server.py
```

The server is now listening at **http://localhost:8000**. Verify with:

```bash
curl http://localhost:8000/health
# → {"status":"healthy","server":"Data Processing MCP","tools":11,...}
```

> **Note:** Without an `API_KEY` environment variable the server runs in **unauthenticated dev mode** and logs a warning on every request. This is intentional for local development — see [Production](#production) for securing the server.

---

## Run the Server

### Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.12+ |
| pip | latest |
| Docker *(optional)* | 24+ |
| Docker Compose *(optional)* | v2+ |

### Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `API_KEY` | **Production** | *(empty)* | Bearer token for client authentication. When unset, the server runs in dev mode. |
| `PORT` | No | `8000` | TCP port the server listens on. |
| `WEB_CONCURRENCY` | No | `2` | Number of Uvicorn worker processes (Docker only). |

Variables are read from the environment and from a `.env` file at the project root (via `pydantic-settings`). A minimal `.env`:

```dotenv
API_KEY=your-strong-random-token
PORT=8000
```

Generate a secure API key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Option A — Direct (Python)

```bash
python src/server.py
```

Uses `uvicorn.run()` with the ASGI factory `server:create_app` under the hood.

### Option B — Uvicorn CLI

```bash
uvicorn --factory "server:create_app" --host 0.0.0.0 --port 8000 --workers 2 --log-level info
```

> Run from the `src/` directory or adjust `PYTHONPATH` accordingly.

### Option C — Docker Compose (recommended)

```bash
docker compose up --build
```

This builds a multi-stage image, starts the container on port `8000`, applies resource limits, and configures health checks automatically. See `docker-compose.yml` for customisation.

### Endpoints

| Path | Method | Auth | Description |
|---|---|---|---|
| `/mcp` | `POST` / `GET` | Bearer token | MCP protocol (StreamableHTTP) |
| `/health` | `GET` | None | Liveness probe — always unauthenticated |

---

## Architecture

### Technology Stack

| Layer | Technology | Version |
|---|---|---|
| Language | Python | 3.12 |
| MCP Framework | FastMCP | 3.2.4 |
| MCP Protocol | mcp | 1.27.0 |
| ASGI Server | Uvicorn | 0.46.0 |
| HTTP Framework | Starlette / FastAPI | 1.0.0 / 0.136.1 |
| Validation | Pydantic | 2.13.3 |
| Configuration | pydantic-settings | 2.14.0 |
| Data Processing | pandas, numpy | 3.0.2, 2.4.4 |
| OCR | pytesseract + Tesseract | 0.3.13 |
| Container | Docker (multi-stage) | python:3.12-slim |

### Project Structure

```
mcp_py/
├── .dockerignore           # Build context exclusions
├── .env                    # Local environment (git-ignored)
├── Dockerfile              # Multi-stage: builder → lean runtime
├── docker-compose.yml      # Orchestration with health checks & resource limits
├── requirements.txt        # Pinned dependencies
└── src/
    ├── server.py           # Entry point, ASGI factory, auth middleware
    ├── tools/              # Auto-registered tool plugins
    │   ├── __init__.py     # Aggregates ALL_TOOLS from sub-packages
    │   ├── csv/            # parse_csv, summarise_csv, filter_csv_rows, csv_to_json
    │   ├── json/           # flatten_json, json_to_csv, extract_json_keys
    │   ├── text/           # word_frequency, text_statistics, find_and_replace
    │   └── numeric/        # compute_stats
    ├── resources/          # Static MCP resources
    │   ├── __init__.py     # Aggregates ALL_RESOURCES
    │   ├── server.py       # info://server — capability map
    │   ├── csv.py          # examples://csv — sample CSV data
    │   └── json.py         # examples://json — sample nested JSON
    └── prompts/            # Reusable prompt templates
        ├── __init__.py     # Aggregates ALL_PROMPTS
        ├── analyse_dataset.py
        └── clean_and_convert.py
```

### System Design

```
┌──────────────────────────────────────────────────────────┐
│                     Client (LLM / SDK)                   │
│         Authorization: Bearer <API_KEY>                  │
└──────────────┬───────────────────────────────────────────┘
               │ HTTP (StreamableHTTP)
               ▼
┌──────────────────────────────────────────────────────────┐
│  Uvicorn  (N workers via --factory "server:create_app")  │
│                                                          │
│  ┌────────────────────────────────────────────────────┐  │
│  │  BearerTokenMiddleware                             │  │
│  │  • Validates Authorization header                  │  │
│  │  • /health bypassed (always public)                │  │
│  │  • Dev mode: pass-through + warning when no key    │  │
│  └──────────────┬─────────────────────────────────────┘  │
│                 ▼                                        │
│  ┌────────────────────────────────────────────────────┐  │
│  │  FastMCP 3.0  (stateless_http=True)                │  │
│  │                                                    │  │
│  │  Tools ──────── 11 tools (CSV, JSON, Text, Num)    │  │
│  │  Resources ──── 3 resources (info, csv, json)      │  │
│  │  Prompts ────── 2 prompts (analyse, clean)         │  │
│  │  Health ─────── GET /health                        │  │
│  └────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────┘
```

**Key design decisions:**

1. **Stateless architecture** — `stateless_http=True` disables FastMCP's in-process session store, enabling safe horizontal scaling across multiple Uvicorn workers.
2. **ASGI factory pattern** — `create_app()` builds the ASGI app at import time, compatible with `uvicorn --factory` and Docker CMD.
3. **Plugin-based registration** — Tools, resources, and prompts are auto-discovered from their respective packages via `ALL_TOOLS`, `ALL_RESOURCES`, and `ALL_PROMPTS` lists, then registered in a loop at startup. Adding a new tool requires only creating a module and appending it to the package's `__init__.py`.
4. **Bearer token middleware** — A Starlette `BaseHTTPMiddleware` enforces authentication on all paths except `/health`. Missing `API_KEY` triggers dev-mode with loud per-request warnings.
5. **Non-root container** — The Docker image creates and runs as `mcpuser` following the principle of least privilege.

---

## Tools, Resources & Prompts

### Tools (11)

#### CSV
| Tool | Description |
|---|---|
| `parse_csv` | Parse CSV text → list of dicts |
| `summarise_csv` | Descriptive statistics for every numeric column |
| `filter_csv_rows` | Return rows where `column == value` |
| `csv_to_json` | Convert CSV → JSON array string |

#### JSON
| Tool | Description |
|---|---|
| `flatten_json` | Flatten nested JSON with dot-notation keys |
| `json_to_csv` | Convert a JSON array of objects → CSV |
| `extract_json_keys` | List every unique key path in a JSON document |

#### Text
| Tool | Description |
|---|---|
| `word_frequency` | Top-N word counts in plain text |
| `text_statistics` | Characters, words, sentences, paragraphs |
| `find_and_replace` | Find & replace with optional case-insensitive mode |

#### Numeric
| Tool | Description |
|---|---|
| `compute_stats` | Min, max, mean, median, stdev, variance for a list of numbers |

### Resources (3)

| URI | Name | Description |
|---|---|---|
| `info://server` | Server Info | Server metadata and capability map (JSON) |
| `examples://csv` | CSV Example | Ready-to-use sample CSV string |
| `examples://json` | JSON Example | Ready-to-use sample nested JSON document |

### Prompts (2)

| Name | Parameters | Description |
|---|---|---|
| `analyse_dataset` | `description` | Full end-to-end analysis workflow for any dataset |
| `clean_and_convert` | `source_format`, `target_format` | Data cleaning + format conversion workflow |

---

## Production

### Pre-deployment Checklist

- [ ] Set a strong `API_KEY` environment variable
- [ ] Review and tune resource limits in `docker-compose.yml`
- [ ] Pin the base Docker image to a specific digest (see Dockerfile comments)
- [ ] Ensure the `.env` file is **never** committed to version control
- [ ] Configure a reverse proxy (Nginx, Caddy, Traefik) with TLS termination

### Docker Deployment

```bash
# Build and start in detached mode
docker compose up --build -d

# Verify the container is healthy
docker compose ps
# STATUS should show "healthy"

# View logs
docker compose logs -f mcp
```

### Multi-Worker Scaling

The server is designed for multi-worker deployments. The `Dockerfile` CMD defaults to `${WEB_CONCURRENCY:-2}` workers:

```dockerfile
CMD uvicorn \
      --factory \
      "server:create_app" \
      --host 0.0.0.0 \
      --port ${PORT} \
      --workers ${WEB_CONCURRENCY:-2} \
      --log-level info \
      --timeout-graceful-shutdown 30
```

Override at runtime:

```bash
docker compose up --build -e WEB_CONCURRENCY=4
```

Or without Docker:

```bash
API_KEY=your-token uvicorn --factory "server:create_app" \
  --host 0.0.0.0 --port 8000 --workers 4 --log-level info
```

### Resource Limits

The `docker-compose.yml` enforces container-level resource constraints to prevent runaway tool executions from exhausting host resources:

```yaml
deploy:
  resources:
    limits:
      cpus: "1.0"
      memory: 512M
    reservations:
      cpus: "0.25"
      memory: 128M
```

Adjust these values to match your workload profile.

### Health Checks

Health probing is configured at **two levels** for maximum compatibility:

1. **Dockerfile** `HEALTHCHECK` — used by cloud platforms (Railway, Fly.io, Render, ECS) that run the image directly without Compose.
2. **docker-compose.yml** `healthcheck` — used by Docker Compose orchestration.

Both use `curl` against `/health` (≈5 ms per probe vs ≈50–80 ms for a Python interpreter cold-start).

### Cloud Deployment

The server is compatible with any platform that supports Docker or ASGI apps:

| Platform | Notes |
|---|---|
| **Railway** | Injects `$PORT` automatically. Set `API_KEY` in dashboard. |
| **Render** | Set `WEB_CONCURRENCY` via environment. Uses Dockerfile health check. |
| **Fly.io** | Use `fly deploy`. Health check from Dockerfile is respected. |
| **AWS ECS** | Use the Docker image directly. Map `$PORT` and `$API_KEY` via task definition. |
| **Heroku** | Respects `WEB_CONCURRENCY`. Set `API_KEY` via config vars. |

### Security Considerations

- **Bearer Token Auth** — All non-health endpoints require `Authorization: Bearer <API_KEY>`.
- **Non-root container** — The runtime user is `mcpuser`, not `root`.
- **No secrets in the image** — `.env`, `*.pem`, and `*.key` files are excluded via `.dockerignore`.
- **TLS** — The server does not handle TLS directly. Terminate TLS at a reverse proxy or load balancer.
- **Graceful shutdown** — `--timeout-graceful-shutdown 30` gives in-flight tool executions 30 seconds to complete on `SIGTERM`.

---

## Connect from a Client

### Python SDK (FastMCP Client)

```python
import asyncio
from fastmcp import Client

client = Client(
    "http://localhost:8000/mcp",
    headers={"Authorization": "Bearer your-api-key"},
)

async def main():
    async with client:
        # Call a tool
        result = await client.call_tool("summarise_csv", {
            "csv_text": "name,score\nAlice,88\nBob,72\nCarol,95"
        })
        print(result)

        # Read a resource
        info = await client.read_resource("info://server")
        print(info)

        # Use a prompt
        prompt = await client.get_prompt("analyse_dataset", {
            "description": "Quarterly sales data with region and revenue columns"
        })
        print(prompt)

asyncio.run(main())
```

### HTTP (cURL)

```bash
# Call a tool directly via the MCP protocol
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-api-key" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "compute_stats",
      "arguments": {"numbers": [10, 20, 30, 40, 50]}
    }
  }'
```

### Claude Desktop

Install the server as a Claude Desktop integration:

```bash
fastmcp install src/server.py:mcp --name "Data Processing Server"
```

Or add it manually to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "data-processing": {
      "url": "http://localhost:8000/mcp",
      "headers": {
        "Authorization": "Bearer your-api-key"
      }
    }
  }
}
```

### Gemini CLI / Other MCP Clients

Any MCP-compatible client can connect using the StreamableHTTP transport:

```json
{
  "mcpServers": {
    "data-processing": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "http://localhost:8000/mcp"],
      "env": {
        "API_KEY": "your-api-key"
      }
    }
  }
}
```

> **Tip:** For clients that only support `stdio` transport, use the [`mcp-remote`](https://www.npmjs.com/package/mcp-remote) bridge to connect to the HTTP server.

---

## License

See [LICENSE](LICENSE) for details.
