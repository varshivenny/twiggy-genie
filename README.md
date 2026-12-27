# Twiggy Genie
1. `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
2. `uvicorn app.main:app --host 0.0.0.0 --port 8000`
3. Test token: `curl -X POST http://127.0.0.1:8000/api/eval/token -H "Content-Type: application/json" -d '{"diet":"veg","allergens":["peanuts"],"city":"Chennai","budget":500}'`
4. Evals: `python evals/run_evals.py`

# Twiggy Genie

FastAPI commerce backend, bearer-authenticated remote MCP server at `/mcp`, deterministic code guardrails, Genie chat UI, and a reproducible 25-intent eval suite.

## Setup

1. Create a virtual environment (optional) and install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Copy the environment template (never commit `.env` or secrets):
   ```powershell
   cp .env.example .env
   ```
3. Start the server:
   ```powershell
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

## `.env.example`

```env
APP_ENV=production
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
DATASET_DIR=./data
SQLITE_PATH=./twiggy.db
HIGH_VALUE_THRESHOLD_INR=2000
CONFIRMATION_TTL_SECONDS=600
```

## Test Logins & Required Eval Contract

- **Eval token (`POST /api/eval/token`)** — creates a fresh user with profile (`diet`: `veg` | `jain` | `eggetarian` | `nonveg`, `allergens`, `city`, `budget`) and returns `{"token": "..."}` usable as the MCP Bearer token:
  ```bash
  curl -X POST [http://127.0.0.1:8000/api/eval/token](http://127.0.0.1:8000/api/eval/token) \
    -H "Content-Type: application/json" \
    -d '{"diet":"veg","allergens":["peanuts"],"city":"Chennai","budget":500}'
  ```
- **Standard auth**: `POST /api/auth/signup`, `POST /api/auth/login`, and `GET /api/profile` with `Authorization: Bearer <token>`.
- **MCP endpoint**: `POST /mcp` (Streamable HTTP JSON-RPC 2.0) with per-user Bearer auth and tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.

## Feature Status

- [x] Auth, per-user isolation, and `POST /api/eval/token`
- [x] Commerce API (filters, ETA = prep + distance-based travel, closed-restaurant checks, `PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED` simulator)
- [x] Remote MCP server at `/mcp` with single-use, expiring `confirmation_id` gating
- [x] Genie web chat UI (`/`) with multi-turn edits, clarifying questions, cart preview, and `"yes"` confirmation
- [x] Deterministic guardrails in code (diet, allergens, prompt-injection sanitization, INR 2,000 confirmation gate)
- [x] Reproducible 25-intent eval script (`python evals/run_evals.py`)

## Eval Results (25 intents — local deterministic baseline)

- Task success rate: `1.0` (25/25)
- Constraint violations: `0`
- Average tool calls: `6.0`
- Average latency: `61.5 ms`
- Estimated cost: `$0.00`

## AI Usage Log

- Used AI assistance to scaffold the FastAPI/MCP server, guardrails module, eval harness, and documentation; manually reviewed, ran, and verified against PowerShell/Python 3.10.

## Architecture

### System Diagram

```text
+-----------------------------------+        +------------------------------------+
| External MCP Clients              |        | Genie Web UI (/)                   |
| (Claude Desktop, Cursor, MCP      |        | Chat + Tool Trace + Cart Preview   |
|  Inspector, Automated Grader)     |        +-----------------+------------------+
+-----------------+-----------------+                          |
                  | Bearer Token                             | Bearer Token
                  v                                            v
+-----------------------------------------------------------------------------+
| FastAPI Application (app/main.py)                                           |
|                                                                             |
|  +-----------------------+  +-----------------------+  +-----------------+  |
|  | Auth & Eval Contract  |  | Remote MCP (/mcp)     |  | Agent Chat      |  |
|  | POST /api/eval/token  |  | JSON-RPC 2.0 tools/*  |  | /api/agent/chat |  |
|  +-----------+-----------+  +-----------+-----------+  +--------+--------+  |
|              |                          |                       |           |
|              +--------------------------+-----------------------+           |
|                                         |                                   |
|                                         v                                   |
|              +-----------------------------------------------------+        |
|              | Guardrails Layer (app/guardrails.py)                |        |
|              | - Diet: jain / veg / eggetarian / nonveg            |        |
|              | - Allergen matching + prompt-injection stripping    |        |
|              | - Single-use TTL confirmation_id + INR 2,000 gate  |        |
|              +--------------------------+--------------------------+        |
|                                         |                                   |
|                                         v                                   |
|              +-----------------------------------------------------+        |
|              | SQLite Database (twiggy.db)                         |        |
|              | users, restaurants, dishes, cart_items,             |        |
|              | confirmations, orders, agent_sessions               |        |
|              +--------------------------+--------------------------+        |
|                                         ^                                   |
|                                         | Background asyncio task           |
|              +--------------------------+--------------------------+        |
|              | Order Lifecycle Simulator                           |        |
|              | PLACED -> ACCEPTED -> PREPARING ->                  |        |
|              | OUT_FOR_DELIVERY -> DELIVERED                       |        |
|              +-----------------------------------------------------+        |
+-----------------------------------------------------------------------------+
```

### Data Model (SQLite)

- `users`: `id`, `email` (unique), `password_hash`, `token` (unique bearer token), `address`, `city`, `diet`, `allergens_json`, `budget`
- `restaurants`: `id`, `name`, `city`, `cuisine`, `rating`, `is_open`, `prep_time_min`, `distance_km`, `description`
- `dishes`: `id`, `restaurant_id` (FK), `name`, `description`, `price`, `diet_type`, `is_veg`, `spice_level`, `allergens_json`
- `cart_items`: `id`, `user_id`, `restaurant_id`, `dish_id`, `qty` (`UNIQUE(user_id, dish_id)`)
- `confirmations`: `confirmation_id` (PK), `user_id`, `payload_json`, `expires_at`, `used`
- `orders`: `id`, `user_id`, `restaurant_id`, `items_json`, `total`, `status`, `created_at`
- `agent_sessions`: `session_id`, `user_id`, `pending_confirmation_id`, `history_json`

### Trade-offs

- **SQLite + single FastAPI process vs. Postgres + microservices**: Keeps local/MCP grading zero-config, at the cost of ephemeral disk resets on hosts without a persistent volume or external Postgres.
- **Deterministic planner fallback vs. live LLM-only routing**: Guarantees reproducible tool traces, zero-cost eval runs, and strict confirmation gating even without an external API key; an LLM planner can sit in front of the same shared tool functions.
- **Background `asyncio` simulator vs. external queue**: Simple to deploy for single-instance demos, though multi-worker production setups should move transitions to a worker or DB lease.
````[cite: 1, 2, 3, 4, 5, 6, 8]

BY K. Varshitha
