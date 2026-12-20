"""Check that docs kept up with the change on this branch. Run before every push:

    python tools/check_docs.py [--base origin/main] [--strict]

Errors (exit 1): broken relative links in docs, generated agent adapters or the content
index out of date. Warnings (exit 1 only with --strict): files changed in an area whose
docs did not change, following Docs/CHANGE_MAP.md. Warnings are hints; read the map.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _roles import ROOT  # noqa: E402
import gen_content_index  # noqa: E402
import sync_agents  # noqa: E402

DOC_GLOBS = ["*.md", "Docs/**/*.md", "Unreal/*.md", ".claude/**/*.md", ".cursor/rules/*.mdc"]
LINK = re.compile(r"\]\(([^)\s]+)\)")

# (changed path prefix, docs that should change too, message) - mirrors Docs/CHANGE_MAP.md
RULES = [
    ("Unreal/Content/", ["Docs/Systems/"], "Unreal content changed: update the system doc (How it works / Data / Changes)."),
    ("Unreal/Config/", ["Docs/Systems/", "Unreal/AGENTS.md", "Unreal/README.md"], "Unreal config changed: update the system doc or Unreal/AGENTS.md."),
    ("Art/Blender/", ["Art/Blender/"], None),  # handled below: README or ASSET_LIST
    ("Docs/DECISIONS.md", ["Docs/GDD", "Docs/Design/", "Docs/Systems/", "Docs/Agents/", "AGENTS.md", "Docs/Tools.md", "Docs/Workflow.md"],
     "A decision was logged but no other doc changed: update every doc that states the old behaviour."),
    ("Docs/Design/ArtDirection", ["Docs/DECISIONS.md"], "Art direction changed without a decision row in Docs/DECISIONS.md."),
    ("Docs/Agents/", ["Docs/Agents/ROUTING.md", "Docs/Agents/README.md"], "A role changed: check Docs/Agents/ROUTING.md and README.md still describe it."),
]


def changed_files(base: str) -> list[str]:
    def git(*a):
        r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
        return r.stdout.split() if r.returncode == 0 else []
    files = set(git("diff", "--name-only", f"{base}...HEAD"))
    files |= set(git("diff", "--name-only", "HEAD"))          # unstaged + staged
    files |= set(git("ls-files", "--others", "--exclude-standard"))
    return sorted(files)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    errors, warnings = [], []

    for pattern in DOC_GLOBS:
        for f in ROOT.glob(pattern):
            if "build" in f.parts:
                continue
            for m in LINK.finditer(f.read_text(encoding="utf-8")):
                target = m.group(1)
                if target.startswith(("http:", "https:", "#", "mailto:")):
                    continue
                if not (f.parent / target.split("#")[0]).exists():
                    errors.append(f"broken link in {f.relative_to(ROOT)}: {target}")

    stale = [p for p, c in sync_agents.outputs().items() if not p.exists() or p.read_text(encoding="utf-8") != c]
    errors += [f"out of date (run tools/sync_agents.py): {p.relative_to(ROOT)}" for p in stale]

    idx = gen_content_index.OUT
    if not idx.exists() or idx.read_text(encoding="utf-8") != gen_content_index.build():
        errors.append("Docs/Generated/CONTENT_INDEX.md is out of date (run tools/gen_content_index.py)")

    changed = changed_files(a.base)
    for prefix, needs, msg in RULES:
        hit = [f for f in changed if f.startswith(prefix)]
        if not hit:
            continue
        if prefix == "Art/Blender/":
            assets = [f for f in hit if f.endswith((".blend", ".glb", ".fbx", ".py"))]
            docs = [f for f in hit if f.endswith(".md")]
            if assets and not docs:
                warnings.append("Blender assets changed: update the asset folder README or Art/Blender/ASSET_LIST.md.")
            continue
        # A need satisfied by a file outside the trigger set, or by an exact file listed in needs.
        if not any(f.startswith(n) and (f not in hit or n.endswith(".md")) for f in changed for n in needs):
            warnings.append(msg)

    for e in errors:
        print("ERROR  ", e)
    for w in warnings:
        print("WARNING", w)
    print(f"{len(changed)} changed files vs {a.base}; {len(errors)} errors, {len(warnings)} warnings. See Docs/CHANGE_MAP.md.")
    return 1 if errors or (a.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
