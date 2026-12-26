"""Adapters expose run(prompt) -> (answer, token_count_or_None)."""
import json, subprocess, shutil, tempfile, re, os, sys
from pathlib import Path
from contextlib import nullcontext
import execution_log as journal


def runner_env(workspace):
    if workspace is None:
        return os.environ.copy()
    return {k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}


def codex(prompt, *, workspace=None):
    exe = shutil.which("codex")
    if not exe:
        raise RuntimeError("Codex CLI unavailable")
    with (nullcontext(workspace) if workspace else tempfile.TemporaryDirectory()) as folder:
        # No shell interpolation. Input through stdin, isolated working directory.
        r = subprocess.run(
            [
                exe,
                "exec",
                "--ignore-user-config",
                "--ephemeral",
                "--sandbox",
                "read-only",
                "--skip-git-repo-check",
                "--json",
                "-",
            ],
            input=prompt,
            cwd=folder,
            env=runner_env(workspace),
            capture_output=True,
            timeout=600,
            encoding="utf-8",
        )
    journal.record_stdout(r.stdout)
    if r.returncode:
        raise RuntimeError("Codex exited unsuccessfully")
    answer = ""
    total = 0
    known = True
    completed = False
    for line in r.stdout.splitlines():
        ev = json.loads(line)
        if ev["type"] in ("turn.failed", "error"):
            raise RuntimeError("turn failed")
        if ev["type"] == "item.completed" and ev["item"]["type"] == "agent_message":
            answer = ev["item"]["text"]
        if ev["type"] == "turn.completed":
            completed = True
            u = ev.get("usage") or {}
            if not all(
                type(u.get(k)) is int and u[k] >= 0
                for k in ("input_tokens", "output_tokens")
            ):
                known = False
            else:
                total += u["input_tokens"] + u["output_tokens"]
    if not completed or not answer.strip():
        raise ValueError("unconfirmed result")
    return answer, total if known else None


def fixture(prompt):
    return "Fixture · " + prompt.upper(), None


def check_alias(name):
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", name):
        raise ValueError("Invalid runner name")


def external(prompt, alias, *, workspace=None):
    """One locally trusted Python bridge per alias. Queue data is never executable."""
    check_alias(alias)
    location = os.environ.get("ALWAYS_ON_RUNNERS")
    if not location or not Path(location).is_absolute():
        raise ValueError("Set ALWAYS_ON_RUNNERS to an absolute directory")
    directory = Path(location).resolve(strict=True)
    path = directory / (alias + ".py")
    if not path.is_file() or path.resolve() != path:
        raise ValueError("Unknown runner")
    env = {k:v for k,v in os.environ.items() if k.upper() in {
        "SYSTEMROOT","WINDIR","TEMP","TMP","TMPDIR","LANG","LC_ALL","PATH"
    }}
    with (nullcontext(workspace) if workspace else tempfile.TemporaryDirectory()) as folder:
        result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(path)],
            cwd=folder, env=env, encoding="utf8", capture_output=True, timeout=600,
            input=json.dumps({"prompt":prompt},ensure_ascii=False))
    if result.returncode:
        raise RuntimeError("Runner failed")
    data = json.loads(result.stdout)
    if not isinstance(data,dict) or not isinstance(data.get("result"),str) or not data["result"].strip():
        raise ValueError("Unconfirmed outcome")
    return data["result"],data.get("tokens")


def adapter(mode):
    return {"fixture":fixture, "codex":codex, "external":external}[mode]


