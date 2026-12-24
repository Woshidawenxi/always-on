"""Consent and dispatch checks with a loopback server and a simulated CLI."""
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))


class WebRunner(unittest.TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"ALWAYS_ON_DATA_DIR": str(tmp),
                                                  "ALWAYS_ON_CONFIG": str(tmp / "unused.json")}))
        import queue_store as q, server, event_scheduler, cli
        self.enterContext(patch.object(q, "DATA", tmp))
        self.enterContext(patch.object(event_scheduler, "notify"))
        self.q, self.server, self.cli = q, server, cli
        self.assertEqual([], q.snapshot()["tasks"])
        http = server.LocalQueueServer(("127.0.0.1", 0), server.Handler)
        self.addCleanup(http.server_close)
        self.port = http.server_port
        self.enterContext(patch.multiple(server, PORT=self.port, CODEX_ENABLED=False,
                                        ORIGIN=f"http://127.0.0.1:{self.port}"))
        threading.Thread(target=http.serve_forever, daemon=True).start()
        self.addCleanup(http.shutdown)

    def submit(self, **kw):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request("POST", "/api/add", json.dumps(dict(prompt="Summarize this", **kw)),
                         {"Origin": self.server.ORIGIN, "X-Queue-Token": self.server.TOKEN})
            res = conn.getresponse()
            res.read()
            return res.status
        finally:
            conn.close()

    def test_disabled_or_unconfirmed(self):
        self.assertEqual(400, self.submit(kind="codex", confirm_codex=True))
        self.server.CODEX_ENABLED = True
        self.assertEqual(400, self.submit(kind="codex"))
        self.assertEqual(400, self.submit(kind="codex", confirm_codex="false"))
        self.assertEqual([], self.q.snapshot()["tasks"])
        self.assertEqual(200, self.submit(kind="task"))
        with patch("runner_adapters.codex") as run:
            self.cli.run_one("codex")
            run.assert_not_called()
        self.assertEqual("queued", self.q.snapshot()["tasks"][0]["status"])

    def test_explicit_runner(self):
        self.server.CODEX_ENABLED = True
        self.assertEqual(200, self.submit(kind="codex", confirm_codex=True))
        task, = self.q.snapshot()["tasks"]
        with self.assertRaises(ValueError):
            self.q.mutate("edit", dict(id=task["id"], prompt="changed", title="changed"))
        response = '\n'.join(json.dumps(e) for e in [
            dict(type="item.completed", item=dict(type="agent_message", text="verified")),
            dict(type="turn.completed", usage=dict(input_tokens=3, output_tokens=1))])
        fake = subprocess.CompletedProcess([], 0, response)
        with patch("runner_adapters.shutil.which", return_value="codex"), \
             patch("runner_adapters.subprocess.run", return_value=fake) as call:
            self.assertEqual("done", self.cli.run_one("codex"))
            self.assertEqual("Summarize this", call.call_args.kwargs["input"])
            self.assertIn("read-only", call.call_args.args[0])
        self.assertIn("verified", self.q.snapshot()["tasks"][0]["result"])
