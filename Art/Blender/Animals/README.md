# Farm animals: tracking list

Animals are **never slaughtered**. Each one grows through its stages, and only the final
(producing) adult gives products, on a timer. When a product is collected the adult may swap to a
"just harvested" look (like the shorn sheep) until its timer refills.

Built with `Scripts/animals.py` (headless Blender Python), same conventions as the crops and
kitchen props: metres, Z up, **facing +X** (Unreal forward), pivot at the bottom centre between the
hooves/feet, flat PBR palette materials (`M_Animal_*`, `M_Food_*`), `.blend` + `.glb` + `.fbx` per
asset, previews in `<Animal>/Previews/` with a labelled `sheet.png`.

```bash
python Scripts/animals.py sheep Animals          # build, export and render the sheep set
python Scripts/crop_sheet.py Animals/Sheep       # labelled preview sheet
```

Status key: ✅ modelled · ⏳ next · ⬜ not started

The game uses the **Soft Ink** versions of all seven animals, built by `Scripts/softink/livestock.py` ([SoftInk/README](../SoftInk/README.md)). Same names, pivots, stages and facing (+X) as the models below. No meat props are in the set.

## Overview

| Animal | Growth stages | Timer products (from the adult) | Extra / processed | Model status |
|---|---|---|---|---|
| **Sheep** | Lamb → Juvenile → Adult | Wool (re-grows after shearing), Milk | Pecorino (from milk), Leg of lamb* | ✅ stages + shorn adult + 4 product items |
| **Cow** | Calf → Heifer → Adult | Milk | Butter, ricotta, mozzarella (from milk), Beef* | ✅ stages + 5 product items |
| **Goat** | Kid → Juvenile → Adult | Milk | Caprino (from milk), Goat meat* | ✅ stages + 3 product items |
| **Chicken** | Chick → Pullet → Hen | Eggs | Chicken meat* | ✅ stages + 3 product items |
| **Turkey** | Poult → Juvenile → Adult | Eggs (large) | Turkey meat* | ✅ stages + 2 product items |
| **Duck** | Duckling → Juvenile → Adult | Duck eggs, Feathers / down | Duck meat* | ✅ stages + 3 product items |
| **Bee** | Hive stages: Nucleus box → One-box colony → Full hive | Honey (jar), honeycomb frame, beeswax | Candle (from wax) | ✅ hive stages + bee + 3 product items |

\* **Meat items are modelled as food props only.** Since animals are not killed on the farm, the
game needs a non-lethal source for meat: for example buying it from a village butcher, a
market stall or a supplier delivery. Decide this before modelling more meat items.

## Sheep ✅

| Asset | What it is | Tris | Size (L × W × H) |
|---|---|---|---|
| `SM_Animal_Sheep_Stage01_Lamb` | Lamb: big head, long legs, thin bright fleece | 11,076 | 68 × 29 × 60 cm |
| `SM_Animal_Sheep_Stage02_Juvenile` | Half-grown, medium fleece, wool starting on the legs | 13,566 | 88 × 32 × 74 cm |
| `SM_Animal_Sheep_Stage03_Adult` | **Producing adult**, full puffy fleece | 16,476 | 113 × 44 × 92 cm |
| `SM_Animal_Sheep_Stage03_Shorn` | Same adult right after shearing; swap back to the full-fleece mesh when the wool timer finishes | 14,124 | 105 × 37 × 80 cm |
| `SM_Food_SheepWool` | Raw fleece rolled into a bundle, tied with twine | 6,716 | 36 × 16 × 15 cm |
| `SM_Food_SheepMilk` | 1 L glass bottle of sheep's milk, cork, twine, ivory label | 1,988 | 10 × 10 × 26 cm |
| `SM_Food_Pecorino` | Pecorino wheel with basket-weave rind and a wedge cut out (made from sheep's milk in the kitchen; pecorino also goes in the pesto) | 5,262 | 21 × 22 × 10 cm |
| `SM_Food_LambLeg` | Leg of lamb with fat cap and shank bone on butcher's paper (see the meat note above) | 4,138 | 56 × 43 × 14 cm |

Suggested timers (tuning placeholders): lamb → juvenile 1 day, juvenile → adult 2 days; wool every
3 days (adult shows the shorn mesh in between), milk every day.

### Rig notes (for when they need to move)
The sheep are **static meshes** for now. To animate them in UE they need to become skeletal meshes:
- Quadruped skeleton: root, pelvis, 3 spine, 2 neck, head, jaw, 2 ears, 2 tail, and per leg
  upper / lower / cannon / hoof (4 bones per leg).
- The legs are separate pieces pushed into the fleece and the head is a separate shell; for skinning,
  weight each leg rigidly to its bones and paint the fleece around the leg tops and neck smoothly.
  A retopo pass (or voxel remesh + shrinkwrap) gives cleaner deformation if they need big motions.
- The shorn and full-fleece adults share proportions and leg/head positions, so one skeleton and
  one set of animations can drive both.
- Idle grazing (head down), walk, sit/lie, and a "being sheared/milked" pose cover the farm needs.

## Cow ✅

| Asset | What it is | Tris | Size (L × W × H) |
|---|---|---|---|
| `SM_Animal_Cow_Stage01_Calf` | Calf: pale fawn, big head, long legs, no horns | 14,834 | 121 × 52 × 75 cm |
| `SM_Animal_Cow_Stage02_Heifer` | Young cow, budding horns | 15,022 | 169 × 62 × 104 cm |
| `SM_Animal_Cow_Stage03_Adult` | **Producing adult** dairy cow: fawn coat, cream muzzle, short horns, udder, leather collar with an antique-brass bell | 17,128 | 212 × 71 × 130 cm |
| `SM_Food_CowMilk` | 2 L sage-enamel milk can with brass lid and bail handle | 2,176 | 15 × 17 × 30 cm |
| `SM_Food_Butter` | Butter block on unfolded parchment, one slice cut off | 302 | 26 × 22 × 7 cm |
| `SM_Food_Ricotta` | Fresh ricotta turned out of its woven basket mould, basket beside it | 1,072 | 29 × 15 × 9 cm |
| `SM_Food_Mozzarella` | Two knotted mozzarella balls in a house bowl (cream with bottle-green rim) | 2,016 | 25 × 25 × 11 cm |
| `SM_Food_BeefSteak` | T-bone steak with a fat rim on butcher's paper (see the meat note) | 3,602 | 38 × 31 × 3 cm |

Suggested timers: calf → heifer 2 days, heifer → adult 3 days; milk every day. Butter, ricotta and
mozzarella are kitchen recipes made from the milk. Rig: same quadruped skeleton as the sheep plus a
4-bone tail and a bell bone on the collar; the udder can stay rigid on the pelvis.

## Goat ✅

| Asset | What it is | Tris | Size (L × W × H) |
|---|---|---|---|
| `SM_Animal_Goat_Stage01_Kid` | Kid: light chestnut, big head, no horns or beard | 14,116 | 81 × 33 × 52 cm |
| `SM_Animal_Goat_Stage02_Juvenile` | Half-grown, horn buds | 14,576 | 106 × 39 × 71 cm |
| `SM_Animal_Goat_Stage03_Adult` | **Producing adult** nanny goat: chestnut coat, swept-back horns, beard, flag tail, two-teat udder, collar with a brass bell | 17,610 | 130 × 44 × 95 cm |
| `SM_Food_GoatMilk` | Goat's milk in a terracotta jug with a pinched spout and a bottle-green band | 1,360 | 15 × 12 × 16 cm |
| `SM_Food_Caprino` | Three fresh caprino rounds (plain, herb-rolled, black pepper) on an oak board | 7,084 | 26 × 15 × 5 cm |
| `SM_Food_GoatChops` | Two goat chops with fat edge and rib bone on butcher's paper (see the meat note) | 2,044 | 35 × 24 × 2 cm |

Suggested timers: kid → juvenile 1 day, juvenile → adult 2 days; milk every day. Built with the cow's
body builder (`cow()` with the `GOAT` presets), so it takes the same quadruped skeleton as the cow.

## Chicken ✅

| Asset | What it is | Tris | Size (L × W × H) |
|---|---|---|---|
| `SM_Animal_Chicken_Stage01_Chick` | Chick: fluffy lemon-yellow down, big eyes | 2,006 | 11 × 6 × 8 cm |
| `SM_Animal_Chicken_Stage02_Pullet` | Young hen: light russet feathers, small comb | 9,122 | 25 × 11 × 21 cm |
| `SM_Animal_Chicken_Stage03_Hen` | **Producing** laying hen: russet feathers, dark tail tuft and wings, red comb and wattles | 10,454 | 41 × 18 × 34 cm |
| `SM_Food_ChickenEgg` | Single brown hen's egg | 1,224 | 6 × 4 × 4 cm |
| `SM_Food_EggBasket` | Wicker basket with a straw bed, six brown and cream eggs and an oak handle | 9,028 | 24 × 24 × 20 cm |
| `SM_Food_ChickenDrumsticks` | Two raw chicken drumsticks on butcher's paper (see the meat note) | 2,246 | 30 × 23 × 5 cm |

Suggested timers: chick → pullet 1 day, pullet → hen 1 day; one egg a day (the basket is the
inventory/stack version). Built with the shared `bird()` builder that the turkey and duck also use.
Rig: root, pelvis, 2 spine, 3 neck, head, 2 wing, tail, and 3 bones per leg (thigh, shank, foot).

## Turkey ✅

| Asset | What it is | Tris | Size (L × W × H) |
|---|---|---|---|
| `SM_Animal_Turkey_Stage01_Poult` | Poult: fluffy buff down, pink legs | 3,254 | 15 × 8 × 12 cm |
| `SM_Animal_Turkey_Stage02_Juvenile` | Half-grown: dark plumage, bronze wings, bare blue head, tail down | 10,138 | 41 × 19 × 34 cm |
| `SM_Animal_Turkey_Stage03_Adult` | **Producing adult** with tail fanned (bronze and dark feathers with cream tips), blue head, red snood and wattle | 16,184 | 63 × 88 × 81 cm |
| `SM_Food_TurkeyEgg` | Turkey egg: larger than a hen's, cream with brown speckles | 3,384 | 7 × 5 × 5 cm |
| `SM_Food_TurkeyLeg` | One big raw turkey drumstick on butcher's paper (see the meat note) | 1,142 | 48 × 36 × 7 cm |

Suggested timers: poult → juvenile 1 day, juvenile → adult 2 days; one egg every 2 days. Same bird
rig as the chicken plus a tail-fan bone (or a separate fanned/closed mesh swap) and a snood bone.

## Duck ✅

| Asset | What it is | Tris | Size (L × W × H) |
|---|---|---|---|
| `SM_Animal_Duck_Stage01_Duckling` | Duckling: fluffy yellow down, short orange bill | 2,856 | 12 × 6 × 9 cm |
| `SM_Animal_Duck_Stage02_Juvenile` | Half-grown: off-white feathers, full bill | 8,468 | 30 × 14 × 20 cm |
| `SM_Animal_Duck_Stage03_Adult` | **Producing adult** white duck, orange bill and webbed feet | 8,478 | 45 × 22 × 30 cm |
| `SM_Food_DuckEgg` | Duck egg, pale green-white shell | 1,224 | 6 × 5 × 5 cm |
| `SM_Food_DuckDown` | Linen pouch of down tied with twine, feathers spilling out, two loose feathers | 5,058 | 24 × 17 × 20 cm |
| `SM_Food_DuckBreast` | Duck breast with a diamond-scored skin cap on butcher's paper (see the meat note) | 3,034 | 30 × 22 × 4 cm |

Suggested timers: duckling → juvenile 1 day, juvenile → adult 1 day; one egg a day, down every
3 days. Same bird rig as the chicken; a water-float idle only needs the body bones.

## Bee ✅

Bees are kept as a hive: the "growth stages" are the colony growing in its hive. The entrance faces +X.

| Asset | What it is | Tris | Size (L × W × H) |
|---|---|---|---|
| `SM_Animal_Beehive_Stage01_Nucleus` | Small sage nucleus box on an oak stand, terracotta roof, a few bees | 7,020 | 65 × 52 × 62 cm |
| `SM_Animal_Beehive_Stage02_Colony` | Full-size bottle-green brood box, more bees at the entrance | 12,652 | 84 × 58 × 62 cm |
| `SM_Animal_Beehive_Stage03_Full` | **Producing** hive: brood box plus sage and cream honey supers, bees flying | 21,960 | 87 × 52 × 94 cm |
| `SM_Animal_Bee` | Single honey bee at true size (for particles / pickups); the hives carry baked-in bees too | 1,408 | 2 × 1 × 1 cm |
| `SM_Food_HoneyJar` | Glass jar of honey, linen cover and twine, ivory label, wooden dipper | 2,460 | 13 × 10 × 16 cm |
| `SM_Food_HoneycombFrame` | Oak frame of capped comb with a patch of open golden cells, both faces | 16,740 | 50 × 3 × 24 cm |
| `SM_Food_Beeswax` | Stamped beeswax bar and a beeswax candle | 390 | 17 × 6 × 13 cm |

Suggested timers: nucleus → colony 2 days, colony → full hive 3 days; a honey jar every 2 days, a comb
frame or wax every 4 days. No rig needed: hives are static, and flying bees are best as a Niagara
mesh-particle system using `SM_Animal_Bee` (flap the wings with a material/WPO wobble).
