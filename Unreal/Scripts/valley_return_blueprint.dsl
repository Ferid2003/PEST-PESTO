; The arena trip starts and ends in L_Valley (owner, 2026-12-24: the old farm map is no longer the one we play).
; Changes three values in /Game/Combat/Blueprints/BP_WaveDirector. No new logic.
;
; Before: stop Play, back up BP_WaveDirector and BP_RewardChest. If enemy_body_blueprint.dsl and arena_rewards_blueprint.dsl
; are also due, apply those first and read the graphs afresh.
; The way home itself works already: the gate passes the map it stands in as the ReturnMap option.

; 1. BeginPlay: the value ReturnMap has when no ReturnMap option was passed (an arena opened on its own).
;    was "/Game/Farm/Maps/FarmValley". The player body work may have changed it already: start from the live Blueprint and only check it then.
(set `self.ReturnMap` "/Game/Valley/Maps/L_Valley")

; 2. ReceiveTick, last-wave branch: the victory banner. Shorter than before, because the old one was cut off in small windows.
;    was "NIGHT CLEARED!  A LEGENDARY CHEST WAITS AT THE FARM"
;    "NIGHT CLEARED!  A CHEST WAITS BY THE PORTAL"

; 3. Search the whole Blueprint for "FarmValley" and "FARM" afterwards. Nothing should be left.

; Then, in this order, with a copy of the L_Valley map file made first:
;   import night_chest as n; n.assets(); n.blueprint()
;   import valley_arena_gate as g; g.build()          (not g.assets(): the portal's own materials have not changed)
; Look at the chest once in the editor: the lid turns up and back, the front faces the path, no gap under the floor, grass doesn't
; stick through it. If the lid turns the wrong way, change the sign of the angle in BP_RewardChest, not the model.

; Test in L_Valley with a host and one joining player:
; - Win: the new banner fits, both come home to the lawn by the portal, and both see one chest.
; - E from the front opens it once for the team; the lid moves on both screens, the reward shows, and the chest is empty next time.
; - Lose a run on purpose: both come home to L_Valley. No legendary reward.
; - Start L_Arena_Bastion on its own and end the run: the game goes to L_Valley, not FarmValley.
; - Once the map has its day and night clock: by day the portal is dark and E closes the day early; at 21:00 it opens; entering
;   stays a choice; the morning after the trip is the next day, and only one day later.
