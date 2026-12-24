# 01 — World and co-op

## Maps
| Map | Type | Contents |
|---|---|---|
| `L_Valley` | Persistent, World Partition, streamed | Trattoria (dining room, terrace, kitchen, pantry, cellar), homestead, farm fields (bought parcel by parcel), animal pens, beehives, orchard, vineyard, village lane with the supplier stall, Blight portal site. |
| `L_Arena_Cellar` | Separate combat map | First arena: flooded wine cellar caves under the valley. Starter arena. |
| `L_Arena_Bastion` | Separate combat map (in work) | Ruined gothic fortress, Doom-like. Reached through the portal in the valley's ruined chapel. |
| `L_Arena_Rotfield` | Separate combat map (later) | Night-mirror of the farm, rotten crops, fog. |
| `L_Arena_Hive` | Separate combat map (later) | Organic Blight nest; the boss arena. |

Travel to an arena: all players in the party stand in the portal ring and hold *Interact* (ready check).
The host does a seamless travel to the arena map; the valley state is saved first. On wave clear, wipe, or
retreat, everyone travels back to `L_Valley`.

## Day/night
- `BP_TimeOfDay` (on GameState, replicated) drives sun angle, sky and the restaurant open/closed state.
- Placeholder: 1 in-game hour = 1 real minute. Server-authoritative clock; clients interpolate.
- Night lighting turns the valley cold and blue; the portal glows violet with drifting spores.

## Co-op networking (listen server, up to 4)
- Host = listen server. The game is for playing with friends, and no Steam release is planned ([D-42](../DECISIONS.md)). How friends connect over the internet is still open; LAN for tests.
- **Server-authoritative**: inventory, bank, crop/animal timers, orders, cooking progress, enemy AI, damage.
- **Client-predicted**: movement, weapon firing visuals, recoil, hit markers (confirmed by server; rollback if rejected).
- Interactions go through one replicated interface `IInteractable` (`CanInteract`, `Interact`, `GetPrompt`), called by server RPC.
- Late join: a new player joins the current day with the shared bank and the current world state.
- If the host leaves, the session ends and saves (no host migration in v1).

## Persistence
One save per team world (stored by the host): `SG_TeamWorld`
- Bank balance, ledger, unlocked upgrades and their levels, owned power-ups.
- Every plot (crop, stage, timer, legendary flag), every animal (species, stage, timers, happiness, legendary flag).
- Pantry inventory, recipes unlocked, restaurant rating, decorations.
- Combat: Essence, highest wave per arena, unlocked guns and attachments, cosmetics.
- Per-player profile (local): skins equipped, personal achievements, settings.

## Player
- First-person `BP_PestCharacter`, true-FP body (arms + legs visible). Third-person mesh for others.
- Day: hands hold a tool or carried item (one carried item at a time + a 9-slot hotbar).
- Night (arena): weapons replace tools; the hotbar becomes 2 weapon slots + grenade + heal.
- Base stats: 100 health, 50 shield in arena; walk 450 cm/s, sprint 650 cm/s, slide, mantle (arena only).
