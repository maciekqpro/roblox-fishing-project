# 07 — Next-Gen Ultra-Vibrant Roblox Stud Fishing Map (`FishingMap_NextGen_AAA.blend`)

> **Blender 5.3.0 Masterpiece Environment (V2 Ultra-Vibrant Roblox Stud Overhaul)** built procedurally via BlenderMCP (`tools/fishing_map_builder/`) obeying [[05_3D_QUALITY_AND_ANIMATION_STANDARDS]] and `AGENTS.md` Zero-Slop Policy (`1 BU = 1m`, `~120m × 120m` playable footprint within a `144m × 144m` sculpted & stepped Roblox terrain skirt).

---

## Scene Files & Modular Scripts
- **Blender Source:** `assets/models/FishingMap_NextGen_AAA.blend` (`167,791` verts, `181,412` polys, `0` N-gons, **`0` 3D grass blades**, `0` boats/campfires/tents)
- **Reusable Stud Node Group:** `NG_Roblox_Studs` (procedural raised circular Roblox studs + `1×1` beveled tile seams + bump/roughness/albedo highlights across terrain, sand, cliffs, snow, cobblestones, docks, roofs, and cave stones)
- **Builder Package:** `tools/fishing_map_builder/` (`core.py`, `terrain_math.py`, `materials.py`, `terrain.py`, `water.py`, `cliffs_ruins.py`, `secret_cave.py`, `village.py`, `docks_bridge_paths.py`, `foliage.py`, `props_lighting_fx.py`, `cameras_render.py`, `build_all.py`)
- **V2 Stud Verification Renders (`1920×1080`, Cycles GPU CUDA, `AgX - Punchy`, `Exposure = +0.25`, Compositor `Saturation = 1.28` + `Fog Glow`):** `renders/fishing_map_stud_v2/`
  - `01_overview_stud.png`
  - `02_village_docks_closeup.png`
  - `03_waterfall_cave_check.png`
  - `04_secret_cave_interior_stud.png`

---

## Modular Collection Breakdown (Roblox-Export Ready)

| Collection | Contents | Key Assets & Notes |
|---|---|---|
| `00_Terrain_Ground` | `6` objs (`6` meshes) | Clean sculpted & terraced Roblox Stud terrain (`Terrain_Main_Ground`) + `11` chunky stepped grass terrace pads (`Terrain_Terrace_RockRisers` / `Terrain_Terrace_StudGrassCaps`), stepped shoreline rock blocks, river pebbles, submerged aquatic flora (**0** noisy 3D grass tufts) |
| `01_Water_System` | `11` objs (`11` meshes) | Glowing crystal-turquoise (`#26E8FF`) to vibrant azure (`#0E8EF8`) lake (`Lake_Crystal_Surface`) with Noise-warped Voronoi sunlit caustic ripples & shadow-ray bypass, NW inlet stream, SE outlet river, upper waterfall stream, 5 translucent waterfall curtains, pure `#FFFFFF` foam, 28 splash mist puffs |
| `02_Cliffs_Mountains_Ruins` | `8` objs (`8` meshes) | Layered 3-tier horizontal-stepped chunky Roblox cliff blocks (`Cliffs_Stepped_RockBlocks` + `Cliffs_Stepped_StudGrassCaps`), 5 multi-tiered stepped Roblox mountain massifs (`Mountains_Stepped_Massifs` + `#F5F9FF` `Mountains_Stepped_SnowCaps`), 16 studded stone steps, ancient studded ruins archway/walls & wooden cliff fences |
| `03_Secret_Waterfall_Cave` | `28` objs (`16` meshes) | Walkable double-walled tunnel (`(18.4, 15.4)` -> `(26.2, 24.9)`) & spacious cavern (`~19m × 17m × 9.2m` at `(31.5, 31.5)`) with stepped slate-blue Roblox wall blocks, glowing `#00E5FF` subterranean pool, studded stone bridge, studded circular flagstone island, 3-step octagonal studded stone pedestal (`Z = 1.90m` clear top + `#00F5FF` runes), framing archway, 22 `#00F0FF`/`#18FFD0` crystal clusters, 4 warm `#FFB833` lanterns, golden skylight `SPOT` + `GodRay` cone |
| `04_Village_FishShop` | `40` objs (`37` meshes) | Hero `FISH SHOP` (honey-cedar studded deck, open counter, royal-blue/cream striped awning, royal-blue studded shingle roof, 3D `FISH SHOP` sign, colorful festival string lights, crates/barrels/table/stools) + `Cottage 1` (cream plaster, coral-terracotta studded shingles, brick chimney, glowing windows) + `Cottage 2` (bright emerald siding, cyan-teal studded shingles, flower box) |
| `05_Docks_Bridges_Paths` | `30` objs (`26` meshes) | `Dock_West`, `Dock_SouthWest`, `Dock_East` in warm honey-cedar `#C87A3B` studded planks + warm string lights + coiled ropes/barrels/crates; `Bridge_Outlet` arched footbridge; `~320` studded cobblestone slabs & rustic wooden fences |
| `06_Foliage_Trees_Grass` | `86` objs (`86` meshes) | `78` chunky layered star-bevel bright green Roblox pines (`#20AD40` / `#32CD32` / `#4AE244`), `12` chunky cloud-block broadleaf trees (`#46DE3A`), `27` chunky blossom bushes, `95` clean bright flower pops (pink, yellow, sky-blue, purple, white), fallen mossy log, stumps, spotted mushrooms, lily pads + lotuses, reeds/cattails, blocky cliff vines |
| `07_Props_Lighting_FX` | `17` objs (`5` meshes) | `12` standing wooden lantern posts (`#FFB833`), `7` pure `#FFFFFF` chunky beveled Roblox 3D clouds, golden sun sparkles |
| `08_Cameras_StudioLights` | `6` objs | `Sun_GoldenDaylight` (`#FFF5DB`, `Energy = 4.6`) + shadowless `Sun_SkyBounceFill` (`#B8E2FF`, `Energy = 0.75`), `World_StylizedSky` (`#2E9CFF`–`#9AD8FF`), `FishingMap_Compositor` (`Fog Glow` + `Saturation = 1.28`), and 4 verification cameras |

---

## 5-Phase Asset-First Production Workflow — Phase 1: Nature Asset Library (`ASSET_LIBRARY_NATURE`)
- **Dedicated Scene:** `Asset_Showcase` inside `assets/models/FishingMap_NextGen_AAA.blend` (main map `Scene` and all 9 collections left 100% untouched).
- **Builder Script:** `tools/fishing_map_builder/phase1_nature_library.py` (fixed `core.bm_add_tapered_cyl` bevel material-index preservation).
- **15 Hero Nature Assets (`8,877` verts, `12,896` polys, `0` N-gons, all seated at `minZ = 0.000`):**
  - **3 Stylized Pines:** `Nature_Pine_Tall` (`10.18m`, 6 tiers), `Nature_Pine_Medium` (`8.02m`, 5 tiers), `Nature_Pine_Bent` (`7.57m`, curved trunk + 5 tiers) — scalloped overhanging star boughs, flared roots, vertical `#1B7D35 -> #6AF248` gradient.
  - **2 Stylized Oaks:** `Nature_Oak_LushRound` (`7.60m`, 15 faceted clusters), `Nature_Oak_Spreading` (`7.24m`, 16 faceted clusters) — chunky twisted trunks, 3–4 visible limbs, 3-tone sunlit greens (`#219432` / `#38C738` / `#64EE46`).
  - **4 Chiseled Rocks & Peaks:** `Nature_CliffBlock_Hero` (`6.01m` stratified chiseled rock block + contoured thick beveled `NG_Roblox_Studs` grass cap + stepped side grass ledge), `Nature_MountainPeak_Hero` (`15.24m` triple-spire chiseled alpine peak + cohesive jagged ridge-hugging `#F5FAFF` snow cap), `Nature_Boulder_River`, `Nature_Boulder_Mossy`.
  - **6 Foliage & Micro-Props:** `Nature_Bush_Flowering_A` (pink/yellow 3D blossoms), `Nature_Bush_Flowering_B` (sky-blue/pink 3D blossoms), `Nature_Wildflower_Clump` (12 curved 3D stems & blooms, zero 2D planes), `Nature_Mushroom_Cluster` (3 bent cream-stem red-cap mushrooms with extruded 3D white spots), `Nature_Stump_FallenLog` (wood core rings, side mushrooms, moss, genuinely hollow fallen log), `Nature_LakeFlora_Cluster` (3 notched lily pads, 12-petal 3D lotus, arched reeds & chocolate-brown cattails).
- **Shading & Verification Renders (`Cycles GPU CUDA`, `AgX - Punchy`, `ShaderNodeAmbientOcclusion` `Distance = 0.6 @ 0.35` on every material):**
  - `renders/phase1_nature_assets.png` (`1920×1080` full studio lineup)
  - `renders/phase1_nature_frontrow_closeup.png` (`1920×680` front-row close-up verification)

---

## 5-Phase Asset-First Production Workflow — Phase 2: Architecture & Props Library (`ASSET_LIBRARY_ARCHITECTURE`)
- **Dedicated Showcase Bay:** Bay B (`X = +180m`) inside `Asset_Showcase` in `assets/models/FishingMap_NextGen_AAA.blend` (Phase 1 `ASSET_LIBRARY_NATURE` `15` objs and main map `Scene` `9` collections untouched).
- **Builder Script:** `tools/fishing_map_builder/phase2_architecture_library.py`.
- **16 Modular Architecture & Prop Assets across all 11 categories (`32,769` verts, `38,718` polys, `0` N-gons, all 14 grounded assets at `minZ = 0.000`):**
  1. `Arch_FishShop_Hero` (`8.79×7.82×6.43m`): raised studded plank deck on pilings + 2 front steps, open counter w/ brackets, back shelves w/ colorful corked jars, side hooks + hanging rope, pitched layered 3D slate-blue shingled roof w/ exposed rafters, striped royal-blue/cream awning, bold extruded 3D `FISH SHOP` text + cyan 3D fish icon, 9 glowing colorful festival bulbs (`Emission = 6.0`).
  2. `Arch_Cottage_Terracotta` (`7.27×5.99×6.29m`): stone plinth, half-timbered cream stucco (`#F5E6CC`) + dark-wood beams (`#5E3A22`), steep flared terracotta 3D shingled roof, tapered stone chimney, arched plank door, circular attic window, 2 protruding glowing paned windows (`#FFD166`) w/ shutters & blooming 3D flower boxes.
  3. `Arch_Cottage_ForestTeal` (`6.78×6.50×5.74m`): forest-green 3D clapboard siding (`#3D8B4F`), honey-wood corner trim (`#C88142`), layered teal shingled roof (`#2E8A99`), covered front porch w/ 2 posts, recessed door, glowing windows & loft window, side firewood stack w/ bright cut log ends.
  4. `Arch_FishingDock_Hero` (`6.96×3.42×4.57m`): 22 individual varied beveled deck planks w/ `0.036m` gaps & subtle studs, stringers, 8 pilings, 2 corner mooring bollards wrapped in 3D helical rope, tall entrance poles w/ draped warm-white string lights (`Emission = 5.0`).
  5. `Arch_Footbridge_Arched` (`8.31×3.92×2.49m`): parabolic timber arch w/ 24 individual curved planks, beveled stone masonry abutments, 10 railing posts, timber handrails & sagging 3D rope mid-rails.
  6. `Arch_Ruins_Archway` & `Arch_Ruins_LowWall`: solidly interlocked normalized chiseled stone masonry blocks (zero floating gaps), bright-green moss cushions & creeping 3D leafy vine.
  7. `Arch_LanternPost_Hero` (`3.51m`): curved rustic timber post w/ stone base & hanging wrought-iron amber lantern (`#FFBE42`, `Emission = 8.0`).
  8. `Arch_Fence_Section` (`3.06m`): beveled timber posts, uneven rails & iron bolts.
  9. Village Props: `Prop_WoodenCrate`, `Prop_BandedBarrel` (10-sided stave barrel w/ 2 dark-iron hoops), `Prop_FishingBucket_Rope` (hollow stave bucket + 3-layer 3D spiral rope coil), `Prop_VillageTable_Stools` (plank table + 2 stools).
  10. `Prop_Cloud_Puffy_A` & `Prop_Cloud_Puffy_B`: pure bright white 6–7 puff faceted 3D clouds w/ flat-ish bottoms.
  11. `Prop_Cobblestones_Set`: 4 distinct chunky beveled polygonal stepping stones w/ subtle top studs.
- **Verification Renders (`Cycles GPU CUDA`, `AgX - Punchy`, `Fog Glow`, `ShaderNodeAmbientOcclusion` `0.5 @ 0.35`):**
  - `renders/phase2_architecture_assets.png` (`1920×1080` full spotless lineup)
  - `renders/phase2_buildings_closeup.png` (`1920×820` close-up verifying 3D `FISH SHOP` sign & layered shingles)
  - `renders/phase2_props_closeup.png` (`1920×820` close-up verifying planks, ruins & props)

---

## 5-Phase Asset-First Production Workflow — Phase 3 V2 (AAA Overhaul): Terrain, Unified Chiseled Cliffs, Alpine Range & Crystal Water
- **Main Scene (`Scene`):** Rebuilt into `00_TERRAIN_AND_WATER`, `01_CLIFFS_AND_MOUNTAINS`, and `08_CAMERAS_AND_LIGHTING` (`54,970` unique verts, `58,943` unique polys, `0` N-gons + `50` instanced Phase 1 shoreline/seam boulders) while preserving `Asset_Showcase` (`ASSET_LIBRARY_NATURE`: `15` objs; `ASSET_LIBRARY_ARCHITECTURE`: `16` objs) 100% intact.
- **Builder Script:** `tools/fishing_map_builder/phase3_terrain_water_cliffs.py` (exports shared valley SDF/height math & Phase 4/5 anchors: `CAVE_PORTAL_CENTER = (17.4, 19.4, 0.25)`, `RUINS_PLATEAU_CENTER = (33.5, 19.5, 11.4)`, `VILLAGE_CENTER = (-29.5, 13.5, 1.85)`, `BRIDGE_CENTER = (21.8, -21.2, 0.30)`).
- **5 Major AAA Fixes Over Rejected V1:**
  1. **Asymmetrical Chiseled Alpine Mountain Range (`Mountains_Alpine_Range`):** Replaced 5 identical cones with one unified, decimated (`ratio=0.22`) multi-ridge alpine massif (`1` massive `39m` upper-right hero peak, `2` flanking ridges, jagged foothills, carved waterfall gorge) w/ asymmetrical `#F5FAFF` snow caps & slate-blue rocky outcrops poking through.
  2. **Continuous Multi-Tiered Chiseled Cliffs (Zero Mario Pillars, Zero Sawtooth):** Unified `Cliffs_NorthWest_RockWall` + `Cliffs_EastRuins_RockWall` + stepped mid-tier ledges (`Cliffs_NW_MidTier_*`, `Cliffs_East_MidTier_*`) w/ 3-tone stone (`#687487`/`#7A8699`/`#586375`), contour-extruded smooth beveled turf overhangs, hillside-embedded 19-step stone staircase, and a verified wide-open **`4.84m × 4.75m` walkable arched cave opening** behind the waterfall (`Waterfall_Cave_Portal_Carved`).
  3. **Enclosed Multi-Tiered Valley & Natural S-Curving Rivers:** High-res `192×192` sculpted valley w/ rising stepped perimeter hills, Catmull-Rom S-curving outlet (`4m–6m` varied width) & inlet rivers, slightly recessed crisp ochre trail, golden beaches w/ edging pebbles, and subtle unstretched World-Space XY Roblox Studs (`NG_WorldSpace_Roblox_Studs`).
  4. **Next-Gen Crystal Water (Zero Voronoi Tiles):** Sculpted `#FCE096 -> #0D7AD9` lakebed w/ `190` underwater stones, dual-scale organic wave normals, whisper-soft caustics (`0.15`), `Roughness = 0.06`, Fresnel + depth transparency (`#2AE2FF -> #0B84FF`), waterfall reflections, organic white shoreline & boulder-collar foam (`#FFFFFF`), and 12m layered waterfall w/ billowing splash cluster.
  5. **Micro-Terrain Detailing:** `50` instanced Phase 1 `Nature_Boulder_River` & `Nature_Boulder_Mossy` assets grounding shorelines, river bends, waterfall base, staircase flanks, and cliff seams.
- **Verification Renders (`Cycles GPU CUDA`, `AgX - Punchy`, Sun `5.5` `#FFF5E0`, Sky `1.2`):**
  - `renders/phase3_terrain_water_v2.png` (`1920×1080` main 3/4 valley overview)
  - `renders/phase3_waterfall_cliffs_v2.png` (`1920×1080` waterfall, multi-tiered cliffs, alpine range & staircase close-up)
  - `renders/phase3_cave_opening_v2.png` (`1920×720` behind-waterfall open cave portal verification)

---

## 5-Phase Asset-First Production Workflow — Phase 4: The Secret Chamber Behind the Waterfall (`03_SECRET_WATERFALL_CAVE`)
- **Dedicated Collection:** `03_SECRET_WATERFALL_CAVE` inside main `Scene` of `assets/models/FishingMap_NextGen_AAA.blend` (`33` objects, `16,529` unique verts, `20,226` unique polys, `0` N-gons) positioned directly behind the Phase 3 waterfall curtain (`PORTAL_Y = 18.6`, cavern centered at `(18.5, 34.4)`). Phase 1 (`15` objs), Phase 2 (`16` objs), and visible Phase 3 exterior remain 100% intact.
- **Builder Script:** `tools/fishing_map_builder/phase4_secret_waterfall_cave.py`.
- **Key Features Built & Verified:**
  - **Walkable Arch & 6.8m Mossy Entrance Tunnel:** `4.76m × 4.65m` unobstructed archway behind `Waterfall_Curtain_Hero` leading through a beveled-flagstone mossy tunnel framed by wet chiseled rocks, glowing crystals & hanging glowing vines.
  - **Watertight `~19.6m × 17.8m × 9.5m` Chiseled Cavern Shell:** Double-walled radial-offset watertight cool slate-blue cavern (`#3D4960`–`#4F5E78`), 30+ chunky faceted ceiling stalactites & pool outcrops, 14 exposed gnarled stylized tree roots, natural jagged skylight fissure (`#FFF4C4`) & silky diagonal golden sunbeam god-ray cone (`#FFF0B8`, shadowless) paired with a `16,000W` directional golden SpotLight.
  - **Glowing Subterranean Turquoise Pool, Carved Bridge & Circular Island:** Crystal-clear turquoise water ring (`#1CE5FF`, `Roughness = 0.05`, caustic glow + glossy reflections) w/ aqua-white foam ring; `~8.7m` circular mossy island paved w/ `42` beveled World-Space Stud flagstones; gently arched `3.65m` carved stone bridge flanked by 4 mossy balustrade pillars.
  - **Hero Central Pedestal & Ancient Archway:** 3 octagonal weathered stone steps + chunky carved stone plinth (`1.22m × 1.58m`) with glowing cyan runes (`#38F2FF`, `Emission = 4.5`) and a **100% flat, clean, empty top surface** (`Z = 2.50m`) ready for Roblox Studio item placement, framed by a `5.4m` tall ancient mossy carved stone archway w/ glowing diamond keystone.
  - **Bioluminescence, Warm-vs-Cool Lighting & Explorer Props:** 12 hexagonal cyan/aqua crystal clusters (`#00E5FF` / `#2DD4BF`, `Emission = 5.0`), lush trailing glowing vines w/ luminous dew-orbs, 9 bioluminescent cyan mushroom clusters (`#67E8F9`), 4 warm-amber iron-and-wood standing lanterns (`#FFB347`, `240W` PointLights), plus reused Phase 2 wooden crates, banded barrels, and fishing bucket & spiral rope.
- **Verification Renders (`Cycles GPU CUDA`, `AgX - Punchy`, `Fog Glow`):**
  - `renders/phase4_cave_entrance.png` (`1920×1080` player-POV entrance shot through mossy tunnel)
  - `renders/phase4_cave_interior_hero.png` (`1920×1080` wide dramatic interior hero shot)
  - `renders/phase4_exterior_intact_check.png` (`1280×720` exterior verification confirming zero waterfall/cliff damage)

---

## 5-Phase Assembly + Phase 6 Final Top-Grossing Polish (`04_WORLD_*` -> `09_POLISH_VFX_AND_DETAILS`)
- **Builder Scripts:** `tools/fishing_map_builder/phase5_master_assembly.py` (full linked-instance world assembly across `04_WORLD_VILLAGE`, `05_WORLD_DOCKS_BRIDGES`, `06_WORLD_FOLIAGE_TREES`, `07_WORLD_PROPS_LIGHTS_CLOUDS`, `08_CAMERAS_AND_LIGHTING` — `640` objs, `0` N-gons, `0` floating objects) + `tools/fishing_map_builder/phase6_final_polish.py` (non-destructive additive polish in `09_POLISH_VFX_AND_DETAILS` -> `660` total scene objects, **`0` N-gons**).
- **Skills & Standards Applied:** `roblox-blender-modeling` (Zero-Slop 3D & VFX), `lihfolk-worldbuilding` + `LihFolk Vault V2` (`Stylized Lighting Recipes`), `lihfolk-vfx`, `roblox-vfx`, `ponytail`, and `Blender MCP` (`get_scene_info`, `look`, `execute_blender_code`).
- **Key Phase 6 Visual Polish & VFX Upgrades:**
  - **Atmospheric VFX:** Soft Fresnel-faded billowing waterfall mist plume (`11` puffs + `680W` aqua mist bounce) & `52` sparkling spray droplets, `16` stylized concentric water ripple arcs/rings on the crystal lake, organic S-curling cottage chimney smoke (`21` soft clustered puffs), `144` enhanced warm-gold & aqua fireflies, plus a silky inner golden skylight sunbeam shaft, `42` sunbeam dust motes, and glowing turquoise subterranean pool mist inside `03_SECRET_WATERFALL_CAVE`.
  - **Shader, Sky & Compositor Polish:** Injected procedural `Layer Weight (Facing)` sunlit rim highlights, multi-scale `Noise` tonal variation, and deepened crevice `Ambient Occlusion` across foliage, cliffs, alpine peaks, snow, ruins, cobbles, roofs, and timber; deepened gem-like `P3_Crystal_Water` turquoise-to-sapphire chroma & specular coat; calibrated cheerful vibrant azure sky dome (`#9EE4FF -> #42B8FF -> #1482FF`); upgraded golden-hour diagonal sun (`6.2`, `1.8°`) + subtle warm rim backlight + Blender 5.3 Compositor (`Fog Glow` Threshold `1.45` @ `0.28` -> `Color Balance` Lift/Gamma/Gain -> `Saturation 1.16`).
  - **Storytelling Micro-Details & Surgical Fixes:** Added `15` stylized swimming fish silhouettes beneath the clear water, `3` leaning bamboo fishing rods with lines & floating red/white bobbers at the docks, subtle hanging fish medallions & crossed display rods on the `FISH SHOP`, `7` soaring stylized sky birds, `18` jewel-bright meadow butterflies, and `92` embedded path-edge transition pebbles; fixed `World_Village_FishShop` Z-elevation (`+1.76m` + solid stone retaining pier), nudged a dock-clipping shoreline boulder aside, and rescaled oversized woodland mushrooms (`0.46x`).
- **Final High-Resolution Showcase Renders (`1920×1080`, Cycles GPU CUDA, visually verified):**
  - `renders/phase6_final_polish/01_polish_overview.png`
  - `renders/phase6_final_polish/02_polish_village_docks.png`
  - `renders/phase6_final_polish/03_polish_waterfall_effects.png`

---

## Phase 7: AAA Master Overhaul, Living World VFX (`08_WORLD_ENVIRONMENTAL_VFX`) & 8-Chunk Baked Roblox GLB Export
- **Builder & Export Scripts:** `tools/fishing_map_builder/phase7_aaa_master_overhaul.py` & `tools/fishing_map_builder/export_roblox_glb_chunks.py` (`686` objects, `0` N-gons, `0` boats/campfires/tents/3D grass carpet).
- **6 High-Res Verification Renders (`1920×1080`, `renders/phase_aaa_overhaul/`):** `01_hero_overview_34.png`, `02_village_fishshop_vfx.png`, `03_player_pov_meadow_lake.png`, `04_waterfall_mist_ruins.png`, `05_secret_cave_interior.png`, `06_topdown_layout_check.png`.
- **8 Baked Roblox `.glb` Chunks (`exports/roblox_glb/`, every mesh `<= 20,000` tris):** `01_Terrain_Studs.glb` (4 seamless quadrants × `18,432` tris + packed 2K Stud BaseColor & Normal maps), `02_Cliffs_Mountains_Stairs.glb`, `03_Water_Waterfall_Foam.glb`, `04_Secret_Waterfall_Cave.glb`, `05_Village_FishShop_Cottages.glb`, `06_Docks_Bridge_Ruins_Fences.glb`, `07_Trees_Foliage_Flora.glb`, `08_Props_Lanterns_Clouds_VFXMeshes.glb`.

Back to [[00_PROJECT_HUB]]
