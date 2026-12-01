"""
PHASE 6: FINAL "TOP-GROSSING ROBLOX GAME" VISUAL POLISH, VFX & STORYTELLING
Non-destructive, additive polish pass on `FishingMap_NextGen_AAA.blend` preserving 100%
of the Phase 3/4/5 layout, terrain, village, docks, bridge, waterfall, ruins, and Secret
Waterfall Chamber (ZERO boats, ZERO campfire/tents, ZERO 3D grass carpet).

Skills & Standards Applied:
  - `roblox-blender-modeling` (Zero-Slop 3D & VFX: Layer Weight rim accents, Noise color/roughness
    breakup, deepened AO, multi-layered VFX, 0 N-gons, strict grounding & silhouette checks)
  - `lihfolk-worldbuilding` & `LihFolk Vault V2` (`Stylized Lighting Recipes`: warm/cool value
    contrast, sky-tinted shadows, bloom threshold 1.45 so clouds stay crisp while lanterns &
    crystals glow, environmental storytelling groups answering "what happened here?")
  - `lihfolk-vfx` & `roblox-vfx` (three-tone VFX readability, rolling textured smoke puffs,
    tapered additive light shafts, zero-shadow VFX meshes, fill-rate discipline)
  - `ponytail` (strictly additive, surgical, zero-bloat polish without rebuilding what already works)
"""

import os
import sys
import math
import time
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from core import hex_to_linear, bm_add_beveled_box, bm_add_tapered_cyl, bm_add_tube_path
import phase3_terrain_water_cliffs as p3
import phase5_master_assembly as p5


MAIN_SCENE_NAME = "Scene"
COL_POLISH = "09_POLISH_VFX_AND_DETAILS"


# =============================================================================
# 1. CLEAN IDEMPOTENT COLLECTION & SURGICAL FIXES (NO LAYOUT CHANGES!)
# =============================================================================

def _reset_polish_collection(sc: bpy.types.Scene) -> bpy.types.Collection:
    col = bpy.data.collections.get(COL_POLISH)
    if col is not None:
        for o in list(col.objects):
            data = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if data is not None and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
                elif isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)
        if col.name not in sc.collection.children:
            sc.collection.children.link(col)
        col.hide_viewport = False
        col.hide_render = False
        return col
    col = bpy.data.collections.new(COL_POLISH)
    sc.collection.children.link(col)
    return col


def _triangulate_ngons(bm: bmesh.types.BMesh):
    ng = [f for f in bm.faces if len(f.verts) > 4]
    if ng:
        bmesh.ops.triangulate(bm, faces=ng)


def _finalize_mesh_obj(bm: bmesh.types.BMesh, name: str, col: bpy.types.Collection,
                       mats: list, cast_shadow: bool = True, smooth: bool = False) -> bpy.types.Object:
    _triangulate_ngons(bm)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    old = bpy.data.meshes.get(name)
    if old is not None and old.users == 0:
        bpy.data.meshes.remove(old)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = cast_shadow
    col.objects.link(obj)
    return obj


def _apply_surgical_grounding_and_scale_fixes(col_polish: bpy.types.Collection, gs: p5.GroundSampler):
    """
    Fix two exact visual defects spotted in our pre-polish Blender `look` inspection
    (without changing the map layout at all!):
      1. `World_Village_FishShop` had sunk to Z=-0.64m because one corner sampled the
         inlet stream edge, burying its raised deck, steps & open counter! Lift cleanly to
         Z=+1.76m on the village terrace and add a clean stone/timber retaining base beneath
         its east stream-side pilings so zero corners float!
      2. Scale oversized `World_Mushrooms_*` down to cozy woodland proportions (0.45x)
         so they accent bushes & paths naturally instead of towering like giant umbrellas.
    """
    fs = bpy.data.objects.get("World_Village_FishShop")
    if fs is not None:
        target_z = 1.76
        if fs.location.z < 1.20:
            dz = target_z - fs.location.z
            fs.location.z = target_z
            for lname in ("Light_FishShop_Awning", "Light_FishShop_Awning.001", "Light_FishShop_Awning.002"):
                lo = bpy.data.objects.get(lname)
                if lo is not None:
                    lo.location.z += dz
            print(f"  [Fix] Un-buried World_Village_FishShop by +{dz:.2f}m -> Z={target_z:.2f}m")
        # Always ensure solid stone retaining foundation pier under FishShop down to Z = -1.2m!
        bm = bmesh.new()
        bm_add_beveled_box(
            bm, (8.45, 7.15, 2.95),
            center=(fs.location.x, fs.location.y, fs.location.z - 1.38),
            rot_euler=(0.0, 0.0, fs.rotation_euler.z),
            bevel=0.08, mat_index=0,
        )
        stone_mat = bpy.data.materials.get("P2_Stone_Chimney") or bpy.data.materials.get("P3_Cliff_Stone")
        _finalize_mesh_obj(bm, "Polish_FishShop_RetainingFoundation", col_polish, [stone_mat], cast_shadow=True)

    # Rescale overly large woodland mushrooms cleanly (idempotent: only scale if currently > 0.72)
    mush_fixed = 0
    for o in bpy.data.objects:
        if o.name.startswith("World_Mushrooms_") and o.scale.x > 0.72:
            o.scale = o.scale * 0.46
            # Re-seat firmly onto exact ground surface
            gz, _, gname = gs.hit(o.location.x, o.location.y)
            if gname is not None:
                o.location.z = gz - 0.04
            mush_fixed += 1
    print(f"  [Fix] Scaled {mush_fixed} oversized mushroom clusters to cozy stylized woodland scale")

    # Nudge any Phase 3 shoreline boulder that pokes through Left Village Dock planks cleanly aside onto the sand!
    dock_boulders_fixed = 0
    for o in bpy.data.objects:
        if o.name.startswith("Detail_ShoreRock_"):
            if -21.2 < o.location.x < -14.2 and 0.4 < o.location.y < 3.9:
                o.location.y += 2.35
                gz, _, gn = gs.hit(o.location.x, o.location.y, allowed_names={"Terrain_Main_Ground"})
                if gn is not None:
                    o.location.z = gz - 0.18
                dock_boulders_fixed += 1
    if dock_boulders_fixed:
        print(f"  [Fix] Nudged {dock_boulders_fixed} shoreline rock(s) clear of Left Village Dock planks")


# =============================================================================
# 2. SHADER, MATERIAL & LIGHTING UPGRADES (ZERO FLAT SURFACES, RIM + DEEP AO!)
# =============================================================================

def _inject_stylized_rim_and_variation(mat: bpy.types.Material,
                                       rim_hex: str = "#FFF5D6",
                                       rim_strength: float = 0.14,
                                       rim_power: float = 0.28,
                                       var_strength: float = 0.06,
                                       noise_scale: float = 2.6,
                                       ao_boost: float = None):
    """
    Non-destructively enrich an existing Principled BSDF material with:
      - Subtle Object/World-space multi-scale Noise color variation (breaks up flat planes)
      - Warm sunlit Layer Weight (Facing) stylized rim accent (`roblox-blender-modeling` §4)
      - Optional deepened Ambient Occlusion distance/contrast for crisp stylized crevices
    Fully idempotent (tagged via node name `P6_RimMix`).
    """
    if mat is None or not mat.use_nodes:
        return False
    nt = mat.node_tree
    if nt.nodes.get("P6_RimMix") is not None:
        return False

    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return False

    # Optionally deepen existing AO node distance for richer crevice pop
    if ao_boost is not None:
        for n in nt.nodes:
            if n.type == "AMBIENT_OCCLUSION":
                n.inputs["Distance"].default_value = max(n.inputs["Distance"].default_value, ao_boost)

    base_inp = bsdf.inputs["Base Color"]
    src_socket = base_inp.links[0].from_socket if base_inp.is_linked else None
    base_col = tuple(base_inp.default_value)

    # 1. Subtle world-space Noise value modulation (0.94..1.06) so roofs, rocks, leaves feel hand-crafted
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.name = "P6_TexCoord"
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.name = "P6_VarNoise"
    ns.inputs["Scale"].default_value = noise_scale
    ns.inputs["Detail"].default_value = 3.0
    ns.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.name = "P6_VarRange"
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 1.0 - var_strength
    mr.inputs["To Max"].default_value = 1.0 + var_strength
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])

    # Color multiply for subtle organic tonal variation
    var_mix = nt.nodes.new("ShaderNodeMix")
    var_mix.name = "P6_VarMix"
    var_mix.data_type = "RGBA"
    var_mix.blend_type = "MULTIPLY"
    var_mix.inputs[0].default_value = 1.0
    if src_socket is not None:
        nt.links.new(src_socket, var_mix.inputs[6])
    else:
        var_mix.inputs[6].default_value = base_col
    # Convert scalar factor to RGB greyscale via CombineColor
    comb = nt.nodes.new("ShaderNodeCombineColor")
    comb.name = "P6_VarGray"
    nt.links.new(mr.outputs["Result"], comb.inputs["Red"])
    nt.links.new(mr.outputs["Result"], comb.inputs["Green"])
    nt.links.new(mr.outputs["Result"], comb.inputs["Blue"])
    nt.links.new(comb.outputs["Color"], var_mix.inputs[7])

    # 2. Warm Stylized Facing Rim Highlight (`Layer Weight -> Facing`)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.name = "P6_LayerWeight"
    lw.inputs["Blend"].default_value = rim_power

    rim_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rim_ramp.name = "P6_RimRamp"
    rim_ramp.color_ramp.elements[0].position = 0.48
    rim_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_ramp.color_ramp.elements[1].position = 0.92
    rim_ramp.color_ramp.elements[1].color = (rim_strength, rim_strength, rim_strength, 1.0)
    nt.links.new(lw.outputs["Facing"], rim_ramp.inputs["Fac"])

    rim_mix = nt.nodes.new("ShaderNodeMix")
    rim_mix.name = "P6_RimMix"
    rim_mix.data_type = "RGBA"
    rim_mix.blend_type = "SCREEN"
    nt.links.new(rim_ramp.outputs["Color"], rim_mix.inputs[0])
    nt.links.new(var_mix.outputs[2], rim_mix.inputs[6])
    rim_mix.inputs[7].default_value = hex_to_linear(rim_hex)

    # Reconnect into BSDF Base Color
    for l in list(base_inp.links):
        nt.links.remove(l)
    nt.links.new(rim_mix.outputs[2], base_inp)
    return True


def upgrade_materials_and_shaders():
    """Upgrade world materials for rich AO crevices, golden rim accents, vibrant water & crisp studs."""
    upgraded = 0

    # 1. Foliage & Trees: warm golden-lime sunlit rim + organic leaf variation + deeper canopy AO
    for mname, rhex, rstr, vstr, aod in (
        ("P1_Pine_Grad_A",     "#D4FF6E", 0.16, 0.07, 1.25),
        ("P1_Pine_Grad_B",     "#CCFF66", 0.16, 0.07, 1.25),
        ("P1_Oak_Leaf_Bright", "#E6FF78", 0.18, 0.07, 1.15),
        ("P1_Oak_Leaf_Mid",    "#C4FF6B", 0.16, 0.07, 1.15),
        ("P1_Oak_Leaf_Deep",   "#88F05C", 0.14, 0.07, 1.20),
        ("P1_Bush_Green",      "#D0FF70", 0.16, 0.07, 0.95),
        ("P1_Bush_Green_Alt",  "#B8FF6E", 0.16, 0.07, 0.95),
        ("P1_Bark_Pine",       "#FFCE8A", 0.10, 0.08, 0.95),
        ("P1_Bark_Oak",        "#FFD496", 0.10, 0.08, 0.95),
    ):
        if _inject_stylized_rim_and_variation(bpy.data.materials.get(mname), rhex, rstr, 0.28, vstr, 2.8, aod):
            upgraded += 1

    # 2. Cliffs, Alpine Mountains, Ruins & Cobblestones: crisp sunlit facet rims + rich crevice depth!
    for mname, rhex, rstr, vstr, aod in (
        ("P3_Cliff_Stone",       "#D4E6FF", 0.14, 0.08, 1.80),
        ("P3_Mountain_Rock",     "#CFE3FF", 0.16, 0.09, 2.20),
        ("P3_Mountain_Snow",     "#FFF8E8", 0.15, 0.04, 1.40),
        ("P3_Stair_StoneStud",   "#E8F0FF", 0.14, 0.07, 1.10),
        ("P1_Boulder_Stone",     "#D6E6FF", 0.15, 0.08, 1.10),
        ("P2_Stone_Ruins_A",     "#FFF2D6", 0.20, 0.08, 1.25),
        ("P2_Stone_Ruins_B",     "#F2ECD8", 0.18, 0.08, 1.25),
        ("P2_Stone_Chimney",     "#E6EEFF", 0.14, 0.07, 1.00),
        ("P2_Cobble_A",          "#EAF2FF", 0.15, 0.08, 0.85),
        ("P2_Cobble_B",          "#E6EEFA", 0.15, 0.08, 0.85),
        ("P2_Cobble_C",          "#F2F5FA", 0.14, 0.08, 0.85),
        ("P5_Bridge_StoneFooting","#DCE8FA", 0.12, 0.08, None),
    ):
        if _inject_stylized_rim_and_variation(bpy.data.materials.get(mname), rhex, rstr, 0.30, vstr, 2.0, aod):
            upgraded += 1

    # 3. Village Architecture, Roof Shingles & Docks: golden warm wood highlights & colorful shingle depth!
    for mname, rhex, rstr, vstr, aod in (
        ("P2_Roof_Blue_A",      "#88D8FF", 0.18, 0.06, 0.85),
        ("P2_Roof_Blue_B",      "#72CCFF", 0.18, 0.06, 0.85),
        ("P2_Roof_Terra_A",     "#FFD09A", 0.18, 0.07, 0.85),
        ("P2_Roof_Terra_B",     "#FFC284", 0.18, 0.07, 0.85),
        ("P2_Roof_Teal_A",      "#88F0FF", 0.18, 0.07, 0.85),
        ("P2_Roof_Teal_B",      "#74E4F8", 0.18, 0.07, 0.85),
        ("P2_Wood_Deck_A",      "#FFE0A8", 0.14, 0.07, 0.90),
        ("P2_Wood_Deck_B",      "#FFD898", 0.14, 0.07, 0.90),
        ("P2_Wood_Honey",       "#FFE0A4", 0.14, 0.07, 0.85),
        ("P2_Wood_Siding_Warm", "#FFDCA0", 0.12, 0.07, 0.85),
        ("P2_Wood_Beam_Dark",   "#D49A64", 0.10, 0.06, 0.90),
        ("P2_Wall_ForestGreen", "#9AF59A", 0.14, 0.06, 0.85),
        ("P2_Stucco_Cream",     "#FFF7E2", 0.10, 0.04, 0.90),
        ("P2_Cloud_White",      "#FFF9EB", 0.16, 0.03, 0.85),
    ):
        if _inject_stylized_rim_and_variation(bpy.data.materials.get(mname), rhex, rstr, 0.30, vstr, 3.2, aod):
            upgraded += 1

    # 4. Crisp Roblox Stud Terrain Polish (`P3_Terrain_MasterStud` & `P3_Cliff_GrassStud`):
    #    Deepen crevice AO & give subtle specular catch so the circular Roblox studs sparkle in golden hour!
    for tname in ("P3_Terrain_MasterStud", "P3_Cliff_GrassStud"):
        tm = bpy.data.materials.get(tname)
        if tm and tm.use_nodes:
            bsdf = next((n for n in tm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                # Subtle sheen & specular boost makes raised Roblox studs read crisp at overview distance!
                if "Specular IOR Level" in bsdf.inputs:
                    bsdf.inputs["Specular IOR Level"].default_value = 0.56
                if "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.08
                    bsdf.inputs["Coat Roughness"].default_value = 0.38
            for n in tm.node_tree.nodes:
                if n.type == "AMBIENT_OCCLUSION":
                    n.inputs["Distance"].default_value = 1.35
                elif n.type == "BUMP":
                    # Crisp unmistakable stylized Roblox studs without harsh noise
                    n.inputs["Strength"].default_value = min(0.42, max(n.inputs["Strength"].default_value, 0.34))
            upgraded += 1

    # 5. Vibrant Gem-Like Crystal Water (`P3_Crystal_Water`):
    #    Richer turquoise-to-deep-azure gem color, crisper sky Fresnel & glistening sunlit speculars!
    wm = bpy.data.materials.get("P3_Crystal_Water")
    if wm and wm.use_nodes:
        nt = wm.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Roughness"].default_value = 0.042
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.55
                bsdf.inputs["Coat Roughness"].default_value = 0.025
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.72
        # Deepen water color ramp / mix tones for vibrant Reference-1 sapphire-turquoise pop!
        for n in nt.nodes:
            if n.type == "VALTORGB":
                elems = n.color_ramp.elements
                if len(elems) >= 2:
                    # Check if this is the shallow-to-deep blue color ramp (blue channel dominant)
                    c0 = elems[0].color
                    if c0[2] > c0[0] + 0.15:
                        elems[0].color = hex_to_linear("#1EEBFF")
                        elems[-1].color = hex_to_linear("#056EE8")
                        if len(elems) >= 3:
                            elems[1].color = hex_to_linear("#0CB6FF")
        upgraded += 1

    # 6. Boost Warm Glow on Festival Bulbs, Lanterns, Windows & Secret Cave Crystals for crisp Fog Glow!
    glow_boosts = {
        "P2_Lantern_Glow":       ("#FFBE45", 10.5),
        "P2_Window_Glow":        ("#FFD064",  4.8),
        "P2_Bulb_WarmWhite":     ("#FFE59A",  7.5),
        "P2_Bulb_Pink":          ("#FF5CB8",  8.0),
        "P2_Bulb_Cyan":          ("#38F2FF",  8.0),
        "P2_Bulb_Yellow":        ("#FFE048",  8.0),
        "P2_Bulb_Orange":        ("#FF9238",  8.0),
        "P4_Crystal_Cyan":       ("#00EEFF",  6.8),
        "P4_Crystal_Aqua":       ("#28FFD4",  6.4),
        "P4_Rune_Glow_Cyan":     ("#38F5FF",  6.0),
        "P4_Lantern_Amber_Glow": ("#FFBA42",  9.5),
    }
    for mname, (chex, estr) in glow_boosts.items():
        m = bpy.data.materials.get(mname)
        if m and m.use_nodes:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = hex_to_linear(chex)
                bsdf.inputs["Emission Strength"].default_value = estr
                upgraded += 1
            else:
                em = next((n for n in m.node_tree.nodes if n.type == "EMISSION"), None)
                if em:
                    em.inputs["Color"].default_value = hex_to_linear(chex)
                    em.inputs["Strength"].default_value = estr
                    upgraded += 1

    print(f"  [Shaders] Enhanced {upgraded} materials (rim highlights, crevice AO, gem water, stud sheen, blooms)")
    return upgraded


# =============================================================================
# 3. ATMOSPHERIC & ENVIRONMENTAL VFX MATERIALS (ZERO-SHADOW, SOFT EDGE FADE)
# =============================================================================

def _make_soft_mist_mat(name: str, top_hex: str, core_hex: str, opacity: float = 0.42,
                        emit_strength: float = 0.45, noise_scale: float = 2.8) -> bpy.types.Material:
    """Stylized soft billowing mist / chimney smoke shader with Fresnel soft edges & textured breakup."""
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Emission Color"].default_value = hex_to_linear(top_hex)
    bsdf.inputs["Emission Strength"].default_value = emit_strength

    # Top-vs-core stylized tint (`lihfolk-vfx`: lighter tops, deeper/cooler cores — never flat grey!)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
    col_ramp = nt.nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.0
    col_ramp.color_ramp.elements[0].color = hex_to_linear(core_hex)
    col_ramp.color_ramp.elements[1].position = 0.85
    col_ramp.color_ramp.elements[1].color = hex_to_linear(top_hex)
    nt.links.new(sep.outputs["Z"], col_ramp.inputs["Fac"])
    nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Base Color"])

    # Soft Fresnel-faded silhouette + subtle procedural noise wisps
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    inv_f = nt.nodes.new("ShaderNodeMath")
    inv_f.operation = "SUBTRACT"
    inv_f.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv_f.inputs[1])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = noise_scale
    ns.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])

    mul1 = nt.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    nt.links.new(inv_f.outputs["Value"], mul1.inputs[0])
    nt.links.new(ns.outputs["Fac"], mul1.inputs[1])

    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.inputs[1].default_value = opacity * 1.65
    nt.links.new(mul1.outputs["Value"], mul2.inputs[0])

    # Clamp & kill shadow rays so mist/smoke NEVER casts ugly dark blobs!
    lp = nt.nodes.new("ShaderNodeLightPath")
    clamp = nt.nodes.new("ShaderNodeClamp")
    clamp.inputs["Min"].default_value = 0.0
    clamp.inputs["Max"].default_value = opacity
    nt.links.new(mul2.outputs["Value"], clamp.inputs["Value"])

    # Multiply by (1 - Is Shadow Ray)
    not_sh = nt.nodes.new("ShaderNodeMath")
    not_sh.operation = "SUBTRACT"
    not_sh.inputs[0].default_value = 1.0
    nt.links.new(lp.outputs["Is Shadow Ray"], not_sh.inputs[1])

    fac_final = nt.nodes.new("ShaderNodeMath")
    fac_final.operation = "MULTIPLY"
    nt.links.new(clamp.outputs["Result"], fac_final.inputs[0])
    nt.links.new(not_sh.outputs["Value"], fac_final.inputs[1])

    nt.links.new(fac_final.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return m


def _make_additive_glow_mat(name: str, hex_col: str, strength: float, alpha: float = 0.85) -> bpy.types.Material:
    """Clean shadowless glowing VFX material for ripples, spray glints, sunbeams & fireflies."""
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hex_to_linear(hex_col)
    em.inputs["Strength"].default_value = strength

    lp = nt.nodes.new("ShaderNodeLightPath")
    not_sh = nt.nodes.new("ShaderNodeMath")
    not_sh.operation = "SUBTRACT"
    not_sh.inputs[0].default_value = 1.0
    nt.links.new(lp.outputs["Is Shadow Ray"], not_sh.inputs[1])

    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    fac.inputs[1].default_value = alpha
    nt.links.new(not_sh.outputs["Value"], fac.inputs[0])

    nt.links.new(fac.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def _make_stylized_solid_mat(name: str, hex_col: str, rough: float = 0.45,
                             rim_hex: str = "#FFF6DC", emit_strength: float = 0.0) -> bpy.types.Material:
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    if emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_to_linear(hex_col)
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "SCREEN"
    nt.links.new(lw.outputs["Facing"], mix.inputs[0])
    mix.inputs[6].default_value = hex_to_linear(hex_col)
    mix.inputs[7].default_value = hex_to_linear(rim_hex)
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


# =============================================================================
# 4. BUILD ENVIRONMENTAL VFX (WATERFALL MIST, RIPPLES, CHIMNEY SMOKE, CAVE SHAFTS)
# =============================================================================

def build_environmental_vfx(col: bpy.types.Collection, gs: p5.GroundSampler) -> dict:
    rng = random.Random(6060)
    counts = {}

    # --- A. Waterfall Billowing Mist Plume + Spray Droplets + Expanding Plunge Ripples ---
    mat_mist = _make_soft_mist_mat("P6_Waterfall_MistSoft", "#FFFFFF", "#B8F2FF", opacity=0.40, emit_strength=0.75, noise_scale=2.2)
    mat_spray = _make_additive_glow_mat("P6_Waterfall_SprayGlint", "#E6FAFF", strength=2.6, alpha=0.88)
    mat_ripple = _make_additive_glow_mat("P6_Water_RippleRing", "#E2FCFF", strength=1.55, alpha=0.68)

    bm_mist = bmesh.new()
    # Multi-layered rising mist halo wrapping waterfall plunge base (17.2, 13.8) — soft backlit vapor!
    mist_specs = [
        # (x, y, z, rx, ry, rz)
        (17.2, 13.4, 1.4, 3.6, 2.8, 2.2),
        (14.8, 13.2, 1.1, 2.5, 2.2, 1.7),
        (19.6, 13.6, 1.2, 2.6, 2.2, 1.8),
        (16.6, 11.4, 0.9, 3.0, 2.2, 1.4),
        (18.6, 11.8, 1.0, 2.6, 2.0, 1.5),
        (17.0, 14.2, 3.1, 2.9, 2.2, 2.0),
        (15.2, 14.5, 2.6, 2.1, 1.8, 1.6),
        (19.2, 14.4, 2.7, 2.2, 1.8, 1.7),
        (16.2, 12.6, 4.4, 2.0, 1.7, 1.4),
        (18.2, 13.2, 4.8, 1.8, 1.5, 1.3),
        (17.3, 19.6, 12.1, 2.4, 1.6, 1.1),  # soft crest mist at waterfall lip!
    ]
    for mx, my, mz, rx, ry, rz in mist_specs:
        xf = Matrix.Translation((mx, my, mz)) @ Matrix.Diagonal((rx, ry, rz, 1.0))
        bmesh.ops.create_icosphere(bm_mist, subdivisions=2, radius=1.0, matrix=xf)
    _finalize_mesh_obj(bm_mist, "VFX_Waterfall_MistPlume", col, [mat_mist], cast_shadow=False, smooth=True)
    counts["mist_puffs"] = len(mist_specs)

    # Faceted sparkling water spray droplets arcing outward from waterfall splash!
    bm_sp = bmesh.new()
    for _ in range(52):
        ang = rng.uniform(-math.pi * 0.92, -math.pi * 0.08)
        dist = rng.uniform(1.8, 5.8)
        sx = 17.2 + math.cos(ang) * dist
        sy = 14.2 + math.sin(ang) * dist * 0.9
        sz = rng.uniform(0.35, 4.6) * (1.0 - 0.10 * dist) + 0.35
        r = rng.uniform(0.06, 0.15)
        xf = Matrix.Translation((sx, sy, sz)) @ Matrix.Diagonal((r, r, r * 1.35, 1.0))
        bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=1.0, matrix=xf)
    _finalize_mesh_obj(bm_sp, "VFX_Waterfall_SprayDroplets", col, [mat_spray], cast_shadow=False, smooth=False)
    counts["spray_droplets"] = 52

    # Warm-aqua sunlight bounce light inside waterfall mist so the spray glows atmospherically!
    wf_ld = bpy.data.lights.new("VFX_Waterfall_MistBounce", type="POINT")
    wf_ld.color = hex_to_linear("#9CF2FF")[:3]
    wf_ld.energy = 680.0
    wf_ld.shadow_soft_size = 2.6
    wf_lo = bpy.data.objects.new("VFX_Waterfall_MistBounce", wf_ld)
    wf_lo.location = Vector((17.0, 12.6, 2.4))
    col.objects.link(wf_lo)

    # --- B. Stylized Concentric Water Ripple Rings on Lake Surface (Z = +0.025m) ---
    bm_rip = bmesh.new()

    def _add_ripple_arc(cx: float, cy: float, radius: float, width: float,
                        arc_start: float = 0.0, arc_end: float = math.tau, segs: int = 24):
        pts_in, pts_out = [], []
        for i in range(segs + 1):
            t = i / segs
            a = arc_start + (arc_end - arc_start) * t
            # Gently taper ring width at open ends
            taper = math.sin(t * math.pi) if (arc_end - arc_start) < math.tau - 0.1 else 1.0
            hw = width * (0.35 + 0.65 * taper)
            r0 = max(0.05, radius - hw)
            r1 = radius + hw
            z_r = p3.WATER_Z + 0.028
            pts_in.append(bm_rip.verts.new((cx + math.cos(a) * r0, cy + math.sin(a) * r0, z_r)))
            pts_out.append(bm_rip.verts.new((cx + math.cos(a) * r1, cy + math.sin(a) * r1, z_r)))
        for i in range(segs):
            try:
                bm_rip.faces.new((pts_in[i], pts_out[i], pts_out[i + 1], pts_in[i + 1]))
            except ValueError:
                pass

    # Concentric expanding plunge-pool ripple arcs radiating from waterfall landing!
    for rad, wid, a0, a1 in (
        (4.2, 0.14, -math.pi * 0.92, -math.pi * 0.12),
        (6.4, 0.11, -math.pi * 0.88, -math.pi * 0.22),
        (8.8, 0.08, -math.pi * 0.80, -math.pi * 0.30),
        (11.2, 0.06, -math.pi * 0.72, -math.pi * 0.38),
    ):
        _add_ripple_arc(17.2, 13.8, rad, wid, a0, a1, segs=22)

    # Gentle circular ripples around fish-bobbers & calm lake lily coves + dock tips!
    ripple_spots = [
        (-12.2,  1.4, 0.55), (-12.2,  1.4, 1.05),   # Left dock fishing bobber!
        (-11.4, -10.9, 0.55), (-11.4, -10.9, 1.05), # SW hero dock bobber!
        ( 14.1, -6.0, 0.55), ( 14.1, -6.0, 1.05),   # East dock bobber!
        ( -4.2, -3.5, 1.15), (  4.8, -1.5, 1.35),   # Open lake fish rings
        (  1.2, -14.8, 0.95), (-10.2,  5.6, 1.10),  # Inlet & south cove ripples
        ( 12.2,  4.2, 1.25), (  6.5, -10.5, 1.05),
    ]
    for rx, ry, rr in ripple_spots:
        a_off = rng.uniform(0, math.tau)
        _add_ripple_arc(rx, ry, rr, 0.055, a_off, a_off + rng.uniform(3.8, 5.6), segs=18)

    _finalize_mesh_obj(bm_rip, "VFX_Lake_WaterRipples", col, [mat_ripple], cast_shadow=False, smooth=False)
    counts["water_ripples"] = 4 + len(ripple_spots)

    # --- C. Cozy Cottage Chimney Smoke Plume (organic billowy curling S-wisp, NOT straight pearls!) ---
    mat_smoke = _make_soft_mist_mat("P6_Cottage_ChimneySmoke", "#FFF9F2", "#D6E2EE", opacity=0.28, emit_strength=0.45, noise_scale=3.8)
    bm_sm = bmesh.new()
    chim_top = Vector((-30.76, 15.19, 7.98))
    # Graceful S-curving billow made of overlapping multi-lobe stylized puffs drifting gently upward & NE
    smoke_spine = [
        # (dx, dy, dz, base_r, lobes)
        (0.00, 0.00, 0.30, 0.28, 2),
        (0.18, 0.20, 0.78, 0.38, 2),
        (0.42, 0.48, 1.38, 0.50, 3),
        (0.62, 0.88, 2.08, 0.62, 3),
        (0.95, 1.25, 2.85, 0.74, 3),
        (1.42, 1.56, 3.68, 0.86, 3),
        (1.98, 1.92, 4.55, 0.96, 3),
        (2.58, 2.35, 5.42, 1.05, 2),
    ]
    smoke_cnt = 0
    for idx_s, (dx, dy, dz, br, lobes) in enumerate(smoke_spine):
        center = chim_top + Vector((dx, dy, dz))
        for lb in range(lobes):
            ang = idx_s * 1.3 + lb * (math.tau / lobes)
            off = Vector((math.cos(ang) * br * 0.34, math.sin(ang) * br * 0.34, rng.uniform(-0.14, 0.16) * br))
            r_l = br * rng.uniform(0.72, 1.04)
            xf = Matrix.Translation(center + off) @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "Z") @ Matrix.Diagonal((r_l * 1.08, r_l * 0.92, r_l * 0.82, 1.0))
            bmesh.ops.create_icosphere(bm_sm, subdivisions=2, radius=1.0, matrix=xf)
            smoke_cnt += 1
    _finalize_mesh_obj(bm_sm, "VFX_Cottage_ChimneySmoke", col, [mat_smoke], cast_shadow=False, smooth=True)
    counts["chimney_puffs"] = smoke_cnt

    # --- D. Enhanced Golden Fireflies & Twinkling Star-Motes near Trees, Meadows & Village ---
    mat_ff_gold = _make_additive_glow_mat("P6_Firefly_GoldWarm", "#FFE670", strength=9.0, alpha=0.95)
    mat_ff_cyan = _make_additive_glow_mat("P6_Firefly_AquaHint", "#78FAFF", strength=7.5, alpha=0.90)
    bm_ff = bmesh.new()
    ff_zones = [
        # (cx, cy, rx, ry, z0, z1, count, mat_idx)
        (-26.5,  10.5, 11.5, 7.5, 1.2, 5.8, 32, 0),  # Village & FISH SHOP golden warmth
        (-22.0, -17.0, 12.0, 9.0, 0.9, 4.6, 28, 0),  # Bottom-left meadow fireflies
        ( 22.0, -16.0, 11.0, 9.0, 1.0, 4.8, 22, 0),  # Bridge & East dock glow
        ( 32.5,  19.0,  8.5, 6.5, 0.8, 4.4, 22, 0),  # Upper mossy ruins golden sparkles
        (  0.0,  22.0, 14.0, 7.0, 1.2, 5.5, 22, 0),  # NW cliff oak & pine grove
        ( 17.2,  13.5,  6.0, 5.0, 1.0, 6.2, 18, 1),  # Waterfall aqua-magical mist motes!
    ]
    ff_total = 0
    for cx, cy, rx, ry, z0, z1, cnt, midx in ff_zones:
        for _ in range(cnt):
            fx = cx + rng.uniform(-rx, rx)
            fy = cy + rng.uniform(-ry, ry)
            gz, _, gname = gs.hit(fx, fy)
            fz = max(0.3, gz if gname else 0.4) + rng.uniform(z0, z1)
            r = rng.uniform(0.05, 0.105)
            prev_f = set(bm_ff.faces)
            bmesh.ops.create_icosphere(bm_ff, subdivisions=1, radius=r, matrix=Matrix.Translation((fx, fy, fz)))
            for f in bm_ff.faces:
                if f not in prev_f:
                    f.material_index = midx
            ff_total += 1
    _finalize_mesh_obj(bm_ff, "VFX_Golden_Fireflies_Enhanced", col, [mat_ff_gold, mat_ff_cyan], cast_shadow=False, smooth=False)
    counts["extra_fireflies"] = ff_total

    # --- E. Enhanced Magical Light Shafts & Floating Motes Inside Secret Waterfall Chamber ---
    mat_shaft = _make_soft_mist_mat("P6_Cave_InnerGoldShaft", "#FFF6C8", "#FFE284", opacity=0.13, emit_strength=2.0, noise_scale=1.6)
    mat_cave_mist = _make_soft_mist_mat("P6_Cave_AquaPoolMist", "#68FAFF", "#1AC8E8", opacity=0.24, emit_strength=1.4, noise_scale=2.0)

    # Tapered bright inner golden skylight shaft aligned to Cave_Skylight_Sunbeam_Spot -> Pedestal!
    bm_sh = bmesh.new()
    top_p = Vector((15.9, 32.0, 8.9))
    bot_p = Vector((18.5, 34.4, 2.3))
    mid_p = (top_p + bot_p) * 0.5
    axis = (bot_p - top_p)
    length = axis.length
    rot_q = axis.normalized().to_track_quat("-Z", "Y").to_euler()
    bm_add_tapered_cyl(bm_sh, r1=1.45, r2=0.45, height=length, segments=16,
                       center=mid_p, rot_euler=rot_q, cap_ends=False, mat_index=0)
    _finalize_mesh_obj(bm_sh, "VFX_Cave_InnerSunbeamShaft", col, [mat_shaft], cast_shadow=False, smooth=True)

    # Low turquoise luminous mist hugging the secret cave subterranean pool + dancing golden motes!
    bm_cm = bmesh.new()
    for a_i in range(10):
        ang = (a_i / 10.0) * math.tau
        px = 18.5 + math.cos(ang) * 5.6
        py = 34.4 + math.sin(ang) * 5.2
        xf = Matrix.Translation((px, py, 0.35)) @ Matrix.Diagonal((2.2, 1.9, 0.65, 1.0))
        bmesh.ops.create_icosphere(bm_cm, subdivisions=2, radius=1.0, matrix=xf)
    _finalize_mesh_obj(bm_cm, "VFX_Cave_SubterraneanMist", col, [mat_cave_mist], cast_shadow=False, smooth=True)

    bm_cmotes = bmesh.new()
    for _ in range(42):
        t = rng.uniform(0.08, 0.92)
        base = top_p.lerp(bot_p, t)
        rad = 0.4 + 1.3 * t
        mx = base.x + rng.uniform(-rad, rad)
        my = base.y + rng.uniform(-rad, rad)
        mz = base.z + rng.uniform(-0.4, 0.4)
        bmesh.ops.create_icosphere(bm_cmotes, subdivisions=1, radius=rng.uniform(0.035, 0.075),
                                   matrix=Matrix.Translation((mx, my, mz)))
    _finalize_mesh_obj(bm_cmotes, "VFX_Cave_SunbeamDustMotes", col, [mat_ff_gold], cast_shadow=False, smooth=False)
    counts["cave_vfx"] = 3

    return counts


# =============================================================================
# 5. HIGH-IMPACT MICRO-DETAILS & STORYTELLING (ZERO CLUTTER ON PATHS!)
# =============================================================================

def build_storytelling_micro_details(col: bpy.types.Collection, gs: p5.GroundSampler) -> dict:
    """
    Build charming, front-page Roblox micro-details with ZERO boats, ZERO campfire/tents,
    and ZERO clutter on playable paths:
      1. 14 Stylized Swimming Fish silhouettes beneath the crystal-clear lake surface!
      2. Leaning Stylized Wooden Fishing Rods + floating red/white bobbers at all 3 docks!
      3. Subtle hanging lantern/fish-sign & tackle details on the un-buried FISH SHOP!
      4. 7 Graceful Stylized Sky Birds soaring high near the alpine peaks & clouds!
      5. 18 Jewel-Bright Stylized Butterflies fluttering above flowers, meadows & ruins!
      6. Smooth Transition Pebbles along path verges, bridge banks & stair edges!
    """
    rng = random.Random(9090)
    counts = {}

    # -------------------------------------------------------------------------
    # A. 15 STYLIZED SWIMMING FISH BENEATH CRYSTAL WATER (`Z = -0.18m .. -0.34m`)
    # -------------------------------------------------------------------------
    mat_koi_gold  = _make_stylized_solid_mat("P6_Fish_KoiGold",   "#FF9C1E", rough=0.32, rim_hex="#FFF0A8", emit_strength=0.42)
    mat_koi_coral = _make_stylized_solid_mat("P6_Fish_KoiCoral",  "#FF4C34", rough=0.32, rim_hex="#FFC8B0", emit_strength=0.38)
    mat_fish_cyan = _make_stylized_solid_mat("P6_Fish_AquaTrout", "#42EEFF", rough=0.30, rim_hex="#D6FFFF", emit_strength=0.35)
    mat_fish_navy = _make_stylized_solid_mat("P6_Fish_ShadowBass","#0C3870", rough=0.38, rim_hex="#3898FF", emit_strength=0.08)
    fish_mats = [mat_koi_gold, mat_koi_coral, mat_fish_cyan, mat_fish_navy]

    bm_fish = bmesh.new()

    def _add_stylized_fish(pos: Vector, yaw: float, scale: float, mat_idx: int):
        prev_f = set(bm_fish.faces)
        # Sculpted stylized lozenge body (faceted diamond-ellipsoid, 0 N-gons)
        xf_body = Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Diagonal((0.52 * scale, 0.20 * scale, 0.18 * scale, 1.0))
        bmesh.ops.create_icosphere(bm_fish, subdivisions=1, radius=1.0, matrix=xf_body)
        # Forked flared tail fin behind (-X)
        ca, sa = math.cos(yaw), math.sin(yaw)
        for t_sign in (-1.0, 1.0):
            tx = pos.x + (-0.54 * scale) * ca - (0.04 * t_sign * scale) * sa
            ty = pos.y + (-0.54 * scale) * sa + (0.04 * t_sign * scale) * ca
            tz = pos.z + 0.05 * t_sign * scale
            bm_add_beveled_box(
                bm_fish, (0.28 * scale, 0.05 * scale, 0.16 * scale),
                center=(tx, ty, tz),
                rot_euler=(0.25 * t_sign, -0.35 * t_sign, yaw + 0.22 * t_sign),
                bevel=0.01, mat_index=mat_idx,
            )
        # Dorsal fin on top
        dx = pos.x - 0.04 * scale * ca
        dy = pos.y - 0.04 * scale * sa
        bm_add_beveled_box(
            bm_fish, (0.24 * scale, 0.04 * scale, 0.13 * scale),
            center=(dx, dy, pos.z + 0.16 * scale),
            rot_euler=(0.0, -0.25, yaw),
            bevel=0.008, mat_index=mat_idx,
        )
        for f in bm_fish.faces:
            if f not in prev_f:
                f.material_index = mat_idx

    fish_specs = [
        # School near Left Dock & NW cove
        (-12.8,  2.8, -0.42,  0.35, 1.15, 0),
        (-11.4,  1.6, -0.52,  0.52, 0.95, 1),
        (-13.6,  0.2, -0.45, -0.25, 1.05, 3),
        # School near Bottom-Left Hero Dock
        (-10.2, -10.2, -0.42,  0.85, 1.25, 0),
        ( -8.6, -11.4, -0.55,  0.65, 1.00, 2),
        (-11.8,  -8.4, -0.48,  1.10, 0.92, 1),
        # Open central crystal lake school (clearly readable golden & shadow fish silhouettes!)
        ( -2.8,  -4.2, -0.55,  0.40, 1.35, 0),
        ( -1.2,  -2.6, -0.62,  0.25, 1.20, 3),
        (  1.6,  -5.4, -0.50, -0.45, 1.28, 1),
        (  4.5,  -1.8, -0.58,  2.65, 1.18, 0),
        (  6.2,  -3.2, -0.52,  2.45, 1.05, 2),
        # School near East Dock & Waterfall Plunge Bay
        ( 13.4,  -4.8, -0.45,  2.85, 1.18, 0),
        ( 11.8,  -6.8, -0.50,  3.05, 1.02, 1),
        ( 11.4,   5.4, -0.48, -2.35, 1.25, 3),
        (  9.6,   7.2, -0.44, -2.10, 1.10, 0),
    ]
    for fx, fy, fz, fyaw, fsc, fm in fish_specs:
        _add_stylized_fish(Vector((fx, fy, fz * 0.48)), fyaw, fsc * 1.24, fm)
    _finalize_mesh_obj(bm_fish, "Detail_Lake_SwimmingFish", col, fish_mats, cast_shadow=False, smooth=False)
    counts["swimming_fish"] = len(fish_specs)

    # -------------------------------------------------------------------------
    # B. STYLIZED FISHING RODS + FLOATING RED/WHITE BOBBERS AT ALL 3 DOCKS!
    # -------------------------------------------------------------------------
    mat_bamboo = _make_stylized_solid_mat("P6_Rod_Bamboo", "#D9A04C", rough=0.45, rim_hex="#FFF0B8")
    mat_brass  = _make_stylized_solid_mat("P6_Rod_Brass",  "#E6B840", rough=0.28, rim_hex="#FFF4C2")
    mat_line   = _make_additive_glow_mat("P6_Rod_Line",    "#FFFFFF", strength=0.9, alpha=0.55)
    mat_bob_r  = _make_stylized_solid_mat("P6_Bobber_Red", "#FF3B3B", rough=0.30, rim_hex="#FFA8A8")
    mat_bob_w  = _make_stylized_solid_mat("P6_Bobber_Wht", "#FFFFFF", rough=0.30, rim_hex="#FFFFFF")
    rod_mats = [mat_bamboo, mat_brass, mat_line, mat_bob_r, mat_bob_w]

    bm_rods = bmesh.new()
    # One leaning wooden fishing rod with dangling line + floating red/white bobber per dock!
    rod_configs = [
        # (butt_pos_on_dock, tip_over_water, bobber_xy)
        (Vector((-15.0,  1.25, 0.72)), Vector((-12.7,  1.45, 2.35)), (-12.2,  1.40)),  # Left Village Dock
        (Vector((-13.9, -12.8, 0.74)), Vector((-11.8, -11.2, 2.40)), (-11.4, -10.9)),  # SW Hero Dock
        (Vector(( 16.9, -6.55, 0.72)), Vector(( 14.5, -6.10, 2.35)), ( 14.1, -6.00)),  # East Outlet Dock
    ]
    for butt, tip, (bx, by) in rod_configs:
        # Curved tapered bamboo fishing rod (4-pt arc)
        mid1 = butt.lerp(tip, 0.40) + Vector((0, 0, 0.14))
        mid2 = butt.lerp(tip, 0.75) + Vector((0, 0, 0.12))
        bm_add_tube_path(bm_rods, [butt, mid1, mid2, tip], [0.036, 0.028, 0.018, 0.010], segments=6, mat_index=0)
        # Small brass reel near handle
        reel_p = butt.lerp(mid1, 0.35) + Vector((0, 0, -0.05))
        bm_add_tapered_cyl(bm_rods, r1=0.065, r2=0.065, height=0.08, segments=8,
                           center=reel_p, rot_euler=(math.pi * 0.5, 0, 0), mat_index=1)
        # Delicate fishing line dropping gracefully from rod tip to floating bobber on lake surface!
        bob_p = Vector((bx, by, p3.WATER_Z + 0.05))
        l_mid = tip.lerp(bob_p, 0.55) + Vector((0, 0, -0.22))
        bm_add_tube_path(bm_rods, [tip, l_mid, bob_p], [0.009, 0.008, 0.008], segments=4, mat_index=2)
        # Red-top / white-bottom floating fishing bobber!
        prev_f = set(bm_rods.faces)
        bmesh.ops.create_icosphere(bm_rods, subdivisions=1, radius=0.11, matrix=Matrix.Translation(bob_p + Vector((0, 0, 0.04))))
        for f in bm_rods.faces:
            if f not in prev_f:
                f.material_index = 3 if f.calc_center_median().z > bob_p.z + 0.04 else 4

    _finalize_mesh_obj(bm_rods, "Detail_Docks_FishingRodsAndBobbers", col, rod_mats, cast_shadow=True, smooth=False)
    counts["dock_fishing_rods"] = len(rod_configs)

    # -------------------------------------------------------------------------
    # C. SUBTLE HANGING DETAILS ON THE UN-BURIED "FISH SHOP" (Tackle Banner, Hanging Fish & Lantern!)
    # -------------------------------------------------------------------------
    fs = bpy.data.objects.get("World_Village_FishShop")
    if fs is not None:
        mat_wood = bpy.data.materials.get("P2_Wood_Honey") or mat_bamboo
        mat_dark = bpy.data.materials.get("P2_Wood_Beam_Dark") or mat_bamboo
        mat_cyan = _make_stylized_solid_mat("P6_Shop_HangingFish", "#38E4FF", rough=0.35, rim_hex="#C8FFFF")
        mat_gold = _make_stylized_solid_mat("P6_Shop_TackleGold",  "#FFD44A", rough=0.35, rim_hex="#FFF6C0")
        bm_shd = bmesh.new()
        fs_m = fs.matrix_world
        # Decorative hanging wooden fish-trophy plaque & crossed fishing rods on front-left & right posts!
        for side_x, f_col_idx in ((-3.55, 2), (3.55, 3)):
            # Bracket & short cord hanging under front awning corner
            p_top = fs_m @ Vector((side_x, -3.55, 3.30))
            p_bot = fs_m @ Vector((side_x, -3.55, 2.68))
            bm_add_tube_path(bm_shd, [p_top, p_bot], [0.025, 0.025], segments=6, mat_index=1)
            # Chunky hanging wooden fish medallion
            xf_m = Matrix.Translation(p_bot) @ Matrix.Rotation(fs.rotation_euler.z, 4, "Z") @ Matrix.Diagonal((0.36, 0.11, 0.22, 1.0))
            prev_f = set(bm_shd.faces)
            bmesh.ops.create_icosphere(bm_shd, subdivisions=1, radius=1.0, matrix=xf_m)
            for f in bm_shd.faces:
                if f not in prev_f:
                    f.material_index = f_col_idx
        # Pair of crossed stylized display fishing rods resting on the right deck post!
        for r_off, tilt in ((0.0, 0.18), (0.18, -0.14)):
            p0 = fs_m @ Vector((3.35 + r_off, -2.50, 0.65))
            p1 = fs_m @ Vector((3.65 + r_off, -2.95, 3.15))
            bm_add_tube_path(bm_shd, [p0, p1], [0.035, 0.014], segments=6, mat_index=0)

        _finalize_mesh_obj(bm_shd, "Detail_FishShop_HangingAccents", col,
                           [mat_wood, mat_dark, mat_cyan, mat_gold], cast_shadow=True, smooth=False)
        counts["fishshop_details"] = 1

    # -------------------------------------------------------------------------
    # D. 7 GRACEFUL STYLIZED SKY BIRDS SOARING NEAR ALPINE PEAKS & CLOUDS!
    # -------------------------------------------------------------------------
    mat_bird_w = _make_stylized_solid_mat("P6_Bird_White",   "#FFFFFF", rough=0.45, rim_hex="#FFF7E2", emit_strength=0.12)
    mat_bird_t = _make_stylized_solid_mat("P6_Bird_WingTip", "#6C88A8", rough=0.50, rim_hex="#D0E8FF")
    bm_birds = bmesh.new()

    bird_specs = [
        # (x, y, z, yaw, bank, scale) — gracefully framing upper valley sky & waterfall gorge!
        (-16.0, 22.0, 22.5,  0.45,  0.18, 1.15),
        (-12.8, 25.2, 23.8,  0.38,  0.12, 0.95),
        (-19.5, 24.8, 21.8,  0.52, -0.10, 0.88),
        ( 10.5, 24.0, 24.5, -0.65,  0.22, 1.20),
        ( 14.2, 27.5, 26.2, -0.58,  0.15, 0.98),
        ( 26.5, 23.5, 23.2, -1.05, -0.18, 1.12),
        ( 29.8, 26.2, 24.8, -0.95,  0.14, 0.92),
    ]
    for bx, by, bz, byaw, bank, bsc in bird_specs:
        rot_m = Matrix.Translation((bx, by, bz)) @ Euler((0.0, bank, byaw), "XYZ").to_matrix().to_4x4()
        # Sleek stylized bird body
        prev_f = set(bm_birds.faces)
        bmesh.ops.create_icosphere(bm_birds, subdivisions=1, radius=1.0,
                                   matrix=rot_m @ Matrix.Diagonal((0.46 * bsc, 0.14 * bsc, 0.12 * bsc, 1.0)))
        for f in bm_birds.faces:
            if f not in prev_f:
                f.material_index = 0
        # Swept gull wings (inner white + angled outer wingtips)
        for sgn in (-1.0, 1.0):
            # Inner wing
            bm_add_beveled_box(
                bm_birds, (0.28 * bsc, 0.68 * bsc, 0.045 * bsc),
                center=(rot_m @ Vector((0.04 * bsc, sgn * 0.36 * bsc, 0.12 * bsc))),
                rot_euler=(sgn * 0.32, bank, byaw - sgn * 0.22),
                bevel=0.01, mat_index=0,
            )
            # Outer wingtip angled slightly down for dynamic soaring V-silhouette!
            bm_add_beveled_box(
                bm_birds, (0.22 * bsc, 0.56 * bsc, 0.038 * bsc),
                center=(rot_m @ Vector((-0.08 * bsc, sgn * 0.88 * bsc, 0.14 * bsc))),
                rot_euler=(-sgn * 0.18, bank, byaw - sgn * 0.38),
                bevel=0.008, mat_index=1,
            )
    _finalize_mesh_obj(bm_birds, "Detail_Sky_StylizedBirds", col, [mat_bird_w, mat_bird_t], cast_shadow=False, smooth=False)
    counts["sky_birds"] = len(bird_specs)

    # -------------------------------------------------------------------------
    # E. 18 JEWEL-BRIGHT STYLIZED BUTTERFLIES ABOVE MEADOWS, FLOWERS & RUINS!
    # -------------------------------------------------------------------------
    mat_bf_cyan = _make_stylized_solid_mat("P6_Butterfly_Cyan",   "#3EEAFF", rough=0.35, rim_hex="#D0FFFF", emit_strength=0.65)
    mat_bf_gold = _make_stylized_solid_mat("P6_Butterfly_Gold",   "#FFE042", rough=0.35, rim_hex="#FFF9C4", emit_strength=0.65)
    mat_bf_pink = _make_stylized_solid_mat("P6_Butterfly_Pink",   "#FF68B4", rough=0.35, rim_hex="#FFD6EB", emit_strength=0.65)
    bf_mats = [mat_bf_cyan, mat_bf_gold, mat_bf_pink]

    bm_bf = bmesh.new()
    bf_spots = [
        # Village flowers & left dock
        (-28.2,  9.2, 1.15), (-24.4,  8.6, 1.35), (-32.6,  5.2, 1.05), (-20.8,  5.8, 1.20),
        # Bottom-left sunny meadow wildflowers
        (-25.8, -16.2, 1.10), (-22.6, -19.0, 1.35), (-27.4, -21.0, 1.00), (-17.5, -24.5, 1.25),
        (-11.2, -26.2, 1.15), ( -3.2, -27.5, 1.20), (  7.5, -27.0, 1.15),
        # East trail & bridge flowers
        ( 28.5, -18.0, 1.15), ( 33.8,  -8.2, 1.25),
        # Upper Ruins Plateau & NW Cliff Terrace wildflowers!
        ( 30.2,  16.8, 1.15), ( 34.4,  18.6, 1.35), ( 28.2,  21.4, 1.05),
        (  5.2,  22.8, 1.20), ( -6.5,  22.5, 1.15),
    ]
    for idx_b, (bx, by, h_off) in enumerate(bf_spots):
        gz, _, gname = gs.hit(bx, by)
        if gname is None:
            continue
        bz = gz + h_off
        yaw = rng.uniform(0, math.tau)
        flap = rng.uniform(0.35, 0.72)
        sc_b = rng.uniform(0.95, 1.35)
        midx = idx_b % 3
        ca, sa = math.cos(yaw), math.sin(yaw)
        for sgn in (-1.0, 1.0):
            wx = bx - sgn * 0.11 * sc_b * sa
            wy = by + sgn * 0.11 * sc_b * ca
            bm_add_beveled_box(
                bm_bf, (0.20 * sc_b, 0.24 * sc_b, 0.025 * sc_b),
                center=(wx, wy, bz + 0.06 * sc_b),
                rot_euler=(sgn * flap, 0.15, yaw),
                bevel=0.008, mat_index=midx,
            )
    _finalize_mesh_obj(bm_bf, "Detail_Meadow_Butterflies", col, bf_mats, cast_shadow=False, smooth=False)
    counts["butterflies"] = len(bf_spots)

    # -------------------------------------------------------------------------
    # F. SMOOTH TRANSITION PEBBLES ALONG PATH EDGES, BRIDGE BANKS & STAIR BASE
    # -------------------------------------------------------------------------
    mat_peb_a = bpy.data.materials.get("P2_Cobble_A") or _make_stylized_solid_mat("P6_Pebble_A", "#929EB0", 0.72)
    mat_peb_b = bpy.data.materials.get("P2_Cobble_B") or _make_stylized_solid_mat("P6_Pebble_B", "#7C889B", 0.75)
    bm_peb = bmesh.new()
    peb_cnt = 0
    for i in range(0, len(p3.DIRT_PATH_PTS), 2):
        px, py = p3.DIRT_PATH_PTS[i]
        # Skip bridge center
        if math.hypot(px - 21.8, py - (-21.2)) < 5.5:
            continue
        for side in (-1.0, 1.0):
            if rng.random() > 0.65:
                continue
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(1.45, 2.35)
            qx = px + math.cos(ang) * dist
            qy = py + math.sin(ang) * dist
            if p3.lake_sdf(qx, qy) < 0.75:
                continue
            gz, _, gname = gs.hit(qx, qy, allowed_names={"Terrain_Main_Ground"})
            if gname is None or gz < 0.25:
                continue
            # Small cluster of 2-3 embedded smooth faceted pebbles
            for _ in range(rng.randint(2, 3)):
                jx = qx + rng.uniform(-0.32, 0.32)
                jy = qy + rng.uniform(-0.32, 0.32)
                jz, _, gn2 = gs.hit(jx, jy, allowed_names={"Terrain_Main_Ground"})
                if gn2 is None:
                    continue
                rx = rng.uniform(0.11, 0.24)
                ry = rx * rng.uniform(0.75, 1.15)
                rz = rx * rng.uniform(0.45, 0.68)
                prev_f = set(bm_peb.faces)
                xf = Matrix.Translation((jx, jy, jz - rz * 0.25)) @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "Z") @ Matrix.Diagonal((rx, ry, rz, 1.0))
                bmesh.ops.create_icosphere(bm_peb, subdivisions=1, radius=1.0, matrix=xf)
                mi = peb_cnt % 2
                for f in bm_peb.faces:
                    if f not in prev_f:
                        f.material_index = mi
                peb_cnt += 1
    _finalize_mesh_obj(bm_peb, "Detail_Transition_Pebbles", col, [mat_peb_a, mat_peb_b], cast_shadow=True, smooth=False)
    counts["transition_pebbles"] = peb_cnt

    return counts


# =============================================================================
# 6. GOLDEN-HOUR SKY DOME, SUN, RIM LIGHT & THUMBNAIL COMPOSITOR POLISH
# =============================================================================

def polish_lighting_sky_and_compositor(sc: bpy.types.Scene, col_polish: bpy.types.Collection):
    """
    Fine-tune Golden-Hour Roblox Thumbnail Lighting per `Stylized Lighting Recipes`:
      - Rich Azure Sky Dome (#1D8CFF zenith -> #62CCFF mid -> #C8EEFF horizon + subtle warm golden sun glow!)
      - Crisp Warm Golden Sun (#FFEDC4, Energy = 6.2, Angle = 1.8 deg) casting dramatic long inviting shadows
      - Subtle warm golden-peach horizon rim kick + crisp sky-blue shadow bounce
      - Compositor: Fog Glow (Threshold = 1.45, Strength = 0.28) -> Lift/Gamma/Gain warm-highlights/cool-shadows -> Saturation 1.17
    """
    # 1. Tune Main Golden-Hour Sun
    sun = bpy.data.objects.get("Final_Sun_GoldenHour")
    if sun and sun.data:
        sun.data.color = hex_to_linear("#FFEDC4")[:3]
        sun.data.energy = 6.2
        sun.data.angle = math.radians(1.8)
        sun_dir = Vector((0.68, 0.45, -0.57)).normalized()
        sun.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()

    # 2. Tune Sky Soft Bounce Fill (crisp cheerful sky blue in shadows — never muddy grey!)
    fill = bpy.data.objects.get("Final_Sky_SoftBounceFill")
    if fill and fill.data:
        fill.data.color = hex_to_linear("#76CEFF")[:3]
        fill.data.energy = 0.58
        fill.data.use_shadow = False

    # 3. Add Subtle Warm Golden Rim Accent kissing mountain crests, waterfall mist & village eaves!
    rim_d = bpy.data.lights.new("Polish_Golden_RimBacklight", type="SUN")
    rim_d.color = hex_to_linear("#FFD48C")[:3]
    rim_d.energy = 0.42
    rim_d.use_shadow = False
    rim_o = bpy.data.objects.new("Polish_Golden_RimBacklight", rim_d)
    rim_o.rotation_euler = Vector((-0.55, -0.62, -0.56)).normalized().to_track_quat("-Z", "Y").to_euler()
    col_polish.objects.link(rim_o)

    # 4. Upgrade Vibrant Azure Sky Dome (calibrated to World ray Z = -0.22..+0.28 so background sky behind
    #    the alpine peaks & clouds glows cheerful Roblox azure blue instead of pale washed grey!)
    w = sc.world
    if w is None:
        w = bpy.data.worlds.new("Final_World_TikTokAzureSky")
        sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.34

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Map ray elevation Z from [-0.22 .. +0.26] cleanly into [0 .. 1]
    mr_sky = nt.nodes.new("ShaderNodeMapRange")
    mr_sky.inputs["From Min"].default_value = -0.22
    mr_sky.inputs["From Max"].default_value = 0.26
    mr_sky.inputs["To Min"].default_value = 0.0
    mr_sky.inputs["To Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], mr_sky.inputs["Value"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.00
    ramp.color_ramp.elements[0].color = hex_to_linear("#9EE4FF")
    e_mid = ramp.color_ramp.elements.new(0.42)
    e_mid.color = hex_to_linear("#42B8FF")
    ramp.color_ramp.elements[-1].position = 0.92
    ramp.color_ramp.elements[-1].color = hex_to_linear("#1482FF")
    nt.links.new(mr_sky.outputs["Result"], ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # 5. Color Management & Compositor Thumbnail Polish (Blender 5.3 compatible!)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.18

    cng = bpy.data.node_groups.get("Final_TikTok_Compositor")
    if cng is not None:
        bpy.data.node_groups.remove(cng)
    cng = bpy.data.node_groups.new("Final_TikTok_Compositor", "CompositorNodeTree")
    cng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = cng.nodes.new("CompositorNodeRLayers")
    glare = cng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 1.45
    glare.inputs["Size"].default_value = 7
    glare.inputs["Strength"].default_value = 0.28

    # Subtle Color Balance (cool crisp shadow lift + warm sunlit highlight gain — Blender 5.3 sockets)
    cb = cng.nodes.new("CompositorNodeColorBalance")
    cb.inputs["Type"].default_value = "Lift/Gamma/Gain"
    def _set_cb_rgba(sock_name, rgba):
        for inp in cb.inputs:
            if inp.name == sock_name and inp.type == "RGBA":
                inp.default_value = rgba
                return
    _set_cb_rgba("Lift",  (0.985, 0.995, 1.015, 1.0))  # cool vibrant shadow lift (zero muddy grey!)
    _set_cb_rgba("Gamma", (1.010, 1.005, 0.995, 1.0))  # gentle warm golden midtones
    _set_cb_rgba("Gain",  (1.030, 1.010, 0.975, 1.0))  # sunlit golden highlights

    hsv = cng.nodes.new("CompositorNodeHueSat")
    hsv.inputs["Hue"].default_value = 0.5
    hsv.inputs["Saturation"].default_value = 1.16
    hsv.inputs["Value"].default_value = 1.01

    gout = cng.nodes.new("NodeGroupOutput")
    cng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    cng.links.new(glare.outputs["Image"], cb.inputs["Image"])
    cng.links.new(cb.outputs["Image"], hsv.inputs["Image"])
    cng.links.new(hsv.outputs["Image"], gout.inputs["Image"])
    sc.compositing_node_group = cng

    # 6. Define the 3 Polish Showcase Cameras cleanly framed for viral thumbnail presentation!
    def _make_cam(name: str, eye: Vector, target: Vector, lens: float) -> bpy.types.Object:
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_start = 0.1
        cd.clip_end = 600.0
        co = bpy.data.objects.new(name, cd)
        co.location = eye
        co.rotation_euler = (target - eye).normalized().to_track_quat("-Z", "Y").to_euler()
        col_polish.objects.link(co)
        return co

    cams = {
        # 1. Main 3/4 Hero Overview (framed tightly so village, 3 docks, bridge, crystal lake, waterfall, ruins, peaks & clouds fill 16:9!)
        "overview": _make_cam(
            "Cam_Polish_01_Overview",
            Vector((-4.2, -70.5, 40.5)),
            Vector((1.5, 5.5, 6.4)),
            lens=28.0,
        ),
        # 2. Warm Close-up of Village (un-buried FISH SHOP + chimney smoke + cottages + cobblestone trail + Left & SW Docks!)
        "village_docks": _make_cam(
            "Cam_Polish_02_Village_Docks",
            Vector((-7.8, -11.5, 11.4)),
            Vector((-24.2, 9.8, 3.8)),
            lens=27.5,
        ),
        # 3. Dramatic Waterfall Mist, Ripples, Chiseled Cliffs, Stone Stairs, Upper Ruins, Sky Birds & Alpine Peaks!
        "waterfall_effects": _make_cam(
            "Cam_Polish_03_Waterfall_Effects",
            Vector((-1.8, -17.5, 16.5)),
            Vector((23.8, 16.2, 9.2)),
            lens=28.5,
        ),
    }
    sc.camera = cams["overview"]
    return cams


# =============================================================================
# 7. MASTER RUNNER, AUDIT & SPLIT RENDER HELPER
# =============================================================================

def run_phase6_polish(save_blend: bool = True) -> dict:
    t0 = time.time()
    sc = bpy.data.scenes[MAIN_SCENE_NAME]
    bpy.context.window.scene = sc

    # Ensure showcase libraries remain 100% hidden
    p5._hide_showcase_libraries()

    col_polish = _reset_polish_collection(sc)
    gs = p5.GroundSampler()

    print("=== PHASE 6 FINAL TOP-GROSSING VISUAL POLISH ===")
    _apply_surgical_grounding_and_scale_fixes(col_polish, gs)
    n_mats = upgrade_materials_and_shaders()
    vfx_counts = build_environmental_vfx(col_polish, gs)
    det_counts = build_storytelling_micro_details(col_polish, gs)
    cams = polish_lighting_sky_and_compositor(sc, col_polish)

    # Full Zero-Slop N-gon & Scene Integrity Audit
    polish_v, polish_p, polish_ng = 0, 0, 0
    for o in col_polish.objects:
        if o.type == "MESH" and o.data:
            polish_v += len(o.data.vertices)
            polish_p += len(o.data.polygons)
            polish_ng += sum(1 for p in o.data.polygons if len(p.vertices) > 4)

    total_ngons = sum(
        sum(1 for p in o.data.polygons if len(p.vertices) > 4)
        for o in sc.objects if o.type == "MESH" and o.data
    )
    print(f"  [VFX] {vfx_counts}")
    print(f"  [Details] {det_counts}")
    print(f"  [Polish Collection] {len(col_polish.objects)} objs | {polish_v:,} verts | {polish_p:,} polys | {polish_ng} N-gons")
    print(f"  [Entire Scene Audit] {len(sc.objects)} objs | TOTAL N-gons={total_ngons}")
    print(f"  Completed Phase 6 polish in {time.time() - t0:.2f}s")

    if save_blend:
        blend_path = r"d:\moje pliki\Desktop\roblox studio project\assets\models\FishingMap_NextGen_AAA.blend"
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"  Saved polished blend -> {blend_path}")

    return {
        "upgraded_mats": n_mats,
        "vfx": vfx_counts,
        "details": det_counts,
        "polish_ngons": polish_ng,
        "total_ngons": total_ngons,
    }


def render_phase6_views(view_keys=("overview",), spp: int = 64):
    sc = bpy.data.scenes[MAIN_SCENE_NAME]
    bpy.context.window.scene = sc
    out_dir = r"d:\moje pliki\Desktop\roblox studio project\renders\phase6_final_polish"
    os.makedirs(out_dir, exist_ok=True)

    cam_map = {
        "overview":          ("Cam_Polish_01_Overview",          "01_polish_overview.png"),
        "village_docks":     ("Cam_Polish_02_Village_Docks",     "02_polish_village_docks.png"),
        "waterfall_effects": ("Cam_Polish_03_Waterfall_Effects", "03_polish_waterfall_effects.png"),
    }

    sc.render.engine = "CYCLES"
    try:
        cprefs = bpy.context.preferences.addons["cycles"].preferences
        cprefs.compute_device_type = "CUDA"
        cprefs.get_devices()
        for d in cprefs.devices:
            d.use = (d.type == "CUDA")
        sc.cycles.device = "GPU"
    except Exception:
        sc.cycles.device = "CPU"
    sc.cycles.samples = spp
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 10
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_compositing = True

    rendered = []
    for k in view_keys:
        cname, fname = cam_map[k]
        cam = bpy.data.objects.get(cname)
        if cam is None:
            raise RuntimeError(f"Missing camera {cname}")
        sc.camera = cam
        out_p = os.path.join(out_dir, fname)
        sc.render.filepath = out_p
        tr = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {fname} ({spp} spp, 1920x1080) in {time.time() - tr:.2f}s -> {out_p}")
        rendered.append(out_p)

    ov = bpy.data.objects.get("Cam_Polish_01_Overview")
    if ov:
        sc.camera = ov
    return rendered


if __name__ == "__main__":
    run_phase6_polish(save_blend=True)
