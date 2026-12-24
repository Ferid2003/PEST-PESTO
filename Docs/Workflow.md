# Workflow

The same scripts for every person, tool and model. The goal is to spend tokens on the feature, not on rediscovering the project.

## Context rule (all tools)
> Treat `Docs/RESOURCE_INDEX.md` as the baseline, not a cage. Before building, read only the 1 to 3 files or sections it points to for the task. Query the live editor only for what `Docs/Generated/CONTENT_INDEX.md` and the system doc don't answer. If a local resource is weak, or you know a better approach or a free tool, say so in one line before building.

Don't read whole large docs. `Docs/Design/LevelArchitecture.md` and `Tycoon_Economy.md` are long: open the heading you need.

## Feature script
1. **Brief.** 5 lines: goal, in scope, out of scope, acceptance test, systems touched. Ask the owner only if it changes the design.
2. **Load.** `AGENTS.md`, then `RESOURCE_INDEX.md`, then the 1 to 3 files it points to. Pick the role in `Docs/Agents/` that fits.
3. **Assets.** Check existing content and the approved libraries in `Docs/Tools.md` before making anything from scratch.
4. **Build.** Editor work in one session on the owner's PC. Repeatable steps go in re-runnable editor Python scripts. Blender assets come from scripts in `Art/Blender/Scripts/`.
5. **Verify.** Run the system doc's How to test (2 players for anything co-op). Attach a screenshot, clip or log line.
6. **Ship.** Copy changed Unreal content into `Unreal/` in the repo. One PR per feature. In the same PR, update every file [`CHANGE_MAP.md`](CHANGE_MAP.md) lists for the changes you made, run `python tools/gen_content_index.py`, then `python tools/check_docs.py` (0 errors). List the CHANGE_MAP rows you hit in the PR description.
7. **Log.** If the owner made a decision along the way, add a row to `Docs/DECISIONS.md`.

## Bug-fix script
1. The report gives a 3-line repro: what you did, what happened, what you expected. A screenshot helps.
2. Read only that system's doc and its entries in the content index.
3. Reproduce, find the cause, make the smallest fix, re-run the repro.
4. Batch small bugs in the same system into one session and one PR.
5. If the doc was wrong, fix it in the same PR. Run `python tools/check_docs.py` before pushing.

## Design-change script (add, change or remove a feature, rule or art style)
The full list of files per kind of change is in [`CHANGE_MAP.md`](CHANGE_MAP.md). In short:
1. Log the decision in `Docs/DECISIONS.md` (new row; mark any older row `Superseded by D-nn`).
2. Update the GDD page or `Docs/Design/` file. For a removed feature, delete its text.
3. In each affected `Docs/Systems/` file, add the gap to Known limits (or delete the section if the feature is removed from the build).
4. List the resulting build work in the PR description, so a feature or debugger session can pick it up.

## Sessions and machines
- **Editor work:** one session at a time controls the owner's Windows PC and Unreal (MCP at `http://127.0.0.1:8000/mcp`, started with `ModelContextProtocol.StartServer`). Two sessions on the editor at once have collided before.
- **Cloud or other machines:** Blender modeling, docs, design and research can run in parallel.
- **PC folder vs repo:** the live Unreal project on the PC is not a git checkout. After editor work, copy the changed files into `Unreal/` in the repo and open a PR on top of `main`.

## Pull requests
- Untested work goes up as a draft PR, no need to ask. It is merged only after a test in the game ([D-43](DECISIONS.md)).
- Branch per feature, one PR per feature or bug batch, merged by the owner unless they've said otherwise for that kind of work.
- The PR description lists: what changed, how it was tested (with proof), docs updated, follow-up work.
