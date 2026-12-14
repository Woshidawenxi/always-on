"""Install into this checkout, verify an isolated queue, and start locally."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
PY = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args, cwd=ROOT, env=None):
    subprocess.run([str(PY), "-B", "-X", "utf8", *args], check=True, cwd=cwd, env=env)


def check_install():
    with tempfile.TemporaryDirectory(prefix="always-on-check-") as tmp:
        here = Path(tmp)
        shutil.copytree(ROOT / "app", here / "app", ignore=shutil.ignore_patterns(
            "*.local.json", "__pycache__", "data", ".env", "*.db", "CONTEXT.html"))
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("CODEX_", "ALWAYS_ON_", "PYTHONPATH"))}
        env["ALWAYS_ON_DATA_DIR"] = str(here / "data")
        run("-c", """
import sys, json, psutil
sys.path.insert(0, 'app')
import cli, queue_store as q, server
assert q.snapshot()['tasks'] == []
q.add('Self-check', 'local test', external_id='test',
      runner_request=dict(adapter='fixture', runner='', project='', group='', delay=0))
outcome = cli.run_one('fixture')
task, = q.snapshot()['tasks']
assert outcome == 'done' and task['status'] == 'done' and 'LOCAL TEST' in task['result']
""", cwd=here, env=env)
    print("Local self-check passed. / 本地自检通过。", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true", help="Install and test without starting the service")
    p.add_argument("--no-open", action="store_true", help="Do not launch a browser")
    p.add_argument("--codex", action="store_true", help="Enable explicit Codex CLI read-only jobs")
    args = p.parse_args()
    if sys.version_info < (3, 11):
        p.error("Python 3.11+ required / 请使用 Python 3.11 或更高版本")
    if not PY.is_file():
        print("Creating .venv / 正在创建项目环境", flush=True)
        venv.create(ENV, with_pip=True)
    probe = subprocess.run([str(PY), "-I", "-c",
                            "import psutil; assert psutil.version_info >= (5,9)"],
                           stderr=subprocess.DEVNULL)
    if probe.returncode:
        run("-m", "pip", "install", "--disable-pip-version-check", "--only-binary=:all:",
            "-r", str(ROOT / "requirements.txt"))
    check_install()
    if args.codex:
        exe = shutil.which("codex")
        if not exe:
            p.error("Install Codex CLI and sign in first. / 请先安装 Codex CLI 并登录。")
        subprocess.run([exe, "exec", "--ignore-user-config", "--ephemeral", "--sandbox",
                        "read-only", "--skip-git-repo-check", "--json", "--help"],
                       check=True, stdout=subprocess.DEVNULL, timeout=30)
        if subprocess.run([exe, "login", "status"], timeout=30, capture_output=True).returncode:
            p.error("Run codex login before enabling Codex. / 请先执行 codex login。")
        print("Codex mode. Explicit jobs use your account. / 仅指定的任务会使用 Codex 账户额度。", flush=True)
    if args.check:
        return
    cmd = ["-m", "always_on"]
    if args.codex:
        cmd.extend(["--adapter", "codex"])
    cmd.append("serve")
    if not args.no_open:
        cmd.append("--open")
    print("Ctrl+C to stop / 按 Ctrl+C 停止服务", flush=True)
    run(*cmd)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
