"""review.py: the independent review of the text: one reviewer per chapter of docs/synopsis.md, four at a time.

    python -X utf8 tools/review.py          review each chapter without a current verdict (work/qa/story/reports, verdicts)

Regenerates the chapter files first; a chapter whose text changed loses its verdict. Minor findings go to docs/polish.md.
The gate: python -X utf8 tools/skill.py qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"
AGENT = "claude:claude-opus-5-6:high"  # docs/decisions.md D8
PROMPT = "Read docs/story-reviewer-brief.md and follow it for the chapter file {}. Your final message is the whole report."


def skill(*args, **kw):
    return subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), *map(str, args)], cwd=ROOT, encoding="utf-8", **kw)


def review(chapter):
    report = STORY / "reports" / f"{chapter}.md"
    run = skill("review_agent.py", AGENT, "--out", report, input=PROMPT.format(f"work/qa/story/chapters/{chapter}.txt"), capture_output=True)
    if run.returncode:
        return f"{chapter}: review failed: {run.stderr[-300:]}"
    run = skill("qa_gate.py", "verdict", report, STORY / "verdicts" / f"{chapter}.tsv", "--polish", ROOT / "docs/polish.md", capture_output=True)
    return f"{chapter}: {(run.stdout + run.stderr).strip()}"


if __name__ == "__main__":
    for d in ("reports", "verdicts"):
        (STORY / d).mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/batches.py"), "chapters"], cwd=ROOT, check=True)
    skill("qa_gate.py", "init", STORY / "manifest.tsv", STORY / "chapters", "--glob", "*.txt", check=True)
    todo = skill("qa_gate.py", "todo", STORY / "manifest.tsv", STORY / "verdicts", "--size", 1, capture_output=True).stdout
    chapters = [p.stem for p in sorted((STORY / "chapters").glob("*.txt")) if p.stem in todo]
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(review, chapters):
            print(line, flush=True)
