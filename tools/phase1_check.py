"""Phase 1 check: the recon notes still hold against the dump. Unpacks, parses every script, re-surveys strings and graphics."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# each group needs only the groups before it, so its commands run side by side
for group in (("check_rom.py", "unpack.py"), ("gava.py check", "codestr.py", "tex.py list"), ("gfx_survey.py",)):
    runs = [(c, subprocess.Popen([sys.executable, "-X", "utf8", *f"tools/{c}".split()], cwd=ROOT)) for c in group]
    failed = [c for c, p in runs if p.wait()]
    if failed:
        sys.exit(f"FAILED: {', '.join(failed)}")

# text strings per section, as docs/re/strings.md lists them
found = {}
for line in (ROOT / "work" / "codestr.tsv").read_text(encoding="utf-8").splitlines()[1:]:
    sec, _, enc, _, refs, _ = line.split("\t")
    if refs != "-":
        found[sec, enc] = found.get((sec, enc), 0) + 1
want = {("arm9", "sjis"): 1026, ("arm9", "utf16"): 2, ("ov000", "sjis"): 4, ("ov001", "utf16"): 27, ("ov002", "sjis"): 13,
        ("ov002", "utf16"): 6, ("ov003", "sjis"): 1, ("ov004", "sjis"): 6, ("ov004", "utf16"): 1, ("ov005", "sjis"): 1,
        ("ov005", "utf16"): 19, ("ov006", "sjis"): 7, ("ov014", "sjis"): 6, ("ov021", "sjis"): 2, ("ov023", "sjis"): 10,
        ("ov024", "sjis"): 2}
if found != want:
    sys.exit(f"FAILED: strings differ from docs/re/strings.md: {sorted(set(found.items()) ^ set(want.items()))}")
print("phase 1 ok")
