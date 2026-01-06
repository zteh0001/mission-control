from __future__ import annotations

import subprocess
import sys

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m mission_control [validate|dispatch]")
        raise SystemExit(2)

    cmd = sys.argv[1].lower()
    if cmd == "validate":
        subprocess.check_call([sys.executable, "mission_control/plan_validate.py"])
    elif cmd == "dispatch":
        subprocess.check_call([sys.executable, "mission_control/dispatch_from_plan.py"])
    else:
        print("Unknown command:", cmd)
        raise SystemExit(2)

if __name__ == "__main__":
    main()
