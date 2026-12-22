"""Check candidate manifests. A published DSH index must pin a separate, immutable source commit."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = [
    'plugins/always/.antigravity-plugin/plugin.json',
    'plugins/always/.cursor-plugin/plugin.json',
    'plugins/always/.claude-plugin/plugin.json',
    'plugins/always/kimi.plugin.json',
    'plugins/always/.codebuddy-plugin/plugin.json',
    'plugins/always/.codex-plugin/plugin.json',
    'plugin/.codex-plugin/plugin.json',
]

def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--published-commit', help='Also verify the discovery index against the released source SHA')
    args = parser.parse_args()
    version = read('package.json')['version']
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:-rc\.\d+)?', version):
        raise SystemExit('Expected X.Y.Z or X.Y.Z-rc.N')
    versions = {path: read(path)['version'] for path in MANIFESTS}
    catalog = read('.codebuddy-plugin/marketplace.json')['plugins']
    versions['WorkBuddy catalog'] = next(p['version'] for p in catalog if p['name'] == 'always-on')
    health = (ROOT / 'app/server.py').read_text(encoding='utf-8')
    versions['health distribution'] = re.search(r"'distribution':'always-on ([^']+)'", health)[1]
    if args.published_commit:
        if not re.fullmatch('[0-9a-f]{40}', args.published_commit):
            raise SystemExit('Expected a full source commit')
        entries = read('docs/dsh-index.json')['plugins']
        bundle = next(p for p in entries if p['name'] == 'dsh-plugin-always-on')
        pins = [p['source']['commit'] for p in bundle['versions'] if p['version'] == version]
        if pins != [args.published_commit]:
            raise SystemExit('DSH release pin missing, duplicate or stale')
    mismatches = {k:v for k,v in versions.items() if v != version}
    if mismatches:
        raise SystemExit(f'Expected {version}, got {mismatches}')
    print('Aligned:', version, 'including DSH pin' if args.published_commit else '(published index excluded)')

if __name__ == '__main__':
    main()
