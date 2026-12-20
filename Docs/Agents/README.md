# Role agents

Each file here is one specialist role. A role says **what to read first** (only the files that role needs), what it may change, and when its work is done. This keeps each session's context small.

The files are plain Markdown, so every tool can use them:

| Tool | How to start a role |
| --- | --- |
| Claude Code | Subagents in `.claude/agents/` (generated from these files). Ask "use the debugger agent to ..." or run `/agents`. |
| Cursor | Rules in `.cursor/rules/` (generated). Mention `@debugger` or let Cursor pick the rule from its description. |
| Codex, Gemini CLI, Copilot, other repo-aware agents | Say: "Act as the role in `Docs/Agents/debugger.md`." They already load `AGENTS.md`. |
| ChatGPT or any chat-only LLM | Run `python tools/agent_context.py debugger --system Farm` and upload or paste the file it writes to `build/agent_context/`. |

| Role | File | Use it for |
| --- | --- | --- |
| Feature developer | [feature-dev.md](feature-dev.md) | Building or changing a gameplay feature in Unreal |
| Debugger | [debugger.md](debugger.md) | Reproducing and fixing a bug |
| Level and terrain | [level-terrain.md](level-terrain.md) | Layout, terrain, backdrop, foliage, lighting, World Partition |
| Animation and rigging | [animation-rigging.md](animation-rigging.md) | Rigs, skeletons, animations, first-person hands |
| Asset artist | [asset-artist.md](asset-artist.md) | Blender models, materials, textures, sounds, importing to Unreal |
| UI and UX | [ui-ux.md](ui-ux.md) | HUD, menus, inventory, prompts, accessibility |
| Game designer | [game-design.md](game-design.md) | Design changes, the decisions log, keeping docs in sync |

## Not sure which role?
[`ROUTING.md`](ROUTING.md) is the router: rules, an ownership table and worked examples. Call it with `/route <request>` in Claude Code, `@route` in Cursor, or tell any other LLM "Route this using `Docs/Agents/ROUTING.md`: <request>". It names a lead role, helpers, a 5-line brief and how to start them.

## Editing roles
Edit the files in this folder only. Then run `python tools/sync_agents.py` to regenerate `.claude/agents/`, `.claude/skills/route/` and `.cursor/rules/`. When a role is added or its scope changes, update `ROUTING.md` too. Front matter fields:
- `name`, `description` (one line, when to use this role)
- `read_first`: files every session of this role reads
- `globs`: paths this role usually works in (used by Cursor)
