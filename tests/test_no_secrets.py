from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_OWNER_ID = "118882030116274176"
SKIP_PARTS = {".git", ".venv", "venv", "__pycache__", ".ruff_cache", ".pytest_cache", ".mypy_cache"}
TEXT_SUFFIXES = {".py", ".md", ".yml", ".yaml", ".txt", ".toml", ".example", ".json"}


def test_real_owner_id_is_not_committed() -> None:
    hits: list[str] = []
    for path in REPO_ROOT.rglob("*"):
        if any(part in SKIP_PARTS for part in path.parts):
            continue
        if path.resolve() == Path(__file__).resolve():
            continue
        if not path.is_file():
            continue
        if path.suffix not in TEXT_SUFFIXES and path.name not in {".env.example", "Dockerfile"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if FORBIDDEN_OWNER_ID in text:
            hits.append(str(path.relative_to(REPO_ROOT)))
    assert hits == [], f"Hardcoded owner ID found in: {hits}"
