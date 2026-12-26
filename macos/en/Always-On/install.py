"""Install into this checkout, verify an isolated queue, and start locally."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
if sys.platform != 'darwin':
    raise SystemExit('Always On for macOS only. Use the separate Windows ZIP.')
import tempfile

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
    print("Local self-check passed.", flush=True)


def desktop_install(register, check):
    if sys.platform != 'darwin':
        raise SystemExit("This installer requires macOS")
    if any(os.getenv(k) for k in ('ALWAYS_ON_DATA_DIR','ALWAYS_ON_CONFIG','CODEX_QUEUE_CONFIG')) or (ROOT/'site.local.json').exists():
        raise SystemExit("Use a clean checkout without site or queue overrides")
    # Use the same Qt binding as the standalone Mac guide. Version 5.15.12
    # can crash while reading its embedded qt.conf during app startup.
    probe = 'from PyQt5 import QtWidgets, QtCore; import sys; sys.exit(QtCore.PYQT_VERSION_STR != "5.15.11")'
    if subprocess.run([PY, '-I', '-c', probe], capture_output=True).returncode:
        run('-m','pip','install','--disable-pip-version-check','--only-binary=:all:','PyQt5==5.15.11')
        run('-I', '-c', probe)
    if check:return
    script=ROOT/'plugins/always/skills/always/switch.py'
    run('-I',str(script),'bind-desktop')
    run('-I','-c',"""import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'app'))
import portable
portable.configure()
import queue_store as q
if (q.DATA/'desktop-dispatch.json').exists():raise SystemExit('External dispatch already configured')
with q.db() as db:
    db.execute("INSERT OR IGNORE INTO settings VALUES('paused','true')")
""")
    if register:
        sys.path.insert(0,str(ROOT/'app'))
        import connect
        exe=connect.find('codex')
        if not exe:
            connect.install('codex')
            exe=connect.find('codex')
        env=dict(os.environ,PATH=connect.paths())
        current=subprocess.run([exe,'plugin','marketplace','list'],capture_output=True,text=True,env=env,check=True)
        entry=next((line.split(None,1) for line in current.stdout.splitlines()
                    if line.split()[:1]==['always-on-local']),None)
        if entry:
            if len(entry)!=2 or Path(entry[1].strip()).resolve()!=ROOT.resolve():
                raise SystemExit('A different Always On marketplace is already registered')
        else:
            subprocess.run([exe,'plugin','marketplace','add',str(ROOT)],check=True,env=env)
        version=__import__('json').loads((ROOT/'plugins/always/.codex-plugin/plugin.json').read_bytes())['version']
        cache=Path(os.environ.get('CODEX_HOME',Path.home()/'.codex'))/'plugins/cache/always-on-local/always'/version
        if not (cache/'skills/always/switch.py').is_file():
            subprocess.run([exe,'plugin','add','always@always-on-local'],check=True,env=env)
    run('-I',str(script),'setup')
    run('-I',str(ROOT/'app/macos_board.py'),'--desktop')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true", help="Install and test without starting the service")
    p.add_argument("--no-open", action="store_true", help="Do not launch a browser")
    p.add_argument("--codex", action="store_true", help="Enable explicit Codex CLI read-only jobs")
    p.add_argument('--desktop',action='store_true',help='Install and start the native widget without opening a browser')
    p.add_argument('--codex-plugin',action='store_true',help='Register this checkout in Codex and start the desktop')
    args = p.parse_args()
    if args.codex and (args.desktop or args.codex_plugin):p.error('Select only one service')
    if sys.version_info < (3, 11):
        p.error("Python 3.11+ required")
    if not PY.is_file():
        print("Creating .venv", flush=True)
        # A PATH shim can point outside the actual Python distribution on macOS.
        base=Path(sys._base_executable).resolve()
        subprocess.run([str(base),'-I','-m','venv',str(ENV)],check=True)
    probe = subprocess.run([str(PY), "-I", "-c",
                            "import psutil; assert psutil.version_info >= (5,9)"],
                           stderr=subprocess.DEVNULL)
    if probe.returncode:
        run("-m", "pip", "install", "--disable-pip-version-check", "--only-binary=:all:",
            "-r", str(ROOT / "requirements.txt"))
    check_install()
    if args.desktop or args.codex_plugin:
        return desktop_install(args.codex_plugin,args.check)
    if args.codex:
        exe = shutil.which("codex")
        if not exe:
            p.error("Install Codex CLI and sign in first.")
        subprocess.run([exe, "exec", "--ignore-user-config", "--ephemeral", "--sandbox",
                        "read-only", "--skip-git-repo-check", "--json", "--help"],
                       check=True, stdout=subprocess.DEVNULL, timeout=30)
        if subprocess.run([exe, "login", "status"], timeout=30, capture_output=True).returncode:
            p.error("Run codex login before enabling Codex.")
        print("Codex mode. Explicit jobs use your account.", flush=True)
    if args.check:
        return
    cmd = ["-m", "always_on"]
    if args.codex:
        cmd.extend(["--adapter", "codex"])
    cmd.append("serve")
    if not args.no_open:
        cmd.append("--open")
    print("Ctrl+C to stop", flush=True)
    run(*cmd)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
