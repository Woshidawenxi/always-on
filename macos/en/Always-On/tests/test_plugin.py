import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class PluginTest(unittest.TestCase):
    def test_controller_uses_bound_queue(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "checkout"
            for folder in ("app", "plugins"):
                shutil.copytree(source / folder, root / folder,
                                ignore=shutil.ignore_patterns("__pycache__", "*.local.json"))
            shutil.copyfile(source / "always_on.py", root / "always_on.py")
            env = {k: v for k, v in os.environ.items()
                   if not k.startswith(("ALWAYS_ON_", "CODEX_QUEUE_"))}
            env.update(USERPROFILE=temp, HOME=temp)
            plugin = str(root / "plugins/always/skills/always/switch.py")

            def run(*args):
                return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", *args],
                                      cwd=root, env=env, capture_output=True, timeout=20)

            self.assertNotEqual(run(plugin, "status").returncode, 0)
            self.assertEqual(run(plugin, "bind").returncode, 0)
            self.assertNotEqual(run(plugin, "status").returncode, 0)
            subprocess.run([sys.executable, "-B", "-m", "always_on", "add", "Review"],
                           cwd=root, env=env, check=True, capture_output=True, timeout=20)
            self.assertTrue(json.loads(run(plugin, "off").stdout)["paused"])
            self.assertNotEqual(run(plugin, "on").returncode, 0)
            state = json.loads(run(plugin, "status").stdout)
            self.assertTrue(state["paused"])
            self.assertEqual(state["queued"], 1)

    def test_local_activity_counts_finishes_not_claims(self):
        import datetime
        import sqlite3
        import ast
        source = Path(__file__).resolve().parents[1] / 'plugins/always/skills/always/switch.py'
        tree = ast.parse(source.read_text('utf8'))
        node = next(n for n in tree.body if getattr(n, 'name', '') == 'completed_hours')
        env = dict(datetime=datetime, sqlite3=sqlite3)
        exec(compile(ast.Module([node], type_ignores=[]), str(source), 'exec'), env)
        now = datetime.datetime(2026, 1, 4, 12, 30)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'activity.db'
            con = sqlite3.connect(db)
            con.execute('CREATE TABLE events(at,task,event)')
            for days, status in [(0,'done'), (6,'done'), (6,'done'), (7,'done'),
                                 (-1,'done'), (1,'claimed'), (0,'needs_review')]:
                stamp = (now-datetime.timedelta(days=days)).astimezone(datetime.timezone.utc)
                con.execute('INSERT INTO events VALUES (?,?,?)',(stamp.isoformat(),'job',status))
            con.commit()
            con.close()
            start, grid = env['completed_hours'](db,now)
            self.assertEqual(start, datetime.date(2025,12,29))
            self.assertEqual((grid[0][12],grid[-1][12],sum(map(sum,grid))),(2,1,3))
