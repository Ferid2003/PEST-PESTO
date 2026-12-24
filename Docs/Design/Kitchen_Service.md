# Kitchen and service: the detailed restaurant

What a day in the trattoria plays like: guests come in, order from a menu the team wrote, and the players cook, pour, plate, serve and take the money. This page is the design. How it is built is in [Systems/Kitchen_Restaurant](../Systems/Kitchen_Restaurant.md). All numbers live in `Unreal/Content/Data/restaurant_data.json` and are placeholders until the balancing pass.

**Requested by the owner on 2026-12-22** ([D-34](../DECISIONS.md)). The owner asked for a "super detailed" restaurant simulator and left most choices to the builder. Those choices are listed under [Choices to review](#choices-to-review).

## The idea in five lines
1. **The farm writes the menu.** Every dish and drink is made from what the team grew, milked or gathered. The menu board shows how many portions today's pantry can still make.
2. **Cooking is done by hand.** Each step is a short action with a skill to it. Good hands and fresh ingredients make better food, and nobody is ever locked out of cooking.
3. **Prepare before you open.** The clock stands still during prep. Chopped, kneaded and simmered parts wait in tubs and on the warm shelf, so a calm morning makes a calm lunch.
4. **Guests are people.** Ten kinds of guests want different things, ten regulars come back and remember you, and everybody shows what they need in a bubble.
5. **Four players, four jobs, no fixed roles.** Cooking, drinks, tables and the pass are separate places, so a team splits up on its own. One player can run a quiet day alone.

## A day
| Time | What happens |
| --- | --- |
| Prep (clock frozen) | A new trattoria starts with a small gift: olive oil, flour and lemons. Bring in the harvest, write the menu (3 to 6 dishes, up to 4 drinks, one special), cook ahead, heat the oven. The board tells what kind of day it will be. |
| Open sign flipped | The first guests come from 10:00. Lunch rush 12:00 to 14:00, dinner rush 18:00 to 20:00. |
| 19:30 | Last orders. Nobody new comes in. Hold the use key at the sign to call them earlier, for example when the pantry is empty. |
| Last guest gone | Close at the sign. The daily report shows guests, stars, reviews, money, tips, Reputation and what tomorrow brings. |
| Evening | The night fight is optional. Hold the use key at the sign to rest until morning, for the whole team, or take the gate to the arena. The strip at the top says what kind of day tomorrow will be. |

**Kinds of day** (known a day ahead): quiet day, market day, rain, heatwave, village festa, school trip, the critic is coming, harvest supper. Each one changes how many guests come and what they want.

## The kitchen
Nine kinds of station. A station does one job at a time, the stove has two pans, and pans and trays can be increased with upgrades.

| Station | What your hands do | Makes |
| --- | --- | --- |
| Cutting board | Cut when the blade meets the line, on a steady beat | Sliced and chopped vegetables, soffritto, fillings |
| Mortar | Circle with the mouse at an even speed | Pesto, ground grain |
| Pastry bench | Press as the ring closes | Doughs, fresh pasta, gnocchi, ravioli, tiramisu layers |
| Dairy corner | Press or circle | Mozzarella, butter, pecorino, ricotta, mascarpone |
| Stove (2 pans) | Set low, medium or high heat, stir or flip when asked, take it off in time | Soups, sauces, pasta, risotto, omelettes, grilled corn |
| Wood oven | Keep the temperature in the right band with logs, take it out in time | Pizza, tart, lasagna, parmigiana, roast vegetables, roast peppers |
| Plating counter | Place each part in the middle of a swaying plate, salt to taste, garnish, oil, cheese, wipe the rim | The finished plate |
| Bar | Pour to the line, press fruit, steep, or stop the espresso shot while it runs golden | 12 drinks |
| Sink | Hold to wash | Clean plates |

**From crop to plate.** Raw ingredients become prepared parts (kept in prep tubs), parts become cooked food (kept on the warm shelf or served from the pan), and everything meets on the plate. Example: tomatoes, onion, carrot and garlic are chopped at the board, simmered as a soup on the stove, then ladled, salted and finished with basil.

**Quality, 0 to 100.** What goes in and how well you did it are mixed at every step. Crop grade, age in the pantry, skill, heat, missed stirs, salt, garnish and neat plating all count. Five steps are shown to the player as stars.

**Heat.** Food on the stove goes raw, cooking, perfect, overcooked, burnt, and after a while on fire. The ring around the pan shows each stage, the perfect moment is the green part, and a label under it says what is wrong ("Wants low heat", "300 C, add a log"). A fire is put out by hand and costs the food, nothing else.

**Mastery.** Every dish has five levels, earned by serving it well. Each level raises its price a little and makes the perfect moment longer.

**Nothing is sold, nothing is bought.** Old ingredients lose grade and go to the compost. Salt, pepper, water, sugar, yeast and ice are free.

### Snacks for the team
Seven consumables from the [upgrade catalogue](Upgrades_Catalogue.md) are cooked here and go straight into the cook's bag: Nonna's Soup, Corn Fritters, Pumpkin Gnocchi and Honey Candy on the stove, Cloud Meringue, Warrior's Lasagna and the Bread Basket in the oven. They use the same pans and crops as the guests' food, so a snack is a choice. A burnt one is lost. **Postcard to Nonna** brings help instead: for 3 minutes the open orders cook themselves from the pantry, perfectly and as the guests asked, one about every 8 seconds. Players still carry them out. A snack appears at the bottom of the station's list as soon as the pantry holds enough of one of its ingredients.

### Menu
The board counts how many portions the pantry can make, marks what can't be cooked, and names the missing goods and the stations a dish needs. Dishes share one pantry, so tomatoes used for soup are gone for the pizza. Guests are only offered what can still be made.

| Reputation tier | Dishes | Drinks |
| --- | --- | --- |
| 1 | Tomato soup, Herb omelette, Caprese, Bruschetta, Minestrone, Roast garden vegetables | Well water, Lemonade, Hot lemon canarino, Carrot and lemon juice |
| 2 | Garden salad, Pesto spaghetti, Pizza margherita, Butter corn, Pumpkin soup, Gnocchi with tomato | Grain coffee, Warm honey milk, Basil spritz |
| 3 | Mushroom risotto, Eggplant parmigiana, Stuffed peppers, Honey lemon tart, Tiramisu | Cappuccino, Watermelon granita, Hot chocolate |
| 4 | Truffle tagliatelle, Garden lasagna, Lemon ricotta ravioli | House red, Valley white |

Everything is meat-free. Tier 5 is kept free for legendary dishes.

## The dining room
1. **Arrive.** Guests walk up the lane and queue at the door, at most four groups. A player shows them to a table, or they sit down by themselves after 15 seconds.
2. **Read and order.** A bubble shows when they are ready. Every guest orders for themselves: a dish, usually a drink, sometimes a dessert. Some can't decide and ask for a tip, some have a wish: extra basil, light on the salt, no oil, or more cheese. The wish shows on the ticket and again on the plate you are finishing.
3. **The ticket.** Orders hang at the top of the screen for the whole team, with the table number, every line, and the guests' patience.
4. **The pass.** Finished plates and glasses stand on the pass, six at most, and hot food cools down there. Every plate is labelled with the table it is for. A plate nobody wants, or one that went cold, can go to the compost. A player carries two at a time at the start and can hand one to a teammate.
5. **Serve.** Only what the table ordered is taken. A wrong plate stays in your hands. When the goods run out after an order, the ticket says so and you can offer the guest something else at the table.
6. **Eat, then maybe dessert.** Bread slows impatience. A treat on the house cheers up a table that waited too long.
7. **Pay.** The card terminal shows the receipt and you type the total. A wrong amount annoys them and has to be typed again.
8. **Clean up.** Clear the plates, mop a spill, wash up. A dirty table seats nobody and a dirty room costs stars. The house owns 12 plates at first and more as tables are added.

**Patience** runs down in the queue, before ordering, while waiting and at the bill. When it is gone the group storms out, and that costs Reputation.

### Stars, money and Reputation
Every guest gives 1 to 5 stars for food (half of it), speed, room and plating, plus or minus their wishes and tastes. Speed and charm can't lift bad food by more than one star.

- **The bill** goes to the shared bank. Price depends on the dish, its mastery, and whether it is the special.
- **Tips** belong to the players who carried something to that table, shared equally in whole coins. No tip below 3 stars.
- **Team share:** the bank gets 1.5 times the bill for a solo player and a bit less than the bill for three or four, and Reputation gains follow the same share, so every team size moves at a similar pace ([Balance](Balance.md#team-share)).
- **Reputation** goes up from 3 stars and down for 1 star and walkouts. It is never spent and unlocks menu tiers.
- **Streak:** 5, 10 and 20 happy tables in a row raise tips.

### Guests
| Guest | From tier | What makes them different |
| --- | --- | --- |
| Valley farmer | 1 | Hungry and easy to please, loves soups |
| Nonna | 1 | Patient, but food quality counts double |
| Tourist couple | 1 | Slow readers, plating counts double |
| Family with kids | 1 | Big orders, fidgety, they spill things |
| Lunch-break worker | 1 | In a hurry, speed counts double, no dessert |
| Couple on a date | 2 | Always dessert, a clean room counts double |
| Harbour fisher | 2 | Loud groups, hot and hearty food |
| Wandering musician | 2 | Pays little, plays while waiting and calms everyone |
| Food critic | 2 | Announced a day ahead, counts as six guests |
| Travelling foodie | 3 | Orders the dearest dish and pays well for five stars |

**Regulars.** Ten people from the valley (Signora Bianca, Tullio the miller, Ines from the post and more) each have a favourite dish and drink. Serve them well to fill their hearts.

## Playing together
- Every action works for every player at the same time. The server decides, everybody sees the same tickets, pans and plates.
- More players bring more guests: about half as many when alone, half again as many with four.
- Teammates see each other's pans, can put out each other's fires, and can hand plates over.
- If somebody leaves, their work goes back to where it came from.
- The game saves during service. Bills that were paid count, and a day that was cut short goes on in the evening.

## Comfort
**Easy hands** gives more time for every hands-on action and never scores below "good". Prompts show the key for everything, and no information is given by colour alone.

## Choices to review
Made while building, so the owner can change them:
1. Typing the bill by hand (the terminal) instead of an automatic payment. Kept by the owner ([D-40](../DECISIONS.md)).
2. Prep tubs and a warm shelf, so parts can be cooked ahead, with 12 kinds in tubs and 8 on the shelf.
3. Tips go to whoever carried food to the table, not to the whole team. Kept by the owner (D-40).
4. Hot drinks use grain coffee from our own wheat, because there is no coffee plant.
5. Wine is in the last tier and needs the vineyard.
6. Milk is worked in the kitchen or pantry until the dairy building in the cortile exists. That differs from [LevelArchitecture](LevelArchitecture.md#the-kitchen).
7. Guests who can't get their dish any more are asked again at the table instead of leaving at once.
8. The gift at the start (olive oil, flour, lemons), because the farm can't make those on day one.
9. All stations are there on day one. The tycoon tiers for the kitchen can still lock them later.

## Later
NPC waiters and cooks (optional, never in the way), a host stand, terrace and Sala Due, a dessert trolley, decoration, legendary dishes for tier 5.

## What we looked at
Other restaurant simulators, for the feel only. The study stays outside the repo.
