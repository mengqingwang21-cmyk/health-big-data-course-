"""Prepare a source-only archive. Never include weights or individual predictions."""
from pathlib import Path
import zipfile
import hashlib

ROOT = Path(__file__).resolve().parent
patterns = [
    ".github/workflows/*.yml",
    ".gitignore",
    "README.md",
    "requirements*.txt",
    "run.py",
    "package_source.py",
    "src/*.py",
    "tests/*.py",
    "configs/*.json",
    "docs/*.md",
    "reference/*.csv",
    "reference/*.json",
    "reference/supplement.png",
    "reference/supplement.pdf",
]
files = sorted(path for pattern in patterns for path in ROOT.glob(pattern))
target = ROOT / "dist/locbench-source.zip"
target.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
    for path in files:
        z.write(path, "locbench/" + path.relative_to(ROOT).as_posix())
print(len(files), "files", hashlib.sha256(target.read_bytes()).hexdigest())
