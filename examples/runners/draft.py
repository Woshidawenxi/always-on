"""Offline demonstration of a user-owned bridge."""
import json, sys

prompt = json.load(sys.stdin)["prompt"]
print(json.dumps({"result":"Draft checklist: " + prompt.strip(), "tokens":None}))
