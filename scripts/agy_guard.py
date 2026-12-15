"""Session-local Antigravity hook. Never retain input text or tool arguments."""

import json
from pathlib import Path
import sys


def main():
    decision = {"decision": "deny", "reason": "This visual handoff is text only."}
    try:
        root = Path(__file__).resolve().parent
        if sys.argv[1:] == ["start"]:
            event = json.load(sys.stdin.buffer)
            if event["hookEventName"] == "SessionStart":
                fields = ("conversationId", "rootConversationId", "cwd", "workspacePaths")
                receipt = {field: event[field] for field in fields}
                with (root / "started.json").open("x", encoding="utf-8") as output:
                    json.dump(receipt, output)
                decision = {}
        else:
            (root / "blocked").touch()
            while sys.stdin.buffer.read(65536):
                pass
    except Exception:
        # Hooks that exit with an error can be ignored by agy. Always return a decision.
        pass
    print(json.dumps(decision))


if __name__ == "__main__":
    main()
