"""One-command check: every test under tests/, plus batches.py check once the script exists. Exit 1 on any failure.
The steps don't depend on each other, so they run side by side, one pytest per file."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

steps = [["-m", "pytest", "-q", "--tb=short", f"tests/{p.name}"] for p in sorted((ROOT / "tests").glob("test_*.py"))]
if (ROOT / "tools" / "batches.py").is_file() and (ROOT / "script").is_dir():
    steps.append(["tools/batches.py", "check"])

runs = [subprocess.Popen([sys.executable, "-X", "utf8", *s], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for s in steps]
failed = []
for step, run in zip(steps, runs):
    print(run.communicate()[0].decode("utf-8", "replace"), end="")
    if run.returncode:
        failed.append(" ".join(step))
if failed or not steps:
    sys.exit(f"FAILED: {', '.join(failed) or 'no steps'}")
print("check ok")
