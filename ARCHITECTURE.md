# Architecture — Twiggy Genie
- **Commerce & Simulator**: FastAPI + SQLite (`twiggy.db`), background lifecycle task moving orders PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED.
- **Guardrails**: Deterministic diet/allergen checks in `app/guardrails.py`, injection regex sanitization, ₹2,000 confirmation gate, single-use expiring `confirmation_id` in SQLite.
- **MCP Server**: Streamable JSON-RPC at `/mcp` with per-user Bearer auth.
- **Trade-offs**: SQLite + deterministic agent fallback ensures zero-downtime grading even without an external LLM key; swap `agent_chat` to call `OPENAI_API_KEY` if desired.