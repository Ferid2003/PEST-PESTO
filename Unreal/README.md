# Pest & Pesto: Unreal project

UE **5.9** project for Pest & Pesto. Agents: read [`../AGENTS.md`](../AGENTS.md) and [`AGENTS.md`](AGENTS.md).

## Open and play
1. Install Git LFS, then clone the repo so the `.uasset` and `.umap` files download.
2. Open `PestPesto.uproject` with Unreal Engine 5.9 and let shaders compile.
3. Open `Content/Valley/Maps/L_Valley` and press Play. That map is on the owner's PC only, because it uses licensed assets; without it, use the old `Content/Farm/Maps/FarmValley`. Use 2 players (Play > Number of Players, listen server) to test co-op.
4. The night arena is `Content/Combat/Maps/L_Arena_Bastion`, reached through the portal in the ruined chapel.

Controls, systems and test steps for each part of the game are in [`Docs/Systems/`](../Docs/Systems/README.md).

## Connect an AI tool to the editor
1. In the Output Log choose **Cmd** and run `ModelContextProtocol.StartServer`. The server listens on `http://127.0.0.1:8000/mcp` (local only, no authentication, so keep it on loopback).
2. Point your local tool at that URL. Codex reads `.codex/config.toml` in this folder; Claude Code and Cursor use their own MCP settings.
3. Stop it with `ModelContextProtocol.StopServer`. Tools running in the cloud or on another computer can't reach this address.

References: [Epic's Unreal MCP setup](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor), [Epic's Python scripting guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python).
