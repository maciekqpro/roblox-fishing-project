# 05 — 3D Modeling, Shading, VFX & Animation Standards (Zero-Slop Policy)

> **PERMANENT, NON-NEGOTIABLE BLENDER 3D PRODUCTION STANDARD for Sector -13.**
> Every 3D model, character, creature, prop, building, map, animation, and VFX built via BlenderMCP MUST obey these exact standards. Low-effort primitive blockouts, flat untextured cubes, broken skinning, and robotic `LINEAR` animations are strictly forbidden.

---

## 1. MODELING, ARCHITECTURE & MAPS (NO PRIMITIVE SLOP)
- **Zero Crude Primitives:** NEVER leave raw cubes, cylinders, or spheres as final geometry. Every asset (characters, props, buildings, rooms, maps) must be sculpted/built procedurally in `bpy`/`bmesh` with **layered silhouettes, beveled edges, structural trim, fasteners, cables, panels, and micro-details**.
- **3D Surface Detail Over Flat Textures:** Where detail defines the silhouette (e.g., dragon scales, bricks, roof tiles, armor plates, pipes, vents, teeth, spikes, foliage), generate **actual 3D layered geometry**—never fake it with a flat color on a smooth tube.
- **Clean Topology & Shading:**
  - Maintain clean quad-dominant game-ready topology (`0` messy N-gons—triangulate/poke any face `> 4` vertices in `finalize_bmesh`; no inverted normals via `bmesh.ops.recalc_face_normals`; no z-fighting; no floating/disconnected mesh islands).
  - Apply `Shade Auto Smooth` (`35°–45°`) or weighted normals (and sharp edges above `~35°–42°`) so stylized/industrial facets read crisply without smooth-shading muddiness.
  - Organize every scene into clean, named Collections (`Architecture`, `Props`, `Character`, `VFX`, `Lighting`, `Cameras`, or `<AssetName>` sub-collections + `Studio_Setup`) and delete all default/temp garbage before finishing.
  - Enforce real-world scale: **1 Blender Unit = 1 meter** (100% Roblox Studio compatible).

---

## 2. RIGGING & SKINNING (ZERO PINCHING OR TORN SEAMS)
- **Watertight Organic Continuity:** Connected body parts (torso-to-tail, neck-to-head, limbs-to-shoulders) MUST be unified continuous meshes with even quad density across bending joints—never disconnected islands that tear apart during motion.
- **Mandatory Dual Quaternion Skinning:** Always set `mod.use_deform_preserve_volume = True` on every `Armature` modifier to prevent candy-wrapper pinching.
- **Smooth & Transferred Weights:** Always smooth vertex weights across joint transitions (`vertex_group_smooth`) and use `DataTransfer` (`VGROUP_WEIGHTS`) to transfer exact weights from the base mesh onto secondary layers (armor, trim, scales, clothing) so all layers deform as one living unit (`0` unweighted vertices; rigid teeth, eyes, horns, skulls, and plates bound cleanly per connected island).
- **Roblox Export Compatibility:** NEVER keyframe bone scale—keep every bone's scale strictly **`(1.0, 1.0, 1.0)`** across all frames (**zero `.scale` F-Curves**). Keep `Root` / `HumanoidRootPart` stationary at `(0, 0, 0)` unless intentional root motion is requested.

---

## 3. ORGANIC ANIMATION & GRAPH EDITOR (ZERO ROBOTIC MOTION)
- **STRICTLY FORBIDDEN:** `LINEAR` interpolation. Every F-Curve keyframe MUST use `BEZIER` interpolation with manually sculpted handle types (`FREE` / `ALIGNED`) in the Graph Editor for snappy Ease-In / Ease-Out dynamics (verified in Blender 5.3 via `action.layers[0].strips[0].channelbag(slot).fcurves`).
- **Mandatory Disney's 12 Principles:**
  - **Anticipation:** Every action (attack, jump, launch, roar) MUST be preceded by a coiled wind-up in the opposite direction.
  - **Follow-Through & Overlapping Action:** Never stop bones on the same frame. Stagger motion down chains (`Hips/COG -> Spine -> Chest -> Neck -> Head -> Jaw -> Whiskers / Wings / Tail / Cloth`) with **2–6 frame delays** (up to 8 frames for long trails) so movement flows in natural waves.
  - **Arcs & Weight:** Limbs, heads, and tails must move in curved arcs—never straight lines. Sell physical weight (wingbeats lift the torso, heavy impacts cause recoil and counter-balance) and seamless loops where applicable (`Frame_Start == Frame_End`).
- **Workflow Order:** 1) Scene/Rig Analysis -> 2) Blocking Extreme Key Poses -> 3) Breakdowns & Overlapping Delays -> 4) Graph Editor Polish -> 5) Visual Verification.

---

## 4. MATERIALS, LIGHTING & CINEMA-GRADE VFX
- **Rich PBR & Stylized Shaders:** Never use flat single-color Principled BSDFs. Build layered node trees using `Noise`/`Voronoi` roughness variation, `Ambient Occlusion`, `Layer Weight (Facing)` rim accents, and crisp `ColorRamp` gradients.
  - Always convert hex colors from **sRGB -> Linear** before writing to `Principled BSDF` sockets (`Base Color`, `Emission Color`), and mirror `Base Color` to `mat.diffuse_color` (`Viewport Display`) so Solid viewport shading matches.
  - For EEVEE reference/marketing renders with exact palette fidelity, prefer `view_transform = 'Standard'`.
- **Multi-Layered VFX (Fire, Magic, Smoke, Impacts):** Never use a single cone or basic sphere for VFX. Always stack multiple layers:
  - True 3D volumetric cores (`Principled Volume` driven by animated 4D `Noise` shaders) OR nested scrolling alpha-cutout cel/anime shells.
  - Secondary motion: spiraling ribbons, expanding shockwave rings, turbulent stretched embers/sparks, and stylized low-poly smoke.
- **Dynamic Scene Lighting & Bloom:** Always pair bright VFX with animated flickering `POINT`/`AREA` lights that cast real color onto nearby geometry, and enable Blender 5.3 Compositor **`Glare` (`FOG_GLOW` / `Fog Glow`)** via `scene.compositing_node_group` for cinematic bloom.

---

## 5. MANDATORY VISUAL VERIFICATION LOOP (NEVER DELIVER BLIND)
- You are **STRICTLY FORBIDDEN** from finishing a task without visually inspecting your own work.
- For every model, map, or animation:
  1. Set up **at least two cameras** (Front/3/4 Hero View + Side/Close-Up Detail View) with clean 3-point studio or atmospheric lighting.
  2. Render keyframe stills (e.g., `1024x1024`) and an Eevee/OpenGL `.mp4` for animations to `renders/<project_name>_check/`.
  3. **Inspect every rendered image directly (`read_file`).** Aggressively check for: crude/blocky silhouettes, stretched/torn seams, floating geometry, stiff/robotic timing, z-fighting, or weak/flat VFX.
  4. If ANY flaw exists, **refine the `bpy` code and re-render** until the output looks like a polished, high-budget production asset. Only then save `.blend` / `.fbx` and report completion.

Back to [[00_PROJECT_HUB]]
