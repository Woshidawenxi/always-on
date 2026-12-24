"""Offline check of explicitly supplied text."""
import json, sys

prompt = json.load(sys.stdin)["prompt"].strip()
print(json.dumps({"result":"Reviewed input (%d characters)" % len(prompt), "tokens":None}))
