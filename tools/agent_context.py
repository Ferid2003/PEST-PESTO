"""Bundle the docs one role needs into a single Markdown file for chat-only LLMs
(ChatGPT, Claude.ai chat, Gemini web) that can't read the repo.

Usage:
  python tools/agent_context.py <role> [--system Farm] [--system Combat] [--extra path.md]
  python tools/agent_context.py --list

Writes build/agent_context/<role>[-systems].md and prints its size.
"""
import argparse
import sys
from _roles import ROOT, load_roles

SYSTEMS_DIR = ROOT / "Docs" / "Systems"


def main() -> int:
    roles = {r["name"]: r for r in load_roles()}
    ap = argparse.ArgumentParser()
    ap.add_argument("role", nargs="?", choices=sorted(roles))
    ap.add_argument("--system", action="append", default=[], help="Docs/Systems file name without .md")
    ap.add_argument("--extra", action="append", default=[], help="any other repo file to include")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list or not a.role:
        for name, r in sorted(roles.items()):
            print(f"{name:18} {r['description']}")
        print("systems:", ", ".join(p.stem for p in sorted(SYSTEMS_DIR.glob('*.md')) if p.stem != "README"))
        return 0
    role = roles[a.role]
    files = ["AGENTS.md", role["path"].relative_to(ROOT).as_posix(), *role["read_first"]]
    files += [f"Docs/Systems/{s}.md" for s in a.system] + a.extra
    seen, parts = set(), []
    for f in files:
        if f in seen:
            continue
        seen.add(f)
        p = ROOT / f
        if not p.is_file():
            print(f"missing: {f}", file=sys.stderr)
            return 1
        parts.append(f"\n\n<!-- FILE: {f} -->\n\n" + p.read_text(encoding="utf-8"))
    intro = (f"# Pest & Pesto context bundle: {a.role}\n\nYou are working as the {a.role} role on the "
             "Pest & Pesto game. The files below are copies from the repo. You can't see other files; "
             "ask for any you need by path.\n")
    out = ROOT / "build" / "agent_context" / (a.role + "".join(f"-{s}" for s in a.system) + ".md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(intro + "".join(parts), encoding="utf-8", newline="\n")
    print(f"{out.relative_to(ROOT)}  ({out.stat().st_size // 1024} KB, {len(seen)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
