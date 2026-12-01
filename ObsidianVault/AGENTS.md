# AGENTS.md: using LihFolk with any AI coding agent

For Roblox work (Luau, Studio, remotes, DataStores, UI, worldbuilding, modelling, VFX, animation, design, monetisation, performance, security, publishing):

1. **One call first:** run `python "LihFolk Vault V2/_tools/vault.py" "<the task or bug in plain words>"` (Windows without `python` on PATH: `py`). It prints the best 3 notes' TL;DR bullets and section lists, plus matching lines from `LihFolk Vault V2/SYMPTOMS.md` (symptom | cause | fix | note) for bugs. Measured: the right note is in the top 3 for 93% of held-out tasks. `--paths` prints titles only; `-k 5` widens.
2. **No Python, or a miss?** Grep `LihFolk Vault V2/INDEX_SLIM.md` (`title | path | tags`) for exact API names, and `LihFolk Vault V2/SYMPTOMS.md` for what the bug looks like. `LihFolk Vault V2/ROUTER.md` (about 5 KB) maps core topics to their best notes; read it only at the start of a long multi-topic session.
3. **TL;DR before sections:** the search already printed the TL;DRs. For a note found another way (1-2 best notes, up to 4 for big tasks), read only its TL;DR block: `grep -A 10 "tldr:start" "LihFolk Vault V2/<path>"` (Claude Code: `Grep pattern="tldr:start" glob="**/<title>.md" output_mode=content -A 10`). It distils the note's Common mistakes and Checklist and names the sections worth reading.
4. **Open a full section only when the TL;DR isn't enough:** `python "LihFolk Vault V2/_tools/vault.py" --read "<title>" "<heading words>"` prints just that section (or `grep -n "^## "` the note and read that range). Never read whole large notes.
5. **Apply and cite** the note titles you used.
6. **Trust labels:** prefer `Roblox docs` and `Measured`; verify `Unverified` claims; never invent APIs or asset ids.
7. **Quality bar:** for generated assets and systems, score against `skills/quality-score/rubrics/<type>.md`. Hard gates must pass, and the minimum is 8.5/10. Don't grade your own work alone; get an independent review.
8. **Mandatory High-Craft 3D Modeling & Animation Standard (Zero-Slop Policy):** EVERY 3D model, character, creature, prop, building, map, animation, and VFX created via BlenderMCP MUST strictly obey the **# PERMANENT BLENDER 3D & ANIMATION QUALITY STANDARD (ZERO-SLOP POLICY)** below, as well as [[05_3D_QUALITY_AND_ANIMATION_STANDARDS]] and `skills/roblox-blender-modeling/SKILL.md`. Low-effort primitive blockouts, flat untextured cubes, broken skinning, and robotic `LINEAR` animations are strictly forbidden.

**Accuracy over savings (non-negotiable):** the TL;DR is a pointer, not a substitute. For high-stakes work (player data and DataStores, purchases and receipts, paid random items and policy, remotes and security, anything that ships to live players), always read the note's full `## Common mistakes` and `## Checklist` sections, and the section that holds the exact numbers or API rules you are about to use. Also read further whenever the TL;DR leaves any doubt. Never cite a number you only saw in a TL;DR without opening its section.

Deeper workflows (Blender modelling, trend games, council review) are in `skills/*/SKILL.md`; any agent can follow them as plain instructions.

---

# PERMANENT BLENDER 3D & ANIMATION QUALITY STANDARD (ZERO-SLOP POLICY)

### 1. MODELING, ARCHITECTURE & MAPS (NO PRIMITIVE SLOP)
- **Zero Crude Primitives:** NEVER leave raw cubes, cylinders, or spheres as final geometry. Every asset (characters, props, buildings, rooms, maps) must be sculpted/built procedurally in `bpy`/`bmesh` with **layered silhouettes, beveled edges, structural trim, fasteners, cables, panels, and micro-details**.
- **3D Surface Detail Over Flat Textures:** Where detail defines the silhouette (e.g., dragon scales, bricks, roof tiles, armor plates, pipes, vents, teeth, spikes, foliage), generate **actual 3D layered geometry**—never fake it with a flat color on a smooth tube.
- **Clean Topology & Shading:**
  - Maintain clean quad-dominant game-ready topology (no messy N-gons, no inverted normals, no z-fighting, no floating/disconnected mesh islands).
  - Apply `Shade Auto Smooth` (35°–45°) or weighted normals so stylized/industrial facets read crisply.
  - Organize every scene into clean, named Collections (`Architecture`, `Props`, `Character`, `VFX`, `Lighting`, `Cameras`) and delete all default/temp garbage before finishing.
  - Enforce real-world scale: **1 Blender Unit = 1 meter** (100% Roblox Studio compatible).

### 2. RIGGING & SKINNING (ZERO PINCHING OR TORN SEAMS)
- **Watertight Organic Continuity:** Connected body parts (torso-to-tail, neck-to-head, limbs-to-shoulders) MUST be unified continuous meshes with even quad density across bending joints—never disconnected islands that tear apart during motion.
- **Mandatory Dual Quaternion Skinning:** Always set `mod.use_deform_preserve_volume = True` on every `Armature` modifier to prevent candy-wrapper pinching.
- **Smooth & Transferred Weights:** Always smooth vertex weights across joint transitions (`vertex_group_smooth`) and use `DataTransfer` (`VGROUP_WEIGHTS`) to transfer exact weights from the base mesh onto secondary layers (armor, trim, scales, clothing) so all layers deform as one living unit.
- **Roblox Export Compatibility:** NEVER keyframe bone scale—keep every bone's scale strictly `(1.0, 1.0, 1.0)` across all frames. Keep `Root` / `HumanoidRootPart` stationary unless intentional root motion is requested.

### 3. ORGANIC ANIMATION & GRAPH EDITOR (ZERO ROBOTIC MOTION)
- **STRICTLY FORBIDDEN:** `LINEAR` interpolation. Every F-Curve keyframe MUST use `BEZIER` interpolation with manually sculpted handle types (`FREE` / `ALIGNED`) in the Graph Editor for snappy Ease-In / Ease-Out dynamics.
- **Mandatory Disney's 12 Principles:**
  - **Anticipation:** Every action (attack, jump, launch, roar) MUST be preceded by a coiled wind-up in the opposite direction.
  - **Follow-Through & Overlapping Action:** Never stop bones on the same frame. Stagger motion down chains (Hips/COG -> Spine -> Chest -> Neck -> Head -> Whiskers/Tail/Cloth) with **2–6 frame delays** so movement flows in natural waves.
  - **Arcs & Weight:** Limbs, heads, and tails must move in curved arcs—never straight lines. Sell physical weight (wingbeats lift the torso, heavy impacts cause recoil and counter-balance).
- **Workflow Order:** 1) Scene/Rig Analysis -> 2) Blocking Extreme Key Poses -> 3) Breakdowns & Overlapping Delays -> 4) Graph Editor Polish -> 5) Visual Verification.

### 4. MATERIALS, LIGHTING & CINEMA-GRADE VFX
- **Rich PBR & Stylized Shaders:** Never use flat single-color Principled BSDFs. Build layered node trees using `Noise`/`Voronoi` roughness variation, `Ambient Occlusion`, `Layer Weight (Facing)` rim accents, and crisp `ColorRamp` gradients.
- **Multi-Layered VFX (Fire, Magic, Smoke, Impacts):** Never use a single cone or basic sphere for VFX. Always stack multiple layers:
  - True 3D volumetric cores (`Principled Volume` driven by animated 4D `Noise` shaders) OR nested scrolling alpha-cutout cel/anime shells.
  - Secondary motion: spiraling ribbons, expanding shockwave rings, turbulent stretched embers/sparks, and stylized low-poly smoke.
  - **Dynamic Scene Lighting & Bloom:** Always pair bright VFX with animated flickering `POINT`/`AREA` lights that cast real color onto nearby geometry, and enable Compositor **`Glare` (`FOG_GLOW`)** for cinematic bloom.

### 5. MANDATORY VISUAL VERIFICATION LOOP (NEVER DELIVER BLIND)
- You are **STRICTLY FORBIDDEN** from finishing a task without visually inspecting your own work.
- For every model, map, or animation:
  1. Set up **at least two cameras** (Front/3/4 Hero View + Side/Close-Up Detail View) with clean 3-point studio or atmospheric lighting.
  2. Render keyframe stills (and an Eevee/OpenGL `.mp4` for animations) to `renders/<project_name>_check/`.
  3. **Inspect every rendered image yourself.** Aggressively check for: crude/blocky silhouettes, stretched/torn seams, floating geometry, stiff/robotic timing, or weak/flat VFX.
  4. If ANY flaw exists, **refine the `bpy` code and re-render** until the output looks like a polished, high-budget production asset. Only then save and report completion.
