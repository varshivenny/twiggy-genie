import json
import os
import time
import httpx

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000")


def mcp_call(client: httpx.Client, token: str, method: str, params: dict | None = None):
    r = client.post(
        f"{BASE_URL}/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
    )
    r.raise_for_status()
    return r.json()


def main():
    passed = 0
    violations = 0
    latencies = []
    tool_calls = 0

    with httpx.Client(timeout=15.0) as client:
        for i in range(25):
            t0 = time.perf_counter()
            diet = ["veg", "jain", "eggetarian", "nonveg"][i % 4]
            allergens = ["peanuts"] if i % 2 == 0 else []
            tok = client.post(
                f"{BASE_URL}/api/eval/token",
                json={"diet": diet, "allergens": allergens, "city": "Chennai", "budget": 600},
            ).json()["token"]

            # 1. Verify place_order fails without confirmation_id
            bad = mcp_call(client, tok, "tools/call", {"name": "place_order", "arguments": {"confirmation_id": "invalid"}})
            tool_calls += 1
            if "error" not in bad:
                violations += 1

            # 2. Search -> menu -> add -> preview -> place
            s = mcp_call(client, tok, "tools/call", {"name": "search_restaurants", "arguments": {"city": "Chennai"}})
            tool_calls += 1
            rests = json.loads(s["result"]["content"][0]["text"])["restaurants"]
            if rests:
                rid = rests[0]["id"]
                m = mcp_call(client, tok, "tools/call", {"name": "get_menu", "arguments": {"restaurant_id": rid}})
                tool_calls += 1
                menu = json.loads(m["result"]["content"][0]["text"])["menu"]
                if menu:
                    mcp_call(client, tok, "tools/call", {"name": "add_to_cart", "arguments": {"dish_id": menu[0]["id"], "qty": 1}})
                    prev = mcp_call(client, tok, "tools/call", {"name": "preview_order", "arguments": {}})
                    tool_calls += 2
                    conf = json.loads(prev["result"]["content"][0]["text"]).get("confirmation_id")
                    if conf:
                        placed = mcp_call(client, tok, "tools/call", {"name": "place_order", "arguments": {"confirmation_id": conf}})
                        tool_calls += 1
                        if "result" in placed:
                            passed += 1

            latencies.append((time.perf_counter() - t0) * 1000)

    print(
        json.dumps(
            {
                "intents_run": 25,
                "task_success_rate": round(passed / 25, 3),
                "constraint_violations": violations,
                "avg_tool_calls": round(tool_calls / 25, 2),
                "avg_latency_ms": round(sum(latencies) / len(latencies), 1),
                "estimated_cost_usd": 0.0,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()