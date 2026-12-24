"""Synthetic CLI responses only. No local account, network or real message."""
import json
import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from uuid import uuid4
import feishu, feishu_binding as b


class Binding(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.app = "cli_" + uuid4().hex[:16]
        self.user = "ou_" + uuid4().hex
        self.bot = dict(
            profile="demo",
            identity="bot",
            brand="feishu",
            available=True,
            appId=self.app,
        )
        self.info = dict(
            app=dict(
                app_id=self.app, owner=dict(owner_id=self.user), creator_id=self.user
            )
        )
        self.enterContext(patch.object(b, "executable", return_value="mock"))
        self.call = self.enterContext(
            patch.object(subprocess, "run", side_effect=self.response)
        )
        self.hidden = self.enterContext(
            patch.object(b, "hidden", side_effect=[self.app, "YES"])
        )

    def response(self, argv, **kwargs):
        if "whoami" in argv:
            result = self.bot
        elif "api" in argv:
            result = {"data": self.info}
        elif "im" in argv:
            result = {"ok": True, "data": {"message_id": "proof"}}
        elif "list" in argv:
            result = []
        elif "init" in argv:
            result = None
        else:
            raise AssertionError("unexpected operation")
        return SimpleNamespace(returncode=0, stdout=json.dumps(result))

    def test_no_implicit_recipient(self):
        with patch.dict(
            os.environ,
            {"ALWAYS_ON_FEISHU_USER": self.user, "ALWAYS_ON_FEISHU_PROFILE": "demo"},
        ):
            self.assertTrue(feishu.dispatch(self.root, test=True)[0].get("preview"))
            with self.assertRaises(ValueError):
                feishu.dispatch(self.root, test=True, send=True)
        self.call.assert_not_called()

    def test_import_hidden_and_not_saved(self):
        value = uuid4().hex
        self.hidden.side_effect = [self.app, value, "YES"]
        feishu.bind(self.root, "demo", True)
        self.assertTrue(all("im" not in x.args[0] for x in self.call.call_args_list))
        imports = [x for x in self.call.call_args_list if "init" in x.args[0]]
        self.assertEqual(len(imports), 1)
        self.assertEqual(imports[0].kwargs["input"], value + "\n")
        self.assertNotIn(value, str(imports[0].args))
        for path in self.root.rglob("*"):
            if path.is_file():
                for private in [self.app, self.user, value]:
                    self.assertNotIn(private.encode(), path.read_bytes())

    def test_owner_only(self):
        feishu.bind(self.root, "demo")
        result = feishu.dispatch(self.root, test=True, send=True)
        self.assertEqual(result, [{"event": 0, "state": "accepted"}])
        args = self.call.call_args.args[0]
        self.assertEqual(args[args.index("--user-id") + 1], self.user)
        self.assertEqual(args[args.index("--profile") + 1], "demo")

    def test_app_replaced(self):
        feishu.bind(self.root, "demo")
        self.bot["appId"] = self.info["app"]["app_id"] = "cli_" + uuid4().hex[:16]
        with self.assertRaises(ValueError):
            feishu.dispatch(self.root, test=True, send=True)
        self.assertFalse(any("im" in x.args[0] for x in self.call.call_args_list))

    def test_transfer_or_unknown(self):
        self.info["app"]["owner"]["owner_id"] = "ou_" + "another"
        with self.assertRaises(ValueError):
            feishu.bind(self.root, "demo")
        self.info["app"].pop("owner")
        with self.assertRaises(ValueError):
            b.identify("demo")

    def test_profile_mismatch(self):
        self.bot["profile"] = "other"
        with self.assertRaises(ValueError):
            feishu.bind(self.root, "demo")
        with self.assertRaises(ValueError):
            b.identify("--user-id")

    def test_confirmation_required(self):
        self.hidden.side_effect = [self.app, "NO"]
        with self.assertRaises(ValueError):
            feishu.bind(self.root, "demo")
        with feishu.ledger(self.root) as c:
            self.assertFalse(c.execute("select 1 from binding").fetchone())

    def test_refuse_existing_profile(self):
        self.call.side_effect = None
        self.call.return_value = SimpleNamespace(
            returncode=0, stdout='[{"name":"demo"}]'
        )
        with self.assertRaises(ValueError):
            feishu.bind(self.root, "demo", True)
        self.hidden.assert_called_once()

    def test_cli_errors_masked(self):
        self.call.side_effect = subprocess.TimeoutExpired([self.user], 35)
        with self.assertRaises(ValueError) as err:
            b.identify("demo")
        self.assertNotIn(self.user, str(err.exception))
        self.assertNotIn(self.app, str(err.exception))
