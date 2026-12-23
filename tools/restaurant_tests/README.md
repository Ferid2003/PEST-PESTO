# Restaurant tests

Runs the game's own restaurant rules (`Unreal/Source/PestPesto/Restaurant/Pr*.cpp`) outside Unreal. Needs only a C++20 compiler (g++ or clang++).

- `python tools/restaurant_tests/run.py` checks the rules, then the data file.
- `python tools/restaurant_tests/run.py sim` (add 1, 2 or 3 for one Reputation tier only) plays whole service days with scripted cooks (1 to 4 players, three skill levels) and prints guests served, walkouts, stars and income. Use it before changing numbers in `Unreal/Content/Data/restaurant_data.json`.
- `python tools/restaurant_tests/hud_preview.py OUT_DIR [KITCHEN.png DINING.png]` draws every restaurant screen to PNG, on your own background pictures if you give them, with the same layout code the game uses. Look at these before changing `PrHud.cpp`.
