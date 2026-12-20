"""Shared parser for Docs/Agents/*.md front matter (no third-party deps)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = ROOT / "Docs" / "Agents"


def parse_role(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path} has no front matter")
    head, body = text[4:].split("\n---\n", 1)
    meta: dict = {"body": body.lstrip("\n"), "path": path}
    key = None
    for line in head.splitlines():
        if line.startswith("  - ") and key:
            meta.setdefault(key, []).append(line[4:].strip())
        elif ":" in line:
            key, value = line.split(":", 1)
            key, value = key.strip(), value.strip()
            meta[key] = value if value else []
    for field in ("name", "description"):
        if not meta.get(field):
            raise ValueError(f"{path} is missing '{field}'")
    meta.setdefault("read_first", [])
    return meta


def load_roles() -> list[dict]:
    return [parse_role(p) for p in sorted(AGENTS_DIR.glob("*.md")) if not p.stem.isupper()]  # README.md, ROUTING.md are not roles
