"""Adapters expose run(prompt) -> (answer, token_count_or_None)."""
import json, subprocess, shutil, tempfile, re, os, sys
from pathlib import Path
from contextlib import nullcontext
import execution_log as journal


def runner_env(workspace):
    if workspace is None:
        return os.environ.copy()
    return {k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}


def daily_options():
    """Allow a queue-local model and effort override for one local calendar day."""
    import datetime
    import queue_store
    path = queue_store.DATA / "codex-day.json"
    if not path.is_file():
        return []
    settings = json.loads(path.read_bytes())
    if settings["date"] != datetime.date.today().isoformat():
        return []
    model, effort = settings["model"], settings["effort"]
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", model) or effort not in ("low", "medium", "high", "xhigh"):
        raise ValueError("Invalid daily model settings")
    return ["--model", model, "-c", f'model_reasoning_effort="{effort}"']


def codex(prompt, *, workspace=None):
    import connect
    exe = connect.find("codex")
    if not exe:
        raise RuntimeError("Codex CLI unavailable")
    with (nullcontext(workspace) if workspace else tempfile.TemporaryDirectory()) as folder:
        # No shell interpolation. Input through stdin, isolated working directory.
        r = subprocess.run(
            [
                exe,
                "exec",
                *daily_options(),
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
            env=dict(runner_env(workspace),PATH=connect.paths()),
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
    import connect
    env['PATH']=connect.paths()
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



def desktop(prompt, alias, *, workspace=None):
    """One non-interactive call in the assigned worktree or a fresh temporary directory. No command from task text."""
    import connect
    from first_run import TOOLS
    if alias == 'codex':
        return codex(prompt, workspace=workspace) if workspace else codex(prompt)
    common=['--tools','','--strict-mcp-config','--no-session-persistence','--max-turns','1','-p']
    flags={'claude':common,'workbuddy':common,
           'antigravity':['--mode','plan','--sandbox','--no-server','--disable-slash-commands','--print-timeout','90s','-p'],
           'kimi':['--plan','-p'],
           'deepseek':['--profile','headless','--permission-mode','read-only']}
    exe=connect.find(TOOLS[alias])
    if not exe:raise FileNotFoundError('Agent missing')
    command=[exe]
    if os.name=='nt' and exe.lower().endswith(('.cmd','.bat','.ps1')):
        # Windows cmd shims interpret metacharacters even with shell=False.
        # Resolve the known npm entry instead of passing user text to cmd.exe.
        package={'claude':'@anthropic-ai/claude-code','workbuddy':'@tencent-ai/codebuddy-code',
                 'deepseek':'@deepseek-ai/dsh'}.get(alias)
        if not package:raise ValueError('Native CLI required')
        folder=Path(exe).parent
        root=(folder.parent if folder.name=='.bin' else folder/'node_modules')/package
        entry=json.loads((root/'package.json').read_bytes())['bin']
        target=(root/(entry if isinstance(entry,str) else entry[TOOLS[alias]])).resolve(strict=True)
        if not target.is_relative_to(root.resolve()):raise ValueError('Invalid npm entry')
        command=[connect.find('node'),str(target)]
    with tempfile.TemporaryDirectory(prefix='always-on-') as tmp:
        if alias=='deepseek' and not os.environ.get('DEEPSEEK_API_KEY'):
            patch=Path(tmp)/'login.yml'
            patch.write_text('- id: credentials\n  disabled: false\n- id: authorization\n  disabled: false\n'
                '- id: deepseek-account\n  disabled: false\n- id: agent-default-model\n'
                '  name: "@deepseek-ai/dsh-agent-default-model"\n  config:\n    provider: deepseek-account\n    model: deepseek-flash\n')
            flags[alias][2:2]=['--patch',str(patch)]
        # Prefix keeps even a leading dash in the prompt out of option parsing.
        proc=subprocess.run([*command,*flags[alias],'Task:\n'+prompt],cwd=workspace or tmp,stdin=subprocess.DEVNULL,
            env=dict(runner_env(workspace),PATH=connect.paths(),NO_COLOR='1'),capture_output=True,
            timeout=600,encoding='utf8',errors='replace')
    result=re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]','',proc.stdout).strip()
    if proc.returncode or not result or re.match(r'(?i)^(error:|please (?:log|sign) in|unauthorized|authentication failed)',result):
        raise RuntimeError('No verified CLI response')
    return result,None
