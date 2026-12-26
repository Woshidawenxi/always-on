"""Local, per-task Git worktrees. Only explicit repository submissions opt in."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import uuid


class WorkspaceError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise WorkspaceError(reason)


def git(directory, *args):
    # Never inherit another checkout's index, object database or hooks.
    executable = shutil.which('git')
    require(executable, 'Git is required for repository tasks.')
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1')
    try:
        proc = subprocess.run(
            [executable, '-c', 'core.hooksPath=' + os.devnull,
             '-c', 'core.fsmonitor=false', '-c', 'submodule.recurse=false',
             '-C', str(directory), *args], env=env, timeout=90, stdin=subprocess.DEVNULL,
            capture_output=True)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise WorkspaceError('Local Git operation interrupted. Inspect the checkout.') from exc
    require(proc.returncode == 0, 'Git could not verify or prepare the task checkout. Check the repository and Git worktree list.')
    return os.fsdecode(proc.stdout).rstrip('\r\n')


def identity(path):
    top = Path(git(path, 'rev-parse', '--show-toplevel')).resolve(strict=True)
    require(top == path, 'Choose the root of a local Git checkout.')
    return Path(git(path, 'rev-parse', '--path-format=absolute', '--git-common-dir')).resolve(strict=True)


def repository(repo):
    require(isinstance(repo, str) and repo and not any(ord(c) < 32 for c in repo)
            and Path(repo).is_absolute() and not repo.startswith(('//', chr(92)*2)),
            'Use an absolute path to a trusted local Git checkout.')
    try:
        return str(Path(repo).resolve(strict=True))
    except (OSError, RuntimeError) as exc:
        raise WorkspaceError('Repository unavailable.') from exc


def pin(db, data, tid, repo):
    """Reserve a stable slot with the task. A duplicate ID never repins HEAD."""
    try:
        root = Path(repo).resolve(strict=True)
        common = identity(root)
        queue = data.resolve(strict=True)
        require(not (queue.is_relative_to(root) or root.is_relative_to(queue)
                     or queue.is_relative_to(common)), 'Keep the queue separate from the repository.')
        base = git(root, 'rev-parse', '--verify', 'HEAD^{commit}')
        require(re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', base), 'Expected a local commit.')
    except (OSError, RuntimeError) as exc:
        raise WorkspaceError('Repository unavailable.') from exc
    db.execute("""CREATE TABLE IF NOT EXISTS task_worktrees(
        task TEXT PRIMARY KEY, source TEXT NOT NULL, common_dir TEXT NOT NULL,
        base TEXT NOT NULL, slot TEXT UNIQUE NOT NULL, state TEXT NOT NULL)""")
    db.execute("INSERT INTO task_worktrees VALUES (?,?,?,?,?,'planned')",
               (tid, str(root), str(common), base, uuid.uuid4().hex))


def lookup(db, tid):
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='task_worktrees'").fetchone():
        return db.execute('SELECT * FROM task_worktrees WHERE task=?', (tid,)).fetchone()


def binding(db, tid, meta):
    record = lookup(db, tid)
    if record is None and 'repo' not in meta:
        return None
    require(record and meta.get('repo') == record['source'], 'Repository binding changed.')
    return [record[k] for k in ('source', 'common_dir', 'base', 'slot')]


def locations(data, row):
    slot = row['slot']
    require(re.fullmatch('[a-f0-9]{32}', slot), 'Invalid worktree identity.')
    parent = data.resolve(strict=True) / 'worktrees'
    path = parent / slot
    for item in (parent, path):
        require(not item.is_symlink() and item.resolve() == item, 'Workspace path changed.')
    return path, 'always-on/' + slot


def verify(row, path, branch):
    require(path.is_dir() and (path/'.git').is_file() and not (path/'.git').is_symlink(),
            'Task checkout missing or replaced. Restore the original worktree.')
    common = Path(row['common_dir'])
    require(identity(path) == common, 'Task repository changed.')
    private = Path(git(path, 'rev-parse', '--absolute-git-dir')).resolve(strict=True)
    require(private.parent == common/'worktrees', 'Unexpected Git administration directory.')
    pointer = (private/'gitdir').read_bytes().rstrip(b'\r\n')
    require((private/os.fsdecode(pointer)).resolve(strict=True) == path/'.git',
            'Worktree registration changed.')
    require(git(path, 'symbolic-ref', 'HEAD') == 'refs/heads/' + branch,
            'Task branch changed. Check the worktree before continuing.')
    git(path, 'merge-base', '--is-ancestor', row['base'], 'HEAD')


def prepare(q, tid, lease, meta):
    """Called under the worker lock, before marking a step as dispatched."""
    with q.db() as db:
        db.execute('BEGIN IMMEDIATE')
        require(db.execute("SELECT 1 FROM tasks WHERE id=? AND lease=? AND status='running'",
                           (tid, lease)).fetchone(), 'Task owner changed.')
        binding(db, tid, meta)
        row = lookup(db, tid)
        require(row['state'] in ('planned', 'creating', 'ready'), 'Checkout unavailable.')
        if row['state'] == 'planned':
            db.execute("UPDATE task_worktrees SET state='creating' WHERE task=?", (tid,))
    path, branch = locations(q.DATA, row)
    source = Path(row['source'])
    require(identity(source) == Path(row['common_dir']), 'Source repository changed.')
    if row['state'] == 'planned':
        require(not path.exists(), 'Reserved path already exists.')
    if row['state'] != 'ready' and not path.exists():
        path.parent.mkdir(mode=0o700, exist_ok=True)
        git(source, 'worktree', 'add', '-b', branch, '--', str(path), row['base'])
    verify(row, path, branch)
    if row['state'] != 'ready':
        # A crash during checkout can leave a partial directory. Never reset it.
        require(git(path, 'rev-parse', 'HEAD') == row['base'] and not dirty(path),
                'Incomplete checkout. Inspect the reserved directory before resuming.')
        with q.db() as db:
            db.execute('BEGIN IMMEDIATE')
            cursor = db.execute("UPDATE task_worktrees SET state='ready' WHERE task=? AND state='creating'",
                                (tid,))
            require(cursor.rowcount == 1, 'Worktree registration changed.')
            q.record(db, tid, 'worktree_ready')
    return path


def dirty(path):
    # Git status can hide edits to assume-unchanged or sparse paths.
    flags = git(path, 'ls-files', '-v', '-z').split('\0')
    if any(entry and entry[0] != 'H' for entry in flags):
        return True
    return bool(git(path, 'status', '--porcelain=v1', '-z', '--ignored',
                    '--untracked-files=all', '--ignore-submodules=none'))


def annotate(db, tasks):
    # No absolute paths in queue snapshots, exports or notifications.
    states = dict(db.execute('SELECT task,state FROM task_worktrees'))
    for task in tasks:
        if task['id'] in states:
            task['worktree_state'] = states[task['id']]


def inspect(q, tid):
    with q.db() as db:
        row = lookup(db, tid)
        require(row, 'No task worktree.')
    path, branch = locations(q.DATA, row)
    info = dict(state=row['state'], branch=branch, base=row['base'], path=str(path))
    if row['state'] == 'ready':
        verify(row, path, branch)
        info.update(dirty=dirty(path), head=git(path, 'rev-parse', 'HEAD'))
    return info


def remove_clean(q, tid):
    """Manual, terminal-only. Never force removal, prune, delete a branch or merge."""
    from desktop_resume import ownership
    with ownership(q.DATA) as owned:
        require(owned, 'An execution is active.')
        with q.db() as db:
            db.execute('BEGIN IMMEDIATE')
            row = lookup(db, tid)
            require(row and row['state'] == 'ready', 'No active worktree to remove.')
            require(db.execute("SELECT 1 FROM tasks WHERE id=? AND status IN ('done','cancelled')",
                               (tid,)).fetchone(), 'Only completed or cancelled tasks are eligible.')
            path, branch = locations(q.DATA, row)
            verify(row, path, branch)
            require(not dirty(path), 'Keep this worktree. It contains local changes or ignored files.')
            require(identity(Path(row['source'])) == Path(row['common_dir']), 'Source repository changed.')
            git(row['source'], 'worktree', 'remove', '--', str(path))
            db.execute("UPDATE task_worktrees SET state='removed' WHERE task=?", (tid,))
            q.record(db, tid, 'worktree_removed_branch_retained')
    return dict(state='removed', branch=branch)
