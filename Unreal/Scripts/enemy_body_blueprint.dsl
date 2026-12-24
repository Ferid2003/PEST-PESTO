; Connects /Game/Combat/Blueprints/BP_EnemyBase to the C++ enemy body (Source/PestPesto, Combat/PestEnemyBody.h).
;
; Before: module compiled, import_enemy_rigs.component() has added the `Body` component. Stop Play.
; 1. BlueprintToolset.SetVariableReplication: MaxHealth = Replicated (the server raises it per player, clients never saw that).
; 2. BlueprintToolset.AddFunctionGraph: BodyStrike, BodyShoot, BodySummon.
; 3. BlueprintDslToolset Read each graph below, compare with the text it replaces, then Write.
; 4. Delete the functions Think, SteerDir and DoAttack, and the variables only they used:
;    NavI, NavPts, NextPath, NextThink, NextAttack, NextLeap, NextSpit, NextBrood, ChargeUntil, StrafeDir, PreferDist, StuckTime, Target.
;    Keep MoveDir: BP_WaveDirector still clears it on defeat.
; 5. Compile, save.
; Unchanged: InitKind, IsWeakSpot, SetupLooks, UserConstructionScript, Multicast_Hit, Multicast_Death, Multicast_Sound.
; In ReceiveBeginPlay only remove the two `set` lines for StrafeDir and NextThink.

; A player was hit. Reach, height and walls were checked by the body.
(fn `BodyStrike`
  (params (Player :type "Actor Object Reference") (Damage :type "Float (double-precision)"))
  (bind (_player _is_player) (cast `/Game/Combat/Blueprints/BP_CombatCharacter` Player :!pure true))
  (if _is_player
    (`/Game/Combat/Blueprints/BP_CombatCharacter.TakeHit` _player Damage self)))

(fn `BodyShoot`
  (params (From :type "Vector Structure") (Direction :type "Vector Structure") (Damage :type "Float (double-precision)"))
  (bind _shot (`|SpawnActorFromClass` "/Game/Combat/Blueprints/BP_EnemyProjectile.BP_EnemyProjectile_C" (`KismetMathLibrary.MakeTransform` From (`KismetMathLibrary.MakeRotFromX` Direction)) "AlwaysSpawn" "MultiplyWithRoot" self null))
  (if (`KismetSystemLibrary.IsValid` _shot)
    (set `/Game/Combat/Blueprints/BP_EnemyProjectile.Damage` _shot Damage)))

(fn `BodySummon`
  (params (Count :type Integer))
  (bind (_director _has_director) (cast `/Game/Combat/Blueprints/BP_WaveDirector` (`self.Director`) :!pure true))
  (if _has_director
    (`/Game/Combat/Blueprints/BP_WaveDirector.SpawnAdds` _director (`self.K2_GetActorLocation` self) Count)))

; Same as before plus one line: the squad and the flinch hear about every hit.
(fn `ApplyHit`
  (params (Amount :type "Float (double-precision)") (Shooter :type "Actor Object Reference") (HitLoc :type "Vector Structure") (bHead :type Boolean))
  (returns (Killed :type Boolean) (Dealt :type "Float (double-precision)"))
  (locals (D :type "Float (double-precision)"))
  (if (`self.bDead`)
    (return false 0.0)
    (else
      (set `local.D` (* Amount (`KismetMathLibrary.SelectFloat` (`self.ArmorMult`) 1.0 (and (`self.bArmored`) (not bHead)))))
      (set `self.Health` (- (`self.Health`) (`local.D`)))
      (set `self.LastHitTime` (`GameStateBase.GetServerWorldTimeSeconds` (`GameplayStatics.GetGameState`)))
      (`PestEnemyBody.NotifyHit` (`self.Body`) (/ (`local.D`) (`self.MaxHealth`)) Shooter HitLoc)
      (`self.Multicast_Hit`)
      (if (and (`self.bArmored`) (< (`self.Health`) (* (`self.MaxHealth`) 0.5)))
        (set `self.bArmored` false)
        (`self.Multicast_Sound` "/Game/Combat/Audio/S_ShieldBreak.S_ShieldBreak" 1.2))
      (if (<= (`self.Health`) 0.0)
        (`self.Die` Shooter)
        (return true (`local.D`))
        (else
          (return false (`local.D`)))))))

; The capsule keeps its floor, so a leaping enemy falls down dead instead of hanging in the air.
(fn `Die`
  (params (Killer :type "Actor Object Reference"))
  (bind (_director _has_director) (cast `/Game/Combat/Blueprints/BP_WaveDirector` (`self.Director`) :!pure true))
  (set `self.bDead` true)
  (`PestEnemyBody.NotifyDied` (`self.Body`))
  (`self.Multicast_Death`)
  (if _has_director
    (`/Game/Combat/Blueprints/BP_WaveDirector.OnEnemyKilled` _director self Killer))
  (`self.SetLifeSpan` self (`PestEnemyBody.GetCorpseTime` (`self.Body`))))

; The body thinks, moves, turns and animates. What is left is the look of a kind that has no rig yet.
(event `self.ReceiveTick`
  (params (DeltaSeconds :type "Float (single-precision)"))
  (if (not (`PestEnemyBody.HasRig` (`self.Body`)))
    (bind _now (`GameplayStatics.GetTimeSeconds`))
    (bind _size (`KismetMathLibrary.SelectFloat` (`KismetMathLibrary.FClamp` (- 1.0 (/ (- _now (`self.DeathTime`)) 0.35)) 0.01) (`KismetMathLibrary.FClamp` (/ (- _now (`self.SpawnTime`)) 0.45) 0.05) (`self.bDead`)))
    (`SceneComponent.SetRelativeScale3D` (`self.Visual`) (`KismetMathLibrary.MakeVector` _size _size _size))
    (for _material (`self.MIDs`)
      (`MaterialInstanceDynamic.SetScalarParameterValue` _material "Flash" (`KismetMathLibrary.SelectFloat` 0.12 0.0 (> (`self.FlashUntil`) _now))))))

; BP_WaveDirector, ReceiveTick, state 1: in the branch where the queue is empty and Alive <= 0, first line.
; Upgrades that react to a cleared wave listen for this.
; (`PestEffects.Notify` "Combat.WaveCleared" null (`self.K2_GetActorLocation` self))
