# Master Roadmap — Sector -13

## ETAP 1 (Completed & Verified) — Core Architecture, First-Person, Hotbar, Start Quest & Audio
- Obsidian Vault (`ObsidianVault/`) for persistent documentation and IDs
- Multi-Server `TeleportService` architecture (`Lobby` -> reserved dedicated `MatchPlaceId`)
- Camera mode lock: Classic 3rd-person in Lobby, `LockFirstPerson` during active Match
- Custom 1–7 Horror Hotbar + smooth 60 FPS First-Person Viewmodel (`Flashlight` default in Slot 1)
- Fixed Supply Lockers: single outward-swinging hinged door, hollow interior + `ShelfMid`, physical pickable 3D loot (`Key_*`, `BatteryPack`, `CashStack`)
- Upgraded 4-Lock Vault Safe: must equip colored Key in hand to insert, animated spinning `SafeWheel`
- Sealed Start Room Quest: `SecurityCodeLocker` (random 4-digit override code per match) -> `ElevatorKeypad` terminal UI -> sliding `IntroBlastDoor` -> unlocks Stage 1 & Monster spawn
- 60 FPS Client-driven `MonsterAnimator` (`Motor6D.C0` limbs/head/torso) + 3D spatial footsteps (`MonsterStep`) and looping `MonsterGrowl`
- AI Horror Loading Screen + Repositioned HUD (zero Top-Right Roblox Leaderboard overlap)

## ETAP 2 (Completed & Verified) — Labyrinth HorrorMap, Tall Wardrobes, AI Meshes & PBR Materials
- Rebuilt `HorrorMap` (`Z = 433..635`, `X = -96..+96`) into a tangled asymmetric 6-wing looping labyrinth (`Collapsed Intake`, `East Steam & Boiler Labyrinth`, `West Records Archive Maze`, `North Medical Bay`, `Far-North Substation Core`, `Maintenance Bypass Corridors`)
- Placed **10 Massive Tall Hiding Wardrobes** (`9.5` studs tall, animated `LeftDoor` + `RightDoor`, 100% Stalker safety)
- Placed `18` Bulkhead Doors, `28` outward-facing Hollow Supply Lockers, `8` Fuse Spawns, `26` Patrol Waypoints, `8` Stage-2 Alarms
- Generated & integrated Studio 3D AI meshes (`HospitalGurney`, `ElectricalGenerator`, `ArchiveShelfRack`, `OilBarrelCluster`, `SecurityDesk`) and PBR materials (`BunkerConcreteWall`, `BunkerTileFloor`)
- Added floor puddles, creeping mist, ambient dust motes, pipe steam jets, and generator sparks

## ETAP 3 (Completed Highlights) — Blender Showcase, Bugfixes & AAA Textured HUD
- Built 8-model sculpted/beveled PBR gallery showcase in Blender 5.3.0 + rendered EEVEE preview + exported 8 `.fbx` models
- Fixed `1–7` Hotbar key interception (`ContextActionService` high-priority binding), tactical cylindrical Flashlight viewmodel + triple-layer camera `FlashlightLightRig` (`11 / 3.2 / 1.3`), locker cash `$0–$10` with `$0` most frequent, and `120s` delayed Stage-2 Fuse blue Highlight

## ETAP 4 (Completed & Verified) — *South Hell* AAA Visual, Lobby, Audio, VFX & Minimalist UI Overhaul
- **Lobby Transit Concourse (`Workspace.Lobby`):** Complete rebuild into *Sector -13 Transit Concourse* with concrete pilasters, corroded wainscot dados, rusted pipes/valves, boarded backlit windows, ceiling steel I-beam trusses, central iron drain grate & puddles, Class Terminal alcove, Quarantine Generator bay, 8 hanging cage lamps + volumetric cones (`LampBuzz`), 3 sparking cables, and dust/mist emitters (preserving all 4 Queue bays & `ShopPrompt`)
- ***HorrorMap* Anti-Flat-Wall Dressing & Lighting:** `Lighting.Brightness = 0.11`, `HorrorAtmosphere.Density = 0.52`, cold desaturated `ColorCorrectionEffect` + `BloomEffect`, `83` wall pilasters, `45` pipe runs, baseboards, `17` overhead ceiling I-beams, `19` boarded windows/vents, `12` wet puddles, `SafeZone` glowing threshold `Beam`, `8` flickering `LampBuzz` lights, `10` sparking cables, and `8` wing dust volumes
- **Visceral *South Hell* Audio & Stalker Presence:** Replaced `Heartbeat` (`9043365842` + BassBoost EQ, 48-stud range up to `1.47` Vol / `1.85` speed) & `ChaseMusic` (`1843357809`), added `ChaseTerror` strings (`9041749034`), `ChaseStinger` (`1842383968`) + `ShockStab` (`1845391028`), 3D `LampBuzz`, `TransformerHum`, `ElectricSpark`, and added `GlowingEyeL/R`, `EyeGlow`, and `ShadowAura` onto `HorrorMonster`
- **Player Feel & Volumetric Flashlight:** Sprint FOV `70 -> 82` (`86` during active chase), smoothed `CameraBobbing` + Perlin `PanicShake`, and raycast-clamped volumetric `VolumetricBeam` on `FlashlightLightRig`
- **AAA Diegetic Minimalist UI:** Rewrote `LobbyUI`, `GameHUD` (with 4px `CrosshairDot`), `ShopUI`, and `KeypadUI` into smoked obsidian `#07090C` dark cinema minimalism with 1px bone hairlines & crimson accents
- **Blender 5.3 Full-Body Stalker:** Sculpted 65-part full-body `SouthHellStalker_FullBody.fbx` with glowing eyes, fanged maw, exposed ribs & claws (`blender_stalker_render.png`)

Back to [[00_PROJECT_HUB]]
