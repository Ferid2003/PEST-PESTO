# 03 — Kitchen and restaurant

## Starter menu (8 dishes, all from existing crops, animal products and pantry basics)
Pantry basics (salt, pepper, water, sugar, yeast) are free and infinite. Prices are placeholders.
Most dishes already have meshes (`Art/Blender/Dishes`, `Art/Blender/Restaurant`).

| # | Dish | Ingredients | Station steps | Base price | Unlock |
|---|---|---|---|---:|---|
| 1 | Bruschetta | Flour, Tomato, Garlic, Olive oil | Board: chop tomato + garlic → Oven: bake bread → Plating | 12 | start |
| 2 | Caprese salad | Tomato, Mozzarella, Basil, Olive oil | Board: slice tomato + mozzarella → Plating | 14 | start |
| 3 | Tomato soup | Tomato ×2, Onion, Garlic | Board: chop → Stove (pot) → Plating (bowl) | 14 | start |
| 4 | Herb omelette | Egg ×2, Basil, Butter | Stove (pan) → Plating | 13 | start |
| 5 | Pesto spaghetti | Flour, Egg, Basil ×2, Garlic, Pecorino, Olive oil | Mortar: pesto → Stove: pasta → Plating | 22 | Restaurant lv 2 |
| 6 | Pizza margherita | Flour, Tomato, Mozzarella, Basil | Board: dough + sauce → Oven → Plating (board) | 24 | Restaurant lv 2 |
| 7 | Mushroom risotto | Rice, Mushroom, Onion, Butter, Pecorino | Board → Stove (pot, stir) → Plating | 26 | Restaurant lv 3 |
| 8 | Lemon tart | Flour, Butter, Egg, Lemon, Honey | Board: pastry → Oven → Plating (side plate) | 18 | Restaurant lv 3 |

Later dishes with meshes ready: Tiramisu (needs cocoa + coffee), plus wines from the vineyard (see the asset list).

## Kitchen stations
Every station has one **active slot** per level (level 1 = 1 job at a time). A player starts a job by placing the
ingredients and doing a short **interaction** (hold or minigame), then the station runs on a timer. Two players can
work on the same dish at different stations.

| Station | Interaction | Timer (lv 1) | Fail state |
|---|---|---:|---|
| Cutting board | Hold *Use* 2 s per ingredient (rhythmic chops) | — | none |
| Mortar | Hold + mouse circles, 3 s | — | none |
| Stove (pan / pot) | Place, then *Stir* once when prompted | 15 s | Burnt after +10 s idle → ruined (becomes Burnt Mess, bin it) |
| Oven | Place, wait | 20 s | Burnt after +10 s |
| Dairy station | Place milk | 40 s | none |
| Plating counter | Put finished parts on the right ceramic | 1 s | wrong plate = rejected |
| Pass (hand-off window) | Plated dish goes here; waiters pick up | — | dish cools after 60 s (−30% price) |
| Sink | Wash dirty plates, hold 1.5 s each | — | out of clean plates blocks plating |

The **Recipe book** (see concept) lists each dish with its steps. Stations show floating icons for "needs ingredient",
"cooking" (ring timer), "ready" (bell) and "burning" (red pulse).

## Customer flow
```
Spawn at lane → walk to door → (Host seats party OR auto-seat at free table after 15 s)
 → read menu (5 s) → ORANGE bubble "ready to order" → a player takes the order (interact)
 → BLUE bubble "waiting" + patience bar → dish placed on the table
 → GREEN bubble "served" → eat (20 s) → pay at table → leave → table dirty → bus the table
```
- Party size 1–4. Each guest orders one dish from the **current menu** (the team can toggle which unlocked dishes are on the menu).
- **Patience** (placeholder 90 s after ordering): pay scales with remaining patience. Patience 0 → guest leaves, rating −.
- **Pay** = base price × freshness (cooled −30%) × patience bonus (up to +20% tip) × restaurant multipliers.
- All pay goes straight into the **team bank**.
- **Restaurant rating** (1–5 stars): rolling average of served/left guests. Higher rating = more guests per hour.
- Spawn rate (placeholder): 1 party / 45 s at 1 star, 1 party / 20 s at 5 stars. Seats are capped by table count.

## Restaurant areas and tables
- Start: 4 two-seat tables in the dining room. Terrace and second room are upgrades.
- Tables need: clean, set (cutlery from the Utensils sets), and free. A dirty table blocks seating.

## Daily report (20:00)
Guests served / left, money earned, tips, best dish, rating change, Blight warning for tonight.
