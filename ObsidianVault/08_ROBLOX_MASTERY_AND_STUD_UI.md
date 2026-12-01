# 08 — Roblox Mastery Kit & Stud UI Clean Roblox (Permanent Knowledge Base)

> **Global Antigravity Plugin:** `~/.gemini/config/plugins/roblox-mastery/` (**28 unified skills** + always-on `rules/AGENTS.md`, live-verified in Antigravity Language Server, `0` errors, `0` collisions with `ObsidianVault/skills/`).
> **Workspace Ready-to-Use Luau Kits:** `tools/roblox_kits/stud_ui/` & `tools/roblox_kits/roblox_suite_scripts/`.
> **Workspace Auto-Discovery:** `.agents/skills.json` automatically mounts all **22 LihFolk skills** in `ObsidianVault/skills/`, and root `AGENTS.md` binds project standards automatically on session start.

---

## 1. Sources Merged (100% Lossless)
1. **`EL4CTEO/roblox-skills` (23 skills)** — Verified against **Roblox Studio 0.748 (Nov 2026)**, `--!strict` Luau + new type solver, complete `deprecated-apis.md` catalog.
2. **`nonlooped/roblox-suite` (16 skills + 24 reusable Luau scripts & unit tests)** — Deep references, `roblox-vfx`, `roblox-rojo`, `roblox-core`, `roblox-suite-hub`, plus production helper scripts merged losslessly into matching domain skills (`references/suite/` + `scripts/` + `tests/`).
3. **`Stud-UI-Clean-Roblox` (`stud-ui-clean-roblox`)** — Complete measured simulator UI design system (extracted from 17 ScreenGuis / ~7,700 instances): `StudUI.luau`, `StudMotion.luau`, 1,022-icon `CheckUIIcons.luau`, 7 design references, 6 example builders, and 14 reference screenshots.

---

## 2. Installed Global Skills Map (`roblox-mastery` — 28 Skills)

| Category | Skills | Bundled Ready Luau Scripts & Key References |
|---|---|---|
| **UI & Stud Simulator** | `stud-ui-clean-roblox`, `roblox-ui` | `StudUI.luau`, `StudMotion.luau`, `CheckUIIcons.luau` (1,022 icons), 6 UI examples, `UIParticlePool.lua`, `gui-containers.md` |
| **Luau & Architecture** | `roblox-suite-hub`, `roblox-luau`, `roblox-core`, `roblox-architecture`, `roblox-code-review` | `ServiceHelper.lua`, `deprecated-apis.md`, `type-system.md`, `stdlib-cheatsheet.md`, `streaming.md` |
| **Data, Net & Security** | `roblox-data-stores`, `roblox-networking`, `roblox-security`, `roblox-monetization`, `roblox-open-cloud` | `SafeDataStore.lua`, `BudgetMonitor.lua`, `RateLimiter.lua`, `PassPurchaseHelper.lua`, `OpenCloudRequest.lua`, `policyservice.md`, `subscriptions.md` |
| **Gameplay & World** | `roblox-game-systems`, `roblox-physics`, `roblox-characters-animation`, `roblox-npc-ai`, `roblox-world-building`, `roblox-vfx`, `roblox-audio`, `roblox-input`, `roblox-text-chat`, `roblox-teleport-matchmaking` | `DoorHinge.lua`, `PlatformMover.lua`, `Suspension.lua`, `VehicleController.lua`, `AnimationLoader.lua`, `IKSetup.lua`, `TweenHelper.lua`, `NPCPathFollower.lua`, `PatrolBehavior.lua`, `EffectBurst.lua`, `AudioBus.lua`, `TeleportHelper.lua` |
| **MCP, Rojo & QA** | `roblox-studio-mcp`, `roblox-rojo`, `roblox-tooling`, `roblox-testing`, `roblox-performance`, `roblox-analytics-liveops` | `MCPReadyChecker.lua`, `StudioModelProbe.lua`, `TestRunner.lua`, `DebugDraw.lua`, `Logger.lua`, `stylua.toml`, `selene.toml`, `rokit.toml` |

---

## 3. Core Rules Absorbed (Zero-Deprecated 2026 Roblox Standard)
- **Strict Luau:** `--!strict`, `game:GetService(...)`, `task.wait/spawn/delay/defer`, `*Async` APIs.
- **No Legacy APIs:** `LinearVelocity`/`AlignPosition`/`AlignOrientation` (never `BodyVelocity`/`BodyGyro`), `workspace:Raycast`/`GetPartBoundsInBox` (never `Ray.new`/`Region3`), `Animator:LoadAnimation` (never `Humanoid:LoadAnimation`), `GetMarkerReachedSignal` (never `KeyframeReached`), `TextChatService` (never legacy `Chat`), `TeleportAsync` + `TeleportOptions`.
- **Server Authority & Economy:** Validate everything server-side; `UpdateAsync` (pure non-yielding callback) + `pcall` + session locking + `BindToClose`; idempotent `ProcessReceipt` tracking before `PurchaseGranted`; check `PolicyService`.
- **World Building:** Set all `Instance` properties BEFORE `.Parent`; use `Model:PivotTo()`; disable `CanCollide/CanTouch/CanQuery` on decorative parts.

---

## 4. Stud UI Clean Roblox — Key Design Tokens & Rules
- **Layout & Scaling:** Offset pixels only at **`1050×620`** reference; one `WindowScale` `UIScale` per root (`size × clamp(min(vx/1050, vy/620), 0.52, 1.18)`); one `ButtonScale` per clickable.
- **Typography:** ONLY `Montserrat Heavy` (windows), `GothamSSm Heavy` (HUD/buttons), `Montserrat Bold` (descriptions).
- **Depth & Outlines:** Every label gets a `Contextual` `Round` `UIStroke` tinted dark to its surface hue (never pure `#000`), plus 2 px dark extrusion via `UI.ShadowText`.
- **Windows:** Translucent dark glass (`0.5` black) + colored stud header + overflowing `-10°` 96 px icon + chunky red `X` + camera blur (`18`) & FOV `+8`.
- **Color Semantics:** `green` = cash/confirm, `purple` = Robux/skip, `red` = shop/locked/destroy, `blue` = primary nav, `yellow/orange` = premium/claim-all/restock, `gray` = done; rarities `Common -> Cosmic`.
- **French Part Names:** Keep `Fenetre`, `Entete`, `Corps`, `Biseau`, `Face`, `Fond`, `Texte`, `Ombre`, `Icone` so `StudUI` & `StudMotion` bindings work out of the box.

Back to [[00_PROJECT_HUB]]
