"""check.py: the repo's one-command check (tests, and that all English fits its box; the text lint joins in phase 6). The pre-commit hook runs this."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    # One process per test file, all at once: they share nothing.
    runs = [subprocess.Popen([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(f)], cwd=ROOT,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for f in sorted((ROOT / "tests").glob("test_*.py"))]
    runs.append(subprocess.Popen([sys.executable, "-X", "utf8", str(ROOT / "tools/fit.py")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT))
    for run in runs:
        sys.stdout.buffer.write(run.communicate()[0])
    sys.exit(not runs or any(run.returncode for run in runs))
