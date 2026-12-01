# Roblox Fishing Project

Next-Gen stylized Roblox fishing game codebase, 10-second escalating RNG cutscene system, Blender procedural generation pipelines, and Roblox Mastery / Stud UI kits.

## Structure
- `src/FishingCutsceneSystem/` — Modular `--!strict` Luau 10-second RNG cutscene & VFX reveal system (`CutsceneController`, `CameraDirector`, `VFXDirector`, `EnvironmentDirector`, `SilhouetteDirector`, `UIDirector`, `AudioDirector`, `AssetFactory`, `RarityTiersConfig`, `FishCatalogConfig`).
- `tools/fishing_cutscene/` — Blender 3D asset generator & Luau static auditor/packager.
- `tools/roblox_kits/` — Ready-to-use `StudUI` / `StudMotion` / `CheckUIIcons` & `Roblox Suite` helper scripts.
- `ObsidianVault/` — Project architecture docs, changelog, and LihFolk Vault V2 knowledge base + imported kits.
