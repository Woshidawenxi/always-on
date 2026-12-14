"""Export public usage metadata and local scheduler context; never export chat bodies."""
import re
import json
import sqlite3
import statistics
import tomllib
from contextlib import closing
from pathlib import Path
from event_scheduler import now, timestamp
from queue_config import load
from queue_profile import SITE
from wake_snapshot import build

ROOT = Path(__file__).resolve().parent


def usage_metadata(path):
    samples = []
    with Path(path).open(encoding='utf-8') as f:
        for line in f:
            if '"token_count"' not in line:
                continue
            event = json.loads(line)
            payload = event.get('payload', {})
            if event.get('type') != 'event_msg' or payload.get('type') != 'token_count':
                continue
            info = payload.get('info') or {}
            total = info.get('total_token_usage') or {}
            if not all(type(total.get(k)) is int for k in ('input_tokens','cached_input_tokens','output_tokens')):
                continue
            row = {k: total[k] for k in ('input_tokens','cached_input_tokens','output_tokens')}
            row['at'] = event.get('timestamp')
            if not samples or row['input_tokens'] != samples[-1]['input_tokens']:
                samples.append(row)
    if len(samples) < 2:
        return {'status': 'unknown', 'reason': 'Insufficient distinct public cumulative usage records'}
    rows = samples[-31:]
    deltas = []
    for previous, current in zip(rows, rows[1:]):
        delta = {k: current[k] - previous[k] for k in ('input_tokens','cached_input_tokens','output_tokens')}
        if all(v >= 0 for v in delta.values()) and delta['input_tokens'] > 0 and delta['cached_input_tokens'] <= delta['input_tokens']:
            delta.update(at=current['at'], cache_ratio=delta['cached_input_tokens'] / delta['input_tokens'])
            deltas.append(delta)
    if not deltas:
        return {'status': 'unknown'}
    inputs = sum(d['input_tokens'] for d in deltas)
    cached = sum(d['cached_input_tokens'] for d in deltas)
    return {'status': 'observed', 'scope': 'This chat, recent usage intervals; includes manual and automation work, not heartbeat-only.',
            'source': 'public event_msg/token_count numeric usage only', 'sample_intervals': len(deltas),
            'input_tokens': inputs, 'cached_input_tokens': cached, 'cache_ratio': cached / inputs,
            'latest': deltas[-1], 'samples': deltas,
            'limits': 'Usage counters are telemetry, not billing or plan-quota savings. No hidden reasoning text collected.'}


def durations(database):
    with closing(sqlite3.connect(database)) as c:
        rows = c.execute('SELECT task,at,event FROM events ORDER BY id').fetchall()
    starts, seconds = {}, []
    for task, at, event in rows:
        if event == 'claimed':
            starts[task] = at
        elif event in ('done','failed','waiting_quota','needs_review') and task in starts:
            elapsed = (timestamp(at) - timestamp(starts.pop(task))).total_seconds()
            if elapsed >= 0 and event == 'done':
                seconds.append(elapsed)
    return {'completed_attempts': len(seconds), 'median_minutes': statistics.median(seconds) / 60 if seconds else None,
            'scope': 'Whole-task claimed-to-done wall time only; includes idle/waiting, excludes unclosed phases. Not active compute time.'}


def main():
    if not SITE.get('automation'):raise ValueError('Explicit host configuration required')
    config = load()
    automation = Path.home() / '.codex/automations/codex/automation.toml'
    native = tomllib.loads(automation.read_text(encoding='utf-8'))
    packet = build(config['data_dir'], config['memory_workbench_dir'])
    thread=json.loads((Path(config['data_dir'])/'desktop-dispatch.json').read_bytes()).get('thread','')
    if not re.fullmatch(r'[a-fA-F0-9-]{32,36}',thread):raise ValueError('No configured thread')
    session=max((Path.home()/'.codex/sessions').glob('*/*/*/*'+thread+'.jsonl'),key=lambda p:p.stat().st_mtime)
    usage = usage_metadata(session)
    report = {'observed_at': now(), 'wake_packet': packet, 'usage': usage,
              'automation': {'prompt': native['prompt'], 'prompt_chars': len(native['prompt']), 'rrule': native['rrule']},
              'packet_chars': len(json.dumps(packet, ensure_ascii=False, separators=(',', ':'))),
              'skill_chars': len((ROOT/'plugin/skills/task-queue/SKILL.md').read_text(encoding='utf-8')),
              'durations': durations(config['data_dir']/'queue.sqlite3')}
    (config['data_dir']/'context-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    template = (ROOT/'context-report.template.html').read_text(encoding='utf-8')
    payload = json.dumps(report, ensure_ascii=False).replace('<', '\\u003c')
    (ROOT/'CONTEXT.html').write_text(template.replace('__REPORT_DATA__', payload), encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('observed_at','packet_chars','skill_chars','durations')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
