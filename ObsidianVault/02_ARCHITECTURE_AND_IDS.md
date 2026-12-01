# Architecture & Asset IDs

## Server Architecture (`ServerScriptService`)
- `GameServer` (entry Script)
- `Modules.DataManager`
- `Modules.ShopManager`
- `Modules.InventoryManager` *(ETAP 1)*
- `Modules.ElevatorQuestManager` *(Freight Elevator decoys, hidden SW SecurityCodeLocker, `IntroBlastDoor` + `ElevatorKeypad`, `AirlockExitDoor` toggle, bulb flicker)*
- `Modules.DoorManager` *(All `18` doors start closed; `MonsterDoorPass` `PathfindingModifier`s; AI `GetClosedDoorAhead` + `OpenDoor` w/ `2.0s` debounce & spatial SFX; 1 random interior door/round armed `HasDoorJumpscare` + Monster immunity transfer)*
- `Modules.HidingManager`
- `Modules.LockerManager`
- `Modules.ObjectiveManager`
- `Modules.PlayerGearManager` *(incl. `[V]` shove fallback stun vs `ActiveMonster`: `dist <= 8.5`, `12s` cooldown, `StunAndPush(char, 1.8, 7.5)`)*
- `Modules.MonsterManager` (`10`-stud `10StudV5_AAA` `HorrorMonster` skinned rig, `groundPos +4.50`, ray origin `+3.8`, `AgentHeight = 8.5`, `AgentRadius = 1.85`, AI door-opening via `DoorManager.GetClosedDoorAhead` + `DoorBash` phase on Chase, `Spotted`/`Grab`/`Stun`/`WardrobeInspect`, `isInSafeZone` protecting Elevator + Stairs + Safe Room)
- `Modules.MonetizationManager`
- `Modules.JumpscareService` (`TriggerPlayer`, `TriggerAll`)
- `Modules.MatchManager` (`1.85s` delay in `applyLethalHit` synced with `1.90s` B&W jumpscare + `0.6s` hard-cut black screen)
- `Modules.LobbyManager`

## Shared & Replicated Modules (`ReplicatedStorage`)
- `Shared.AnimationRegistry` (Pre-conjugated `Bone.Transform` clips for the `25`-bone V5 Monster [`Monster_Idle`, `Monster_Patrol_Walk`, `Monster_Chase_Run`, `Monster_Attack_Jumpscare`, `Monster_Stun_Shove` + `Monster_Patrol`/`Monster_Chase`/`Monster_Spotted`/`Monster_Grab`/`Monster_Jumpscare`/`Monster_Stun`/`Monster_DoorSlam_Stun` aliases] + `Player_*` clips + `SampleClip` interpolation)
- `Modules.EnvironmentAnimator` (`Door_Slam`, `Door_Break`, `Safe_Open`, `FuseBox_Insert` used by `DoorManager` & `ObjectiveManager`)
- `Animations.Monster` (`7` `Animation`s), `Animations.Player` (`10` `Animation`s), `Animations.KeyframeSequences` (`17` `KeyframeSequence`s)
- `Assets.Monster_Model` / `ServerStorage.Enemies.HorrorMonster` (`10StudV5_AAA`: Open Cloud `111649833891414` calibrated to `Size = (4.144, 10.000, 3.642)`, `25` skinned `Bone`s + `SurfaceAppearance` PBR maps, `HipHeight = 2.20`, `HRP Size = (2.4, 4.6, 1.8)` at `Y = 4.50`, `Head` proxy + `MonsterAura` + `MonsterShadowVFX` + `RigidConstraint` Neon pinpoint `GlowingEyeL/R`)

## Client Architecture (`StarterPlayer.StarterPlayerScripts`)
- `ClientMain` (`--!strict` entry LocalScript)
- `Modules.UITheme` (`--!strict` Tactical Dark Graphite & Glassmorphism design tokens, fonts, motion, tactile buttons)
- `Modules.UIController` (`--!strict` 5-band `ScreenGui` manager, responsive `Fit` UIScales, Single-Modal state machine, camera `Sector13ModalBlur`)
- `Modules.LightingController` (`--!strict` Zone lighting recipes `Lobby`/`HorrorMap` & Camera `Sector13GradeStack`)
- `Modules.LobbyUI` (`--!strict`, `LobbyStatusBanner` removed)
- `Modules.ShopUI` (`--!strict`)
- `Modules.GameHUD` (`--!strict` Match-only Settings gear, centered Lobby `CashCounter`, enlarged `MatchStatusCard` with `-312` `LeaderboardOpen` shift, pulsing `JumpscareAllBtn`, `BatteryGlow` + vector `StaminaLungsIcon`, ultra-miniature `KeyHintsList`)
- `Modules.LeaderboardUI` (`--!strict` Custom `260px` top-right `CASH`/`WINS` leaderboard, `Tab` & `>` toggle, `LeaderboardOpen` attribute)
- `Modules.LoadingUI` (`--!strict`)
- `Modules.KeypadUI` (`--!strict`, `0.85` compact mobile scale on touch)
- `Modules.MobileControlsUI` (`--!strict`, center-screen tap flashlight `[22%–78% × 18%–82%]` with `<0.25s` & `<16px` anti-drag check, bottom-right glassmorphic action arc `Sprint/Battery/Whistle/Shove/Drop`, top-left `MobileLeaderboardBtn`, pulsing `MobileBreakFreeBtn`, 4s flashlight hint)
- `Modules.ViewmodelController` *(ETAP 1, `InJumpscare` hide guard, low-graphics mobile flashlight visibility boost)*
- `Modules.StalkerAnimations` (`--!strict` Blender-exported `WardrobeInspect` clip: 39 sampled keyframes, 3.767s)
- `Modules.MonsterAnimator` (`--!strict`, `25`-bone `Bone.Transform:Lerp` driver + `boneRestRots` character-space conjugation for `WardrobeInspect` + `Motor6D` fallback)
- `Modules.PlayerAnimator` (`--!strict` player `Motor6D`/track animator listening to `PlayPlayerAnim`)
- `Modules.JumpscareClient` (`--!strict` Fullscreen high-contrast B&W analog-horror jumpscare for `Lethal`/`Prank` + dedicated B&W analog-horror `LockerScare` with zero red flashing)
- `Modules.DoorTrapJumpscareClient` (`--!strict` Dedicated B&W Threshold Lurker door-trap jumpscare listener on `TriggerDoorJumpscare`, FOV kick, glitch bars, & `2.0s` non-lethal aftermath)
- `Modules.PlayerController` (`Enum.CoreGuiType.PlayerList` disabled across Lobby & Match)
- `Modules.HorrorEffects` (`--!strict`, `InJumpscare` hide-camera guard)

### 6-Layer `ScreenGui` DisplayOrder Architecture (`PlayerGui`)
- `Sector13_EdgeFX` (`DisplayOrder = 5`, `ScreenInsets.None`, non-interactive vignette, grain, locker slits, screen flash)
- `Sector13_HUD` (`DisplayOrder = 10`, `ScreenInsets.CoreUISafeInsets`, interactive HUD & `[M]` `CursorUnlockModal` / `[E]` `ExitWardrobeWrap`)
- `Sector13_Modals` (`DisplayOrder = 20`, `ScreenInsets.CoreUISafeInsets`, interactive dimmer + single-modal container)
- `Sector13_Loading` (`DisplayOrder = 30`, `ScreenInsets.None`)
- `Sector13_Jumpscare` (`DisplayOrder = 9999`, `IgnoreGuiInset = true`, `ResetOnSpawn = false`, `ScreenInsets.None`)
- `Sector13_DoorTrapJumpscare` (`DisplayOrder = 9999`, `IgnoreGuiInset = true`, `ResetOnSpawn = false`)

## ReplicatedStorage.Shared.Remotes
- Match & Lobby: `QueueStateChanged`, `OpenDifficultyUI`, `SelectDifficulty`, `LeaveQueue`, `MatchStateChanged`, `PlayerDataUpdated`, `ReturnToLobby`, `GetPlayerData`, `ShopAction`
- Gameplay & Quests: `ObjectiveUpdated`, `LootNotification`, `OpenKeypadUI`, `SubmitKeypadCode`, `KeypadResult`, `HideStateChanged`, `LifeLostNotice`, `AlarmStateChanged`
- Gear & Inventory: `InventoryUpdated`, `EquipSlot`, `UseEquippedItem`, `ToggleFlashlight`, `SetSprinting`, `SetCrouching`
- VFX & Loading: `MonsterStateChanged`, `TriggerJumpscare`, `TriggerDoorJumpscare`, `RequestJumpscareAll`, `ScreenTransition`, `LoadingStateChanged`

## UI Icons & Overlays (`GameConfig.Icons`)
- `HeartFull` = `rbxassetid://122192050063899`
- `HeartBroken` = `rbxassetid://115264368162213`
- `Flashlight` = `rbxassetid://128779890865185`
- `Battery` = `rbxassetid://121144755936583`
- `Sprint` = `rbxassetid://82388229705520`
- `Crouch` = `rbxassetid://77464747772328`
- `Key` = `rbxassetid://85661227298576`
- `Fuse` = `rbxassetid://128496208386803`
- `Skull` = `rbxassetid://110919549226603`
- `Shield` = `rbxassetid://117924785411080`
- `Shop` = `rbxassetid://109950545795279`
- `Vignette` = `rbxassetid://130278128914710`
- `LockerVents` = `rbxassetid://81947861965062`
- `FilmGrain` = `rbxassetid://136241579772487`
- `LoadingArt` = `rbxassetid://118572981767942`
- `PanelPlate` = `rbxassetid://119850537599250`
- `SlotPlate` = `rbxassetid://89993871442461`

## Figma Sector-13 Horror UI Kit (`GameConfig.FigmaUI` & Figma Link)
- **Figma Design File:** `https://www.figma.com/design/zQztaERTWau7fJdctCvPPF` (`Sector-13 Horror UI Kit`)
- `DockFrame` = `rbxassetid://85015396391722` (`760x228`)
- `ObjectiveFrame` = `rbxassetid://123097822288781` (`900x192`)
- `HotbarIdle` = `rbxassetid://125410544660358` (`160x160`)
- `HotbarActive` = `rbxassetid://81453284425445` (`160x160`)
- `BtnPrimary` = `rbxassetid://137891923989568` (`360x84`)
- `BtnDanger` = `rbxassetid://112027268665369` (`360x84`)
- `DossierCard` = `rbxassetid://97037223209818` (`520x624`)
- `QueueStrip` = `rbxassetid://139576301891501` (`1140x92`)
- `KeypadBezel` = `rbxassetid://116210363266393` (`744x1008`)
- `KeypadBtn` = `rbxassetid://123782412985821` (`204x144`)

## SoundService SFX IDs
- `AmbientHorror` = `rbxassetid://139765110669684`
- `ChaseMusic` (`Run or Die` — APMOfficial) = `rbxassetid://1843357809`
- `ChaseTerror` (`Cult Classic Crazy Horror Strings 1` — APMOfficial) = `rbxassetid://9041749034`
- `ChaseStinger` (`Fear (F)` — APMOfficial) = `rbxassetid://1842383968`
- `ShockStab` (`Shock Chord` — APMOfficial) = `rbxassetid://1845391028`
- `Heartbeat` (`HEARTBEAT 02 96BPM` — APMOfficial + `BassBoost` EQ) = `rbxassetid://9043365842`
- `LampBuzz` (`Light Bulb Buzz 2` — ProSoundEffects, 3D Loop) = `rbxassetid://9112823813`
- `TransformerHum` (`Transformer Hum 1` — ProSoundEffects, 3D Loop) = `rbxassetid://9112889082`
- `ElectricSpark` (`Quick Electrical Bursts` — ProSoundEffects, 3D) = `rbxassetid://9116279560`
- `JumpscareScream` = `rbxassetid://103702724347967` (`Vol = 2.5`, `Spd = 1.08`)
- `JumpscareShriek` (`Scary scream`) = `rbxassetid://140028279221307` (`Vol = 2.6`, `Spd = 1.05`)
- `LockerJumpscareScream` (`scary_scream_glitch_V2`) = `rbxassetid://139310882854462` (`Vol = 3.0`, `Spd = 1.0`)
- `DoorCreak` = `rbxassetid://9116744611`
- `DoorBang` = `rbxassetid://9116522890`
- `LockerOpen` = `rbxassetid://9116363194`
- `FlashlightClick` = `rbxassetid://9119717523`
- `KeyJingle` = `rbxassetid://9116176803`
- `KeyUnlock` = `rbxassetid://9116176269`
- `MiniScare` = `rbxassetid://9119882039`
- `ElevatorDescent` = `rbxassetid://9116770432`
- `MonsterFootstep` = `rbxassetid://119822112726196`
- `MonsterStep` (ETAP 1) = `rbxassetid://9114523358`
- `MonsterGrowl` (ETAP 1) = `rbxassetid://9114628818`
- `KeypadBeep` (ETAP 1) = `rbxassetid://9117060548`
- `KeypadDeny` (ETAP 1) = `rbxassetid://9118491909`
- `KeypadGrant` (ETAP 1) = `rbxassetid://9116176269`
- `BlastDoorOpen` (ETAP 1) = `rbxassetid://9119388187`
- `AmbientCreak` (ETAP 1) = `rbxassetid://9113135451`

## Multi-Server Setup (`GameConfig.ServerTeleport`)
1. Publish this Experience to Roblox (**File > Publish to Roblox**).
2. In **Asset Manager > Places**, create a second Place (Match Server) cloned from this place (so it contains `HorrorMap`, scripts, and assets).
3. Copy the two numeric Place IDs into `ReplicatedStorage.Shared.GameConfig`:
   - `GameConfig.ServerTeleport.LobbyPlaceId = <LobbyPlaceId>`
   - `GameConfig.ServerTeleport.MatchPlaceId = <MatchPlaceId>`
4. When published outside Studio, `LobbyManager` -> `MatchManager` reserves a private dedicated server via `TeleportService:TeleportAsync` (`ShouldReserveServer = true`).

## Studio AI 3D Meshes (`ReplicatedStorage.Assets`) & PBR Materials (`MaterialService`)
- `HospitalGurney` (Asset `114508383844361`)
- `ElectricalGenerator` (Asset `109249103514664`)
- `ArchiveShelfRack` (Asset `99971703008500`)
- `OilBarrelCluster` (Asset `108082745220588`)
- `SecurityDesk` (Asset `97312385080695`)
- `BunkerConcreteWall` (`MaterialVariant` on `Concrete`)
- `BunkerTileFloor` (`MaterialVariant` on `Slate`)

## Blender Exports (`d:\moje pliki\Desktop\roblox studio project\blender_exports\`)
- `SouthHellStalker_FullBody.blend`, `SouthHellStalker_FullBody.fbx`, & `blender_stalker_render.png` *(ETAP 4 Full-Body Creature)*
- `HorrorHeroAssets.blend` & `blender_showcase_render.png`
- `TacticalFlashlight_Hero.fbx`
- `TallHidingWardrobe_Hero.fbx`
- `VaultSafe_Hero.fbx`
- `BulkheadDoor_Hero.fbx`
- `HospitalGurney_Hero.fbx`
- `KeypadTerminal_Hero.fbx`
- `OilDrumValveRig_Hero.fbx`
- `StalkerSkullBust_Hero.fbx`
- `IndustrialLockers_Showcase.blend`, `LootLocker_Modern.fbx`, & `HidingWardrobe_Modern.fbx` *(Modern zero-rust Blender 5.3 lockers transferred 1:1 into `ReplicatedStorage.Assets.Locker` [90 parts] & `ReplicatedStorage.Assets.HidingWardrobe` [135 parts])*
- `SouthHellStalker_WardrobeInspect.blend` & `SouthHellStalker_WardrobeInspect.fbx` *(Blender 5.3 `StalkerRig` 6-bone armature + 114-frame / 3.767s wardrobe inspection animation exported to `StarterPlayerScripts.Modules.StalkerAnimations`)*
- Legacy exports: `HidingLocker_Hero.fbx`, `HorrorLantern_Hero.fbx`, `StalkerHead_Hero.fbx`
- **New Skull Monster Rig, Renders & Animations (`renders/`, `assets/`):**
  - Renders: `renders/monster_front.png`, `renders/monster_side.png`, `renders/monster_back.png`, `renders/monster_face_closeup.png`
  - Model: `assets/models/Monster_Model.blend`, `assets/models/Monster_Model.fbx`, `assets/models/Monster_DoorSlam_Stun.blend`
  - Monster Animations (`assets/animations/`): `Monster_Idle.fbx`, `Monster_Patrol.fbx`, `Monster_Spotted.fbx`, `Monster_Chase.fbx`, `Monster_Grab.fbx`, `Monster_Stun.fbx`, `Monster_DoorSlam_Stun.fbx`, `Monster_Jumpscare.fbx`, `Door_Impact_Rattle.fbx`
  - Door Slam Contact Renders (`renders/door_slam_check/`): `front34_contact.png`, `side_contact.png`
  - Player Animations (`assets/animations/`): `Player_HoldItem.fbx`, `Player_FlashlightHold.fbx`, `Player_BatterySwap.fbx`, `Player_LootSearch.fbx`, `Player_HideEnter.fbx`, `Player_HideLoop.fbx`, `Player_HideExit.fbx`, `Player_Shove.fbx`, `Player_Whistle.fbx`, `Player_Stumble.fbx`
  - Registry: Paste uploaded `rbxassetid://` IDs into `ReplicatedStorage.Shared.AnimationRegistry.AssetIds` (lines 16–37); empty slots automatically play baked Blender `Motor6D` delta keyframes (`Monster_Stun` uses the `3.0s` `Monster_DoorSlam_Stun` rig animation).
- **Stylized Coiled Eastern Dragon (`CrimsonDragon`, Rig, Anime Fire VFX & Animation):**
  - Model: `assets/models/CrimsonDragon.blend` (`16,860` verts, `17,256` faces [`10,830` quads, `6,426` tris, `0` N-gons], height `4.068m`) + `renders/crimson_dragon_check/{front_34.png, side_34.png}`
  - Overhauled High-Altitude Uncoiling Ultimate VFX Scene & Roblox FBX (`Dragon_Uncoil_Ascend_UltimateVFX`) — **Fixed Volumetric & Continuous Belly Edition:**
    - `.blend`: `assets/models/CrimsonDragon_UltimateVFX_Fixed.blend` (`1,707,717` bytes; previous unpatched scene: `assets/models/CrimsonDragon_UltimateVFX.blend`, `1,512,528` bytes)
    - Roblox Skeletal `.fbx`: `assets/animations/Dragon_Uncoil_Ascend_UltimateVFX.fbx` (`2,783,452` bytes) — `DragonArmature` (`Root` stationary `(0,0,0)`, `Hips` COG, extended 14-bone tail `Tail_01..Tail_14` [`TAIL_SPINE_IDXS`], `Spine_01..Spine_02`, `Neck_01..Neck_04`, `Head`, `Jaw`, `Mouth_VFX_Socket`, `Whiskers`, `Wings`; Dual Quaternion Skinning `use_deform_preserve_volume = True` on all `26/26` `Armature` modifiers; `16,486` skinned verts, `0` unweighted, `135` `QUATERNION` F-Curves, `9,990` keyframe points, `0` bone `.scale` F-Curves, `0` `LINEAR` keyframes)
    - Belly/Waist Repair & Downward Ground-Scorching Pitch (`F150–245`): Flip-free backward Bishop Parallel Transport (`min_dot = 0.9613`), continuous bridged watertight `Belly_Plates`, continuous `Belly_Trim_L/R` (`i = 46..135`), continuous `Body_MainMesh`, `Scales_*` & `Spines_DorsalCrest`; weight-painted smooth (`factor=0.85, repeat=8`) + ring-locked smoothed transfer (`maxWaistAng` reduced `144.8° -> 50.4°` at `F60`, `48.8°` at `F180`); distributed downward pitch (`RayDirZ = -0.80..-0.86`, `t = 7.32..7.90m`) striking `Z = 0.0` Left (`-3.85, -2.47, 0`) -> Center (`0.63, -4.27, 0`) -> Right (`2.62, -2.14, 0`)
    - Procedural 5-Layer Hybrid Volumetric + High-Contrast Anime Fire (`VFX_AnimeOverdrive` + Blender 5.3 Compositor `Fog Glow` [`Quality='High'`]): EEVEE volumetric (`volumetric_tile_size='4'`, `volumetric_samples=64`, `Principled Volume` 4D Noise `#frame * 0.18`), dual `Noise+Voronoi` anime shells (`Inner` white-yellow & `Outer` orange-crimson), twisting double-helix & `5` blast shockwave rings, `VFX_GroundImpactPivot` (`18` gradient splashes, `3` impact shock ripples), `71` volcanic magma-crack `VFX_ScorchArc` decals (`Mat_VolcanicScorch`, `Voronoi DISTANCE_TO_EDGE` + feathered radial alpha), `184` embers, `28` dark ground smoke (`#141418`), `14` vent smoke, and `3` staggered flickering `#FF6200` `POINT` lights (mouth, mid-stream, ground impact `Z = 0.35`)
    - Verified Renders (`renders/dragon_fix_check/`): `Dragon_UltimateVFX_Fixed.mp4` (`1,360,558` bytes, `512x512` 30 FPS H.264, 300 frames) + 6 verification stills (`belly_fix_f60.png` [`1,390,037` B], `belly_fix_f180.png` [`1,612,005` B], `fire_hero_f175.png` [`1,240,806` B], `fire_sweep_f205.png` [`1,237,291` B], `fire_side_f205.png` [`1,273,861` B], `fire_sweep_f235.png` [`1,245,790` B]); prior pass archive in `renders/dragon_ultimate_vfx_check/`
  - Prior Idle Sequence Archive: `assets/animations/Dragon_VFX_Sequence.blend` & `.fbx` (`Dragon_Lobby_Idle_FireBreath`), `renders/dragon_vfx_ani/Dragon_Lobby_Idle_FireBreath.mp4`
- **SUBLEVEL 13 Modular Blender Map Kit, PBR Textures & Tactical Flashlight (`Workspace.HorrorMap.BlenderVisuals`, `ReplicatedStorage.Assets.Sublevel13MapKit`):**
  - Source & Exports: `assets/models/Sublevel13_MapKit.blend`, `.fbx`/`.glb` modules in `assets/exports/sublevel13_map/`, baked PBR PNGs in `assets/exports/sublevel13_map/textures/`, Blender renders `renders/map_overhaul_check/{corridor_view.png, detail_closeup.png}`.
  - Open Cloud Model IDs (`creatorId = 2440316045`): `Sublevel13_TacticalFlashlight` (`70950143751196`), `Sublevel13_PropsKit` (`122394818659910`), `Sublevel13_WetFloor` (`96709361136417`), `Sublevel13_StructureKit` (`72596263741055`).
  - Baked PBR `SurfaceAppearance` Sets (`AlphaMode = Opaque`):
    - `Mat_WetFloor`: `ColorMap = 78069333828650`, `NormalMap = 125755337942339`, `RoughnessMap = 130458773521544`, `MetalnessMap = 138911153348395`
    - `Mat_DampConcrete`: `ColorMap = 89798203800138`, `NormalMap = 126773660195418`, `RoughnessMap = 111282176239866`, `MetalnessMap = 138911153348395`
    - `Mat_RustedSteel`: `ColorMap = 132111362730792`, `NormalMap = 109210549685886`, `RoughnessMap = 118093398251578`, `MetalnessMap = 89455088150621`
    - `Mat_TacticalAluminum`: `ColorMap = 72237791990831`, `NormalMap = 81706450666814`, `RoughnessMap = 116536992351582`, `MetalnessMap = 71630051521282`
  - Calibrated Studio Kit: `14` calibrated templates in `ReplicatedStorage.Assets.Sublevel13MapKit`; `Workspace.HorrorMap.BlenderVisuals` hosts non-colliding (`CanCollide = false`) architectural/prop `MeshPart`s (`wallBays = 166` after restoring both `Lintel_SZ_North/SouthWall_Lintel`, `SZ_NorthWall_A/B` & `SZ_SouthWall_A/B` corrected from `RotY=90` -> `0`, `Airlock_JambL/R`, `StairExit_CornerN/S`, `SafeRoom_Corner*`, `Barricade_Intake_Barricade_1` `-18°`, trimmed `SW_WestPassageWall_N_1`/`S_1`, `Overhangs = 0`, `doorFrames = 23`, `pillars = 23+`, `stairs = 1`, `floors = 71`, `ceilings = 71`, `props = 67` incl. `8` `DrainGrate_*` seated flush at `Y = 1.00`, `CagedLight_1..8`, `CagedLight_SafeRoom`, `CagedLight_WestPassage`, `WallCage_Stair_1/2`, `EmergLight_*`), leaving `Doors (18)`, `LockerSpawns (28)`, `HidingLockers (10)`, `PatrolWaypoints (26)`, and `FuseSpawns (8)` intact.
  - Tactical Player Flashlight (`ReplicatedStorage.Assets.Flashlight`, `ViewmodelController`, `PlayerGearManager`): Welded Blender `Tactical_Flashlight_Body` (`Mat_TacticalAluminum`, `Size = (0.47, 0.47, 1.47)`) + `LensDisc` (`Neon`, `Z = -0.675`); pure circular Dual-SpotLight with zero rectangular `VolumetricBeam` (`SpotLight`/`BeamSpot` `66°`, `Range = 55`, `Brightness = 1.95`, `Shadows = true` + `SpillSpot`/`BeamSpill` `104°`, `Range = 34`, `Brightness = 0.38`, `Shadows = false`); rotational `smoothedLightCF:Lerp` (`0.20`).
- **SUBLEVEL 13 AAA Underground Bunker Lobby Kit, PBR Textures & Ambiance (`Workspace.Lobby.LobbyAAA_Visuals`, `ReplicatedStorage.Assets.Sublevel13LobbyKit`, `LobbyAmbianceClient`):**
  - Source & Exports: `assets/models/Sublevel13_Lobby_AAA.blend` (`58,526,729` B), `.fbx` & split `.glb` packs in `assets/exports/sublevel13_lobby_aaa/`, `2048×2048` PBR PNGs (`LobbyConcrete_*`, `LobbyRustedSteel_*`, `LobbyWetFloor_*`) + `1024×1024` `LobbyHazardTrim_*` in `assets/exports/sublevel13_lobby_aaa/textures/`, Blender renders `renders/lobby_aaa_check/{lobby_hero_wide.png, airlock_closeup.png, props_and_benches.png}`.
  - Open Cloud Model IDs (`creatorId = 2440316045`): `Sublevel13_LobbyAAA_Arch` (`116309564455064`), `Sublevel13_LobbyAAA_Airlock` (`107610874834911`), `Sublevel13_LobbyAAA_ExhaustFan` (`106770450633353`), `Sublevel13_LobbyAAA_FloorGrate` (`85987850085558`), `Sublevel13_LobbyAAA_Props` (`90135933165381`).
  - Baked PBR `SurfaceAppearance` Sets (`AlphaMode = Opaque`):
    - `Mat_LobbyConcrete`: `ColorMap = 84011559686919`, `NormalMap = 71983980900014`, `RoughnessMap = 134493726949724`, `MetalnessMap = 131391246971725`
    - `Mat_LobbyRustedSteel`: `ColorMap = 121933764468239`, `NormalMap = 93780532653719`, `RoughnessMap = 132912662695074`, `MetalnessMap = 75717497633448`
    - `Mat_LobbyWetFloor`: `ColorMap = 91534331581830`, `NormalMap = 137925838194359`, `RoughnessMap = 118543947701883`, `MetalnessMap = 131391246971725`
    - `Mat_LobbyHazard`: `ColorMap = 77373829283321`, `NormalMap = 105806020312804`, `RoughnessMap = 80473071519266`, `MetalnessMap = 131391246971725`
  - Assembled Lobby (`Workspace.Lobby.LobbyAAA_Visuals`, `VisCollideErr = 0`, center floor completely open): recessed `Lobby_WallBay`s (`Arch = 35`), `8` `Lobby_ButtressPillar`s, coffered ceiling + central `Lobby_ExhaustShaft` & spinning `Lobby_TurbineFan` (`Ceil = 38`), `Lobby_FloorTile` + symmetric `Lobby_FloorGrate` lanes (`Floor = 61`), `4` `Lobby_Airlock` bulkheads + hazard thresholds + steel interiors (`Solo, Duo, Trio, Squad`), `5` sculpted `Lobby_IndustrialBench`es under all `10` working `Seat`s, `TelemetryCabinet_W`, `Barrels_*`, `SupplyCrate_*`, `FireCabinet_*`, `CableCoil_*`, `PipeRun_*` (`Props = 18`), lore stencils (`SECTOR 04`, `SUBLEVEL 13 — RESTRICTED ACCESS`, `PROTOCOL: CHECK YOUR FLASHLIGHT BEFORE DEPLOYMENT`), plus `DustVolume.AmbientDust` & `LobbyPipeSteam_1/2`.
  - `LobbyAmbianceClient` (`StarterPlayerScripts.Modules.LobbyAmbianceClient`, wired in `ClientMain`): spins `Lobby_TurbineFan` at `34 deg/s`, flickers `DefectiveFlickerLight` + `FluorescentBuzz` (`9112823813`), and plays soft `LobbyBunkerVentHum` (`9112889082`, `PlaybackSpeed = 0.72, Vol = 0.14`) strictly outside matches (`InMatch ~= true`).
- **Player Controller `[M]` Cursor Lock & Top-Center Directives (`PlayerController`, `GameHUD`):**
  - `PlayerController`: enforces `UserInputService.MouseIconEnabled = false` alongside `Enum.MouseBehavior.LockCenter` whenever cursor is re-locked during active play (`CursorUnlocked == false`), leaving only `CrosshairDot` visible.
  - `GameHUD.DirectiveBanner`: top-center (`UDim2.new(0.5, 0, 0, 20)`, `ToastStack` shifted to `Y = 86`) per-match milestone hint banner for Stage 0 override code, Stage 1 stairwell/Airlock 01, main corridor 4-key search, Stage 2 2-fuse power outage, Stage 3 exit escape, and critical battery `[B]` swap.

## Lighting & VFX Recipes (`LightingController`)
- **`Lobby` Zone:** `Brightness = 0.00`, `Ambient = RGB(36, 44, 56)`, `OutdoorAmbient = RGB(24, 30, 40)`, `ExposureCompensation = 0.60`, `EnvironmentDiffuseScale = 0.52`, `EnvironmentSpecularScale = 0.80`, `Atmosphere = {Density=0.24, Offset=0.25, Haze=1.10, Color=RGB(22,30,40), Decay=RGB(10,14,20)}`, `CC = {Bright=0.04, Contrast=0.11, Sat=-0.10, Tint=RGB(238,246,255)}`; `Workspace.Lobby.Lighting` (`25` emitters: Tier 1 cold `SpotLight`s `88° / 56 / 7.6` incl. `Tier1_WestSouth`/`Tier1_EastSouth` + `CeilingBounce` `1.50` [`1.85` under Turbine] + volumetric `Beam` shafts + `DefectiveFlickerLight` `5.6`, Tier 2 crimson Airlock lights `3.8` + interior `1.9`, Tier 3 soft rim/bench fills `1.50`).
- **`HorrorMap` Zone:** `LightingStyle = Enum.LightingStyle.Realistic` (`PrioritizeLightingQuality = true`), `Brightness = 0.00`, `Ambient = RGB(6, 8, 10)`, `OutdoorAmbient = RGB(6, 8, 10)`, `ExposureCompensation = 0.12`, `EnvironmentDiffuseScale = 0.15`, `EnvironmentSpecularScale = 0.35`, `HorrorAtmosphere = {Density=0.42, Offset=0.20, Glare=0.00, Haze=2.00}`, `HorrorColorCorrection = {Brightness=-0.01, Contrast=0.12, Saturation=-0.24}`; corridor `CeilingFix_1..8` (`FixtureSpot` `Angle = 82°, Brightness = 1.60, Range = 30, Shadows = true`, `PointLight` `Brightness = 0.35, Range = 18`).
- **Post-FX:** `HorrorBloom` (`Threshold = 1.30`, `Intensity = 0.45`, `Size = 24`), Camera `Sector13ModalBlur`, Camera `Sector13GradeStack` (priorities: `Hiding=5`, `LowHealth=10`, `Chase=20`, `Jumpscare=100`)

## SafeZone Start Sequence Geometry (`Workspace.HorrorMap.SafeZone`)
- **Stage 1 — `FreightElevator` (`X = 26..52, Z = 366..392, Floor Y = 11.0`):** Matte diffuse industrial materials (`Concrete`/`BunkerConcreteWall` `RGB(108,114,124)` walls/ceiling, `Slate`/`BunkerTileFloor` `RGB(92,98,108)` floor, matte `Slate`/`Plastic` props & `IntroBlastDoor` with `Reflectance = 0`, `CastShadow = false` on all transparent `SafeZone` zone/prompt bounds) for clean flashlight illumination without metallic glare; `SpawnPad (39, 11.1, 379)`, flickering `ElevatorFlickerBulb`, `CARGO LIFT B-13` console, 3 decoy `ProximityPrompt`s (`StorageShelf_West.DecoyCratePrompt`, `ToolBench_East.DecoyToolCasePrompt`, `ServicePanel_South.DecoyPanelPrompt`), hidden `SecurityCodeLocker` (`MAINT. BOX #04` at SW corner `(29.8, 14.5, 368.3)` screened by `CoverCrate_1`/`2`), `IntroBlastDoor @ Z=392`, `ElevatorKeypad @ (46.5, 15.2, 390.7)`.
- **Stage 2 — `StairwellCorridor` (`Z = 392..424`):** Blender `Blender_Stairwell` + `SWUpperLandingSlab` + smooth collision `StairWalkRamp` (`Y = 11 -> 1`), shielded `StairSconce_1/2` (`Y = 11.9 / 8.7`) inside `WallCage_Stair_1/2` and shielded `WestPassageLamp` inside `CagedLight_WestPassage`, crimson `"DANGER — DO NOT PROCEED"` warning sign (`AutoLocalize = true`) at North landing (`Z = 423.85`), turning West (`X = 18..45, Z = 414..424`) into the split `EastWall` doorway.
- **Stage 3 — Safe Room & `AirlockExitDoor` (`X = -18..+18, Z = 400..432, Floor Y = 1.0`):** `RespawnPad (0, 1.1, 416)`, `SafeObject`, `FuseBox`, `ExitDoor`, `SafeRack_NW`/`SW`, `SafeWorkbench` (with spare `Loot_Battery` spawn `(15.2, 4.65, 407.5)`), `NorthWall_A/B` & `Lintel` sealed to `Y = 17.5` (`0.5`-stud ceiling gap fixed), legacy `SafeBarrierBeam` removed, and heavy `AirlockExitDoor` (`"AIRLOCK 01"`, `AirlockDoorPrompt`) at `Z = 432`.
- **SafeZone Enforcement:** `ZoneBounds`, `ElevatorZoneBounds`, and `StairsZoneBounds` (`SafeZoneNoEntry` `PathfindingModifier`), `0` structure/stairwell overlaps (`minWallDist = 1.50`), `LockerSpot_19` (`-2.6, 1.1, 514.0`) & `LockerSpot_20` (`2.6, 1.1, 546.0`) clear of walls (`0` overlaps), plus `MonsterManager.isInSafeZone` covering all 3 zones.

## Intro Loading, Jumpscare & Matchmaking Lock Systems
- **Cinematic Intro Loading Screen (`Sublevel13_IntroLoading`, `DisplayOrder = 999`, `IgnoreGuiInset = true`, `AutoLocalize = true`):**
  - `ReplicatedFirst.RemoveDefaultLoading` (`LocalScript`): calls `ReplicatedFirst:RemoveDefaultLoadingScreen()` immediately on client load.
  - `StarterPlayerScripts.Modules.IntroLoadingUI` (`ModuleScript`, `--!strict`): black backdrop, pulsing crimson glow, 24 drifting ash/dust particles, rusty gear + blood-stained `"SUBLEVEL 13"` (`Creepster`) logo + 7 blood drips, rotating 4-blade fan, cycling English status lines (`"Initializing underground systems..."`, `"Checking elevator stability..."`, `"Listening..."`), 30s nonlinear 10-segment `NumberValue` tween bar (`1% -> 100%`) + `1.5s` fade-out, and bottom-right `[ SKIP ]` (`SkipButton`) dismissing in `0.5s`.
  - Wired at start of `StarterPlayerScripts.ClientMain` (`IntroLoadingUI.Play()` before `UIController.Init()`).
- **SUBLEVEL 13 V5 Horror Monster & B&W Analog-Horror Jumpscare Assets (`assets/exports/sublevel13_monster_aaa/`, `assets/exports/sublevel13_jumpscare/`):**
  - Open Cloud Model ID (`creatorId = 2440316045`): `Sublevel13_MonsterV5_Rig` (`111649833891414`, calibrated to `10.000` studs / `18,320` tris / `25` Dual-Quaternion `Bone`s).
  - Baked `2048×2048` PBR `SurfaceAppearance` (`AlphaMode = Opaque`): `ColorMap = 119845828398201`, `NormalMap = 115583616287008`, `RoughnessMap = 123139988630040`, `MetalnessMap = 77308910458322`.
  - Animations: `baked_clips_aaa.json` -> `AnimationRegistry` (`Monster_Idle`, `Monster_Patrol_Walk`, `Monster_Chase_Run`, `Monster_Attack_Jumpscare`, `Monster_Stun_Shove` + aliases) & `MonsterAnimator` (`Bone.Transform`).
  - B&W Analog-Horror Jumpscare Images (`1024×1024`):
    - Main Monster (`assets/exports/sublevel13_jumpscare/`): `Jumpscare_Face_BW.png` (`rbxassetid://104778124604997`), `Jumpscare_Face_BW_Inverted.png` (`rbxassetid://92790450804670`)
    - Locker Entity (`assets/models/LockerEntity_Jumpscare_AAA.blend` -> `assets/exports/sublevel13_locker_jumpscare/`): `LockerEntity_BW.png` (`rbxassetid://103154110466679`), `LockerEntity_BW_Inverted.png` (`rbxassetid://129424714132671`), `LockerEntity_BW_Zoomed.png` (`rbxassetid://90695761787708`)
    - Threshold Lurker Door-Trap (`assets/models/DoorTrap_Lurker_AAA.blend` -> `assets/exports/sublevel13_doortrap_jumpscare/`): `DoorTrap_Face_BW.png` (`rbxassetid://134956311433793`), `DoorTrap_Face_BW_Inverted.png` (`rbxassetid://75579302512814`), `DoorTrap_Face_BW_ExtremeClose.png` (`rbxassetid://118435750415851`)
- **Restored Jumpscares (`JumpscareClient`, `DoorTrapJumpscareClient`):**
  - `JumpscareClient` preloads Main & Locker B&W portraits + `DoorBang`, `LockerOpen`, `LockerJumpscareScream`, `MiniScare`, `JumpscareScream`, `JumpscareShriek`, `ShockStab`; `"LockerScare"` runs `runLockerBWAnalogJumpscare` (`1.25s` `#000000↔#FFFFFF` strobe w/ Inverted & Zoomed 1-frame swaps, `0.80x→1.55x` lunge, `±20–38 px` shake, `±6°–11°` roll, `DoorBang`+`LockerOpen`+distorted scream, `0.45s` `#000000` silence, zero red flashing).
  - `DoorTrapJumpscareClient` preloads all `3` Threshold Lurker portraits + `DoorBang`, `JumpscareScream`, `JumpscareShriek`, `Heartbeat`; `TriggerDoorJumpscare` runs `0.00–0.14s` `0.45x→1.70x` lunge + `70→96` FOV punch + `Camera.Value+5` pitch kick -> `0.14–1.15s` `#000000↔#FFFFFF` strobe w/ glitch bars -> `0.35s` `#000000` silence -> `2.0s` non-lethal panicked `Heartbeat` fade-out & camera tremor. See [[06_HORROR_AI_DOORS_AND_JUMPSCARES]].
- **Hard Lobby Matchmaking Exit Lock (`LobbyManager`, `LobbyUI`, `Workspace.Lobby.Queues`):**
  - `PhysicsService` collision groups: `Default` vs `MatchmakingBarrier` = `false` (free entry); `QueuedPlayer` vs `MatchmakingBarrier` = `true` (physical doorway block).
  - Invisible `MatchmakingBarrier` parts (`14.8 x 13.0 x 1.2`, `CanCollide = true`, `CollisionGroup = "MatchmakingBarrier"` at `(tz.X, 7.2, -63.8)`) mounted on `Solo`, `Duo`, `Trio`, `Squad`.
  - Server boundary clamp (`Z > -64.6` / `|X - cx| > 6.4` -> clamped back inside `Z <= -67.8`) + rate-limited (`1.8s`) `ExitBlockedNotice` driving `Sector13_HUD.ExitBlockedToast` (`"Use the LEAVE button to exit"`, `2.0s` auto-hide); `LeaveQueue` (`LEAVE`) restores `"Default"` collision group before teleporting to `ExitPoint`.

Back to [[00_PROJECT_HUB]]
