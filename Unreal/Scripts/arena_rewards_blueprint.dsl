; Connects /Game/Combat/Blueprints/BP_WaveDirector to the arena drops and the Essence purse (Source/PestPesto, Effects).
;
; Before: module compiled with Effects/PestGiftNote.cpp in it. Stop Play. Back up BP_WaveDirector.
; BlueprintDslToolset: read each graph afresh, add the lines below, write, compile, save.
; Everything here runs on the server only.

; 1. OnEnemyKilled, Kind 3 branch: right after `BossKilled` is set to true, BEFORE the loop that kills the other enemies.
;    Only while the fight is on: after a defeat (State 3) a late shot can still kill the boss, and that pays nothing.
(if (== (`self.State`) 1)
  (`PestEffects.Notify` "Combat.BossKilled" null (`self.K2_GetActorLocation` Enemy)))

; 2. ReceiveTick, State 1, last-wave branch (where State becomes 2), after the "Combat.WaveCleared" line.
(`PestEffects.Notify` "Combat.ArenaCleared" null (`self.K2_GetActorLocation` self))

; 3. SaveResults: pays each player's own purse, once per run, on a win and on a defeat (TeamEssence is halved before).
;    In the same step remove the node that adds TeamEssence to SG_CombatProgress. Read first who uses that saved number:
;    the Night Chest on the farm adds it as well, so take its Essence part out too, or players are paid twice.
;    Essence that is already in old saves stays there unused.
(bind _players (`self.AllPlayers`))
(for _player _players
  (`PestEffects.AddEssence` _player (`self.TeamEssence`)))

; Test with a host and one joining player:
; - Kill the boss and clear the arena: each screen shows its own notes. The log has "Boss defeated: player 0 gets ...".
; - Back on the farm, about 5 seconds after arriving, each player has their items in the backpack, once.
; - Press K, tab "You": both have the run's Essence, plus any from a Common or Uncommon roll.
; - Lose a run on purpose: half the Essence and no items.
; - Stop right after winning, before the farm loads, and start again: the items still arrive.
