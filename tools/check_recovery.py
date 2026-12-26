"""Offline recovery checks. Run on Windows with the usual Python environment."""
import os
from pathlib import Path
import sys
import tempfile
import unittest


def main():
    print("Platform", sys.platform, sys.version.split()[0], flush=True)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with tempfile.TemporaryDirectory() as root:
        os.environ.update(ALWAYS_ON_DATA_DIR=str(Path(root)/'data'),
                          ALWAYS_ON_CONFIG=str(Path(root)/'config.json'))
        suite = unittest.defaultTestLoader.loadTestsFromNames(
            ['tests.test_task_worktree', 'tests.test_runner_resume', 'tests.test_setup'])
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())
