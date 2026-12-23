"""check.py: the repo's one-command check (tests, text lint, and that all English fits its box). The pre-commit hook runs this."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    # One process per test file and tool, all at once: they share nothing.
    jobs = [["-m", "pytest", "-q", "-p", "no:cacheprovider", str(f)] for f in sorted((ROOT / "tests").glob("test_*.py"))]
    jobs += [[str(ROOT / "tools/fit.py")], [str(ROOT / "tools/batches.py"), "lint"]]
    runs = [subprocess.Popen([sys.executable, "-X", "utf8", *job], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for job in jobs]
    for run in runs:
        sys.stdout.buffer.write(run.communicate()[0])
    sys.exit(any(run.returncode for run in runs))
