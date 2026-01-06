from __future__ import annotations

import json
import sys

REQUIRED_TOP_KEYS = ["architecture", "issues"]
ALLOWED_AGENTS = {"COPILOT", "AMAZON_Q", "HUMAN"}

def fail(msg: str) -> None:
    print(f"❌ {msg}")
    sys.exit(1)

def main() -> None:
    path = "plan.json"
    try:
        with open(path, "r", encoding="utf-8") as f:
            plan = json.load(f)
    except FileNotFoundError:
        fail("plan.json not found. Paste JSON plan from ChatGPT web into plan.json first.")
    except json.JSONDecodeError as e:
        fail(f"plan.json is not valid JSON: {e}")

    for k in REQUIRED_TOP_KEYS:
        if k not in plan:
            fail(f"Missing top-level key: {k}")

    if not isinstance(plan["issues"], list):
        fail("issues must be a list")

    bad = 0
    counts = {"COPILOT": 0, "AMAZON_Q": 0, "HUMAN": 0}

    for i, it in enumerate(plan["issues"], start=1):
        if not isinstance(it, dict):
            print(f"❌ Issue #{i} is not an object")
            bad += 1
            continue

        for req in ["title", "body", "labels", "agent"]:
            if req not in it:
                print(f"❌ Issue #{i} missing field: {req}")
                bad += 1

        agent = str(it.get("agent", "")).upper()
        if agent not in ALLOWED_AGENTS:
            print(f"❌ Issue #{i} agent must be one of {sorted(ALLOWED_AGENTS)} (got {it.get('agent')})")
            bad += 1
        else:
            counts[agent] += 1

    if bad:
        fail(f"{bad} validation errors. Fix plan.json and try again.")

    print("✅ plan.json looks valid.")
    print("Issues by agent:", counts)
    print("Next: python mission_control/dispatch_from_plan.py")

if __name__ == "__main__":
    main()
