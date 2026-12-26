"""CLI entry point for a checkout of always-on."""
import os
import sys
if sys.platform != 'darwin':
    raise SystemExit('Always On for macOS only. Use the separate Windows ZIP.')
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

if __name__ == "__main__" and PYTHON.is_file() and Path(sys.prefix).resolve() != PYTHON.parent.parent.resolve():
    import subprocess
    try:
        sys.exit(subprocess.call([str(PYTHON), "-B", "-X", "utf8", "-m", "always_on", *sys.argv[1:]], cwd=ROOT))
    except KeyboardInterrupt:
        sys.exit(130)

sys.path.insert(0, str(ROOT / "app"))
from cli import main, run_one

if __name__ == "__main__":
    main()
