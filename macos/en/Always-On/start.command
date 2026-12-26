#!/bin/sh
set -eu
if [ "$(uname -s)" != Darwin ]; then
  echo 'Always On for macOS only. Use the separate Windows ZIP.' >&2
  exit 1
fi
cd "$(dirname "$0")"
for py in .venv/bin/python python3.12 python3.13 python3 python3.11 "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3.12"; do
  if "$py" -I -c 'import sys;sys.exit(sys.version_info < (3,11))' 2>/dev/null; then
    exec "$py" -IB -X utf8 install.py --desktop "$@"
  fi
done
if command -v uv >/dev/null; then exec uv run --no-project --python 3.12 install.py --desktop "$@"; fi
echo 'Always On requires Python 3.11+ or uv.'
exit 1
