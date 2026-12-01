# Game Design Specification — South Hell Inspired

## Language & Tone
- **100% English** across all in-game UI, signage, prompts, room names, and feedback.
- Heavy industrial bunker aesthetic (`Lighting.Technology = Future`, `Brightness = 0.15`, `HorrorAtmosphere` `Density = 0.48`).

## Lobby & Multi-Server Queues
- 4 Match Gates: `Solo (1)`, `Duo (2)`, `Trio (3)`, `Squad (4)` players.
- Leader chooses difficulty:
  - **Easy:** `3` Lives (`MonsterSpeed = 12.5`, `MoneyMultiplier = 1.0x`)
  - **Hard:** `2` Lives (`MonsterSpeed = 16.5`, `MoneyMultiplier = 1.75x`)
  - **Nightmare:** `1` Life (`MonsterSpeed = 21.0`, `MoneyMultiplier = 3.0x`)
- Dedicated server matchmaking via `TeleportService:TeleportAsync(MatchPlaceId, party, opts)` (`ShouldReserveServer = true`) with automatic local/Studio seamless fallback when `MatchPlaceId == 0` or `RunService:IsStudio()`.

## Camera, Controls & Hotbar
- **Lobby:** `CameraMode.Classic` (3rd-person, Leaderboard visible).
- **Match:** `CameraMode.LockFirstPerson` (Default Backpack & Leaderboard disabled).
- **Custom 7-Slot Hotbar (`1–7` / Mouse Wheel / Click):**
  - Slot `1` spawns with **Flashlight** (toggle with `[F]` or `Left-Click`).
  - Keys (`Key_Red`, `Key_Blue`, `Key_Yellow`, `Key_Green`), `Fuse`, and `BatteryPack` occupy inventory slots and display animated 3D First-Person Viewmodels.
- **Movement:** `[Shift]` Sprint (generates noise), `[C]` / `[LeftControl]` Crouch (stealth & camera lower), `[E]` Interact / Exit Hiding Locker.

## Match Progression
- **Stage 0 (Start Room):** Player spawns sealed behind `IntroBlastDoor`. Open `SecurityCodeLocker` on the East wall to read the randomized 4-digit override code -> enter code into `ElevatorKeypad` -> `IntroBlastDoor` unseals and Stalker grace timer begins.
- **Stage 1 (Vault Keys):** Open single-door hollow `SpawnedLockers` -> pick up physical 3D loot on `ShelfMid` (`Key_*`, `BatteryPack`, `CashStack`) -> equip matching Key in hand to unlock all 4 colored locks -> `SafeWheel` spins & `SafeDoor` opens.
- **Stage 2 (Emergency Power):** Red alarm beacons activate (`6` lights) -> retrieve `2` Power Fuses -> equip Fuse in hand and insert into `FuseBox`.
- **Stage 3 (Extraction):** `ExitDoor` opens -> escape to claim win bonus (scaled by Difficulty & Class).

## Monster AI & Spatial Audio
- Phases: `Patrol`, `Investigate` (sprint noise / lost target), `Chase` (accelerated pursuit).
- Client 60 FPS `Motor6D.C0` skeletal animation + binaural 3D spatial `MonsterStep` footsteps (`InverseTapered`, `85` stud range) & looping `MonsterGrowl` (`55` stud range) for directional headphone awareness.
- `< 40` stud heartbeat + radial vignette (`HorrorEffects`) + full Jumpscare on catch / `Jumpscare All`.

## Character Classes
- `Rookie` ($0), `Ghost` ($500 — silent sprint), `Sprinter` ($1200 — +20% speed, +30% stamina), `Technician` ($2500 — 2x slower battery, 1.5x faster search), `Scavenger` ($4000 — +50% cash), `Survivor` ($7500 — 1 attack shield per match).

Back to [[00_PROJECT_HUB]]
