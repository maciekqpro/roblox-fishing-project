# SUBLEVEL 13 — Horror AI Doors, Locker Entity & Door-Trap Jumpscare Overhaul

> **Saved Place Version:** TeamCreate v`46`  
> **Verification Mode:** Visual inspection of all Blender renders (`1024×1024`) + static Luau & Workspace DataModel audit in `Edit` mode (**ZERO automated Studio playtests run**, per workflow rule).

---

## 1. Blender B&W Analog-Horror Entities & Uploaded Asset IDs

### 1.1 The Locker Entity (`LockerEntity_Jumpscare_AAA.blend`)
- **Blend Source:** `d:\moje pliki\Desktop\roblox studio project\assets\models\LockerEntity_Jumpscare_AAA.blend`
- **Export Directory:** `d:\moje pliki\Desktop\roblox studio project\assets\exports\sublevel13_locker_jumpscare\`
- **Geometry & Look:** Gaunt sunken humanoid skull with protruding brow ridge, deep shadowed orbital sockets, wide unblinking staring sclera + pinpoint white pupils, vertically hyper-extended screaming jaw lined with `36` crooked needle teeth + stretched desiccated cheek sinew straps, continuous sternocleidomastoid/clavicle bust fading into `#000000`, flanked by two subdivision-surfaced gnarled clawed hands bordering an industrial metal locker frame (`24mm` / `34mm` camera, off-axis raking flash + analog grain).
- **Uploaded Assets (`1024×1024`):**
  - `LockerEntity_BW.png`: `rbxassetid://103154110466679`
  - `LockerEntity_BW_Inverted.png`: `rbxassetid://129424714132671`
  - `LockerEntity_BW_Zoomed.png`: `rbxassetid://90695761787708`

### 1.2 The Threshold Lurker (`DoorTrap_Lurker_AAA.blend`)
- **Blend Source:** `d:\moje pliki\Desktop\roblox studio project\assets\models\DoorTrap_Lurker_AAA.blend`
- **Export Directory:** `d:\moje pliki\Desktop\roblox studio project\assets\exports\sublevel13_doortrap_jumpscare\`
- **Geometry & Look:** Visually distinct from The Locker Entity — warped wide-jawed charred-and-pale skull mask with sunken temples/cheeks, vertical chin striations, massive pitch-black orbital pits holding manic asymmetrical glowing-white pupils, an impossibly wide ear-to-ear jagged grin armed with double-row staggered razor needle teeth, and two charred skeletal clawed hands lunging upward from the bottom-left and bottom-right corners (`20mm` / `30mm` camera).
- **Uploaded Assets (`1024×1024`):**
  - `DoorTrap_Face_BW.png`: `rbxassetid://134956311433793`
  - `DoorTrap_Face_BW_Inverted.png`: `rbxassetid://75579302512814`
  - `DoorTrap_Face_BW_ExtremeClose.png`: `rbxassetid://118435750415851`

---

## 2. Modified & Created Roblox Systems

### 2.1 New RemoteEvent
- `ReplicatedStorage.Shared.Remotes.TriggerDoorJumpscare` (`RemoteEvent`) — fired by `DoorManager` (`FireClient(player)`) strictly to the player who opens the single armed Door-Trap door.

### 2.2 Closed Doors, AI Door-Opening & Random Door-Trap (`ServerScriptService.Modules.DoorManager`, `MonsterManager`)
- **All Doors Start Closed:** `DoorManager.Init()` and `DoorManager.ResetForMatch()` close all `18` bulkhead doors in `Workspace.HorrorMap.Doors` (`DefaultOpen = false`, `IsOpen = false`, `IsMoving = false`, `HasDoorJumpscare = false`, `Prompt.ActionText = "Open"`, preserving locked door flags).
- **AI Pathfinding Penetration:** Non-locked door collision parts carry a `PathfindingModifier` (`Name = "MonsterDoorPass"`, `Label = "ClosedDoor"`, `PassThrough = true`) so pathfinding routes cleanly through closed doorways.
- **Monster AI Door Interaction (`MonsterManager` + `DoorManager`):**
  - `MonsterManager` queries `DoorManager.GetClosedDoorAhead(hrp.Position, hrp.CFrame.LookVector, 7.6, monster)` instead of stunning itself on closed doors.
  - Patrol opens closed doors smoothly via `DoorManager.OpenDoor(closedDoor, true, false)`; Chase/Spotted triggers fast bash-open via `DoorManager.OpenDoor(closedDoor, true, true)` (`DoorBash` phase `0.28s`, `+0.35s` chase grace, forced path recalc), subject to a `2.0s` per-door `MonsterDebounceUntil` and spatial 3D SFX (`DoorCreak` + `DoorBang`, `RollOffMaxDistance = 65`).
  - **Monster Trap Immunity:** Opening a trapped door as Monster (`isMonster = true`) never triggers `TriggerDoorJumpscare`; if other eligible closed unlocked non-Safe/Exit/Elevator/Blast doors exist, `HasDoorJumpscare` quietly transfers to another closed door.
- **Random Door-Trap Mechanic (1 Door/Round):**
  - `armRandomTrapDoor()` clears `HasDoorJumpscare` across all doors and tags **1** eligible interior unlocked door `HasDoorJumpscare = true`.
  - When a player opens it: `HasDoorJumpscare` is immediately consumed (`false`), door swings open with muffled 3D `DoorBang`, noise callback alerts nearby AI (`radius = 30`), and `TriggerDoorJumpscare:FireClient(player)` fires strictly for that opener.

### 2.3 Locker Entity B&W Analog Jumpscare (`StarterPlayer.StarterPlayerScripts.Modules.JumpscareClient`)
- Replaced legacy `ViewportFrame` (`LockerPhantom_Model`) / cool-blue LockerScare flow with `runLockerBWAnalogJumpscare(jumpscareLayer)` (**zero red flashing**):
  - Enforces `IgnoreGuiInset = true`, `DisplayOrder = 9999`, `ResetOnSpawn = false`, square `RelativeYY`/`RelativeXX` + `UIAspectRatioConstraint` (`ScaleType.Fit`) across PC `16:9` and Mobile `20:9`.
  - Frame 1 hides `Sector13_HUD` (including `MobileControlsRoot`), `Sector13_EdgeFX`, and `TouchGui`, binds input sink (`Sector13_JumpscareInputSink`), zeroes `WalkSpeed`/`AutoRotate`, and applies `Lighting.JumpscareBWMonochrome` (`Saturation = -1`, `Contrast = 1.65`) + `LightingController.pushGrade`.
  - Audio: metallic slam (`DoorBang` + `LockerOpen`) layered with distorted shriek (`LockerJumpscareScream`, `MiniScare`, `ShockStab`, `DistortionSoundEffect Level = 0.45`; attenuated safely when `SofterJumpscares = true`).
  - `0.00–1.25s`: `#000000 ↔ #FFFFFF` strobe (`0.03–0.045s`) with random 1-frame swaps to `LOCKER_FACE_BW_INV` and `LOCKER_FACE_BW_ZOOM`, scale lunge `0.80x → 1.55x`, `±20–38 px` X/Y shake, `±6°–11°` roll (or calm reduced-flash mode under `NoFlashingLights`/`ReducedMotionEnabled`).
  - `1.25–1.70s`: hard cut to pure `#000000` silence (`0.45s`), then disconnects `RenderStepped` and restores state cleanly.

### 2.4 Door-Trap B&W Jumpscare (`StarterPlayer.StarterPlayerScripts.Modules.DoorTrapJumpscareClient`, `ClientMain`)
- Dedicated client module initialized in `StarterPlayer.StarterPlayerScripts.ClientMain` (`DoorTrapJumpscareClient.Init()`).
- Dedicated `PlayerGui.Sector13_DoorTrapJumpscare` (`IgnoreGuiInset = true`, `DisplayOrder = 9999`, `ResetOnSpawn = false`).
- Sequence (`1.50s` scare + `2.0s` non-lethal aftermath):
  - `0.00s`: Frame-1 HUD/EdgeFX/TouchGui hide + input sink, `DoorTrapBWMonochrome` (`Saturation = -1`, `Contrast = 1.9`, `Brightness = -0.15`), `LightingController.pushGrade("DoorTrapJumpscare", 105, ...)`, FOV punch `70 → 96` in `0.06s` Expo Out + pitch kick bound at `Enum.RenderPriority.Camera.Value + 5` (`Sector13_DoorTrapCamKick`), and 2-layer SFX (`DoorBang` `PlaybackSpeed = 0.95, Volume = 2.0` + `JumpscareScream`/`JumpscareShriek` `Distortion Level = 0.55`, `HighGain = 6`, `MidGain = 4`).
  - `0.00–0.14s`: violent lunge `0.45x → 1.70x` (`0.12s` Expo Out).
  - `0.14–1.15s`: extreme `#000000 ↔ #FFFFFF` strobe (`0.025–0.04s`), random 1-frame `Inverted` / `ExtremeClose` swaps, `±28–48 px` shake, `±9°–16°` roll, and `2–3` horizontal `4–12 px` B&W glitch bars snapping vertically per frame.
  - `1.15–1.50s`: hard cut to `#000000` dead silence (`0.35s`).
  - `1.50s`: disconnects UI `RenderStepped`, unbinds `Sector13_DoorTrapCamKick`, restores HUD/FOV/Lighting/Music, and triggers non-lethal `2.0s` aftermath (`Heartbeat` volume fade-out + decaying camera tremor at `Camera.Value + 5` guaranteed to unbind `Sector13_DoorTrapAftermathTremor` cleanly).

---

## 3. Static Verification Results (`Edit` Mode)
- `TriggerDoorJumpscare` = `RemoteEvent`; `TriggerJumpscare` = `RemoteEvent`.
- `Workspace.HorrorMap.Doors`: `18/18` closed (`DefaultOpen = false`, `IsOpen = false`, `IsMoving = false`), `18/18` `ActionText = "Open"`, `18/18` `MonsterDoorPass` `PathfindingModifier` (`Label = "ClosedDoor"`, `PassThrough = true`).
- `SoundService.SFX`: all `9` required sounds (`DoorBang`, `DoorCreak`, `LockerOpen`, `LockerJumpscareScream`, `MiniScare`, `ShockStab`, `JumpscareScream`, `JumpscareShriek`, `Heartbeat`) verified present.
- Static invariants (`PASS`): `DoorManager`, `MonsterManager`, `JumpscareClient` (`0` `ViewportFrame`), `DoorTrapJumpscareClient`, and `ClientMain`.

Back to [[00_PROJECT_HUB]]
