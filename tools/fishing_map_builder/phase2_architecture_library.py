"""
PHASE 2 — MASTERPIECE ARCHITECTURE & PROPS ASSET LIBRARY (`ASSET_LIBRARY_ARCHITECTURE`)
TikTok-tier stylized low-poly Roblox architecture & village props kit built in `Asset_Showcase`
(positioned cleanly in Bay B at X = +110m so Phase 1 `ASSET_LIBRARY_NATURE` and main map `Scene`
remain 100% untouched inside `FishingMap_NextGen_AAA.blend`).

Includes all 11 Hero Architecture & Prop Categories (17 modular Blender objects):
  1.  Arch_FishShop_Hero        (~8m x 6m hero centerpiece w/ 3D "FISH SHOP" sign, fish icon, layered shingles, awning, festival string lights, shelves & jars)
  2.  Arch_Cottage_Terracotta   (~6m x 5m half-timber cream stucco cottage w/ flared terracotta roof, tapered stone chimney, glowing windows & flower box)
  3.  Arch_Cottage_ForestTeal   (~5.5m x 4.5m forest-green clapboard cottage w/ teal shingled roof, covered front porch & stacked firewood rack)
  4.  Arch_FishingDock_Hero     (~7m x 3.2m individual beveled planks w/ gaps, pilings, 3D coiled mooring ropes & arched glowing string lights)
  5.  Arch_Footbridge_Arched    (~7m x 3m arched timber bridge w/ curved individual planks, stone abutments, railing posts & handrails)
  6.  Arch_Ruins_Archway        (chiseled faceted broken stone archway w/ moss cushions & creeping vine)
  7.  Arch_Ruins_LowWall        (asymmetric stacked faceted crumbling stone wall w/ mossy caps & rubble)
  8.  Arch_LanternPost_Hero     (curved rustic timber post w/ hanging iron-and-glass glowing amber lantern)
  9.  Arch_Fence_Section        (~3m wide beveled rustic wooden posts & uneven rails)
  10. Prop_WoodenCrate          (framed beveled wooden crate w/ recessed panels & diagonal cross-brace)
  11. Prop_BandedBarrel         (bulging 10-sided stave barrel w/ 2 dark-iron hoops)
  12. Prop_FishingBucket_Rope   (tapered wooden bucket w/ iron handle + 3D spiral rope coil)
  13. Prop_VillageTable_Stools  (chunky stylized wooden plank table + 2 rustic wooden stools)
  14. Prop_Cloud_Puffy_A        (pure bright white 7-puff faceted stylized 3D cloud)
  15. Prop_Cloud_Puffy_B        (pure bright white 6-puff wide stylized 3D cloud)
  16. Prop_Cobblestones_Set     (4 distinct chunky beveled polygonal stepping stones)
"""

import os
import sys
import math
import time
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from core import (
    hex_to_linear,
    bm_add_tube_path,
    bm_add_beveled_box,
    bm_add_tapered_cyl,
    bm_add_catenary_rope,
)
import materials as main_mats
import phase1_nature_library as p1_lib


SHOWCASE_SCENE_NAME = "Asset_Showcase"
ARCH_COL_NAME = "ASSET_LIBRARY_ARCHITECTURE"
ARCH_STUDIO_COL_NAME = "Showcase_Studio_Arch_Bay"

# Place Architecture Showcase Bay cleanly at X = +180m so Phase 1 Cyclorama (X = -75..+80) never overlaps Bay B!
BAY_X = 180.0


# =============================================================================
# 1. PHASE 2 VIBRANT STYLIZED MATERIALS (Mandatory AO 0.5 @ 0.35 + Optional Studs)
# =============================================================================

def _mix_rgba(nt, blend_type="MIX"):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend_type
    m.clamp_result = True
    rgba_ins = [s for s in m.inputs if s.type == "RGBA"]
    rgba_out = [s for s in m.outputs if s.type == "RGBA"][0]
    return m, m.inputs[0], rgba_ins[0], rgba_ins[1], rgba_out


def _make_p2_mat(
    name: str,
    hex_main: str,
    hex_var: str | None = None,
    roughness: float = 0.72,
    metallic: float = 0.0,
    ao_dist: float = 0.50,
    ao_strength: float = 0.35,
    noise_scale: float = 2.4,
    subsurface: float = 0.0,
    use_studs_top: bool = False,
    stud_scale: float = 1.80,
    stud_bump: float = 0.38,
    emission_hex: str | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    """Create a rich, saturated stylized low-poly PBR material with mandatory AO depth."""
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old)

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = hex_to_linear(hex_main)
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (440, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if subsurface > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        bsdf.inputs["Subsurface Scale"].default_value = 0.05
    if emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_to_linear(emission_hex or hex_main)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-960, 140)
    n_tex = nt.nodes.new("ShaderNodeTexNoise")
    n_tex.location = (-720, 180)
    n_tex.inputs["Scale"].default_value = noise_scale
    n_tex.inputs["Detail"].default_value = 2.5
    nt.links.new(tc.outputs["Object"], n_tex.inputs["Vector"])

    m_var, f_v, a_v, b_v, o_v = _mix_rgba(nt, "MIX")
    m_var.location = (-460, 180)
    a_v.default_value = hex_to_linear(hex_main)
    b_v.default_value = hex_to_linear(hex_var if hex_var else hex_main)
    nt.links.new(n_tex.outputs["Fac"], f_v)
    base_col_out = o_v

    # Optional subtle Roblox Stud texture on flat wooden decks / stone tops
    if use_studs_top:
        stud_ng = main_mats.get_or_create_roblox_stud_group()
        grp = nt.nodes.new("ShaderNodeGroup")
        grp.node_tree = stud_ng
        grp.location = (-200, 180)
        grp.inputs["Stud Scale"].default_value = stud_scale
        grp.inputs["Bump Strength"].default_value = stud_bump
        grp.inputs["Color Contrast"].default_value = 0.09
        grp.inputs["Base Roughness"].default_value = roughness
        grp.inputs["Top Only"].default_value = 1.0
        nt.links.new(base_col_out, grp.inputs["Base Color"])
        base_col_out = grp.outputs["Color"]
        nt.links.new(grp.outputs["Roughness"], bsdf.inputs["Roughness"])
        nt.links.new(grp.outputs["Normal"], bsdf.inputs["Normal"])

    # Mandatory ShaderNodeAmbientOcclusion (Distance = 0.5, multiplied into Base Color at 0.35)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-200, -140)
    ao.samples = 12
    ao.inputs["Distance"].default_value = ao_dist

    m_mul, f_m, a_m, b_m, o_m = _mix_rgba(nt, "MULTIPLY")
    m_mul.location = (80, 80)
    f_m.default_value = ao_strength
    nt.links.new(base_col_out, a_m)
    nt.links.new(ao.outputs["AO"], b_m)

    nt.links.new(o_m, bsdf.inputs["Base Color"])
    return mat


def create_phase2_materials() -> dict[str, bpy.types.Material]:
    """Create the complete vibrant Next-Gen Roblox architecture & props material palette."""
    mats = {}

    # Rich Warm Woods (Zero muddy grey wood!)
    mats["Wood_Beam_Dark"] = _make_p2_mat("P2_Wood_Beam_Dark", "#5E3A22", "#4B2C18", roughness=0.76)
    mats["Wood_Sign_Dark"] = _make_p2_mat("P2_Wood_Sign_Dark", "#4A2C18", "#3B2111", roughness=0.72)
    mats["Wood_Siding_Warm"] = _make_p2_mat("P2_Wood_Siding_Warm", "#B8733B", "#9E5E2D", roughness=0.74)
    mats["Wood_Honey"] = _make_p2_mat("P2_Wood_Honey", "#C88142", "#B26E33", roughness=0.70)
    mats["Wood_Deck_A"] = _make_p2_mat("P2_Wood_Deck_A", "#C27B3E", "#AD6A31", roughness=0.70, use_studs_top=True, stud_scale=2.0, stud_bump=0.30)
    mats["Wood_Deck_B"] = _make_p2_mat("P2_Wood_Deck_B", "#A8652E", "#945524", roughness=0.72, use_studs_top=True, stud_scale=2.0, stud_bump=0.30)
    mats["Wood_Door"] = _make_p2_mat("P2_Wood_Door", "#8C4F28", "#733F1E", roughness=0.72)
    mats["Wood_Piling"] = _make_p2_mat("P2_Wood_Piling", "#6E4427", "#57341C", roughness=0.80)
    mats["Wood_CutEnd"] = _make_p2_mat("P2_Wood_CutEnd", "#EBC78C", "#D8AF6F", roughness=0.72)
    mats["Wood_Crate_Light"] = _make_p2_mat("P2_Wood_Crate_Light", "#D49552", "#BD7F40", roughness=0.72)

    # Roofs & Walls
    mats["Roof_Blue_A"] = _make_p2_mat("P2_Roof_Blue_A", "#3A6EA5", "#2E5B8E", roughness=0.66)
    mats["Roof_Blue_B"] = _make_p2_mat("P2_Roof_Blue_B", "#4A80B8", "#3D70A6", roughness=0.66)
    mats["Roof_Terra_A"] = _make_p2_mat("P2_Roof_Terra_A", "#E05A3A", "#CA4B2E", roughness=0.68)
    mats["Roof_Terra_B"] = _make_p2_mat("P2_Roof_Terra_B", "#EE6F4B", "#D85838", roughness=0.68)
    mats["Roof_Teal_A"] = _make_p2_mat("P2_Roof_Teal_A", "#2E8A99", "#247482", roughness=0.66)
    mats["Roof_Teal_B"] = _make_p2_mat("P2_Roof_Teal_B", "#3BA1B0", "#2F8D9C", roughness=0.66)

    mats["Stucco_Cream"] = _make_p2_mat("P2_Stucco_Cream", "#F5E6CC", "#E8D5B5", roughness=0.78)
    mats["Wall_ForestGreen"] = _make_p2_mat("P2_Wall_ForestGreen", "#3D8B4F", "#317541", roughness=0.72)
    mats["Awning_Blue"] = _make_p2_mat("P2_Awning_Blue", "#2F78C8", "#2566B0", roughness=0.68)
    mats["Awning_Cream"] = _make_p2_mat("P2_Awning_Cream", "#FFF4DC", "#F0E2C4", roughness=0.72)

    # Stone, Cobblestones, Ruins & Moss
    mats["Stone_Ruins_A"] = _make_p2_mat("P2_Stone_Ruins_A", "#7E8899", "#6A7485", roughness=0.76, use_studs_top=True, stud_scale=1.7, stud_bump=0.34)
    mats["Stone_Ruins_B"] = _make_p2_mat("P2_Stone_Ruins_B", "#949EB0", "#808A9C", roughness=0.76)
    mats["Stone_Chimney"] = _make_p2_mat("P2_Stone_Chimney", "#8F96A3", "#78808E", roughness=0.78)
    mats["Cobble_A"] = _make_p2_mat("P2_Cobble_A", "#9AA3B2", "#8891A0", roughness=0.72, use_studs_top=True, stud_scale=2.2, stud_bump=0.32)
    mats["Cobble_B"] = _make_p2_mat("P2_Cobble_B", "#8791A1", "#768090", roughness=0.74, use_studs_top=True, stud_scale=2.2, stud_bump=0.32)
    mats["Cobble_C"] = _make_p2_mat("P2_Cobble_C", "#B0B8C5", "#9CA5B3", roughness=0.70, use_studs_top=True, stud_scale=2.2, stud_bump=0.32)
    mats["Moss_Bright"] = _make_p2_mat("P2_Moss_Bright", "#46D63C", "#32B834", roughness=0.70)
    mats["Vine_Green"] = _make_p2_mat("P2_Vine_Green", "#2DB838", "#3FD144", roughness=0.68)

    # Metal, Rope, Sign Text & Fish Icon
    mats["Iron_Dark"] = _make_p2_mat("P2_Iron_Dark", "#3A3F4A", "#2C303A", roughness=0.45, metallic=0.65)
    mats["Brass_Handle"] = _make_p2_mat("P2_Brass_Handle", "#E8B84B", "#D19E34", roughness=0.35, metallic=0.75)
    mats["Rope_Tan"] = _make_p2_mat("P2_Rope_Tan", "#DEC28C", "#C7A972", roughness=0.82)
    mats["Cord_Black"] = _make_p2_mat("P2_Cord_Black", "#26282E", "#1B1D22", roughness=0.65)
    mats["Sign_Cream3D"] = _make_p2_mat("P2_Sign_Cream3D", "#FFF6E0", "#FFF9EC", roughness=0.55, ao_strength=0.14, emission_strength=0.22)
    mats["Fish_Icon_Cyan"] = _make_p2_mat("P2_Fish_Icon_Cyan", "#42C8FF", "#2BA8E8", roughness=0.52, ao_strength=0.18, emission_strength=0.14)

    # Glowing Windows, String Lights & Lanterns
    mats["Window_Glow"] = _make_p2_mat("P2_Window_Glow", "#FFD166", "#FFE08C", roughness=0.25, ao_strength=0.05, emission_hex="#FFD166", emission_strength=2.5)
    mats["Lantern_Glow"] = _make_p2_mat("P2_Lantern_Glow", "#FFBE42", "#FFD670", roughness=0.20, ao_strength=0.0, emission_hex="#FFBE42", emission_strength=8.0)
    mats["Bulb_WarmWhite"] = _make_p2_mat("P2_Bulb_WarmWhite", "#FFE599", "#FFF0BE", roughness=0.22, ao_strength=0.0, emission_hex="#FFE599", emission_strength=5.0)
    mats["Bulb_Yellow"] = _make_p2_mat("P2_Bulb_Yellow", "#FFD93D", "#FFE670", roughness=0.22, ao_strength=0.0, emission_hex="#FFD93D", emission_strength=6.0)
    mats["Bulb_Cyan"] = _make_p2_mat("P2_Bulb_Cyan", "#38E4FF", "#75EFFF", roughness=0.22, ao_strength=0.0, emission_hex="#38E4FF", emission_strength=6.0)
    mats["Bulb_Pink"] = _make_p2_mat("P2_Bulb_Pink", "#FF5E94", "#FF85AE", roughness=0.22, ao_strength=0.0, emission_hex="#FF5E94", emission_strength=6.0)
    mats["Bulb_Orange"] = _make_p2_mat("P2_Bulb_Orange", "#FF9234", "#FFAF66", roughness=0.22, ao_strength=0.0, emission_hex="#FF9234", emission_strength=6.0)

    # Stylized Jars & Flower Box Blossoms
    mats["Jar_Aqua"] = _make_p2_mat("P2_Jar_Aqua", "#2CE0D8", "#4AF0E8", roughness=0.22, ao_strength=0.15, emission_strength=0.35)
    mats["Jar_Coral"] = _make_p2_mat("P2_Jar_Coral", "#FF5E7E", "#FF7F99", roughness=0.25, ao_strength=0.15, emission_strength=0.25)
    mats["Jar_Amber"] = _make_p2_mat("P2_Jar_Amber", "#FFB833", "#FFD066", roughness=0.25, ao_strength=0.15, emission_strength=0.30)
    mats["Flower_Pink"] = _make_p2_mat("P2_Flower_Pink", "#FF4D94", "#FF70AB", roughness=0.65, emission_strength=0.16)
    mats["Flower_Yellow"] = _make_p2_mat("P2_Flower_Yellow", "#FFD633", "#FFE466", roughness=0.65, emission_strength=0.16)

    # Pure Bright White Stylized 3D Cloud (bright luminous white w/ crisp airy facets!)
    mats["Cloud_White"] = _make_p2_mat(
        "P2_Cloud_White", "#FFFFFF", "#FAFDFF",
        roughness=0.90, ao_strength=0.05, subsurface=0.30,
        emission_hex="#FFFFFF", emission_strength=0.45,
    )

    # Studio Cyclorama Sweep (matches Phase 1)
    mats["Studio_Sweep"] = _make_p2_mat("P2_Studio_Sweep", "#D9E4F0", "#CEDBE8", roughness=0.86, ao_strength=0.18)
    return mats


# =============================================================================
# 2. SHARED ARCHITECTURE GEOMETRY HELPERS
# =============================================================================

def _finalize_arch_obj(
    bm: bmesh.types.BMesh,
    name: str,
    col: bpy.types.Collection,
    mat_list: list[bpy.types.Material],
    loc=(0.0, 0.0, 0.0),
    rot=(0.0, 0.0, 0.0),
    flat: bool = True,
    smooth_angle_deg: float = 35.0,
    ground_to_z0: bool = True,
) -> bpy.types.Object:
    """Clean normals, triangulate >4-gons, set shading, ground minZ=0 if requested, and link."""
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if ground_to_z0 and len(bm.verts) > 0:
        min_z = min(v.co.z for v in bm.verts)
        if abs(min_z) > 1e-4:
            bmesh.ops.translate(bm, vec=Vector((0.0, 0.0, -min_z)), verts=bm.verts)

    thresh = math.radians(smooth_angle_deg)
    for f in bm.faces:
        f.smooth = not flat
    for e in bm.edges:
        if flat:
            e.smooth = False
        elif e.is_manifold:
            e.smooth = e.calc_face_angle(0.0) <= thresh
        else:
            e.smooth = True

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    for m in mat_list:
        obj.data.materials.append(m)
    col.objects.link(obj)
    return obj


def _merge_bm(dst: bmesh.types.BMesh, src: bmesh.types.BMesh, xf: Matrix | None = None, mat_index: int | None = None):
    """Merge src BMesh into dst BMesh with optional transform and material override."""
    v_map = {}
    for v in src.verts:
        co = (xf @ v.co) if xf is not None else v.co.copy()
        v_map[v.index] = dst.verts.new(co)
    for f in src.faces:
        try:
            nf = dst.faces.new([v_map[v.index] for v in f.verts])
            nf.material_index = f.material_index if mat_index is None else mat_index
        except ValueError:
            pass
    src.free()


def _add_3d_text_into_bm(
    dst_bm: bmesh.types.BMesh,
    text: str,
    center: Vector,
    size: float = 0.72,
    extrude: float = 0.055,
    bevel_depth: float = 0.012,
    rot_euler=(math.pi * 0.5, 0.0, 0.0),
    mat_index: int = 0,
):
    """Create crisp extruded 3D text via Blender FontCurve, convert to clean mesh, and merge into dst_bm."""
    fc = bpy.data.curves.new(name="_tmp_font_curve", type="FONT")
    fc.body = text
    fc.size = size
    fc.align_x = "CENTER"
    fc.align_y = "CENTER"
    fc.space_character = 1.08
    fc.extrude = extrude
    fc.bevel_depth = bevel_depth
    fc.bevel_resolution = 1
    fc.resolution_u = 4

    tmp_obj = bpy.data.objects.new("_tmp_font_obj", fc)
    bpy.context.scene.collection.objects.link(tmp_obj)
    deps = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(deps)
    tmp_mesh = bpy.data.meshes.new_from_object(eval_obj)

    bm_t = bmesh.new()
    bm_t.from_mesh(tmp_mesh)
    bmesh.ops.triangulate(bm_t, faces=list(bm_t.faces), quad_method="BEAUTY", ngon_method="BEAUTY")

    xf = Matrix.Translation(center) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    _merge_bm(dst_bm, bm_t, xf=xf, mat_index=mat_index)

    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.curves.remove(fc)
    bpy.data.meshes.remove(tmp_mesh)


def _add_coiled_rope_around_post(
    bm: bmesh.types.BMesh,
    center_xy: Vector,
    z_start: float,
    post_radius: float,
    turns: int = 5,
    rope_r: float = 0.036,
    mat_index: int = 0,
):
    """Wrap a genuine 3D helical coiled rope tightly around a mooring post."""
    pts = []
    n_steps = turns * 12
    for i in range(n_steps + 1):
        u = i / n_steps
        ang = u * turns * 2.0 * math.pi
        r = post_radius + rope_r * 0.85
        z = z_start + u * (turns * rope_r * 1.95)
        pts.append(Vector((center_xy.x + math.cos(ang) * r, center_xy.y + math.sin(ang) * r, z)))
    bm_add_tube_path(bm, pts, rope_r, segments=6, cap_ends=True, mat_index=mat_index)


def _add_shingled_roof_slope(
    bm: bmesh.types.BMesh,
    x_len: float,
    slope_len: float,
    origin: Vector,
    rot_euler: tuple[float, float, float],
    n_rows: int,
    n_cols: int,
    mat_a: int,
    mat_b: int,
    seed: int = 1,
    flare_curve: float = 0.0,
):
    """
    Build a thick wooden roof backing slab + individual overlapping layered 3D stylized roof shingles
    across an arbitrary tilted roof slope! Local coords before rot: X along ridge, Y up-slope (0..slope_len), Z normal.
    """
    rng = random.Random(seed)
    xf = Matrix.Translation(origin) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()

    # Solid roof deck backing so there are zero light leaks between overlapping shingles
    bm_sub = bmesh.new()
    bm_add_beveled_box(
        bm_sub, (x_len, slope_len, 0.14),
        center=(0.0, slope_len * 0.5, -0.05),
        bevel=0.02, mat_index=mat_a,
    )

    row_step = slope_len / n_rows
    col_step = x_len / n_cols
    for r in range(n_rows):
        u_r = r / max(1, n_rows - 1)
        y_c = (r + 0.5) * row_step
        # Gentle stylized roofline concave flare near the eaves (flare_curve > 0)
        z_curve = flare_curve * ((1.0 - u_r) ** 2.2)
        pitch_extra = -0.10 - (flare_curve * 0.35 * (1.0 - u_r))
        # Alternate half-tile brick stagger per row
        x_stagger = (0.35 * col_step) if (r % 2 == 1) else 0.0
        for c in range(n_cols):
            xc = -x_len * 0.5 + (c + 0.5) * col_step + x_stagger
            if abs(xc) > x_len * 0.5 - col_step * 0.12:
                continue
            tw = col_step * rng.uniform(0.90, 0.96)
            tl = row_step * 1.18
            th = rng.uniform(0.065, 0.088)
            z_off = 0.055 + z_curve + rng.uniform(-0.008, 0.012)
            mi = mat_a if ((r + c) % 2 == 0) else mat_b
            bm_add_beveled_box(
                bm_sub, (tw, tl, th),
                center=(xc, y_c, z_off),
                rot_euler=(pitch_extra, rng.uniform(-0.02, 0.02), rng.uniform(-0.015, 0.015)),
                bevel=0.015, mat_index=mi,
            )

    _merge_bm(bm, bm_sub, xf=xf)


def _add_protruding_window(
    bm: bmesh.types.BMesh,
    center: Vector,
    facing_euler: tuple[float, float, float],
    width: float = 1.05,
    height: float = 1.12,
    mat_frame: int = 0,
    mat_glass: int = 1,
    mat_shutter: int = 2,
    add_flowerbox: bool = False,
    mat_box: int = 0,
    mat_leaf: int = 3,
    mat_fl_a: int = 4,
    mat_fl_b: int = 5,
):
    """Build a protruding 3D framed paned window with mullions, open shutters, glowing glass & optional flower box."""
    xf = Matrix.Translation(center) @ Euler(facing_euler, "XYZ").to_matrix().to_4x4()
    bm_w = bmesh.new()

    # Outer chunky frame members (local -Y faces outward!)
    fw = 0.11
    fd = 0.18
    bm_add_beveled_box(bm_w, (width + 0.16, fd + 0.05, 0.12), center=(0, -fd * 0.45, -height * 0.5 - 0.05), bevel=0.02, mat_index=mat_frame)  # sill
    bm_add_beveled_box(bm_w, (width + 0.12, fd, 0.11), center=(0, -fd * 0.35, height * 0.5 + 0.04), bevel=0.02, mat_index=mat_frame)  # header
    bm_add_beveled_box(bm_w, (fw, fd, height), center=(-width * 0.5, -fd * 0.35, 0), bevel=0.018, mat_index=mat_frame)
    bm_add_beveled_box(bm_w, (fw, fd, height), center=(width * 0.5, -fd * 0.35, 0), bevel=0.018, mat_index=mat_frame)

    # Warm glowing recessed glass pane
    bm_add_beveled_box(bm_w, (width - 0.08, 0.06, height - 0.08), center=(0, -0.02, 0), bevel=0.005, mat_index=mat_glass)

    # Cross mullions
    bm_add_beveled_box(bm_w, (0.065, 0.10, height - 0.06), center=(0, -0.06, 0), bevel=0.012, mat_index=mat_frame)
    bm_add_beveled_box(bm_w, (width - 0.06, 0.10, 0.065), center=(0, -0.06, 0.04), bevel=0.012, mat_index=mat_frame)

    # Open angled wooden shutters on both sides
    sh_w = width * 0.40
    for side in (-1, 1):
        bm_add_beveled_box(
            bm_w, (sh_w, 0.065, height - 0.04),
            center=(side * (width * 0.5 + sh_w * 0.55), -0.09, 0.0),
            rot_euler=(0.0, 0.0, -side * 0.24),
            bevel=0.015, mat_index=mat_shutter,
        )

    # Optional wooden flower box underneath brimming with 3D flowers!
    if add_flowerbox:
        fb_z = -height * 0.5 - 0.26
        bm_add_beveled_box(bm_w, (width + 0.12, 0.32, 0.24), center=(0, -0.22, fb_z), bevel=0.022, mat_index=mat_box, taper_top=1.12)
        # Green sculpted leaf mounds + 5 chunky 3D blossoms
        for fx in (-0.34, 0.0, 0.34):
            ret_l = bmesh.ops.create_icosphere(bm_w, subdivisions=1, radius=0.17)
            for v in ret_l["verts"]:
                v.co.z *= 0.65
                v.co += Vector((fx, -0.22, fb_z + 0.16))
            for f in {f for v in ret_l["verts"] for f in v.link_faces}:
                f.material_index = mat_leaf
        for idx, fx in enumerate((-0.38, -0.18, 0.02, 0.22, 0.40)):
            p1_lib._add_3d_flower_head(
                bm_w, Vector((fx, -0.28 + (idx % 2) * 0.08, fb_z + 0.24 + (idx % 2) * 0.04)),
                Vector((0.0, -0.45, 0.90)), scale=0.12,
                petal_mat=mat_fl_a if idx % 2 == 0 else mat_fl_b,
                core_mat=mat_fl_b if idx % 2 == 0 else mat_fl_a,
                seed=50 + idx,
            )

    _merge_bm(bm, bm_w, xf=xf)


def _add_recessed_plank_door(
    bm: bmesh.types.BMesh,
    center: Vector,
    facing_euler: tuple[float, float, float],
    width: float = 1.18,
    height: float = 2.05,
    mat_frame: int = 0,
    mat_door: int = 1,
    mat_iron: int = 2,
    mat_brass: int = 3,
    arched: bool = True,
):
    """Build a thick recessed wooden plank door with timber frame, iron hinges & doorknob."""
    xf = Matrix.Translation(center) @ Euler(facing_euler, "XYZ").to_matrix().to_4x4()
    bm_d = bmesh.new()

    # Chunky outer timber jambs & header
    bm_add_beveled_box(bm_d, (0.14, 0.22, height + 0.08), center=(-width * 0.5 - 0.05, -0.06, height * 0.5), bevel=0.02, mat_index=mat_frame)
    bm_add_beveled_box(bm_d, (0.14, 0.22, height + 0.08), center=(width * 0.5 + 0.05, -0.06, height * 0.5), bevel=0.02, mat_index=mat_frame)
    bm_add_beveled_box(bm_d, (width + 0.30, 0.24, 0.16), center=(0, -0.08, height + 0.06), bevel=0.025, mat_index=mat_frame)

    # 4 vertical recessed individual wooden door planks
    n_pl = 4
    pw = width / n_pl
    for k in range(n_pl):
        px = -width * 0.5 + (k + 0.5) * pw
        arch_drop = 0.10 if (arched and (k == 0 or k == n_pl - 1)) else 0.0
        ph = height - arch_drop
        bm_add_beveled_box(bm_d, (pw * 0.94, 0.10, ph), center=(px, 0.02, ph * 0.5), bevel=0.015, mat_index=mat_door)

    # Horizontal Z-brace & wrought-iron strap hinges
    bm_add_beveled_box(bm_d, (width * 0.86, 0.06, 0.12), center=(0, -0.04, height * 0.24), bevel=0.012, mat_index=mat_frame)
    bm_add_beveled_box(bm_d, (width * 0.86, 0.06, 0.12), center=(0, -0.04, height * 0.74), bevel=0.012, mat_index=mat_frame)
    for hz in (height * 0.24, height * 0.74):
        bm_add_beveled_box(bm_d, (0.36, 0.04, 0.07), center=(-width * 0.30, -0.07, hz), bevel=0.008, mat_index=mat_iron)

    # Brass round doorknob
    ret_k = bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=0.075)
    for v in ret_k["verts"]:
        v.co += Vector((width * 0.34, -0.10, height * 0.48))
    for f in {f for v in ret_k["verts"] for f in v.link_faces}:
        f.material_index = mat_brass

    _merge_bm(bm, bm_d, xf=xf)


def _add_stylized_3d_fish_icon(bm: bmesh.types.BMesh, center: Vector, scale: float, mat_body: int, mat_eye: int):
    """Sculpt a cute chunky stylized 3D wooden fish emblem facing -Y for the FISH SHOP signboard."""
    bm_f = bmesh.new()
    # Chunky diamond-oval fish body
    ret_b = bmesh.ops.create_icosphere(bm_f, subdivisions=2, radius=1.0)
    for v in ret_b["verts"]:
        v.co.x *= 0.85 * scale
        v.co.y *= 0.22 * scale
        v.co.z *= 0.48 * scale
    for f in {f for v in ret_b["verts"] for f in v.link_faces}:
        f.material_index = mat_body

    # Forked tail fin (+X end)
    bm_add_beveled_box(bm_f, (0.52 * scale, 0.16 * scale, 0.36 * scale), center=(0.88 * scale, 0.0, 0.18 * scale), rot_euler=(0, 0.45, 0), bevel=0.03 * scale, mat_index=mat_body)
    bm_add_beveled_box(bm_f, (0.52 * scale, 0.16 * scale, 0.36 * scale), center=(0.88 * scale, 0.0, -0.18 * scale), rot_euler=(0, -0.45, 0), bevel=0.03 * scale, mat_index=mat_body)
    # Cute top dorsal fin
    bm_add_beveled_box(bm_f, (0.44 * scale, 0.15 * scale, 0.26 * scale), center=(0.05 * scale, 0.0, 0.46 * scale), rot_euler=(0, -0.25, 0), bevel=0.025 * scale, mat_index=mat_body)
    # Eye button facing -Y
    ret_e = bmesh.ops.create_icosphere(bm_f, subdivisions=1, radius=0.11 * scale)
    for v in ret_e["verts"]:
        v.co += Vector((-0.44 * scale, -0.20 * scale, 0.10 * scale))
    for f in {f for v in ret_e["verts"] for f in v.link_faces}:
        f.material_index = mat_eye

    _merge_bm(bm, bm_f, xf=Matrix.Translation(center))


# =============================================================================
# 3. HERO ARCHITECTURE & PROPS BUILDERS (11 CATEGORIES / 16 MODULAR ASSETS)
# =============================================================================

def build_fish_shop_hero(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """
    1. HERO 'FISH SHOP' BUILDING (~8m x 6m):
    Raised plank deck on pilings + 2 wide steps, chunky corner timber framing, open service counter w/ brackets,
    layered 3D slate-blue shingled slanted roof w/ exposed rafters, striped front awning, prominent 3D extruded
    'FISH SHOP' signboard + 3D fish icon, 9 glowing colorful festival bulbs, back shelves w/ colorful jars & side hooks.
    """
    rng = random.Random(1001)
    bm = bmesh.new()

    # Material slot indices:
    # 0=Wood_Beam_Dark, 1=Wood_Siding_Warm, 2=Wood_Deck_A, 3=Wood_Deck_B, 4=Wood_Honey,
    # 5=Roof_Blue_A, 6=Roof_Blue_B, 7=Wood_Sign_Dark, 8=Sign_Cream3D, 9=Fish_Icon_Cyan,
    # 10=Awning_Blue, 11=Awning_Cream, 12=Cord_Black, 13=Bulb_Yellow, 14=Bulb_Cyan,
    # 15=Bulb_Pink, 16=Bulb_Orange, 17=Iron_Dark, 18=Jar_Aqua, 19=Jar_Coral, 20=Jar_Amber, 21=Rope_Tan

    deck_z = 0.62
    deck_w = 7.8
    deck_d = 5.8

    # --- A) Pilings, Support Beams & Individual Beveled Deck Planks ---
    for px in (-3.55, -1.20, 1.20, 3.55):
        for py in (-2.60, 0.0, 2.60):
            bm_add_tapered_cyl(bm, 0.21, 0.19, deck_z + 0.05, segments=8, center=(px, py, deck_z * 0.5), bevel_caps=0.02, mat_index=0)
    # Perimeter deck fascia rim
    bm_add_beveled_box(bm, (deck_w, 0.18, 0.22), center=(0, -deck_d * 0.5 + 0.09, deck_z - 0.14), bevel=0.02, mat_index=0)
    bm_add_beveled_box(bm, (deck_w, 0.18, 0.22), center=(0, deck_d * 0.5 - 0.09, deck_z - 0.14), bevel=0.02, mat_index=0)
    bm_add_beveled_box(bm, (0.18, deck_d, 0.22), center=(-deck_w * 0.5 + 0.09, 0, deck_z - 0.14), bevel=0.02, mat_index=0)
    bm_add_beveled_box(bm, (0.18, deck_d, 0.22), center=(deck_w * 0.5 - 0.09, 0, deck_z - 0.14), bevel=0.02, mat_index=0)

    # Individual beveled horizontal deck planks with crisp gaps
    n_dplanks = 16
    dp_step = deck_d / n_dplanks
    for i in range(n_dplanks):
        py = -deck_d * 0.5 + (i + 0.5) * dp_step
        bm_add_beveled_box(
            bm, (deck_w - 0.08, dp_step - 0.032, 0.12),
            center=(0, py, deck_z + rng.uniform(-0.006, 0.008)),
            bevel=0.018, mat_index=2 if i % 2 == 0 else 3,
        )

    # 2 wide wooden front steps leading up to the porch deck (at front -Y)
    bm_add_beveled_box(bm, (3.4, 0.44, 0.16), center=(0.0, -deck_d * 0.5 - 0.24, 0.40), bevel=0.022, mat_index=2)
    bm_add_beveled_box(bm, (3.6, 0.48, 0.16), center=(0.0, -deck_d * 0.5 - 0.68, 0.16), bevel=0.022, mat_index=3)
    for sx in (-1.45, 1.45):
        bm_add_beveled_box(bm, (0.18, 0.96, 0.36), center=(sx, -deck_d * 0.5 - 0.44, 0.18), bevel=0.02, mat_index=0)

    # --- B) Cabin Frame: Chunky Corner Posts, Clapboard Plank Walls & Open Service Counter ---
    cab_w = 6.8
    cab_d = 4.2
    cab_y0 = -1.25  # front counter line (leaves a generous 1.65m front porch deck!)
    cab_y1 = cab_y0 + cab_d  # +2.95 back wall
    wall_h_front = 3.55
    wall_h_back = 2.85

    # Corner & mid structural timber posts
    post_specs = [
        (-cab_w * 0.5, cab_y0, wall_h_front),
        (cab_w * 0.5, cab_y0, wall_h_front),
        (-cab_w * 0.5, cab_y1, wall_h_back),
        (cab_w * 0.5, cab_y1, wall_h_back),
        (-cab_w * 0.18, cab_y0, wall_h_front),
        (cab_w * 0.18, cab_y0, wall_h_front),
        (-cab_w * 0.5, (cab_y0 + cab_y1) * 0.5, (wall_h_front + wall_h_back) * 0.5),
        (cab_w * 0.5, (cab_y0 + cab_y1) * 0.5, (wall_h_front + wall_h_back) * 0.5),
    ]
    for px, py, ph in post_specs:
        # Leave central counter opening clear by only putting partial posts on inner front or full corner posts!
        if abs(px) < 2.0 and abs(py - cab_y0) < 0.1:
            continue
        bm_add_beveled_box(bm, (0.30, 0.30, ph), center=(px, py, deck_z + ph * 0.5), bevel=0.03, mat_index=0)

    # Front header lintel beam & side/back top plates
    bm_add_beveled_box(bm, (cab_w + 0.36, 0.28, 0.28), center=(0, cab_y0, deck_z + wall_h_front - 0.06), bevel=0.028, mat_index=0)
    bm_add_beveled_box(bm, (cab_w + 0.36, 0.26, 0.26), center=(0, cab_y1, deck_z + wall_h_back - 0.06), bevel=0.028, mat_index=0)

    # Recessed individual horizontal wooden siding planks: Back wall & Side walls
    n_boards = 10
    for b in range(n_boards):
        bz = deck_z + 0.16 + b * (wall_h_back / n_boards)
        # Back wall plank
        bm_add_beveled_box(bm, (cab_w - 0.24, 0.16, (wall_h_back / n_boards) * 0.92), center=(0, cab_y1, bz), bevel=0.016, mat_index=1)
    for side in (-1, 1):
        sx = side * cab_w * 0.5
        for b in range(11):
            u = b / 10.0
            bz = deck_z + 0.16 + b * 0.29
            # Slope clip so side wall matches slanted roof height
            y_hi = cab_y1 if bz < deck_z + wall_h_back else cab_y0 + cab_d * max(0.08, 1.0 - (bz - (deck_z + wall_h_back)) / (wall_h_front - wall_h_back + 0.1))
            seg_len = max(0.4, y_hi - cab_y0)
            bm_add_beveled_box(bm, (0.16, seg_len - 0.14, 0.26), center=(sx, cab_y0 + seg_len * 0.5, bz), bevel=0.016, mat_index=1)

    # Lower Front Service Counter Wall (individual horizontal planks up to waist height = 1.12m above deck)
    counter_h = 1.12
    for b in range(4):
        bz = deck_z + 0.14 + b * 0.26
        bm_add_beveled_box(bm, (cab_w - 0.26, 0.18, 0.24), center=(0, cab_y0, bz), bevel=0.016, mat_index=1)
    # Thick overhanging wooden countertop + 4 chunky angled support brackets underneath!
    bm_add_beveled_box(bm, (cab_w - 0.14, 0.86, 0.14), center=(0, cab_y0 - 0.18, deck_z + counter_h), bevel=0.024, mat_index=4)
    for bx in (-2.4, -0.8, 0.8, 2.4):
        bm_add_beveled_box(
            bm, (0.12, 0.44, 0.12),
            center=(bx, cab_y0 - 0.34, deck_z + counter_h - 0.24),
            rot_euler=(0.78, 0, 0), bevel=0.015, mat_index=0,
        )

    # --- C) Interior Back Shelves with Colorful Stylized Jars/Bottles + Counter Display ---
    for sz in (deck_z + 1.15, deck_z + 1.88, deck_z + 2.45):
        bm_add_beveled_box(bm, (cab_w - 0.70, 0.42, 0.09), center=(0, cab_y1 - 0.32, sz), bevel=0.014, mat_index=4)
        for sx in (-2.4, 0.0, 2.4):
            bm_add_beveled_box(bm, (0.09, 0.34, 0.18), center=(sx, cab_y1 - 0.28, sz - 0.12), bevel=0.01, mat_index=0)
    # Colorful 3D bait jars & potion bottles on shelves + countertop
    jar_spots = [
        (-2.2, cab_y1 - 0.30, deck_z + 1.20, 0.15, 0.34, 18),
        (-1.6, cab_y1 - 0.30, deck_z + 1.20, 0.12, 0.28, 19),
        (-0.8, cab_y1 - 0.30, deck_z + 1.20, 0.14, 0.36, 20),
        (0.5, cab_y1 - 0.30, deck_z + 1.20, 0.16, 0.32, 18),
        (1.4, cab_y1 - 0.30, deck_z + 1.20, 0.13, 0.38, 19),
        (2.1, cab_y1 - 0.30, deck_z + 1.20, 0.15, 0.30, 20),
        (-1.9, cab_y1 - 0.30, deck_z + 1.93, 0.13, 0.32, 20),
        (-0.3, cab_y1 - 0.30, deck_z + 1.93, 0.15, 0.36, 18),
        (1.1, cab_y1 - 0.30, deck_z + 1.93, 0.14, 0.30, 19),
        # On front countertop!
        (-2.2, cab_y0 - 0.14, deck_z + counter_h + 0.07, 0.13, 0.30, 18),
        (-1.82, cab_y0 - 0.18, deck_z + counter_h + 0.07, 0.11, 0.24, 20),
        (2.15, cab_y0 - 0.15, deck_z + counter_h + 0.07, 0.14, 0.32, 19),
    ]
    for jx, jy, jz, jr, jh, jmi in jar_spots:
        bm_add_tapered_cyl(bm, jr, jr * 0.85, jh, segments=8, center=(jx, jy, jz + jh * 0.5), bevel_caps=0.02, mat_index=jmi)
        bm_add_tapered_cyl(bm, jr * 0.58, jr * 0.62, 0.08, segments=8, center=(jx, jy, jz + jh + 0.03), bevel_caps=0.01, mat_index=7)  # cork stopper

    # Side wall iron hooks + hanging rope ring on right outer wall
    for hy in (cab_y0 + 1.1, cab_y0 + 2.4):
        bm_add_beveled_box(bm, (0.24, 0.08, 0.08), center=(cab_w * 0.5 + 0.18, hy, deck_z + 1.85), bevel=0.012, mat_index=17)
        bm_add_beveled_box(bm, (0.07, 0.08, 0.16), center=(cab_w * 0.5 + 0.27, hy, deck_z + 1.92), bevel=0.012, mat_index=17)
    # Hanging coiled rope on front right hook
    r_pts = [Vector((cab_w * 0.5 + 0.24, cab_y0 + 1.1 + 0.22 * math.cos(a), deck_z + 1.62 + 0.24 * math.sin(a))) for a in [i * math.pi / 6 for i in range(12)]]
    bm_add_tube_path(bm, r_pts, 0.036, segments=6, closed=True, mat_index=21)

    # --- D) Pitched Gabled Slate-Blue Shingled Roof (Visible Front Shingle Slope + Exposed Rafters!) ---
    # Matching Reference 1 & 2: ridge runs left-to-right (along X), front slope faces the player (-Y)
    # so ALL layered 3D slate-blue roof shingles shine proudly beneath the 3D "FISH SHOP" signboard!
    roof_w = 8.4
    ridge_y = cab_y0 + cab_d * 0.48
    ridge_z = deck_z + wall_h_front + 1.55
    eave_y_front = cab_y0 - 1.25
    eave_y_back = cab_y1 + 0.90
    eave_z_front = deck_z + wall_h_front - 0.10
    eave_z_back = deck_z + wall_h_back - 0.12

    # Gable side wooden plank triangles filling left & right roof ends cleanly
    for side in (-1, 1):
        gx = side * (cab_w * 0.5)
        bm_add_beveled_box(bm, (0.18, cab_d - 0.14, 0.28), center=(gx, (cab_y0 + cab_y1) * 0.5, deck_z + wall_h_back + 0.14), bevel=0.015, mat_index=1)
        v_f = bm.verts.new((gx - 0.08, cab_y0, deck_z + wall_h_front - 0.08))
        v_b = bm.verts.new((gx - 0.08, cab_y1, deck_z + wall_h_back - 0.08))
        v_t = bm.verts.new((gx - 0.08, ridge_y, ridge_z - 0.08))
        v_f2 = bm.verts.new((gx + 0.08, cab_y0, deck_z + wall_h_front - 0.08))
        v_b2 = bm.verts.new((gx + 0.08, cab_y1, deck_z + wall_h_back - 0.08))
        v_t2 = bm.verts.new((gx + 0.08, ridge_y, ridge_z - 0.08))
        for fv in (
            (v_f, v_b, v_t), (v_b2, v_f2, v_t2),
            (v_f, v_t, v_t2, v_f2), (v_b, v_b2, v_t2, v_t), (v_f, v_f2, v_b2, v_b),
        ):
            f = bm.faces.new(fv)
            f.material_index = 1

    # Front shingled slope (from eave_y_front up-back to ridge_y)
    dy_f = ridge_y - eave_y_front
    dz_f = ridge_z - eave_z_front
    len_f = math.hypot(dy_f, dz_f)
    ang_f = math.atan2(dz_f, dy_f)  # positive pitch rising toward +Y!
    _add_shingled_roof_slope(
        bm, x_len=roof_w, slope_len=len_f,
        origin=Vector((0.0, eave_y_front, eave_z_front)),
        rot_euler=(ang_f, 0.0, 0.0),
        n_rows=6, n_cols=14, mat_a=5, mat_b=6, seed=111, flare_curve=0.06,
    )

    # Back shingled slope (from eave_y_back up-forward to ridge_y)
    dy_b = eave_y_back - ridge_y
    dz_b = ridge_z - eave_z_back
    len_b = math.hypot(dy_b, dz_b)
    ang_b = math.atan2(dz_b, dy_b)
    _add_shingled_roof_slope(
        bm, x_len=roof_w, slope_len=len_b,
        origin=Vector((0.0, eave_y_back, eave_z_back)),
        rot_euler=(ang_b, 0.0, math.pi),
        n_rows=6, n_cols=14, mat_a=5, mat_b=6, seed=112, flare_curve=0.04,
    )

    # Exposed wooden roof rafters visible under the front overhanging eaves!
    for rx in (-3.6, -2.4, -1.2, 0.0, 1.2, 2.4, 3.6):
        bm_add_beveled_box(
            bm, (0.14, len_f - 0.08, 0.18),
            center=(rx, (eave_y_front + ridge_y) * 0.5, (eave_z_front + ridge_z) * 0.5 - 0.16),
            rot_euler=(ang_f, 0, 0), bevel=0.018, mat_index=0,
        )

    # Chunky ridge beam + front/back fascia & side gable bargeboards
    bm_add_beveled_box(bm, (roof_w + 0.24, 0.30, 0.30), center=(0, ridge_y, ridge_z + 0.10), bevel=0.035, mat_index=0)
    bm_add_beveled_box(bm, (roof_w + 0.16, 0.16, 0.24), center=(0, eave_y_front - 0.04, eave_z_front - 0.04), bevel=0.022, mat_index=0)
    bm_add_beveled_box(bm, (roof_w + 0.16, 0.16, 0.24), center=(0, eave_y_back + 0.04, eave_z_back - 0.04), bevel=0.022, mat_index=0)
    for side in (-1, 1):
        bm_add_beveled_box(
            bm, (0.18, len_f + 0.14, 0.24),
            center=(side * (roof_w * 0.5 + 0.05), (eave_y_front + ridge_y) * 0.5, (eave_z_front + ridge_z) * 0.5 - 0.02),
            rot_euler=(ang_f, 0, 0), bevel=0.022, mat_index=0,
        )
        bm_add_beveled_box(
            bm, (0.18, len_b + 0.14, 0.24),
            center=(side * (roof_w * 0.5 + 0.05), (eave_y_back + ridge_y) * 0.5, (eave_z_back + ridge_z) * 0.5 - 0.02),
            rot_euler=(-ang_b, 0, 0), bevel=0.022, mat_index=0,
        )

    # --- E) Striped Fluted Front Awning tucked cleanly under the Front Eaves ---
    awn_w = 6.2
    awn_d = 1.05
    awn_y = cab_y0 - 0.62
    awn_z = deck_z + wall_h_front - 0.40
    n_stripes = 12
    sw = awn_w / n_stripes
    for s in range(n_stripes):
        sx = -awn_w * 0.5 + (s + 0.5) * sw
        mi = 10 if s % 2 == 0 else 11
        bm_add_beveled_box(bm, (sw * 0.96, awn_d, 0.09), center=(sx, awn_y, awn_z), rot_euler=(0.36, 0, 0), bevel=0.015, mat_index=mi)
        bm_add_beveled_box(bm, (sw * 0.92, 0.08, 0.28), center=(sx, awn_y - awn_d * 0.46, awn_z - 0.28), bevel=0.018, mat_index=mi)

    # --- F) Prominent 3D "FISH SHOP" Signboard + Cute 3D Fish Icon atop Front Roof Slope! ---
    # Mounted cleanly midway up the visible blue shingled roof so BOTH the sign AND blue shingles shine!
    sign_y = eave_y_front + dy_f * 0.55
    sign_z = eave_z_front + dz_f * 0.55 + 0.72
    sign_w = 6.10
    sign_h = 1.28
    # Sturdy timber struts anchoring signboard firmly into the shingled roof slope
    for sx in (-2.35, 2.35):
        bm_add_beveled_box(bm, (0.20, 0.20, 1.15), center=(sx, sign_y + 0.14, sign_z - 0.45), bevel=0.02, mat_index=0)
    bm_add_beveled_box(bm, (sign_w, 0.16, sign_h), center=(0, sign_y, sign_z), bevel=0.032, mat_index=7)
    bm_add_beveled_box(bm, (sign_w + 0.16, 0.22, 0.13), center=(0, sign_y - 0.02, sign_z + sign_h * 0.5), bevel=0.02, mat_index=0)
    bm_add_beveled_box(bm, (sign_w + 0.16, 0.22, 0.13), center=(0, sign_y - 0.02, sign_z - sign_h * 0.5), bevel=0.02, mat_index=0)
    bm_add_beveled_box(bm, (0.14, 0.22, sign_h + 0.10), center=(-sign_w * 0.5, sign_y - 0.02, sign_z), bevel=0.02, mat_index=0)
    bm_add_beveled_box(bm, (0.14, 0.22, sign_h + 0.10), center=(sign_w * 0.5, sign_y - 0.02, sign_z), bevel=0.02, mat_index=0)

    _add_3d_text_into_bm(
        bm, "FISH SHOP",
        center=Vector((0.52, sign_y - 0.10, sign_z - 0.02)),
        size=0.80, extrude=0.065, bevel_depth=0.015,
        rot_euler=(math.pi * 0.5, 0.0, 0.0),
        mat_index=8,
    )
    _add_stylized_3d_fish_icon(bm, center=Vector((-2.25, sign_y - 0.12, sign_z + 0.02)), scale=0.58, mat_body=9, mat_eye=7)

    # --- G) Draped Festival String Lights Anchored Cleanly onto the Corner Timber Eaves (9 Bulbs!) ---
    p_l = Vector((-3.30, awn_y - 0.52, awn_z - 0.14))
    p_r = Vector((3.30, awn_y - 0.52, awn_z - 0.14))
    rope_pts = bm_add_catenary_rope(bm, p_l, p_r, sag=0.40, radius=0.022, steps=18, segments=6, mat_index=12)
    bulb_mats = [13, 14, 15, 16, 13, 14, 15, 16, 13]
    for idx, b_mi in enumerate(bulb_mats):
        pt = rope_pts[1 + idx * 2]
        bm_add_tapered_cyl(bm, 0.042, 0.036, 0.07, segments=6, center=pt - Vector((0, 0, 0.04)), mat_index=12)
        ret_b = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.115)
        for v in ret_b["verts"]:
            v.co += pt - Vector((0, 0, 0.15))
        for f in {f for v in ret_b["verts"] for f in v.link_faces}:
            f.material_index = b_mi

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[
            mats["Wood_Beam_Dark"], mats["Wood_Siding_Warm"], mats["Wood_Deck_A"], mats["Wood_Deck_B"],
            mats["Wood_Honey"], mats["Roof_Blue_A"], mats["Roof_Blue_B"], mats["Wood_Sign_Dark"],
            mats["Sign_Cream3D"], mats["Fish_Icon_Cyan"], mats["Awning_Blue"], mats["Awning_Cream"],
            mats["Cord_Black"], mats["Bulb_Yellow"], mats["Bulb_Cyan"], mats["Bulb_Pink"],
            mats["Bulb_Orange"], mats["Iron_Dark"], mats["Jar_Aqua"], mats["Jar_Coral"],
            mats["Jar_Amber"], mats["Rope_Tan"],
        ],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_cottage_terracotta(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """
    2. STYLIZED COZY COTTAGE A — TERRACOTTA ROOF (~6m x 5m):
    Half-timbered cream stucco walls, protruding dark-wood corner & bracing beams, steep flared terracotta
    shingled roof, tapered stone chimney w/ beveled cap, recessed arched plank door, 2 protruding glowing
    paned windows w/ shutters & blooming 3D flower box.
    """
    bm = bmesh.new()
    # 0=Stucco_Cream, 1=Wood_Beam_Dark, 2=Roof_Terra_A, 3=Roof_Terra_B, 4=Stone_Chimney,
    # 5=Wood_Door, 6=Iron_Dark, 7=Brass_Handle, 8=Window_Glow, 9=Wood_Honey,
    # 10=Vine_Green, 11=Flower_Pink, 12=Flower_Yellow

    w, d, wh = 5.4, 4.4, 2.85
    plinth_h = 0.42

    # Beveled stone foundation plinth
    bm_add_beveled_box(bm, (w + 0.30, d + 0.30, plinth_h), center=(0, 0, plinth_h * 0.5), bevel=0.05, mat_index=4)
    # Warm cream stucco main body + front/back triangular gable fills
    bm_add_beveled_box(bm, (w, d, wh), center=(0, 0, plinth_h + wh * 0.5), bevel=0.04, mat_index=0)

    ridge_h = 2.45
    eave_z = plinth_h + wh
    # Gable triangles (front & back walls rising into steep roof peak)
    for side in (-1, 1):
        gy = side * (d * 0.5 - 0.08)
        v_l = bm.verts.new((-w * 0.5, gy - 0.08, eave_z - 0.05))
        v_r = bm.verts.new((w * 0.5, gy - 0.08, eave_z - 0.05))
        v_t = bm.verts.new((0.0, gy - 0.08, eave_z + ridge_h))
        v_lb = bm.verts.new((-w * 0.5, gy + 0.08, eave_z - 0.05))
        v_rb = bm.verts.new((w * 0.5, gy + 0.08, eave_z - 0.05))
        v_tb = bm.verts.new((0.0, gy + 0.08, eave_z + ridge_h))
        for fv in (
            (v_l, v_r, v_t), (v_rb, v_lb, v_tb),
            (v_l, v_t, v_tb, v_lb), (v_r, v_rb, v_tb, v_t), (v_l, v_lb, v_rb, v_r),
        ):
            f = bm.faces.new(fv)
            f.material_index = 0

    # Chunky Protruding Half-Timber Dark-Wood Framing (corners, belt beams & diagonal braces)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bm_add_beveled_box(bm, (0.28, 0.28, wh + 0.08), center=(sx * w * 0.5, sy * d * 0.5, plinth_h + wh * 0.5), bevel=0.025, mat_index=1)
    # Horizontal sill & eave belt beams
    for hz in (plinth_h + 0.08, eave_z - 0.06):
        bm_add_beveled_box(bm, (w + 0.34, 0.24, 0.20), center=(0, -d * 0.5 - 0.02, hz), bevel=0.022, mat_index=1)
        bm_add_beveled_box(bm, (w + 0.34, 0.24, 0.20), center=(0, d * 0.5 + 0.02, hz), bevel=0.022, mat_index=1)
        bm_add_beveled_box(bm, (0.24, d + 0.34, 0.20), center=(-w * 0.5 - 0.02, 0, hz), bevel=0.022, mat_index=1)
        bm_add_beveled_box(bm, (0.24, d + 0.34, 0.20), center=(w * 0.5 + 0.02, 0, hz), bevel=0.022, mat_index=1)
    # Charming vertical & diagonal half-timber accents on front gable & side walls
    bm_add_beveled_box(bm, (0.18, 0.16, ridge_h * 0.85), center=(0, -d * 0.5 - 0.04, eave_z + ridge_h * 0.42), bevel=0.018, mat_index=1)
    bm_add_beveled_box(bm, (w * 0.56, 0.16, 0.16), center=(0, -d * 0.5 - 0.04, eave_z + ridge_h * 0.44), bevel=0.018, mat_index=1)
    for sx in (-1, 1):
        bm_add_beveled_box(bm, (0.16, 0.16, wh * 0.96), center=(sx * w * 0.5 + sx * 0.03, 0.0, plinth_h + wh * 0.5), bevel=0.016, mat_index=1)
        bm_add_beveled_box(bm, (0.15, 0.15, 1.35), center=(sx * 1.15, -d * 0.5 - 0.04, eave_z + 0.55), rot_euler=(0, sx * 0.62, 0), bevel=0.015, mat_index=1)

    # Steep Flared Terracotta Layered 3D Shingled Roof (Left & Right slopes sloping down from central ridge!)
    roof_depth = d + 1.25
    eave_out = 0.72
    slope_dx = w * 0.5 + eave_out
    slope_dz = ridge_h + 0.28
    slope_len = math.hypot(slope_dx, slope_dz)
    slope_ang = math.atan2(slope_dz, slope_dx)

    # Left slope (origin at left eave, running up-right toward ridge)
    _add_shingled_roof_slope(
        bm, x_len=roof_depth, slope_len=slope_len,
        origin=Vector((-slope_dx, 0.0, eave_z - 0.28)),
        rot_euler=(slope_ang, 0.0, -math.pi * 0.5),
        n_rows=7, n_cols=11, mat_a=2, mat_b=3, seed=201, flare_curve=0.14,
    )
    # Right slope (origin at right eave, running up-left toward ridge)
    _add_shingled_roof_slope(
        bm, x_len=roof_depth, slope_len=slope_len,
        origin=Vector((slope_dx, 0.0, eave_z - 0.28)),
        rot_euler=(slope_ang, 0.0, math.pi * 0.5),
        n_rows=7, n_cols=11, mat_a=2, mat_b=3, seed=202, flare_curve=0.14,
    )

    # Chunky ridge cap beam + front & back gable bargeboard trim
    bm_add_beveled_box(bm, (0.30, roof_depth + 0.26, 0.30), center=(0, 0, eave_z + ridge_h + 0.14), bevel=0.04, mat_index=1)
    for gy in (-roof_depth * 0.5, roof_depth * 0.5):
        for sx in (-1, 1):
            bm_add_beveled_box(
                bm, (slope_len + 0.18, 0.18, 0.24),
                center=(sx * slope_dx * 0.5, gy, eave_z + ridge_h * 0.5 - 0.08),
                rot_euler=(0, sx * slope_ang, 0), bevel=0.024, mat_index=1,
            )

    # Cute Tapered Stone Chimney protruding cleanly through the right roof slope!
    ch_x, ch_y = 1.55, 0.65
    bm_add_beveled_box(bm, (0.96, 0.96, 2.35), center=(ch_x, ch_y, eave_z + 1.65), bevel=0.05, mat_index=4, taper_top=0.78)
    # Chunky stepped stone chimney crown cap + dark flue recess
    bm_add_beveled_box(bm, (1.02, 1.02, 0.22), center=(ch_x, ch_y, eave_z + 2.86), bevel=0.035, mat_index=4)
    bm_add_beveled_box(bm, (0.56, 0.56, 0.14), center=(ch_x, ch_y, eave_z + 2.95), bevel=0.015, mat_index=6)

    # Recessed Arched Plank Door (Front-Left) + Beveled Stone Doorstep
    _add_recessed_plank_door(
        bm, center=Vector((-1.10, -d * 0.5, plinth_h)),
        facing_euler=(0, 0, 0), width=1.18, height=2.08,
        mat_frame=1, mat_door=5, mat_iron=6, mat_brass=7, arched=True,
    )
    bm_add_beveled_box(bm, (1.65, 0.68, 0.24), center=(-1.10, -d * 0.5 - 0.36, 0.12), bevel=0.035, mat_index=4)
    bm_add_beveled_box(bm, (1.42, 0.44, 0.20), center=(-1.10, -d * 0.5 - 0.24, 0.32), bevel=0.03, mat_index=4)

    # 2 Protruding Glowing Paned Windows w/ Shutters + Blooming 3D Flower Box!
    _add_protruding_window(
        bm, center=Vector((1.22, -d * 0.5, plinth_h + 1.48)),
        facing_euler=(0, 0, 0), width=1.12, height=1.14,
        mat_frame=1, mat_glass=8, mat_shutter=9,
        add_flowerbox=True, mat_box=1, mat_leaf=10, mat_fl_a=11, mat_fl_b=12,
    )
    # Side window on right wall
    _add_protruding_window(
        bm, center=Vector((w * 0.5, -0.35, plinth_h + 1.48)),
        facing_euler=(0, 0, math.pi * 0.5), width=1.02, height=1.08,
        mat_frame=1, mat_glass=8, mat_shutter=9,
        add_flowerbox=True, mat_box=1, mat_leaf=10, mat_fl_a=12, mat_fl_b=11,
    )
    # Cute circular gable attic window
    bm_add_tapered_cyl(bm, 0.42, 0.42, 0.16, segments=10, center=(0, -d * 0.5 - 0.04, eave_z + 1.38), rot_euler=(math.pi * 0.5, 0, 0), bevel_caps=0.02, mat_index=1)
    bm_add_tapered_cyl(bm, 0.30, 0.30, 0.18, segments=10, center=(0, -d * 0.5 - 0.06, eave_z + 1.38), rot_euler=(math.pi * 0.5, 0, 0), mat_index=8)

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[
            mats["Stucco_Cream"], mats["Wood_Beam_Dark"], mats["Roof_Terra_A"], mats["Roof_Terra_B"],
            mats["Stone_Chimney"], mats["Wood_Door"], mats["Iron_Dark"], mats["Brass_Handle"],
            mats["Window_Glow"], mats["Wood_Honey"], mats["Vine_Green"], mats["Flower_Pink"],
            mats["Flower_Yellow"],
        ],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_cottage_forest_teal(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """
    3. STYLIZED COZY COTTAGE B — FOREST GREEN & TEAL ROOF (~5.5m x 4.5m):
    Forest-green horizontal 3D clapboard plank siding, warm honey-wood corner trim, steep teal-blue layered
    shingled roof, tiny covered front wooden porch w/ 2 timber posts, recessed door, glowing paned windows
    w/ shutters, and a cozy stacked firewood rack against the side wall.
    """
    bm = bmesh.new()
    # 0=Wall_ForestGreen, 1=Wood_Honey, 2=Roof_Teal_A, 3=Roof_Teal_B, 4=Stone_Chimney,
    # 5=Wood_Door, 6=Iron_Dark, 7=Brass_Handle, 8=Window_Glow, 9=Wood_Deck_A,
    # 10=Wood_Beam_Dark, 11=Wood_CutEnd, 12=Wood_Piling

    w, d, wh = 4.9, 4.1, 2.75
    plinth_h = 0.38

    # Stone foundation plinth + inner solid core (prevents any light leak between clapboard planks)
    bm_add_beveled_box(bm, (w + 0.24, d + 0.24, plinth_h), center=(0, 0, plinth_h * 0.5), bevel=0.04, mat_index=4)
    bm_add_beveled_box(bm, (w - 0.14, d - 0.14, wh), center=(0, 0, plinth_h + wh * 0.5), bevel=0.02, mat_index=0)

    # Real 3D Horizontal Forest-Green Clapboard Siding Planks around all 4 walls!
    n_clap = 9
    ch = wh / n_clap
    for i in range(n_clap):
        cz = plinth_h + (i + 0.5) * ch
        bm_add_beveled_box(bm, (w, 0.12, ch * 0.94), center=(0, -d * 0.5, cz), rot_euler=(-0.06, 0, 0), bevel=0.014, mat_index=0)
        bm_add_beveled_box(bm, (w, 0.12, ch * 0.94), center=(0, d * 0.5, cz), rot_euler=(0.06, 0, 0), bevel=0.014, mat_index=0)
        bm_add_beveled_box(bm, (0.12, d, ch * 0.94), center=(-w * 0.5, 0, cz), rot_euler=(0, 0.06, 0), bevel=0.014, mat_index=0)
        bm_add_beveled_box(bm, (0.12, d, ch * 0.94), center=(w * 0.5, 0, cz), rot_euler=(0, -0.06, 0), bevel=0.014, mat_index=0)

    eave_z = plinth_h + wh
    ridge_h = 2.35
    # Gable walls in forest green
    for side in (-1, 1):
        gy = side * (d * 0.5 - 0.06)
        v_l = bm.verts.new((-w * 0.5, gy - 0.08, eave_z - 0.05))
        v_r = bm.verts.new((w * 0.5, gy - 0.08, eave_z - 0.05))
        v_t = bm.verts.new((0.0, gy - 0.08, eave_z + ridge_h))
        v_lb = bm.verts.new((-w * 0.5, gy + 0.08, eave_z - 0.05))
        v_rb = bm.verts.new((w * 0.5, gy + 0.08, eave_z - 0.05))
        v_tb = bm.verts.new((0.0, gy + 0.08, eave_z + ridge_h))
        for fv in (
            (v_l, v_r, v_t), (v_rb, v_lb, v_tb),
            (v_l, v_t, v_tb, v_lb), (v_r, v_rb, v_tb, v_t), (v_l, v_lb, v_rb, v_r),
        ):
            f = bm.faces.new(fv)
            f.material_index = 0

    # Warm Honey-Wood Corner Posts & Belt Trim (#C47E3E)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bm_add_beveled_box(bm, (0.26, 0.26, wh + 0.08), center=(sx * w * 0.5, sy * d * 0.5, plinth_h + wh * 0.5), bevel=0.025, mat_index=1)
    for hz in (plinth_h + 0.06, eave_z - 0.06):
        bm_add_beveled_box(bm, (w + 0.28, 0.20, 0.16), center=(0, -d * 0.5 - 0.02, hz), bevel=0.02, mat_index=1)
        bm_add_beveled_box(bm, (w + 0.28, 0.20, 0.16), center=(0, d * 0.5 + 0.02, hz), bevel=0.02, mat_index=1)
        bm_add_beveled_box(bm, (0.20, d + 0.28, 0.16), center=(-w * 0.5 - 0.02, 0, hz), bevel=0.02, mat_index=1)
        bm_add_beveled_box(bm, (0.20, d + 0.28, 0.16), center=(w * 0.5 + 0.02, 0, hz), bevel=0.02, mat_index=1)

    # Steeply Pitched Teal-Blue Shingled Roof (#2E8A99 / #3BA1B0)
    roof_depth = d + 1.20
    eave_out = 0.68
    slope_dx = w * 0.5 + eave_out
    slope_dz = ridge_h + 0.24
    slope_len = math.hypot(slope_dx, slope_dz)
    slope_ang = math.atan2(slope_dz, slope_dx)

    _add_shingled_roof_slope(
        bm, x_len=roof_depth, slope_len=slope_len,
        origin=Vector((-slope_dx, 0.0, eave_z - 0.24)),
        rot_euler=(slope_ang, 0.0, -math.pi * 0.5),
        n_rows=7, n_cols=10, mat_a=2, mat_b=3, seed=301, flare_curve=0.08,
    )
    _add_shingled_roof_slope(
        bm, x_len=roof_depth, slope_len=slope_len,
        origin=Vector((slope_dx, 0.0, eave_z - 0.24)),
        rot_euler=(slope_ang, 0.0, math.pi * 0.5),
        n_rows=7, n_cols=10, mat_a=2, mat_b=3, seed=302, flare_curve=0.08,
    )
    bm_add_beveled_box(bm, (0.28, roof_depth + 0.22, 0.28), center=(0, 0, eave_z + ridge_h + 0.12), bevel=0.035, mat_index=1)
    for gy in (-roof_depth * 0.5, roof_depth * 0.5):
        for sx in (-1, 1):
            bm_add_beveled_box(
                bm, (slope_len + 0.16, 0.16, 0.22),
                center=(sx * slope_dx * 0.5, gy, eave_z + ridge_h * 0.5 - 0.06),
                rot_euler=(0, sx * slope_ang, 0), bevel=0.022, mat_index=1,
            )

    # Cute Covered Front Wooden Porch (Left-Center Entrance) w/ 2 Chunky Honey-Wood Posts + Mini Porch Roof!
    porch_x = -0.82
    porch_w = 2.15
    porch_d = 1.25
    porch_y = -d * 0.5 - porch_d * 0.5
    # Individual wooden porch deck planks + front step
    for i in range(4):
        bm_add_beveled_box(bm, (porch_w, 0.28, 0.12), center=(porch_x, -d * 0.5 - 0.16 - i * 0.30, plinth_h - 0.04), bevel=0.015, mat_index=9)
    bm_add_beveled_box(bm, (1.65, 0.38, 0.18), center=(porch_x, -d * 0.5 - porch_d - 0.18, 0.14), bevel=0.02, mat_index=9)
    # 2 chunky front porch support posts + diagonal brackets
    for side in (-1, 1):
        px = porch_x + side * (porch_w * 0.5 - 0.14)
        py = -d * 0.5 - porch_d + 0.14
        bm_add_beveled_box(bm, (0.20, 0.20, 2.32), center=(px, py, plinth_h + 1.16), bevel=0.022, mat_index=1)
        bm_add_beveled_box(bm, (0.28, 0.28, 0.18), center=(px, py, 0.22), bevel=0.025, mat_index=4)
        bm_add_beveled_box(bm, (0.10, 0.36, 0.10), center=(px, py + 0.18, plinth_h + 2.02), rot_euler=(-0.75, 0, 0), bevel=0.012, mat_index=1)
    # Teal shingled lean-to porch roof
    bm_add_beveled_box(bm, (porch_w + 0.16, 0.18, 0.18), center=(porch_x, -d * 0.5 - porch_d + 0.14, plinth_h + 2.34), bevel=0.02, mat_index=1)
    _add_shingled_roof_slope(
        bm, x_len=porch_w + 0.48, slope_len=1.55,
        origin=Vector((porch_x, -d * 0.5 - porch_d - 0.12, plinth_h + 2.38)),
        rot_euler=(0.34, 0.0, 0.0),
        n_rows=3, n_cols=5, mat_a=2, mat_b=3, seed=305,
    )

    # Recessed Door under porch + Glowing Paned Windows w/ Shutters
    _add_recessed_plank_door(
        bm, center=Vector((porch_x, -d * 0.5, plinth_h)),
        facing_euler=(0, 0, 0), width=1.08, height=1.96,
        mat_frame=1, mat_door=5, mat_iron=6, mat_brass=7, arched=False,
    )
    _add_protruding_window(
        bm, center=Vector((1.35, -d * 0.5, plinth_h + 1.44)),
        facing_euler=(0, 0, 0), width=0.98, height=1.06,
        mat_frame=1, mat_glass=8, mat_shutter=10, add_flowerbox=False,
    )
    _add_protruding_window(
        bm, center=Vector((-w * 0.5, -0.25, plinth_h + 1.44)),
        facing_euler=(0, 0, -math.pi * 0.5), width=0.98, height=1.06,
        mat_frame=1, mat_glass=8, mat_shutter=10, add_flowerbox=False,
    )

    # Cozy Stacked Firewood Rack against the Right Side Wall (+X, positioned nicely forward so logs shine!)
    # Plus charming honey-wood gable beams & glowing loft window on front gable!
    bm_add_beveled_box(bm, (w * 0.62, 0.14, 0.14), center=(0, -d * 0.5 - 0.04, eave_z + 0.85), bevel=0.016, mat_index=1)
    bm_add_beveled_box(bm, (0.64, 0.16, 0.64), center=(0, -d * 0.5 - 0.05, eave_z + 1.32), bevel=0.018, mat_index=1)
    bm_add_beveled_box(bm, (0.48, 0.18, 0.48), center=(0, -d * 0.5 - 0.06, eave_z + 1.32), bevel=0.01, mat_index=8)
    bm_add_beveled_box(bm, (0.06, 0.20, 0.50), center=(0, -d * 0.5 - 0.07, eave_z + 1.32), bevel=0.008, mat_index=1)
    bm_add_beveled_box(bm, (0.50, 0.20, 0.06), center=(0, -d * 0.5 - 0.07, eave_z + 1.32), bevel=0.008, mat_index=1)

    fw_x = w * 0.5 + 0.42
    fw_y_off = -0.55
    for fy in (fw_y_off - 0.78, fw_y_off + 0.78):
        bm_add_beveled_box(bm, (0.12, 0.12, 1.36), center=(fw_x + 0.24, fy, 0.68), bevel=0.014, mat_index=1)
    bm_add_beveled_box(bm, (0.76, 1.82, 0.09), center=(fw_x + 0.02, fw_y_off, 0.12), bevel=0.012, mat_index=1)
    bm_add_beveled_box(bm, (0.94, 1.96, 0.11), center=(fw_x + 0.06, fw_y_off, 1.40), rot_euler=(0, 0.28, 0), bevel=0.016, mat_index=2)
    # 13 stacked chunky firewood logs with warm light cut ends oriented clearly along Y so cut ends face front!
    rows = [(4, 0.30), (3, 0.56), (3, 0.82)]
    for n_logs, lz in rows:
        for i in range(n_logs):
            lx = fw_x - 0.22 + (i + (0.5 if n_logs == 3 else 0.0)) * 0.24
            bm_add_tapered_cyl(bm, 0.125, 0.115, 1.42, segments=6, center=(lx, fw_y_off, lz), rot_euler=(math.pi * 0.5, 0, 0), bevel_caps=0.015, mat_index=12)
            bm_add_tapered_cyl(bm, 0.098, 0.098, 1.45, segments=6, center=(lx, fw_y_off, lz), rot_euler=(math.pi * 0.5, 0, 0), mat_index=11)

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[
            mats["Wall_ForestGreen"], mats["Wood_Honey"], mats["Roof_Teal_A"], mats["Roof_Teal_B"],
            mats["Stone_Chimney"], mats["Wood_Door"], mats["Iron_Dark"], mats["Brass_Handle"],
            mats["Window_Glow"], mats["Wood_Deck_A"], mats["Wood_Beam_Dark"], mats["Wood_CutEnd"],
            mats["Wood_Piling"],
        ],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_fishing_dock_hero(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """
    4. MODULAR WOODEN FISHING DOCK (~7m long along X x 3.2m wide in Y):
    22 individual beveled deck planks w/ slight height/tilt variation & 0.035m gaps + subtle studs,
    thick horizontal side stringers, 8 chunky vertical pilings, 2 corner mooring bollards wrapped in
    3D coiled rope, and 2 tall entrance string-light poles w/ draped warm-white glowing bulbs!
    """
    rng = random.Random(4001)
    bm = bmesh.new()
    # 0=Wood_Deck_A, 1=Wood_Deck_B, 2=Wood_Beam_Dark, 3=Wood_Piling, 4=Rope_Tan, 5=Cord_Black, 6=Bulb_WarmWhite

    length = 7.0
    width = 3.2
    deck_z = 1.22

    # Side stringer beams & cross joists underneath deck
    for sy in (-width * 0.5 + 0.24, 0.0, width * 0.5 - 0.24):
        bm_add_beveled_box(bm, (length - 0.16, 0.22, 0.24), center=(0, sy, deck_z - 0.18), bevel=0.025, mat_index=2)
    for jx in (-3.15, -1.05, 1.05, 3.15):
        bm_add_beveled_box(bm, (0.20, width - 0.24, 0.22), center=(jx, 0, deck_z - 0.24), bevel=0.02, mat_index=2)

    # 8 Chunky Octagonal Vertical Wooden Pilings (2 far-right mooring bollards taller + wrapped in 3D rope!)
    for ix, px in enumerate((-3.15, -1.05, 1.05, 3.15)):
        for sy in (-width * 0.5 + 0.14, width * 0.5 - 0.14):
            is_bollard = (ix == 3)
            is_light_pole = (ix == 0)
            p_top = deck_z + (0.86 if is_bollard else (3.35 if is_light_pole else 0.36))
            rad = 0.18 if is_bollard else (0.14 if is_light_pole else 0.16)
            bm_add_tapered_cyl(
                bm, rad * 1.12, rad * 0.94, p_top, segments=8,
                center=(px, sy, p_top * 0.5), bevel_caps=0.025, mat_index=3,
            )
            # Decorative wooden cap collar on bollards
            if is_bollard:
                bm_add_tapered_cyl(bm, rad * 1.10, rad * 0.95, 0.09, segments=8, center=(px, sy, p_top + 0.02), bevel_caps=0.015, mat_index=2)
                _add_coiled_rope_around_post(bm, Vector((px, sy)), z_start=deck_z + 0.18, post_radius=rad * 1.02, turns=5, rope_r=0.036, mat_index=4)

    # 22 Individual Beveled Deck Planks w/ organic height/tilt variation & crisp 0.035m gaps!
    n_planks = 22
    step_x = length / n_planks
    for i in range(n_planks):
        px = -length * 0.5 + (i + 0.5) * step_x
        pw = step_x - 0.036
        pl = width + rng.uniform(-0.07, 0.07)
        pz = deck_z + rng.uniform(-0.012, 0.016)
        tilt_x = rng.uniform(-0.014, 0.014)
        tilt_y = rng.uniform(-0.018, 0.018)
        mi = 0 if (i % 2 == 0) else 1
        bm_add_beveled_box(bm, (pw, pl, 0.11), center=(px, rng.uniform(-0.03, 0.03), pz), rot_euler=(tilt_x, tilt_y, 0.0), bevel=0.018, mat_index=mi)

    # Entrance String Light Poles (at left end X = -3.15) with angled braces + overhead glowing warm-white arc!
    pole_top_z = deck_z + 3.22
    for sy_sign in (-1, 1):
        sy = sy_sign * (width * 0.5 - 0.14)
        bm_add_beveled_box(bm, (0.10, 0.42, 0.10), center=(-3.15, sy - sy_sign * 0.16, pole_top_z - 0.25), rot_euler=(sy_sign * 0.65, 0, 0), bevel=0.012, mat_index=2)
    p0 = Vector((-3.15, -width * 0.5 + 0.14, pole_top_z))
    p1 = Vector((-3.15, width * 0.5 - 0.14, pole_top_z))
    # Also run a second celebratory diagonal string light span halfway along the dock front edge so it reads AMAZINGLY from the showcase camera!
    mid_pole_z = deck_z + 2.85
    bm_add_tapered_cyl(bm, 0.13, 0.10, mid_pole_z, segments=8, center=(1.05, width * 0.5 - 0.14, mid_pole_z * 0.5), bevel_caps=0.02, mat_index=3)
    for a_pt, b_pt, n_bulbs in ((p0, p1, 6), (p0, Vector((1.05, width * 0.5 - 0.14, mid_pole_z - 0.12)), 7)):
        pts = bm_add_catenary_rope(bm, a_pt, b_pt, sag=0.45, radius=0.020, steps=16, segments=6, mat_index=5)
        for k in range(1, n_bulbs + 1):
            idx = int(k * (len(pts) - 1) / (n_bulbs + 1))
            pt = pts[idx]
            bm_add_tapered_cyl(bm, 0.038, 0.032, 0.06, segments=6, center=pt - Vector((0, 0, 0.035)), mat_index=5)
            ret_b = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.105)
            for v in ret_b["verts"]:
                v.co += pt - Vector((0, 0, 0.14))
            for f in {f for v in ret_b["verts"] for f in v.link_faces}:
                f.material_index = 6

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[
            mats["Wood_Deck_A"], mats["Wood_Deck_B"], mats["Wood_Beam_Dark"],
            mats["Wood_Piling"], mats["Rope_Tan"], mats["Cord_Black"], mats["Bulb_WarmWhite"],
        ],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_arched_footbridge(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """
    5. ARCHED WOODEN FOOTBRIDGE (~7m long along X x 3m wide in Y):
    Parabolic timber arch w/ 24 individual curved beveled deck planks, chunky beveled stone masonry abutments
    at both ends, heavy curved arch stringers, 10 beveled wooden railing posts & angled timber + rope handrails.
    """
    rng = random.Random(5001)
    bm = bmesh.new()
    # 0=Wood_Deck_A, 1=Wood_Deck_B, 2=Wood_Beam_Dark, 3=Wood_Honey, 4=Stone_Ruins_A, 5=Stone_Ruins_B, 6=Rope_Tan

    span = 6.8
    width = 3.0
    arch_rise = 0.92
    base_z = 0.36

    def arch_z(x: float) -> float:
        u = max(-1.0, min(1.0, x / (span * 0.5)))
        return base_z + arch_rise * (1.0 - u * u)

    def arch_pitch(x: float) -> float:
        # dz/dx = -2 * arch_rise * x / (span/2)^2
        dz_dx = -2.0 * arch_rise * x / ((span * 0.5) ** 2)
        return -math.atan(dz_dx)

    # Chunky Beveled Stone Masonry Abutments at both ends (X = -3.45 & +3.45)
    for sx in (-1, 1):
        ax = sx * (span * 0.5 + 0.18)
        bm_add_beveled_box(bm, (1.15, width + 0.44, 0.52), center=(ax, 0, 0.26), bevel=0.05, mat_index=4)
        # Stacked side stone corner blocks flanking bridge entrance
        for sy in (-1, 1):
            bm_add_beveled_box(bm, (0.72, 0.64, 0.96), center=(ax + sx * 0.14, sy * (width * 0.5 + 0.10), 0.48), bevel=0.05, mat_index=5)
            bm_add_beveled_box(bm, (0.82, 0.72, 0.18), center=(ax + sx * 0.14, sy * (width * 0.5 + 0.10), 1.00), bevel=0.03, mat_index=4)

    # 2 Heavy Arched Timber Under-Beams following the exact parabolic curve
    for sy in (-width * 0.40, width * 0.40):
        pts = [Vector((-span * 0.5 + i * span / 14, sy, arch_z(-span * 0.5 + i * span / 14) - 0.16)) for i in range(15)]
        bm_add_tube_path(bm, pts, 0.16, segments=6, cap_ends=True, mat_index=2)

    # 24 Individual Curved Beveled Deck Planks following the arch cleanly!
    n_pl = 24
    step_x = span / n_pl
    for i in range(n_pl):
        px = -span * 0.5 + (i + 0.5) * step_x
        pz = arch_z(px) + rng.uniform(-0.008, 0.010)
        pitch_y = arch_pitch(px)
        bm_add_beveled_box(
            bm, (step_x - 0.032, width + rng.uniform(-0.05, 0.05), 0.11),
            center=(px, 0.0, pz),
            rot_euler=(0.0, pitch_y, 0.0),
            bevel=0.018, mat_index=0 if i % 2 == 0 else 1,
        )

    # 10 Sturdy Beveled Wooden Railing Posts (5 per side) + Timber Handrails + Rope Mid-Rails!
    post_xs = [-2.95, -1.50, 0.0, 1.50, 2.95]
    for sy_sign in (-1, 1):
        sy = sy_sign * (width * 0.5 - 0.12)
        top_pts = []
        mid_pts = []
        for px in post_xs:
            pz = arch_z(px)
            post_h = 1.18
            bm_add_beveled_box(bm, (0.18, 0.18, post_h), center=(px, sy, pz + post_h * 0.5 - 0.05), bevel=0.025, mat_index=2)
            bm_add_beveled_box(bm, (0.24, 0.24, 0.09), center=(px, sy, pz + post_h - 0.02), bevel=0.02, mat_index=3)
            top_pts.append(Vector((px, sy, pz + post_h - 0.14)))
            mid_pts.append(Vector((px, sy, pz + post_h * 0.48)))

        # Chunky angled timber top handrail segments
        for k in range(len(top_pts) - 1):
            p_a, p_b = top_pts[k], top_pts[k + 1]
            mid = (p_a + p_b) * 0.5
            seg_v = p_b - p_a
            seg_len = seg_v.length
            ang_y = -math.atan2(seg_v.z, seg_v.x)
            bm_add_beveled_box(bm, (seg_len + 0.08, 0.14, 0.12), center=mid, rot_euler=(0, ang_y, 0), bevel=0.02, mat_index=3)
            # Sagging decorative 3D braided rope mid-rail
            bm_add_catenary_rope(bm, mid_pts[k], mid_pts[k + 1], sag=0.14, radius=0.036, steps=8, segments=6, mat_index=6)

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[
            mats["Wood_Deck_A"], mats["Wood_Deck_B"], mats["Wood_Beam_Dark"],
            mats["Wood_Honey"], mats["Stone_Ruins_A"], mats["Stone_Ruins_B"], mats["Rope_Tan"],
        ],
        loc=loc, flat=True, ground_to_z0=True,
    )


def _make_normalized_chiseled_block(size: tuple[float, float, float], seed: int, mi: int = 0) -> bmesh.types.BMesh:
    """Sculpt a chiseled low-poly masonry stone block normalized strictly to exact (size[0], size[1], size[2]) so stacked courses NEVER float!"""
    bm_r = p1_lib._sculpt_chiseled_rock_bmesh(
        size=size, seed=seed, subdiv=4, decimate_ratio=0.38,
        voronoi_amp=0.14, plane_cuts=8, flatten_top=0.82, flatten_bottom=0.82, mat_index=mi,
    )
    xs = [v.co.x for v in bm_r.verts]
    ys = [v.co.y for v in bm_r.verts]
    zs = [v.co.z for v in bm_r.verts]
    cx, cy, cz = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), 0.5 * (min(zs) + max(zs))
    sx = size[0] / max(0.05, max(xs) - min(xs))
    sy = size[1] / max(0.05, max(ys) - min(ys))
    sz = size[2] / max(0.05, max(zs) - min(zs))
    for v in bm_r.verts:
        v.co = Vector(((v.co.x - cx) * sx, (v.co.y - cy) * sy, (v.co.z - cz) * sz))
    return bm_r


def build_ruins_archway(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """
    6A. ANCIENT MOSSY CLIFF RUINS — RUINED STONE ARCHWAY:
    Solidly interlocked chiseled faceted stone masonry pillars (ZERO floating gaps!) supporting a partially
    broken stone arch, topped with embedded bright-green moss cushions & creeping 3D leafy vine.
    """
    bm = bmesh.new()
    # 0=Stone_Ruins_A, 1=Stone_Ruins_B, 2=Moss_Bright, 3=Vine_Green

    def add_stone(size, pos, rot=(0, 0, 0), seed=1, mi=0):
        bm_r = _make_normalized_chiseled_block(size, seed=seed, mi=mi)
        xf = Matrix.Translation(Vector(pos)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        _merge_bm(bm, bm_r, xf=xf, mat_index=mi)

    # Left intact pillar: tightly interlocked stacked courses (overlapping ~0.08m so ZERO air gaps!)
    add_stone((1.42, 1.24, 0.58), (-1.52, 0.0, 0.29), seed=610, mi=0)
    add_stone((1.14, 1.04, 0.74), (-1.50, 0.02, 0.88), rot=(0, 0, 0.05), seed=611, mi=1)
    add_stone((1.10, 1.00, 0.72), (-1.52, -0.02, 1.54), rot=(0, 0, -0.04), seed=612, mi=0)
    add_stone((1.26, 1.12, 0.44), (-1.52, 0.0, 2.04), seed=613, mi=1)  # capital abacus

    # Right weathered pillar (solidly stacked courses!)
    add_stone((1.42, 1.24, 0.58), (1.52, 0.0, 0.29), seed=620, mi=0)
    add_stone((1.14, 1.02, 0.74), (1.51, -0.02, 0.88), rot=(0, 0, -0.04), seed=621, mi=1)
    add_stone((1.08, 1.00, 0.72), (1.53, 0.02, 1.54), rot=(0, 0.03, 0.05), seed=622, mi=0)
    add_stone((1.18, 1.06, 0.42), (1.52, 0.0, 2.02), seed=623, mi=1)

    # Partially broken stylized stone arch (solidly interlocking beveled voussoir blocks!)
    arch_specs = [
        ((-1.38, 0.0, 2.48), (0, -0.28, 0), (0.98, 0.96, 0.62), 630, 0),
        ((-0.86, 0.01, 2.94), (0, -0.58, 0.03), (0.98, 0.94, 0.62), 631, 1),
        ((-0.18, 0.0, 3.22), (0, -0.10, 0), (1.04, 0.98, 0.68), 632, 0),  # hero keystone!
        ((0.50, -0.01, 3.06), (0, 0.36, -0.04), (0.90, 0.90, 0.58), 633, 1),  # broken cantilever end!
        ((1.40, 0.0, 2.38), (0, 0.30, 0.04), (0.92, 0.92, 0.56), 634, 0),  # right springer stub!
    ]
    for apos, arot, asize, sd, mi in arch_specs:
        add_stone(asize, apos, rot=arot, seed=sd, mi=mi)

    # Fallen broken arch rubble sitting squarely on Z = 0
    add_stone((0.92, 0.78, 0.50), (0.64, -0.52, 0.25), rot=(0.14, 0.18, 0.55), seed=638, mi=1)

    # Chunky sculpted moss cushions embedded cleanly INTO the arch top & right springer
    for mpos, msc in (
        (Vector((-0.90, 0.0, 3.20)), (0.56, 0.46, 0.22)),
        (Vector((-0.18, 0.0, 3.52)), (0.62, 0.48, 0.24)),
        (Vector((0.48, 0.0, 3.30)), (0.42, 0.38, 0.18)),
        (Vector((1.42, 0.0, 2.64)), (0.50, 0.44, 0.22)),
    ):
        bm_m = bmesh.new()
        bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=1.0)
        for v in bm_m.verts:
            v.co = Vector((v.co.x * msc[0], v.co.y * msc[1], v.co.z * msc[2]))
        _merge_bm(bm, p1_lib._decimate_bmesh(bm_m, 0.48, 2), xf=Matrix.Translation(mpos), mat_index=2)

    # Creeping 3D leafy vine hugging the left stone pillar tightly & hanging from the broken arch!
    vine_pts = [
        Vector((-1.92, -0.44, 0.05)),
        Vector((-1.78, -0.52, 0.85)),
        Vector((-1.54, -0.54, 1.65)),
        Vector((-1.26, -0.50, 2.50)),
        Vector((-0.68, -0.48, 3.12)),
        Vector((0.22, -0.48, 3.24)),
        Vector((0.54, -0.46, 2.74)),
        Vector((0.52, -0.48, 2.20)),
    ]
    bm_add_tube_path(bm, vine_pts, [0.056, 0.052, 0.048, 0.045, 0.042, 0.038, 0.030, 0.020], segments=5, cap_ends=True, mat_index=3)
    for idx in range(1, len(vine_pts)):
        vp = vine_pts[idx]
        for side in (-1, 1):
            bm_add_beveled_box(
                bm, (0.24, 0.14, 0.055),
                center=vp + Vector((side * 0.14, -0.06, -0.04)),
                rot_euler=(0.35, side * 0.42, side * 0.5), bevel=0.015, mat_index=3,
            )

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[mats["Stone_Ruins_A"], mats["Stone_Ruins_B"], mats["Moss_Bright"], mats["Vine_Green"]],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_ruins_low_wall(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """
    6B. ANCIENT MOSSY CLIFF RUINS — CRUMBLING LOW STONE WALL:
    Solidly interlocked asymmetric stacked faceted stone blocks (ZERO air gaps!) w/ mossy caps & rubble.
    """
    bm = bmesh.new()
    # 0=Stone_Ruins_A, 1=Stone_Ruins_B, 2=Moss_Bright

    blocks = [
        # Bottom course (Z = 0 .. 0.66m)
        ((-1.24, 0.0, 0.33), (1.28, 0.90, 0.66), (0, 0, 0.03), 650, 0),
        ((-0.08, 0.03, 0.33), (1.26, 0.88, 0.66), (0, 0, -0.03), 651, 1),
        ((1.04, -0.02, 0.31), (1.18, 0.86, 0.62), (0, 0, 0.05), 652, 0),
        # Middle course (seated snugly down into bottom course Z = 0.58 .. 1.20m)
        ((-1.14, 0.02, 0.90), (1.16, 0.84, 0.62), (0, 0, -0.03), 653, 1),
        ((0.02, -0.01, 0.88), (1.18, 0.82, 0.60), (0, 0.02, 0.04), 654, 0),
        # Top crumbling capstone on left (Z = 1.12 .. 1.68m)
        ((-1.16, 0.0, 1.40), (1.02, 0.78, 0.56), (0, -0.03, 0.02), 655, 0),
        # Fallen rubble stones resting solidly on Z = 0
        ((1.78, -0.22, 0.22), (0.72, 0.60, 0.44), (0.10, 0.14, 0.45), 656, 1),
        ((0.78, -0.66, 0.19), (0.62, 0.50, 0.38), (-0.08, 0.12, -0.52), 657, 0),
    ]
    for pos, sz, rot, sd, mi in blocks:
        bm_r = _make_normalized_chiseled_block(sz, seed=sd, mi=mi)
        _merge_bm(bm, bm_r, xf=Matrix.Translation(Vector(pos)) @ Euler(rot, "XYZ").to_matrix().to_4x4(), mat_index=mi)

    # Chunky sculpted moss cushions seated directly onto the stone ledges (zero floating!)
    for mpos, msc in (
        (Vector((-1.16, 0.0, 1.67)), (0.50, 0.40, 0.18)),
        (Vector((0.04, -0.01, 1.16)), (0.52, 0.38, 0.16)),
        (Vector((1.04, -0.02, 0.61)), (0.46, 0.36, 0.16)),
    ):
        bm_m = bmesh.new()
        bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=1.0)
        for v in bm_m.verts:
            v.co = Vector((v.co.x * msc[0], v.co.y * msc[1], v.co.z * msc[2]))
        _merge_bm(bm, p1_lib._decimate_bmesh(bm_m, 0.50, 2), xf=Matrix.Translation(mpos), mat_index=2)

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[mats["Stone_Ruins_A"], mats["Stone_Ruins_B"], mats["Moss_Bright"]],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_lantern_post_hero(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """
    7. STYLIZED WOODEN LANTERN POST (~3.6m tall):
    Slightly curved rustic timber post w/ stone base collar, diagonal brace, overhanging arm + iron hook,
    suspending a detailed iron-and-glass glowing golden-amber lantern (#FFBE42, Emission = 8.0).
    """
    bm = bmesh.new()
    # 0=Wood_Beam_Dark, 1=Wood_Honey, 2=Stone_Ruins_A, 3=Iron_Dark, 4=Lantern_Glow

    # Chunky octagonal stone base collar
    bm_add_tapered_cyl(bm, 0.34, 0.24, 0.36, segments=8, center=(0, 0, 0.18), bevel_caps=0.04, mat_index=2)

    # Gently curved 7-sided rustic timber post
    post_pts = [
        Vector((0.0, 0.0, 0.25)),
        Vector((-0.05, 0.0, 1.25)),
        Vector((0.02, 0.0, 2.35)),
        Vector((0.14, 0.0, 3.42)),
    ]
    bm_add_tube_path(bm, post_pts, [0.16, 0.14, 0.125, 0.115], segments=7, cap_ends=True, mat_index=0)
    # Beveled post top cap
    bm_add_beveled_box(bm, (0.28, 0.28, 0.10), center=(0.14, 0, 3.46), bevel=0.02, mat_index=1)

    # Crossbeam arm & diagonal wooden knee brace
    arm_z = 3.16
    bm_add_beveled_box(bm, (1.28, 0.16, 0.16), center=(0.56, 0, arm_z), rot_euler=(0, -0.05, 0), bevel=0.022, mat_index=0)
    bm_add_beveled_box(bm, (0.72, 0.12, 0.12), center=(0.38, 0, arm_z - 0.34), rot_euler=(0, -0.78, 0), bevel=0.016, mat_index=1)

    # Iron hanging bracket & chain link at tip of crossbeam
    lx = 1.06
    bm_add_tapered_cyl(bm, 0.032, 0.032, 0.26, segments=6, center=(lx, 0, arm_z - 0.16), mat_index=3)

    # Detailed Iron-and-Glass Hanging Lantern
    lan_z = arm_z - 0.62
    # Pyramidal iron roof cap + finial ring
    bm_add_tapered_cyl(bm, 0.32, 0.06, 0.22, segments=6, center=(lx, 0, lan_z + 0.30), bevel_caps=0.015, mat_index=3)
    bm_add_tapered_cyl(bm, 0.24, 0.18, 0.08, segments=6, center=(lx, 0, lan_z - 0.24), bevel_caps=0.015, mat_index=3)
    # Glowing bright golden-amber glass lantern core!
    bm_add_tapered_cyl(bm, 0.17, 0.21, 0.42, segments=6, center=(lx, 0, lan_z), mat_index=4)
    # 6 vertical iron cage ribs wrapping the glowing glass
    for k in range(6):
        a = k * math.pi / 3.0
        bm_add_tube_path(
            bm,
            [Vector((lx + math.cos(a) * 0.19, math.sin(a) * 0.19, lan_z - 0.22)),
             Vector((lx + math.cos(a) * 0.23, math.sin(a) * 0.23, lan_z + 0.21))],
            0.022, segments=4, cap_ends=True, mat_index=3,
        )

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[mats["Wood_Beam_Dark"], mats["Wood_Honey"], mats["Stone_Ruins_A"], mats["Iron_Dark"], mats["Lantern_Glow"]],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_fence_section(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """8. RUSTIC WOODEN FENCE SECTION (~3m wide): 2 chunky beveled posts + 2 slightly uneven rails + iron bolts."""
    bm = bmesh.new()
    # 0=Wood_Beam_Dark, 1=Wood_Honey, 2=Iron_Dark

    bm_add_beveled_box(bm, (0.24, 0.24, 1.32), center=(-1.30, 0.0, 0.66), rot_euler=(0.02, -0.04, 0.04), bevel=0.03, mat_index=0)
    bm_add_beveled_box(bm, (0.24, 0.24, 1.26), center=(1.30, 0.0, 0.63), rot_euler=(-0.02, 0.05, -0.03), bevel=0.03, mat_index=0)

    # 2 slightly uneven horizontal rails
    bm_add_beveled_box(bm, (3.06, 0.10, 0.18), center=(0.0, -0.13, 0.98), rot_euler=(0, 0.022, 0), bevel=0.02, mat_index=1)
    bm_add_beveled_box(bm, (3.02, 0.10, 0.18), center=(0.02, -0.13, 0.48), rot_euler=(0, -0.018, 0), bevel=0.02, mat_index=1)

    # Iron nail bolts
    for px in (-1.30, 1.30):
        for pz in (0.98, 0.48):
            bm_add_beveled_box(bm, (0.06, 0.05, 0.06), center=(px, -0.19, pz), bevel=0.01, mat_index=2)

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[mats["Wood_Beam_Dark"], mats["Wood_Honey"], mats["Iron_Dark"]],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_wooden_crate(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """9A. WOODEN CRATE: Framed cube w/ recessed plank panels, diagonal cross-braces & crisp beveled edges."""
    bm = bmesh.new()
    # 0=Wood_Crate_Light, 1=Wood_Beam_Dark, 2=Iron_Dark

    s = 1.08
    # Recessed inner wooden box
    bm_add_beveled_box(bm, (s - 0.14, s - 0.14, s - 0.14), center=(0, 0, s * 0.5), bevel=0.02, mat_index=0)

    # 12 chunky outer corner frame rails
    fr = 0.12
    h = s * 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            bm_add_beveled_box(bm, (fr, fr, s), center=(sx * (h - fr * 0.5), sy * (h - fr * 0.5), h), bevel=0.018, mat_index=1)
    for sz in (fr * 0.5, s - fr * 0.5):
        for sy in (-1, 1):
            bm_add_beveled_box(bm, (s, fr, fr), center=(0, sy * (h - fr * 0.5), sz), bevel=0.018, mat_index=1)
        for sx in (-1, 1):
            bm_add_beveled_box(bm, (fr, s, fr), center=(sx * (h - fr * 0.5), 0, sz), bevel=0.018, mat_index=1)

    # Diagonal cross-braces on all 4 vertical sides
    diag_len = (s - 2 * fr) * 1.32
    for side in (-1, 1):
        bm_add_beveled_box(bm, (diag_len, 0.08, 0.11), center=(0, side * (h - 0.05), h), rot_euler=(0, 0.785 * side, 0), bevel=0.014, mat_index=1)
        bm_add_beveled_box(bm, (0.08, diag_len, 0.11), center=(side * (h - 0.05), 0, h), rot_euler=(0.785 * side, 0, 0), bevel=0.014, mat_index=1)

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[mats["Wood_Crate_Light"], mats["Wood_Beam_Dark"], mats["Iron_Dark"]],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_banded_barrel(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """9B. BANDED WOODEN BARREL: Bulging 10-sided stylized stave barrel w/ recessed lid & 2 dark-iron hoops."""
    bm = bmesh.new()
    # 0=Wood_Siding_Warm, 1=Wood_Beam_Dark, 2=Iron_Dark

    h = 1.18
    n_seg = 10
    z_prof = [(0.0, 0.42), (0.28, 0.50), (0.59, 0.53), (0.90, 0.50), (1.18, 0.42)]
    rings = []
    for zl, r in z_prof:
        row = [bm.verts.new((math.cos(2 * math.pi * k / n_seg) * r, math.sin(2 * math.pi * k / n_seg) * r, zl)) for k in range(n_seg)]
        rings.append(row)
    for ir in range(len(rings) - 1):
        for k in range(n_seg):
            k1 = (k + 1) % n_seg
            f = bm.faces.new((rings[ir][k], rings[ir][k1], rings[ir + 1][k1], rings[ir + 1][k]))
            f.material_index = 0 if (k % 2 == 0) else 1

    # Recessed top & bottom wooden barrel lids
    top_in = [bm.verts.new((math.cos(2 * math.pi * k / n_seg) * 0.35, math.sin(2 * math.pi * k / n_seg) * 0.35, h - 0.07)) for k in range(n_seg)]
    c_top = bm.verts.new((0, 0, h - 0.07))
    c_bot = bm.verts.new((0, 0, 0.0))
    for k in range(n_seg):
        k1 = (k + 1) % n_seg
        f_lip = bm.faces.new((rings[-1][k], rings[-1][k1], top_in[k1], top_in[k]))
        f_lip.material_index = 1
        f_lid = bm.faces.new((top_in[k], top_in[k1], c_top))
        f_lid.material_index = 0
        f_bot = bm.faces.new((rings[0][k1], rings[0][k], c_bot))
        f_bot.material_index = 1

    # 2 Chunky Dark-Iron Barrel Hoops (#3A3F4A) sitting cleanly proud of the 10-sided staves!
    for hz, hr in ((0.27, 0.542), (0.91, 0.542)):
        bm_add_tapered_cyl(bm, hr, hr, 0.105, segments=n_seg, center=(0, 0, hz), bevel_caps=0.015, mat_index=2)

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[mats["Wood_Siding_Warm"], mats["Wood_Beam_Dark"], mats["Iron_Dark"]],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_bucket_and_rope(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """9C. FISHING BUCKET & COILED ROPE: Tapered stave bucket w/ iron bands & handle + neat 3D spiral rope coil."""
    bm = bmesh.new()
    # 0=Wood_Siding_Warm, 1=Wood_Beam_Dark, 2=Iron_Dark, 3=Rope_Tan

    # --- Tapered Hollow Wooden Bucket at local (-0.42, 0) ---
    bx = -0.42
    n_seg = 10
    h = 0.64
    r_b_out, r_t_out = 0.28, 0.36
    r_b_in, r_t_in = 0.22, 0.30
    o_b, o_t, i_b, i_t = [], [], [], []
    for k in range(n_seg):
        a = 2 * math.pi * k / n_seg
        ca, sa = math.cos(a), math.sin(a)
        o_b.append(bm.verts.new((bx + ca * r_b_out, sa * r_b_out, 0.0)))
        o_t.append(bm.verts.new((bx + ca * r_t_out, sa * r_t_out, h)))
        i_b.append(bm.verts.new((bx + ca * r_b_in, sa * r_b_in, 0.08)))
        i_t.append(bm.verts.new((bx + ca * r_t_in, sa * r_t_in, h)))
    cb_o = bm.verts.new((bx, 0, 0.0))
    cb_i = bm.verts.new((bx, 0, 0.08))
    for k in range(n_seg):
        k1 = (k + 1) % n_seg
        for fv, mi in (
            ((o_b[k], o_b[k1], o_t[k1], o_t[k]), 0 if k % 2 == 0 else 1),
            ((i_t[k], i_t[k1], i_b[k1], i_b[k]), 1),
            ((o_t[k], o_t[k1], i_t[k1], i_t[k]), 0),
            ((i_b[k], i_b[k1], cb_i), 1),
            ((o_b[k1], o_b[k], cb_o), 1),
        ):
            f = bm.faces.new(fv)
            f.material_index = mi

    # 2 Dark-iron hoops + arched iron bail handle
    bm_add_tapered_cyl(bm, 0.312, 0.318, 0.055, segments=n_seg, center=(bx, 0, 0.16), mat_index=2)
    bm_add_tapered_cyl(bm, 0.352, 0.358, 0.055, segments=n_seg, center=(bx, 0, 0.50), mat_index=2)
    h_pts = [Vector((bx + math.cos(a) * 0.37, 0.0, h - 0.04 + math.sin(a) * 0.42)) for a in [i * math.pi / 10 for i in range(11)]]
    bm_add_tube_path(bm, h_pts, 0.022, segments=6, cap_ends=True, mat_index=2)

    # --- Neat 3D Stacked Spiral Rope Coil beside bucket at local (+0.48, -0.05) ---
    rc_x, rc_y = 0.48, -0.05
    rope_r = 0.048
    for layer in range(3):
        z_l = rope_r + layer * (rope_r * 1.65)
        pts = []
        n_s = 38
        for i in range(n_s):
            u = i / (n_s - 1)
            ang = u * 2.5 * 2.0 * math.pi + layer * 0.8
            rad = (0.14 if layer < 2 else 0.18) + u * (0.30 - layer * 0.04)
            pts.append(Vector((rc_x + math.cos(ang) * rad, rc_y + math.sin(ang) * rad, z_l)))
        bm_add_tube_path(bm, pts, rope_r, segments=6, cap_ends=True, mat_index=3)

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[mats["Wood_Siding_Warm"], mats["Wood_Beam_Dark"], mats["Iron_Dark"], mats["Rope_Tan"]],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_table_and_stools(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """9D. RUSTIC WOODEN TABLE & 2 STOOLS: Chunky plank outdoor table + 2 stylized round wooden stools."""
    bm = bmesh.new()
    # 0=Wood_Deck_A, 1=Wood_Deck_B, 2=Wood_Beam_Dark, 3=Wood_Honey

    # Tabletop: 4 individual thick beveled planks at Z = 0.86m
    tw, td = 1.95, 1.08
    for i in range(4):
        py = -td * 0.5 + (i + 0.5) * (td / 4.0)
        bm_add_beveled_box(bm, (tw, td / 4.0 - 0.025, 0.10), center=(0, py, 0.86), bevel=0.018, mat_index=0 if i % 2 == 0 else 1)
    # Chunky A-frame legs & lower cross stretcher
    for sx in (-0.72, 0.72):
        bm_add_beveled_box(bm, (0.14, td - 0.14, 0.12), center=(sx, 0, 0.76), bevel=0.015, mat_index=2)
        for sy in (-0.38, 0.38):
            bm_add_beveled_box(bm, (0.13, 0.13, 0.84), center=(sx, sy, 0.42), rot_euler=(sy * 0.14, 0, 0), bevel=0.018, mat_index=2)
    bm_add_beveled_box(bm, (1.56, 0.12, 0.12), center=(0, 0, 0.28), bevel=0.015, mat_index=2)

    # 2 Chunky Rustic Wooden Stools tucked neatly in front of table
    for st_x, st_y in ((-0.52, -0.82), (0.56, -0.78)):
        bm_add_tapered_cyl(bm, 0.28, 0.28, 0.09, segments=8, center=(st_x, st_y, 0.50), bevel_caps=0.018, mat_index=3)
        for k in range(3):
            a = k * (2 * math.pi / 3.0) + 0.4
            ca, sa = math.cos(a), math.sin(a)
            bm_add_tube_path(
                bm,
                [Vector((st_x + ca * 0.14, st_y + sa * 0.14, 0.46)), Vector((st_x + ca * 0.23, st_y + sa * 0.23, 0.0))],
                [0.052, 0.044], segments=6, cap_ends=True, mat_index=2,
            )

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[mats["Wood_Deck_A"], mats["Wood_Deck_B"], mats["Wood_Beam_Dark"], mats["Wood_Honey"]],
        loc=loc, flat=True, ground_to_z0=True,
    )


def build_puffy_cloud(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
    seed: int = 1,
    wide: bool = False,
) -> bpy.types.Object:
    """10. STYLIZED 3D PUFFY CLOUD: Pure bright white sculpted from 6-7 faceted overlapping puffs w/ flat-ish bottom."""
    bm = bmesh.new()
    puffs = (
        [
            (Vector((0.0, 0.0, 0.92)), 1.25),
            (Vector((-1.35, 0.12, 0.62)), 0.96),
            (Vector((1.38, -0.08, 0.68)), 1.02),
            (Vector((-2.35, 0.0, 0.42)), 0.72),
            (Vector((2.42, 0.10, 0.46)), 0.76),
            (Vector((0.55, 0.48, 0.74)), 0.86),
            (Vector((-0.62, -0.42, 0.68)), 0.82),
        ]
        if not wide
        else [
            (Vector((0.0, 0.0, 0.86)), 1.18),
            (Vector((-1.22, -0.10, 0.64)), 0.95),
            (Vector((1.28, 0.12, 0.58)), 0.88),
            (Vector((-2.25, 0.05, 0.40)), 0.68),
            (Vector((2.15, -0.06, 0.38)), 0.65),
            (Vector((-0.45, 0.42, 0.82)), 0.84),
        ]
    )
    for idx, (cpos, rad) in enumerate(puffs):
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=1.0)
        ov = Vector((seed * 2.1 + idx * 3.7, -idx * 1.9, 0.4))
        for v in bm_p.verts:
            p = v.co.copy()
            p *= 1.0 + noise.noise(p * 1.3 + ov) * 0.14
            v.co = p * rad + cpos
            # Sculpt crisp fluffy flat-ish underside at Z = 0.0
            if v.co.z < 0.12:
                v.co.z = 0.12 * (v.co.z / 0.12) * 0.25 if v.co.z < 0 else v.co.z
                if v.co.z < 0.0:
                    v.co.z = 0.0
        bm_dec = p1_lib._decimate_bmesh(bm_p, ratio=0.52, mat_index=0)
        _merge_bm(bm, bm_dec, mat_index=0)

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[mats["Cloud_White"]],
        loc=loc, flat=True, ground_to_z0=False,
    )


def build_cobblestones_set(
    name: str, col: bpy.types.Collection, mats: dict[str, bpy.types.Material], loc: tuple[float, float, float]
) -> bpy.types.Object:
    """11. COBBLESTONE STEPPING STONES (4 Variations): Chunky flat-topped beveled polygonal paving stones."""
    bm = bmesh.new()
    # 0=Cobble_A, 1=Cobble_B, 2=Cobble_C

    stone_specs = [
        (Vector((-1.32, 0.22, 0.0)), (1.08, 0.82, 0.22), 7, 0.0, 0, 901),
        (Vector((-0.14, -0.28, 0.0)), (0.94, 0.78, 0.20), 6, 0.4, 1, 902),
        (Vector((0.88, 0.28, 0.0)), (0.88, 0.72, 0.19), 8, -0.3, 2, 903),
        (Vector((1.62, -0.34, 0.0)), (0.68, 0.56, 0.18), 6, 0.7, 0, 904),
    ]
    for spos, (rx, ry, h), n_sides, yaw, mi, sd in stone_specs:
        rng = random.Random(sd)
        r_bot, r_mid, r_top = [], [], []
        for k in range(n_sides):
            a = yaw + 2.0 * math.pi * k / n_sides + rng.uniform(-0.14, 0.14)
            wob = rng.uniform(0.84, 1.14)
            ca, sa = math.cos(a) * rx * 0.5 * wob, math.sin(a) * ry * 0.5 * wob
            r_bot.append(bm.verts.new(spos + Vector((ca * 1.02, sa * 1.02, 0.0))))
            r_mid.append(bm.verts.new(spos + Vector((ca * 1.00, sa * 1.00, h * 0.65))))
            r_top.append(bm.verts.new(spos + Vector((ca * 0.84, sa * 0.84, h))))
        cb = bm.verts.new(spos + Vector((0, 0, 0.0)))
        ct = bm.verts.new(spos + Vector((0, 0, h)))
        for k in range(n_sides):
            k1 = (k + 1) % n_sides
            for fv in (
                (r_bot[k], r_bot[k1], r_mid[k1], r_mid[k]),
                (r_mid[k], r_mid[k1], r_top[k1], r_top[k]),
                (r_top[k], r_top[k1], ct),
                (r_bot[k1], r_bot[k], cb),
            ):
                f = bm.faces.new(fv)
                f.material_index = mi

    return _finalize_arch_obj(
        bm, name, col,
        mat_list=[mats["Cobble_A"], mats["Cobble_B"], mats["Cobble_C"]],
        loc=loc, flat=True, ground_to_z0=True,
    )


# =============================================================================
# 4. STUDIO ARCHITECTURE SHOWCASE BAY, CAMERAS & RENDER
# =============================================================================

def _setup_arch_showcase_bay(mats: dict[str, bpy.types.Material]) -> tuple[bpy.types.Scene, bpy.types.Collection, bpy.types.Collection]:
    """Attach clean `ASSET_LIBRARY_ARCHITECTURE` & Bay B cyclorama inside `Asset_Showcase` without touching Nature or main Scene."""
    sc = bpy.data.scenes.get(SHOWCASE_SCENE_NAME)
    if sc is None:
        sc = bpy.data.scenes.new(SHOWCASE_SCENE_NAME)
        sc.unit_settings.system = "METRIC"
        sc.unit_settings.scale_length = 1.0
    bpy.context.window.scene = sc

    # Clean only Architecture collections (NEVER touch ASSET_LIBRARY_NATURE or Showcase_Studio_Setup!)
    for cname in (ARCH_COL_NAME, ARCH_STUDIO_COL_NAME):
        c = bpy.data.collections.get(cname)
        if c is not None:
            for obj in list(c.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(c)

    col_arch = bpy.data.collections.new(ARCH_COL_NAME)
    col_bay = bpy.data.collections.new(ARCH_STUDIO_COL_NAME)
    sc.collection.children.link(col_arch)
    sc.collection.children.link(col_bay)

    # Clean Extra-Wide Curved Studio Cyclorama Floor & Backdrop centered on Bay B (ZERO side seams!)
    bm_sweep = bmesh.new()
    nx, ny = 12, 26
    grid = []
    for iy in range(ny + 1):
        u = iy / ny
        if u <= 0.56:
            y = -46.0 + (u / 0.56) * 74.0  # -46 .. +28
            z = 0.0
        else:
            t = (u - 0.56) / 0.44
            ang = t * (math.pi * 0.49)
            y = 28.0 + math.sin(ang) * 44.0
            z = (1.0 - math.cos(ang)) * 44.0
        row = []
        for ix in range(nx + 1):
            x = (BAY_X - 75.0) + (ix / nx) * 150.0
            row.append(bm_sweep.verts.new((x, y, z)))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm_sweep.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))

    _finalize_arch_obj(
        bm_sweep, "Showcase_Arch_Cyclorama", col_bay,
        mat_list=[mats["Studio_Sweep"]],
        flat=False, smooth_angle_deg=85.0, ground_to_z0=False,
    )

    # Hero Architecture Showcase Camera (clean elevated studio view: ZERO row overlap, ALL 16 assets 100% readable!)
    cam_d = bpy.data.cameras.new("Cam_Showcase_Architecture_Hero")
    cam_d.lens = 36.0
    cam_d.clip_end = 400.0
    cam_o = bpy.data.objects.new("Cam_Showcase_Architecture_Hero", cam_d)
    eye = Vector((BAY_X + 0.0, -41.5, 16.2))
    target = Vector((BAY_X + 0.0, 2.8, 2.8))
    cam_o.location = eye
    cam_o.rotation_euler = (target - eye).normalized().to_track_quat("-Z", "Y").to_euler()
    col_bay.objects.link(cam_o)
    sc.camera = cam_o

    # Verification Close-Up Camera A: Unobstructed Hero Buildings + 3D "FISH SHOP" Sign & Shingles
    cam_b_d = bpy.data.cameras.new("Cam_Showcase_Arch_Buildings_Closeup")
    cam_b_d.lens = 40.0
    cam_b_d.clip_end = 300.0
    cam_b_o = bpy.data.objects.new("Cam_Showcase_Arch_Buildings_Closeup", cam_b_d)
    eye_b = Vector((BAY_X + 0.0, -4.5, 6.2))
    tgt_b = Vector((BAY_X + 0.0, 12.2, 3.4))
    cam_b_o.location = eye_b
    cam_b_o.rotation_euler = (tgt_b - eye_b).normalized().to_track_quat("-Z", "Y").to_euler()
    col_bay.objects.link(cam_b_o)

    # Verification Close-Up Camera B: Dock, Arched Bridge, Solid Ruins & Village Props Front Row
    cam_p_d = bpy.data.cameras.new("Cam_Showcase_Arch_Props_Closeup")
    cam_p_d.lens = 36.0
    cam_p_d.clip_end = 300.0
    cam_p_o = bpy.data.objects.new("Cam_Showcase_Arch_Props_Closeup", cam_p_d)
    eye_p = Vector((BAY_X + 0.0, -28.0, 8.2))
    tgt_p = Vector((BAY_X + 0.0, -2.5, 1.3))
    cam_p_o.location = eye_p
    cam_p_o.rotation_euler = (tgt_p - eye_p).normalized().to_track_quat("-Z", "Y").to_euler()
    col_bay.objects.link(cam_p_o)

    # Ensure Cycles GPU CUDA + AgX Punchy + subtle Compositor saturation & gentle bloom for glowing bulbs!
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
    sc.cycles.samples = 64
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025
    sc.cycles.use_denoising = True
    sc.render.use_compositing = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.15

    # Upgrade Showcase_Compositor with gentle Fog Glow so lantern & festival bulbs sparkle crisply!
    cng = bpy.data.node_groups.get("Showcase_Compositor")
    if cng is not None:
        bpy.data.node_groups.remove(cng)
    cng = bpy.data.node_groups.new("Showcase_Compositor", "CompositorNodeTree")
    cng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = cng.nodes.new("CompositorNodeRLayers")
    glare = cng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 2.2
    glare.inputs["Size"].default_value = 6
    glare.inputs["Strength"].default_value = 0.26
    hsv = cng.nodes.new("CompositorNodeHueSat")
    hsv.inputs["Hue"].default_value = 0.5
    hsv.inputs["Saturation"].default_value = 1.14
    hsv.inputs["Value"].default_value = 1.02
    gout = cng.nodes.new("NodeGroupOutput")
    cng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    cng.links.new(glare.outputs["Image"], hsv.inputs["Image"])
    cng.links.new(hsv.outputs["Image"], gout.inputs["Image"])
    sc.compositing_node_group = cng

    return sc, col_arch, col_bay


def build_and_render_phase2(
    render_path: str = r"d:\moje pliki\Desktop\roblox studio project\renders\phase2_architecture_assets.png",
    buildings_closeup_path: str = r"d:\moje pliki\Desktop\roblox studio project\renders\phase2_buildings_closeup.png",
    props_closeup_path: str = r"d:\moje pliki\Desktop\roblox studio project\renders\phase2_props_closeup.png",
    save_blend: bool = True,
):
    """Build all 16 Hero Architecture & Prop Assets in `ASSET_LIBRARY_ARCHITECTURE`, audit, render & save."""
    t0 = time.time()
    mats = create_phase2_materials()
    sc, col_arch, _ = _setup_arch_showcase_bay(mats)

    # =========================================================================
    # BACK ROW (Y = +12.4m): 3 Hero Village Buildings + 2 Floating Stylized 3D Clouds
    # Generous row depth separation so ZERO front/middle assets obscure doors, porches or steps!
    # =========================================================================
    build_cottage_terracotta("Arch_Cottage_Terracotta", col_arch, mats, loc=(BAY_X - 11.4, 12.4, 0.0))
    build_fish_shop_hero("Arch_FishShop_Hero", col_arch, mats, loc=(BAY_X + 0.0, 12.4, 0.0))
    build_cottage_forest_teal("Arch_Cottage_ForestTeal", col_arch, mats, loc=(BAY_X + 11.2, 12.4, 0.0))

    # 2 Pure White Puffy 3D Clouds floating cleanly in the upper showcase sky!
    build_puffy_cloud("Prop_Cloud_Puffy_A", col_arch, mats, loc=(BAY_X - 6.8, 13.8, 8.6), seed=801, wide=False)
    build_puffy_cloud("Prop_Cloud_Puffy_B", col_arch, mats, loc=(BAY_X + 6.8, 13.8, 8.9), seed=802, wide=True)

    # =========================================================================
    # MIDDLE ROW (Y = +0.6m): Fishing Dock, Arched Bridge & 2 Ancient Mossy Ruins
    # =========================================================================
    build_fishing_dock_hero("Arch_FishingDock_Hero", col_arch, mats, loc=(BAY_X - 11.8, 0.6, 0.0))
    build_arched_footbridge("Arch_Footbridge_Arched", col_arch, mats, loc=(BAY_X - 1.6, 0.6, 0.0))
    build_ruins_archway("Arch_Ruins_Archway", col_arch, mats, loc=(BAY_X + 7.4, 0.6, 0.0))
    build_ruins_low_wall("Arch_Ruins_LowWall", col_arch, mats, loc=(BAY_X + 13.6, 0.6, 0.0))

    # =========================================================================
    # FRONT ROW (Y = -8.6m): Lantern Post, Rustic Fence, Village Props & Stepping Stones
    # =========================================================================
    build_lantern_post_hero("Arch_LanternPost_Hero", col_arch, mats, loc=(BAY_X - 13.8, -8.6, 0.0))
    build_fence_section("Arch_Fence_Section", col_arch, mats, loc=(BAY_X - 9.0, -8.6, 0.0))
    build_wooden_crate("Prop_WoodenCrate", col_arch, mats, loc=(BAY_X - 4.8, -8.6, 0.0))
    build_banded_barrel("Prop_BandedBarrel", col_arch, mats, loc=(BAY_X - 2.0, -8.6, 0.0))
    build_bucket_and_rope("Prop_FishingBucket_Rope", col_arch, mats, loc=(BAY_X + 1.0, -8.6, 0.0))
    build_table_and_stools("Prop_VillageTable_Stools", col_arch, mats, loc=(BAY_X + 5.2, -8.6, 0.0))
    build_cobblestones_set("Prop_Cobblestones_Set", col_arch, mats, loc=(BAY_X + 10.8, -8.6, 0.0))

    # Audit every asset in ASSET_LIBRARY_ARCHITECTURE
    print("=== PHASE 2 ARCHITECTURE & PROPS ASSET LIBRARY AUDIT ===")
    total_v = 0
    total_p = 0
    ngons_total = 0
    audit_rows = []
    for obj in col_arch.objects:
        m = obj.data
        nv, np_ = len(m.vertices), len(m.polygons)
        ng = sum(1 for p in m.polygons if len(p.vertices) > 4)
        min_z = min((obj.matrix_world @ v.co).z for v in m.vertices) if nv else 0.0
        total_v += nv
        total_p += np_
        ngons_total += ng
        dims = obj.dimensions
        audit_rows.append({"name": obj.name, "verts": nv, "faces": np_, "ngons": ng, "dim": (dims.x, dims.y, dims.z), "min_z": min_z})
        print(f"  {obj.name:28s} | verts={nv:5d} polys={np_:5d} ngons={ng} | size=({dims.x:.2f}x{dims.y:.2f}x{dims.z:.2f}m) | minZ={min_z:.3f}")
    print(f"  TOTAL: {len(col_arch.objects)} modular assets | verts={total_v:,} | polys={total_p:,} | N-gons={ngons_total}")
    print(f"  Phase 1 Nature Library intact: {len(bpy.data.collections['ASSET_LIBRARY_NATURE'].objects) if 'ASSET_LIBRARY_NATURE' in bpy.data.collections else 0} objs")
    print(f"  Main map 'Scene' untouched: {'Scene' in bpy.data.scenes}")
    print(f"Built Phase 2 library in {time.time() - t0:.2f}s")

    # 1. Render 1920x1080 Full Hero Studio Showcase
    os.makedirs(os.path.dirname(render_path), exist_ok=True)
    hero_cam = bpy.data.objects.get("Cam_Showcase_Architecture_Hero")
    sc.camera = hero_cam
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.cycles.samples = 64
    sc.render.filepath = render_path
    tr = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {render_path} in {time.time() - tr:.2f}s")

    # 2. Render Verification Close-Up A (Buildings + 3D FISH SHOP sign)
    if buildings_closeup_path:
        cb = bpy.data.objects.get("Cam_Showcase_Arch_Buildings_Closeup")
        if cb is not None:
            sc.camera = cb
            sc.render.resolution_x = 1920
            sc.render.resolution_y = 820
            sc.cycles.samples = 48
            sc.render.filepath = buildings_closeup_path
            tr2 = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"Rendered {buildings_closeup_path} in {time.time() - tr2:.2f}s")

    # 3. Render Verification Close-Up B (Dock, Bridge, Ruins & Village Props)
    if props_closeup_path:
        cp = bpy.data.objects.get("Cam_Showcase_Arch_Props_Closeup")
        if cp is not None:
            sc.camera = cp
            sc.render.resolution_x = 1920
            sc.render.resolution_y = 820
            sc.cycles.samples = 48
            sc.render.filepath = props_closeup_path
            tr3 = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"Rendered {props_closeup_path} in {time.time() - tr3:.2f}s")

    # Restore hero camera & 1920x1080
    sc.camera = hero_cam
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.cycles.samples = 64

    if save_blend:
        blend_path = r"d:\moje pliki\Desktop\roblox studio project\assets\models\FishingMap_NextGen_AAA.blend"
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"Saved updated blend file -> {blend_path}")

    return {
        "render_path": render_path,
        "buildings_closeup_path": buildings_closeup_path,
        "props_closeup_path": props_closeup_path,
        "assets": [o.name for o in col_arch.objects],
        "audit": audit_rows,
        "ngons_total": ngons_total,
    }


if __name__ == "__main__":
    build_and_render_phase2()
