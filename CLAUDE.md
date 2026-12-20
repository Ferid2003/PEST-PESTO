@AGENTS.md

## Claude Code specifics
- `/route <request>` (skill in `.claude/skills/route/`) picks the right role and can start it as a subagent.
- Role subagents are in `.claude/agents/` and are generated from `Docs/Agents/` by `python tools/sync_agents.py`. Edit `Docs/Agents/`, never the generated files.
- Editor work runs through a Remote Control session on the owner's Windows PC, where the Unreal MCP server and Epic's Unreal Engine skills plugin are available. Cloud sessions can't reach the editor.
- Project memory (if your session has it) holds the owner's preferences and pointers. Repo facts belong in `Docs/`, not in memory.
