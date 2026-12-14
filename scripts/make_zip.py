"""Build careercopilot.zip without caches, databases, logs or secrets."""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache"}
SKIP_NAMES = {".env", ".server.json"}
SKIP_SUFFIXES = {".log", ".zip", ".pyc", ".db"}

with zipfile.ZipFile(ROOT / "careercopilot.zip", "w", zipfile.ZIP_DEFLATED) as bundle:
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if not path.is_file() or SKIP_DIRS.intersection(rel.parts):
            continue
        if rel.parts[:2] == ("backend", "data"):
            continue
        if rel.name in SKIP_NAMES or path.suffix in SKIP_SUFFIXES:
            continue
        bundle.write(path, Path("careercopilot") / rel)
print("Wrote careercopilot.zip")
