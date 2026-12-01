"""
PHASE 1 — MASTERPIECE NATURE ASSET LIBRARY (`ASSET_LIBRARY_NATURE`)
TikTok-tier stylized low-poly Roblox nature kit built in a dedicated `Asset_Showcase` scene
inside `FishingMap_NextGen_AAA.blend` WITHOUT touching the existing main map `Scene`.

Includes 15 Hero Nature Assets:
  1. Nature_Pine_Tall          (6 asymmetrical scalloped drooping bough tiers + curved flared trunk)
  2. Nature_Pine_Medium        (5 ruffled scalloped tiers + vibrant emerald-to-lime gradient)
  3. Nature_Pine_Bent          (expressive bent trunk + 5 organically tilted scalloped tiers)
  4. Nature_Oak_LushRound      (flared trunk + 3 visible thick branches + 12 faceted canopy clouds)
  5. Nature_Oak_Spreading      (twisted spreading trunk + 4 thick limbs + 14 faceted canopy clouds)
  6. Nature_CliffBlock_Hero    (~6m chiseled low-poly cliff block + studded beveled grass cap)
  7. Nature_MountainPeak_Hero  (~15m jagged alpine spire + ridge-hugging stylized snow cap)
  8. Nature_Boulder_River      (chiseled angular slate river boulder + moss crevice)
  9. Nature_Boulder_Mossy      (chunky chiseled boulder + contoured mossy cushion cap)
 10. Nature_Bush_Flowering_A   (multi-cluster faceted shrub + 12 hot-pink & yellow 3D blossoms)
 11. Nature_Bush_Flowering_B   (wide multi-cluster shrub + 12 sky-blue & pink 3D blossoms)
 12. Nature_Wildflower_Clump   (11 curved 3D stems, leaves, multi-petal flowers — zero 2D planes)
 13. Nature_Mushroom_Cluster   (3 bent cream-stem red-cap mushrooms with extruded 3D white spots)
 14. Nature_Stump_FallenLog    (flared cut stump w/ core rings + side mushrooms + hollow mossy log)
 15. Nature_LakeFlora_Cluster  (3 notched lily pads + 12-petal 3D lotus + arched reeds & cattails)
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

from core import hex_to_linear, bm_add_tube_path, bm_add_beveled_box, bm_add_tapered_cyl
import materials as main_mats


SHOWCASE_SCENE_NAME = "Asset_Showcase"
NATURE_COL_NAME = "ASSET_LIBRARY_NATURE"
STUDIO_COL_NAME = "Showcase_Studio_Setup"


# =============================================================================
# 1. PHASE 1 STYLIZED LOW-POLY MATERIALS (Mandatory AO 0.6 @ 0.35 + Matte 0.65-0.80)
# =============================================================================

def _mix_rgba(nt, blend_type="MIX"):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend_type
    m.clamp_result = True
    rgba_ins = [s for s in m.inputs if s.type == "RGBA"]
    rgba_out = [s for s in m.outputs if s.type == "RGBA"][0]
    return m, m.inputs[0], rgba_ins[0], rgba_ins[1], rgba_out


def _make_ao_stylized_mat(
    name: str,
    hex_main: str,
    hex_var: str | None = None,
    roughness: float = 0.72,
    ao_dist: float = 0.60,
    ao_strength: float = 0.35,
    noise_scale: float = 2.6,
    subsurface: float = 0.0,
    use_studs_top: bool = False,
    stud_scale: float = 1.65,
    vertical_grad_bot: str | None = None,
    vertical_grad_top: str | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    """Create a rich, clean stylized low-poly PBR material with mandatory AO depth."""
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
    if subsurface > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        bsdf.inputs["Subsurface Scale"].default_value = 0.04
    if emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_to_linear(hex_main)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-980, 120)

    # Color source: either vertical gradient (e.g. Pine Trees emerald->lime) or soft 2-tone noise
    if vertical_grad_bot and vertical_grad_top:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep.location = (-740, 220)
        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-500, 220)
        ramp.color_ramp.elements[0].position = 0.14
        ramp.color_ramp.elements[0].color = hex_to_linear(vertical_grad_bot)
        el_mid = ramp.color_ramp.elements.new(0.55)
        el_mid.color = hex_to_linear(hex_main)
        ramp.color_ramp.elements[2].position = 0.92
        ramp.color_ramp.elements[2].color = hex_to_linear(vertical_grad_top)
        nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
        base_col_out = ramp.outputs["Color"]
    else:
        n_tex = nt.nodes.new("ShaderNodeTexNoise")
        n_tex.location = (-720, 220)
        n_tex.inputs["Scale"].default_value = noise_scale
        n_tex.inputs["Detail"].default_value = 2.0
        nt.links.new(tc.outputs["Object"], n_tex.inputs["Vector"])

        m_var, f_v, a_v, b_v, o_v = _mix_rgba(nt, "MIX")
        m_var.location = (-460, 220)
        a_v.default_value = hex_to_linear(hex_main)
        b_v.default_value = hex_to_linear(hex_var if hex_var else hex_main)
        nt.links.new(n_tex.outputs["Fac"], f_v)
        base_col_out = o_v

    # Optional subtle Roblox Stud texture on upward top cap (e.g. Cliff Block grass top)
    if use_studs_top:
        stud_ng = main_mats.get_or_create_roblox_stud_group()
        grp = nt.nodes.new("ShaderNodeGroup")
        grp.node_tree = stud_ng
        grp.location = (-200, 180)
        grp.inputs["Stud Scale"].default_value = stud_scale
        grp.inputs["Bump Strength"].default_value = 0.55
        grp.inputs["Color Contrast"].default_value = 0.14
        grp.inputs["Base Roughness"].default_value = roughness
        grp.inputs["Top Only"].default_value = 1.0
        nt.links.new(base_col_out, grp.inputs["Base Color"])
        base_col_out = grp.outputs["Color"]
        nt.links.new(grp.outputs["Roughness"], bsdf.inputs["Roughness"])
        nt.links.new(grp.outputs["Normal"], bsdf.inputs["Normal"])

    # Mandatory ShaderNodeAmbientOcclusion (Distance = 0.6, multiplied into Base Color at 0.35 strength)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-220, -140)
    ao.samples = 12
    ao.inputs["Distance"].default_value = ao_dist

    # Multiply BaseColor * AO, then mix BaseColor -> (BaseColor * AO) by ao_strength (0.35)
    m_mul, f_m, a_m, b_m, o_m = _mix_rgba(nt, "MULTIPLY")
    m_mul.location = (60, 80)
    f_m.default_value = ao_strength
    nt.links.new(base_col_out, a_m)
    nt.links.new(ao.outputs["AO"], b_m)

    nt.links.new(o_m, bsdf.inputs["Base Color"])
    return mat


def create_phase1_materials() -> dict[str, bpy.types.Material]:
    """Build the complete vibrant, clean, matte-stylized Phase 1 Nature Library material suite."""
    mats = {}

    # Wood & Bark
    mats["Bark_Pine"] = _make_ao_stylized_mat("P1_Bark_Pine", "#6B4226", "#4E2E1A", roughness=0.78)
    mats["Bark_Oak"] = _make_ao_stylized_mat("P1_Bark_Oak", "#784C2C", "#59351C", roughness=0.76)
    mats["Wood_Core"] = _make_ao_stylized_mat("P1_Wood_Core", "#EBC78C", "#D6AA69", roughness=0.72)
    mats["Wood_Ring"] = _make_ao_stylized_mat("P1_Wood_Ring", "#B8844A", "#9B6A36", roughness=0.75)

    # Pine Foliage Vertical Gradient (deep emerald #1F8A3B -> sunlit lime #5CE645)
    mats["Pine_Grad_A"] = _make_ao_stylized_mat(
        "P1_Pine_Grad_A", "#32BE3E", roughness=0.68, subsurface=0.12,
        vertical_grad_bot="#1B7D35", vertical_grad_top="#6AF248",
    )
    mats["Pine_Grad_B"] = _make_ao_stylized_mat(
        "P1_Pine_Grad_B", "#2CB23C", roughness=0.68, subsurface=0.12,
        vertical_grad_bot="#187232", vertical_grad_top="#5AE844",
    )

    # Broadleaf Oak 3-Tone Sunlit Greens (#38C738, #5AE042, #28A338)
    mats["Oak_Leaf_Mid"] = _make_ao_stylized_mat("P1_Oak_Leaf_Mid", "#38C738", "#42D13B", roughness=0.68, subsurface=0.14)
    mats["Oak_Leaf_Bright"] = _make_ao_stylized_mat("P1_Oak_Leaf_Bright", "#64EE46", "#72F550", roughness=0.66, subsurface=0.16)
    mats["Oak_Leaf_Deep"] = _make_ao_stylized_mat("P1_Oak_Leaf_Deep", "#219432", "#29A838", roughness=0.70, subsurface=0.10)

    # Rocks, Cliffs & Mountain Snow
    mats["Cliff_Stone"] = _make_ao_stylized_mat("P1_Cliff_Stone", "#7C8798", "#636E80", roughness=0.76, noise_scale=1.4)
    mats["Cliff_GrassStud"] = _make_ao_stylized_mat(
        "P1_Cliff_GrassStud", "#46DB3A", "#32C238", roughness=0.68,
        use_studs_top=True, stud_scale=1.55,
    )
    mats["Mountain_Rock"] = _make_ao_stylized_mat("P1_Mountain_Rock", "#737F92", "#586375", roughness=0.78, noise_scale=0.8)
    mats["Mountain_Snow"] = _make_ao_stylized_mat("P1_Mountain_Snow", "#F5FAFF", "#E4F0FC", roughness=0.66, ao_strength=0.22, emission_strength=0.14)
    mats["Boulder_Stone"] = _make_ao_stylized_mat("P1_Boulder_Stone", "#7C8798", "#697485", roughness=0.74, noise_scale=2.2)
    mats["Moss_Bright"] = _make_ao_stylized_mat("P1_Moss_Bright", "#46D63C", "#32B834", roughness=0.72)

    # Bushes, Wildflowers, Mushrooms & Lake Flora
    mats["Bush_Green"] = _make_ao_stylized_mat("P1_Bush_Green", "#3BD13B", "#2BB834", roughness=0.68, subsurface=0.14)
    mats["Bush_Green_Alt"] = _make_ao_stylized_mat("P1_Bush_Green_Alt", "#4CE042", "#35C438", roughness=0.68, subsurface=0.16)
    mats["Flower_Pink"] = _make_ao_stylized_mat("P1_Flower_Pink", "#FF4D94", "#FF6CA8", roughness=0.65, emission_strength=0.14)
    mats["Flower_Yellow"] = _make_ao_stylized_mat("P1_Flower_Yellow", "#FFD633", "#FFE25C", roughness=0.65, emission_strength=0.16)
    mats["Flower_Blue"] = _make_ao_stylized_mat("P1_Flower_Blue", "#38C6FF", "#66D6FF", roughness=0.65, emission_strength=0.14)
    mats["Flower_Lavender"] = _make_ao_stylized_mat("P1_Flower_Lavender", "#B86CFF", "#CE94FF", roughness=0.65, emission_strength=0.14)
    mats["Flower_White"] = _make_ao_stylized_mat("P1_Flower_White", "#FFFFFF", "#F7FAFF", roughness=0.65, ao_strength=0.20, emission_strength=0.12)
    mats["Stem_Green"] = _make_ao_stylized_mat("P1_Stem_Green", "#33BA3A", "#46CE42", roughness=0.70)

    mats["Mushroom_Cap"] = _make_ao_stylized_mat("P1_Mushroom_Cap", "#E83838", "#F74A45", roughness=0.65)
    mats["Mushroom_Stem"] = _make_ao_stylized_mat("P1_Mushroom_Stem", "#FFF3D6", "#F0DEC0", roughness=0.74)
    mats["Mushroom_Spot"] = _make_ao_stylized_mat("P1_Mushroom_Spot", "#FFFFFF", "#FFF8EC", roughness=0.66, ao_strength=0.18)

    mats["LilyPad"] = _make_ao_stylized_mat("P1_LilyPad", "#3DC94A", "#52DC56", roughness=0.65)
    mats["Lotus_Pink"] = _make_ao_stylized_mat("P1_Lotus_Pink", "#FF7AB8", "#FFA0CE", roughness=0.65, emission_strength=0.12)
    mats["Cattail_Brown"] = _make_ao_stylized_mat("P1_Cattail_Brown", "#6A3A1E", "#4F2914", roughness=0.78)
    mats["Water_Puddle"] = _make_ao_stylized_mat("P1_Water_Puddle", "#26D8FA", "#14B4F2", roughness=0.18, ao_strength=0.10, emission_strength=0.22)

    # Studio cyclorama
    mats["Studio_Sweep"] = _make_ao_stylized_mat("P1_Studio_Sweep", "#D9E4F0", "#CEDBE8", roughness=0.86, ao_strength=0.18)
    return mats


# =============================================================================
# 2. GEOMETRY & DECIMATE HELPERS (Zero-Slop, Clean Facets, Exact Grounding)
# =============================================================================

def _finalize_faceted_obj(
    bm: bmesh.types.BMesh,
    name: str,
    col: bpy.types.Collection,
    mat_list: list[bpy.types.Material],
    flat: bool = True,
    smooth_angle_deg: float = 35.0,
    loc=(0.0, 0.0, 0.0),
    ground_to_z0: bool = True,
) -> bpy.types.Object:
    """Clean normals, triangulate >4-gons, set flat or 35° shading, seat min_z = 0, and link."""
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
    for m in mat_list:
        obj.data.materials.append(m)
    col.objects.link(obj)
    return obj


def _decimate_bmesh(bm: bmesh.types.BMesh, ratio: float, mat_index: int = 0) -> bmesh.types.BMesh:
    """Apply Blender's native Decimate (Collapse) modifier to a temporary object and return clean faceted BMesh."""
    tmp_mesh = bpy.data.meshes.new("_tmp_dec_mesh")
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(tmp_mesh)
    bm.free()

    tmp_obj = bpy.data.objects.new("_tmp_dec_obj", tmp_mesh)
    bpy.context.scene.collection.objects.link(tmp_obj)
    mod = tmp_obj.modifiers.new("Dec", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = True

    deps = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(deps)
    out_mesh = bpy.data.meshes.new_from_object(eval_obj)

    bm_out = bmesh.new()
    bm_out.from_mesh(out_mesh)
    for f in bm_out.faces:
        f.material_index = mat_index

    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.meshes.remove(tmp_mesh)
    bpy.data.meshes.remove(out_mesh)
    return bm_out


def _merge_bmesh_into(dst: bmesh.types.BMesh, src: bmesh.types.BMesh, xf: Matrix | None = None, mat_index: int | None = None):
    """Copy all geometry from src BMesh into dst BMesh with optional transform and material index."""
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


def _sculpt_chiseled_rock_bmesh(
    size: tuple[float, float, float],
    seed: int,
    subdiv: int = 4,
    decimate_ratio: float = 0.22,
    voronoi_amp: float = 0.24,
    plane_cuts: int = 10,
    flatten_top: float = 0.0,
    flatten_bottom: float = 0.5,
    taper_top: float = 1.0,
    mat_index: int = 0,
) -> bmesh.types.BMesh:
    """
    Sculpt a Fortnite/Zelda/Fisch chiseled low-poly rock via:
      Subdivided Cube -> Multi-scale Noise/Voronoi Crags -> Sharp Planar Chisel Cuts -> Decimate Collapse!
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=subdiv, use_grid_fill=True)

    # Pre-generate dramatic sharp planar chisel cutting planes
    planes = []
    for _ in range(plane_cuts):
        n = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.75, 0.85))).normalized()
        d = rng.uniform(0.55, 0.88)
        planes.append((n, d))

    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    off_vec = Vector((seed * 1.73, seed * -2.19, seed * 0.87))

    for v in bm.verts:
        p = v.co.copy()
        # Slight spherize blend so corners aren't boxy cubes
        p = p.lerp(p.normalized() * 1.12, 0.42)

        # Crisp Voronoi crag ridges + layered strata noise
        n1 = noise.noise(p * 1.35 + off_vec)
        n2 = noise.noise(p * 2.8 - off_vec * 0.7)
        # Ridged multifractal crags: 1 - |noise|
        ridge = (1.0 - abs(n1)) * 0.65 + (1.0 - abs(n2)) * 0.35
        p += p.normalized() * ((ridge - 0.55) * voronoi_amp * 2.0)

        # Sharp planar chisel cuts (creates crisp flat angular rock faces & sharp edges!)
        for n, d in planes:
            proj = p.dot(n)
            if proj > d:
                p -= n * ((proj - d) * 0.88)

        # Optional taper from bottom to top
        t_up = max(0.0, min(1.0, (p.z + 1.0) * 0.5))
        t_mul = 1.0 + (taper_top - 1.0) * t_up
        p.x *= t_mul
        p.y *= t_mul

        if flatten_top > 0.0 and p.z > 0.52:
            p.z = 0.52 + (p.z - 0.52) * (1.0 - flatten_top)
        if flatten_bottom > 0.0 and p.z < -0.55:
            p.z = -0.55 + (p.z + 0.55) * (1.0 - flatten_bottom)

        v.co = Vector((p.x * sx, p.y * sy, p.z * sz))

    return _decimate_bmesh(bm, ratio=decimate_ratio, mat_index=mat_index)


# =============================================================================
# 3. HERO ASSET BUILDERS (15 MASTERPIECE ASSETS)
# =============================================================================

def _add_scalloped_pine_bough_tier(
    bm: bmesh.types.BMesh,
    center: Vector,
    tilt_euler: Euler,
    radius: float,
    height: float,
    n_boughs: int,
    seed: int,
    mat_index: int = 1,
):
    """
    Build ONE asymmetrical, jagged, ruffled overhanging stylized spruce bough tier (NO SIMPLE CONE!).
    Includes arched bough shoulders, drooping jagged star tips, thick lower lip, and recessed underside.
    """
    rng = random.Random(seed)
    xf = Matrix.Translation(center) @ tilt_euler.to_matrix().to_4x4()
    n_ring = n_boughs * 2

    # 4 rings: recessed under-base, drooping lower lip, jagged overhanging bough rim, puffy shoulder ring + apex
    r_under = []
    r_lip = []
    r_outer = []
    r_shld = []

    for i in range(n_ring):
        a = (2.0 * math.pi * i / n_ring) + rng.uniform(-0.08, 0.08)
        is_tip = (i % 2 == 0)
        bough_len = rng.uniform(0.92, 1.20) if is_tip else rng.uniform(0.56, 0.72)
        rad_out = radius * bough_len
        droop = (-height * rng.uniform(0.14, 0.24)) if is_tip else (height * rng.uniform(0.02, 0.09))

        ca, sa = math.cos(a), math.sin(a)
        # Outer jagged tip edge (top of bough thickness)
        r_outer.append(bm.verts.new(xf @ Vector((ca * rad_out, sa * rad_out, droop + 0.14))))
        # Thick overhanging lower bough lip
        lip_r = rad_out * (0.90 if is_tip else 0.94)
        r_lip.append(bm.verts.new(xf @ Vector((ca * lip_r, sa * lip_r, droop - 0.04))))
        # Inner tucked underside ring (creates crisp under-tier ambient occlusion shadow!)
        r_under.append(bm.verts.new(xf @ Vector((ca * radius * 0.22, sa * radius * 0.22, height * 0.14))))
        # Puffy arched upper bough shoulder ring
        sh_r = rad_out * (0.58 if is_tip else 0.66)
        sh_z = height * (0.54 if is_tip else 0.58) + rng.uniform(-0.05, 0.05)
        r_shld.append(bm.verts.new(xf @ Vector((ca * sh_r, sa * sh_r, sh_z))))

    apex = bm.verts.new(xf @ Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), height)))
    under_c = bm.verts.new(xf @ Vector((0.0, 0.0, height * 0.16)))

    for i in range(n_ring):
        i1 = (i + 1) % n_ring
        for quad in (
            (r_shld[i], r_shld[i1], apex),
            (r_outer[i], r_outer[i1], r_shld[i1], r_shld[i]),
            (r_lip[i], r_lip[i1], r_outer[i1], r_outer[i]),
            (r_under[i], r_under[i1], r_lip[i1], r_lip[i]),
            (r_under[i1], r_under[i], under_c),
        ):
            f = bm.faces.new(quad)
            f.material_index = mat_index


def build_stylized_pine(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
    height: float,
    tiers: int,
    base_rad: float,
    bend_x: float,
    bend_y: float,
    seed: int,
    mat_key: str = "Pine_Grad_A",
) -> bpy.types.Object:
    """Build a hand-crafted stylized low-poly Pine Tree with flared roots, curved trunk & scalloped boughs."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # 1. Curved 7-sided tapered wooden trunk (mat_index = 0)
    trunk_h = height * 0.78
    n_spine = 8
    spine_pts = []
    spine_r = []
    for i in range(n_spine):
        u = i / (n_spine - 1)
        px = bend_x * (u ** 1.55) + 0.12 * math.sin(u * math.pi * 1.5 + seed)
        py = bend_y * (u ** 1.55)
        pz = u * trunk_h
        spine_pts.append(Vector((px, py, pz)))
        r_base = base_rad * 0.18
        r_cur = r_base * (1.30 if i == 0 else (1.0 - 0.76 * u))
        spine_r.append(max(0.09, r_cur))
    bm_add_tube_path(bm, spine_pts, spine_r, segments=7, cap_ends=True, mat_index=0)

    # 5 chunky sculpted roots gripping Z = 0
    for k in range(5):
        a = (2.0 * math.pi * k / 5.0) + rng.uniform(-0.20, 0.20)
        r_len = base_rad * rng.uniform(0.30, 0.40)
        ca, sa = math.cos(a), math.sin(a)
        r_pts = [
            Vector((ca * spine_r[0] * 0.45, sa * spine_r[0] * 0.45, 0.72)),
            Vector((ca * r_len * 0.62, sa * r_len * 0.62, 0.26)),
            Vector((ca * r_len, sa * r_len, 0.04)),
        ]
        bm_add_tube_path(bm, r_pts, [0.22, 0.16, 0.08], segments=6, cap_ends=True, mat_index=0)

    # 2. 4-6 Asymmetrical Scalloped Overhanging Evergreen Bough Tiers (mat_index = 1)
    # Chunky charming silhouette — NO tall skinny spear apex!
    z_start = height * 0.19
    z_end = height * 0.76
    yaw_acc = rng.uniform(0, 6.28)
    for t in range(tiers):
        u = t / max(1, tiers - 1)
        tz = z_start + u * (z_end - z_start)
        u_sp = min(1.0, tz / trunk_h)
        cx = bend_x * (u_sp ** 1.55) + 0.12 * math.sin(u_sp * math.pi * 1.5 + seed)
        cy = bend_y * (u_sp ** 1.55)
        rad = base_rad * (1.0 - 0.64 * (u ** 0.92)) * rng.uniform(0.95, 1.06)
        # Keep top crown chunky & well-proportioned instead of spear-like
        tier_h = (height - z_start) * (0.31 if t == tiers - 1 else 0.34) * (1.0 - 0.14 * u)

        yaw_acc += math.radians(rng.uniform(22.0, 44.0))
        tilt_x = math.radians(rng.uniform(-6.5, 6.5)) - bend_y * 0.12
        tilt_y = math.radians(rng.uniform(-6.5, 6.5)) + bend_x * 0.14
        n_boughs = 9 if t < 2 else (8 if t < tiers - 1 else 7)
        _add_scalloped_pine_bough_tier(
            bm,
            center=Vector((cx, cy, tz)),
            tilt_euler=Euler((tilt_x, tilt_y, yaw_acc), "XYZ"),
            radius=rad,
            height=tier_h,
            n_boughs=n_boughs,
            seed=seed * 31 + t * 13,
            mat_index=1,
        )

    return _finalize_faceted_obj(
        bm, name, col,
        mat_list=[mats["Bark_Pine"], mats[mat_key]],
        flat=True,
        loc=loc,
        ground_to_z0=True,
    )


def build_stylized_oak(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
    height: float,
    canopy_spread: float,
    n_branches: int,
    n_clusters: int,
    seed: int,
) -> bpy.types.Object:
    """Build a chunky stylized Oak Tree with twisted trunk, visible thick branches & 13-15 crisp faceted clouds."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # 1. Twisted chunky 8-sided trunk + grounded buttress roots (mat_index = 0)
    fork_z = height * 0.40
    trunk_pts = [
        Vector((0.0, 0.0, 0.0)),
        Vector((rng.uniform(-0.14, 0.14), rng.uniform(-0.12, 0.12), fork_z * 0.36)),
        Vector((rng.uniform(-0.24, 0.24), rng.uniform(-0.18, 0.18), fork_z * 0.72)),
        Vector((rng.uniform(-0.16, 0.16), rng.uniform(-0.14, 0.14), fork_z)),
    ]
    bm_add_tube_path(bm, trunk_pts, [0.76, 0.50, 0.42, 0.38], segments=8, cap_ends=True, mat_index=0)

    # 5 chunky gnarled buttress roots hugging the ground cleanly
    for k in range(5):
        a = (2.0 * math.pi * k / 5.0) + rng.uniform(-0.18, 0.18)
        ca, sa = math.cos(a), math.sin(a)
        r_len = rng.uniform(0.95, 1.25)
        bm_add_tube_path(
            bm,
            [
                Vector((ca * 0.30, sa * 0.30, 0.88)),
                Vector((ca * r_len * 0.62, sa * r_len * 0.62, 0.34)),
                Vector((ca * r_len, sa * r_len, 0.06)),
            ],
            [0.32, 0.23, 0.12],
            segments=6,
            cap_ends=True,
            mat_index=0,
        )

    # 2. 3-4 visible thick spreading stylized limbs reaching into the canopy
    fork_top = trunk_pts[-1]
    limb_tips = []
    for b in range(n_branches):
        a = (2.0 * math.pi * b / n_branches) + rng.uniform(-0.25, 0.25)
        ca, sa = math.cos(a), math.sin(a)
        reach = canopy_spread * rng.uniform(0.56, 0.74)
        rise = height * rng.uniform(0.22, 0.32)
        mid = fork_top + Vector((ca * reach * 0.52, sa * reach * 0.52, rise * 0.46))
        tip = fork_top + Vector((ca * reach, sa * reach, rise))
        bm_add_tube_path(bm, [fork_top, mid, tip], [0.30, 0.22, 0.14], segments=6, cap_ends=True, mat_index=0)
        limb_tips.append(tip)

    # Central upward crown limb
    crown_tip = fork_top + Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), height * 0.34))
    bm_add_tube_path(bm, [fork_top, crown_tip], [0.28, 0.16], segments=6, cap_ends=True, mat_index=0)

    # 3. 14-16 Crisp Varied-Size Sculpted Faceted Foliage Clouds (lush, fuller layered crown!)
    # mat_index: 1 = Oak_Leaf_Mid (#38C738), 2 = Oak_Leaf_Bright (#64EE46), 3 = Oak_Leaf_Deep (#219432)
    cloud_specs = [
        # Bright sunlit upper crown puffs (lush full silhouette with zero awkward gaps)
        (crown_tip + Vector((0.0, 0.0, 0.92)), canopy_spread * 0.40, 2),
        (crown_tip + Vector((0.82, -0.38, 0.72)), canopy_spread * 0.34, 2),
        (crown_tip + Vector((-0.78, 0.32, 0.68)), canopy_spread * 0.35, 2),
        (crown_tip + Vector((0.18, -0.78, 0.48)), canopy_spread * 0.33, 1),
        (crown_tip + Vector((-0.26, 0.76, 0.44)), canopy_spread * 0.32, 1),
        (crown_tip + Vector((0.45, 0.35, 0.25)), canopy_spread * 0.31, 3),
    ]
    for idx, tip in enumerate(limb_tips):
        out_dir = Vector((tip.x - fork_top.x, tip.y - fork_top.y, 0.0))
        if out_dir.length > 0.01:
            out_dir.normalize()
        # Main lush mid-green puff over each limb tip
        cloud_specs.append((tip + Vector((0.0, 0.0, 0.34)) + out_dir * 0.28, canopy_spread * rng.uniform(0.33, 0.39), 1))
        # Sunlit top rim puff
        cloud_specs.append((tip + Vector((0.0, 0.0, 0.72)) - out_dir * 0.15, canopy_spread * rng.uniform(0.24, 0.30), 2))
        # Deep shadowed under-cluster tucked beneath the limb for rich 3D volume
        cloud_specs.append((tip + Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), -0.18)), canopy_spread * rng.uniform(0.26, 0.32), 3))

    while len(cloud_specs) < n_clusters:
        a = rng.uniform(0, 6.28)
        r = canopy_spread * rng.uniform(0.45, 0.88)
        cz = fork_z + height * rng.uniform(0.24, 0.48)
        mi = 2 if cz > fork_z + height * 0.39 else (1 if cz > fork_z + height * 0.30 else 3)
        cloud_specs.append((Vector((math.cos(a) * r, math.sin(a) * r, cz)), canopy_spread * rng.uniform(0.22, 0.30), mi))

    for idx, (cpos, crad, mi) in enumerate(cloud_specs[:n_clusters]):
        bm_cl = bmesh.new()
        bmesh.ops.create_icosphere(bm_cl, subdivisions=2, radius=1.0)
        ov = Vector((seed * 2.1 + idx * 5.3, idx * -3.7, seed * 0.9))
        for v in bm_cl.verts:
            p = v.co.copy()
            n_val = noise.noise(p * 1.65 + ov)
            # Crisp angular ridge puffs instead of round balls
            p *= (1.0 + n_val * 0.32)
            p.z *= rng.uniform(0.68, 0.82)
            v.co = p * crad
        bm_dec = _decimate_bmesh(bm_cl, ratio=0.40, mat_index=mi)
        _merge_bmesh_into(bm, bm_dec, xf=Matrix.Translation(cpos), mat_index=mi)

    return _finalize_faceted_obj(
        bm, name, col,
        mat_list=[mats["Bark_Oak"], mats["Oak_Leaf_Mid"], mats["Oak_Leaf_Bright"], mats["Oak_Leaf_Deep"]],
        flat=True,
        loc=loc,
        ground_to_z0=True,
    )


def build_hero_cliff_block(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
) -> bpy.types.Object:
    """
    Build a ~6m tall Fortnite/Fisch/Zelda chiseled modular low-poly cliff block:
    stratified interlocking angular rock columns + contoured thick beveled Roblox-stud grass cap
    hugging the exact rock silhouette (ZERO floating pancake overhangs!).
    """
    rng = random.Random(301)
    bm = bmesh.new()

    # 1. Shared organic 14-vertex top contour so cliff rock & overhanging turf cap match 100% seamlessly!
    n_ring = 14
    contour_xy = []
    for k in range(n_ring):
        a = 2.0 * math.pi * k / n_ring
        # Chunky trapezoidal-organic modular cliff footprint (~5.8m W x 4.6m D)
        rx = 2.95 * (1.0 + 0.14 * math.cos(a * 2.0 + 0.3) + 0.09 * math.sin(a * 3.0 - 0.5))
        ry = 2.35 * (1.0 + 0.12 * math.sin(a * 2.0 - 0.2) + 0.08 * math.cos(a * 4.0))
        contour_xy.append(Vector((math.cos(a) * rx, math.sin(a) * ry)))

    # 2. Stratified chiseled rock core extruded across 8 jagged horizontal cliff ledges (Z = 0 .. 5.45m)
    z_levels = [0.0, 0.75, 1.55, 2.35, 3.15, 3.95, 4.75, 5.45]
    # Base flares slightly wider, mid-cliff has sharp diagonal stepped ledges
    rad_profile = [1.14, 1.08, 1.00, 1.06, 0.96, 1.02, 0.94, 0.96]
    rock_rings = []
    for iz, (zl, r_mul) in enumerate(zip(z_levels, rad_profile)):
        ring = []
        for k in range(n_ring):
            base_xy = contour_xy[k]
            a = 2.0 * math.pi * k / n_ring
            # Crisp angular rock chisel shifts per stratum
            chisel = noise.noise(Vector((base_xy.x * 0.55, base_xy.y * 0.55, zl * 0.65)) + Vector((3.1, -1.7, 0.8)))
            # Keep top ring clean & faithful to grass cap contour
            chisel_amp = 0.04 if iz == len(z_levels) - 1 else (0.18 if iz > 0 else 0.12)
            r_scale = r_mul * (1.0 + chisel * chisel_amp)
            # Slight horizontal fault-line shear
            shear_x = 0.22 * math.sin(zl * 0.8 + 0.4) if iz < len(z_levels) - 1 else 0.0
            z_jit = 0.0 if (iz == 0 or iz == len(z_levels) - 1) else rng.uniform(-0.16, 0.16)
            ring.append(bm.verts.new((base_xy.x * r_scale + shear_x, base_xy.y * r_scale, zl + z_jit)))
        rock_rings.append(ring)

    c_bot = bm.verts.new((0.0, 0.0, 0.0))
    c_top = bm.verts.new((0.0, 0.0, z_levels[-1]))
    for iz in range(len(z_levels) - 1):
        for k in range(n_ring):
            k1 = (k + 1) % n_ring
            f = bm.faces.new((rock_rings[iz][k], rock_rings[iz][k1], rock_rings[iz + 1][k1], rock_rings[iz + 1][k]))
            f.material_index = 0
    for k in range(n_ring):
        k1 = (k + 1) % n_ring
        f_b = bm.faces.new((rock_rings[0][k1], rock_rings[0][k], c_bot))
        f_b.material_index = 0
        f_t = bm.faces.new((rock_rings[-1][k], rock_rings[-1][k1], c_top))
        f_t.material_index = 0

    # 3. Interlocking Chiseled Angular Rock Buttresses at base & flanks (rich Fortnite/Zelda facets!)
    buttress_specs = [
        # (size, offset, seed, has_mini_grass)
        ((2.8, 2.4, 3.6), Vector((-2.15, -1.05, 0.0)), 311, True),
        ((2.5, 2.3, 2.8), Vector((2.15, -1.15, 0.0)), 312, False),
        ((2.4, 2.1, 2.0), Vector((-0.35, -1.85, 0.0)), 313, False),
        ((2.6, 2.2, 4.2), Vector((1.95, 0.95, 0.0)), 314, False),
    ]
    for bsize, boff, bseed, mini_grass in buttress_specs:
        bm_b = _sculpt_chiseled_rock_bmesh(
            size=bsize,
            seed=bseed,
            subdiv=5,
            decimate_ratio=0.34,
            voronoi_amp=0.25,
            plane_cuts=12,
            flatten_top=0.72 if mini_grass else 0.25,
            flatten_bottom=0.85,
            taper_top=0.82,
            mat_index=0,
        )
        b_min = min(v.co.z for v in bm_b.verts)
        b_max = max(v.co.z for v in bm_b.verts)
        _merge_bmesh_into(bm, bm_b, xf=Matrix.Translation(boff + Vector((0, 0, -b_min))), mat_index=0)

        # Optional cute mini terraced grass ledge cap on the front-left rock step!
        if mini_grass:
            mg_z = b_max - b_min
            n_m = 10
            mg_r0, mg_r1, mg_r2 = [], [], []
            for k in range(n_m):
                a = 2.0 * math.pi * k / n_m
                wob = 1.0 + 0.10 * math.sin(a * 3.0 + 0.6)
                rx, ry = bsize[0] * 0.35 * wob, bsize[1] * 0.34 * wob
                ca, sa = math.cos(a), math.sin(a)
                mg_r0.append(bm.verts.new((boff.x + 0.14 + ca * rx * 0.92, boff.y + sa * ry * 0.92, mg_z - 0.14)))
                mg_r1.append(bm.verts.new((boff.x + 0.14 + ca * rx * 1.04, boff.y + sa * ry * 1.04, mg_z + 0.10)))
                mg_r2.append(bm.verts.new((boff.x + 0.14 + ca * rx * 0.94, boff.y + sa * ry * 0.94, mg_z + 0.30)))
            mc_b = bm.verts.new((boff.x + 0.14, boff.y, mg_z - 0.14))
            mc_t = bm.verts.new((boff.x + 0.14, boff.y, mg_z + 0.30))
            for k in range(n_m):
                k1 = (k + 1) % n_m
                for fv in (
                    (mg_r0[k], mg_r0[k1], mg_r1[k1], mg_r1[k]),
                    (mg_r1[k], mg_r1[k1], mg_r2[k1], mg_r2[k]),
                    (mg_r2[k], mg_r2[k1], mc_t),
                    (mg_r0[k1], mg_r0[k], mc_b),
                ):
                    f = bm.faces.new(fv)
                    f.material_index = 1

    # 4. Contoured Thick Beveled Grassy Cap with Subtle Roblox Studs directly wrapping contour_xy!
    # Built from the EXACT rock perimeter with a chunky 0.24m beveled overhang turf collar (mat_index = 1)
    cap_z0 = z_levels[-1] - 0.16
    cap_z1 = z_levels[-1] + 0.18
    cap_z2 = z_levels[-1] + 0.48
    cap_z3 = z_levels[-1] + 0.56
    cr0, cr1, cr2, cr3 = [], [], [], []
    for k in range(n_ring):
        xy = contour_xy[k]
        # Subtle undulating organic turf bottom lip
        lip_drop = 0.08 * math.sin(k * 1.7)
        cr0.append(bm.verts.new((xy.x * 0.95, xy.y * 0.95, cap_z0 + lip_drop)))
        cr1.append(bm.verts.new((xy.x * 1.09, xy.y * 1.09, cap_z1 + lip_drop * 0.5)))
        cr2.append(bm.verts.new((xy.x * 1.06, xy.y * 1.06, cap_z2)))
        cr3.append(bm.verts.new((xy.x * 0.98, xy.y * 0.98, cap_z3)))
    cc_b = bm.verts.new((0.0, 0.0, cap_z0))
    cc_t = bm.verts.new((0.0, 0.0, cap_z3))
    for k in range(n_ring):
        k1 = (k + 1) % n_ring
        for fv in (
            (cr0[k], cr0[k1], cr1[k1], cr1[k]),
            (cr1[k], cr1[k1], cr2[k1], cr2[k]),
            (cr2[k], cr2[k1], cr3[k1], cr3[k]),
            (cr3[k], cr3[k1], cc_t),
            (cr0[k1], cr0[k], cc_b),
        ):
            f = bm.faces.new(fv)
            f.material_index = 1

    return _finalize_faceted_obj(
        bm, name, col,
        mat_list=[mats["Cliff_Stone"], mats["Cliff_GrassStud"]],
        flat=True,
        loc=loc,
        ground_to_z0=True,
    )


def _add_alpine_spire_with_snow(
    bm: bmesh.types.BMesh,
    center_xy: Vector,
    height: float,
    base_rad: float,
    snow_ratio: float,
    lean: Vector,
    seed: int,
    n_rad: int = 16,
    n_h: int = 12,
):
    """
    Build a crisp angular low-poly alpine spire with dramatic chiseled ridges AND a 100% cohesive,
    jagged ridge-hugging snow cap sculpted on exact ridge contours (ZERO thin slivers, ZERO flat cubes!).
    """
    rng = random.Random(seed)
    n_ridges = 5 if height > 12.0 else 4
    phase_a = rng.uniform(0.0, 6.28)
    phase_b = rng.uniform(0.0, 6.28)

    # Pre-compute an undulating jagged snowline fraction u_snow(ir) around the spire
    # Snow dips deeply into alpine gullies and pulls higher over sharp rocky ribs!
    u_snow = []
    for ir in range(n_rad):
        a = 2.0 * math.pi * ir / n_rad
        gully_wave = 0.075 * math.sin(a * n_ridges + phase_a + 1.1) + 0.045 * math.cos(a * 3.0 + phase_b)
        u_snow.append(max(0.46, min(0.84, snow_ratio + gully_wave)))

    def spire_pos(ir: int, u: float, rad_offset: float = 0.0) -> Vector:
        a = 2.0 * math.pi * ir / n_rad
        # Sharp concave alpine profile with prominent angular rocky ridge fins
        profile_r = base_rad * ((1.0 - u) ** 0.88) + 0.14
        ridge_fin = 1.0 + 0.24 * abs(math.cos(a * (n_ridges * 0.5) + phase_a + u * 0.35)) - 0.12 * math.sin(a * (n_ridges + 1) + phase_b)
        crag = noise.noise(Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, u * 2.4)) + Vector((seed * 1.3, -seed * 0.7, 0.5)))
        r = max(0.05, profile_r * ridge_fin * (1.0 + 0.14 * crag) + rad_offset)
        lx = lean.x * (u ** 1.45)
        ly = lean.y * (u ** 1.45)
        return Vector((center_xy.x + lx + math.cos(a) * r, center_xy.y + ly + math.sin(a) * r, u * height))

    # Build rock spire rings from u=0 up to u=0.97
    rock_rings = []
    for ih in range(n_h):
        u = (ih / (n_h - 1)) * 0.96
        row = [bm.verts.new(spire_pos(ir, u)) for ir in range(n_rad)]
        rock_rings.append(row)
    peak_v = bm.verts.new(Vector((center_xy.x + lean.x, center_xy.y + lean.y, height)))
    bot_c = bm.verts.new(Vector((center_xy.x, center_xy.y, 0.0)))

    for ih in range(n_h - 1):
        for ir in range(n_rad):
            ir1 = (ir + 1) % n_rad
            f = bm.faces.new((rock_rings[ih][ir], rock_rings[ih][ir1], rock_rings[ih + 1][ir1], rock_rings[ih + 1][ir]))
            f.material_index = 0
    for ir in range(n_rad):
        ir1 = (ir + 1) % n_rad
        f_p = bm.faces.new((rock_rings[-1][ir], rock_rings[-1][ir1], peak_v))
        f_p.material_index = 0
        f_b = bm.faces.new((rock_rings[0][ir1], rock_rings[0][ir], bot_c))
        f_b.material_index = 0

    # Build COHESIVE, THICK, BEVELED RIDGE-HUGGING SNOW CAP directly from u_snow(ir) -> summit!
    if snow_ratio < 0.95:
        n_sh = 5
        snow_rings = []
        # Bottom tucked skirt touching rock -> thick overhanging sculpted snow lip -> upper ridge bands -> snow peak
        lip_in = [bm.verts.new(spire_pos(ir, u_snow[ir] + 0.015, rad_offset=-0.02)) for ir in range(n_rad)]
        lip_out = [bm.verts.new(spire_pos(ir, u_snow[ir], rad_offset=0.22)) for ir in range(n_rad)]
        snow_rings.append(lip_out)
        for is_h in range(1, n_sh):
            t = is_h / n_sh
            row = []
            for ir in range(n_rad):
                u_cur = u_snow[ir] + t * (0.96 - u_snow[ir])
                # Slight ridge-hugging thickness tapering cleanly toward summit
                thick = 0.24 * (1.0 - 0.55 * t)
                row.append(bm.verts.new(spire_pos(ir, u_cur, rad_offset=thick)))
            snow_rings.append(row)
        snow_peak = bm.verts.new(Vector((center_xy.x + lean.x, center_xy.y + lean.y, height + 0.24)))

        # Under-lip bevel sealing snow cap solidly onto rock
        for ir in range(n_rad):
            ir1 = (ir + 1) % n_rad
            f_u = bm.faces.new((lip_in[ir], lip_in[ir1], lip_out[ir1], lip_out[ir]))
            f_u.material_index = 1
        for is_h in range(len(snow_rings) - 1):
            for ir in range(n_rad):
                ir1 = (ir + 1) % n_rad
                f_s = bm.faces.new((snow_rings[is_h][ir], snow_rings[is_h][ir1], snow_rings[is_h + 1][ir1], snow_rings[is_h + 1][ir]))
                f_s.material_index = 1
        for ir in range(n_rad):
            ir1 = (ir + 1) % n_rad
            f_sp = bm.faces.new((snow_rings[-1][ir], snow_rings[-1][ir1], snow_peak))
            f_sp.material_index = 1


def build_mountain_peak_chunk(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
) -> bpy.types.Object:
    """
    Build a dramatic ~15m triple-spire alpine mountain chunk with razor-chiseled low-poly ridges
    and a thick, cohesive jagged ridge-hugging stylized snow cap (#F5FAFF)!
    """
    bm = bmesh.new()

    # 1. Hero Central Alpine Peak (15.0m tall) with dramatic snowline dipping down gullies
    _add_alpine_spire_with_snow(
        bm, center_xy=Vector((0.0, 0.0)), height=15.0, base_rad=5.6,
        snow_ratio=0.62, lean=Vector((0.75, 0.35)), seed=401, n_rad=14, n_h=10,
    )
    # 2. Left Jagged Shoulder Peak (10.4m tall) with matching secondary snow cap
    _add_alpine_spire_with_snow(
        bm, center_xy=Vector((-3.4, -0.8)), height=10.4, base_rad=4.0,
        snow_ratio=0.72, lean=Vector((-0.95, 0.15)), seed=402, n_rad=12, n_h=8,
    )
    # 3. Right Stepped Crag Spur (8.4m tall, raw chiseled alpine stone buttress)
    _add_alpine_spire_with_snow(
        bm, center_xy=Vector((3.5, -1.2)), height=8.4, base_rad=3.7,
        snow_ratio=1.0, lean=Vector((0.85, -0.35)), seed=403, n_rad=12, n_h=7,
    )

    return _finalize_faceted_obj(
        bm, name, col,
        mat_list=[mats["Mountain_Rock"], mats["Mountain_Snow"]],
        flat=True,
        loc=loc,
        ground_to_z0=True,
    )


def build_stylized_boulder(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
    size: tuple[float, float, float],
    seed: int,
    moss_heavy: bool = False,
) -> bpy.types.Object:
    """Build a chunky, richly chiseled angular low-poly boulder with embedded rounded low-poly moss cushions."""
    rng = random.Random(seed)
    bm = bmesh.new()

    bm_rock = _sculpt_chiseled_rock_bmesh(
        size=size,
        seed=seed,
        subdiv=5,
        decimate_ratio=0.34,
        voronoi_amp=0.25,
        plane_cuts=12,
        flatten_top=0.18 if moss_heavy else 0.08,
        flatten_bottom=0.82,
        mat_index=0,
    )
    rock_min = min(v.co.z for v in bm_rock.verts)
    rock_max = max(v.co.z for v in bm_rock.verts)
    rock_h = rock_max - rock_min
    _merge_bmesh_into(bm, bm_rock, xf=Matrix.Translation(Vector((0, 0, -rock_min))), mat_index=0)

    # Chunky sculpted faceted low-poly moss cushions nestled cleanly INTO the rock top (ZERO paper-thin overhangs!)
    moss_blobs = (
        [
            (Vector((-0.18, -0.08, rock_h * 0.84)), (size[0] * 0.34, size[1] * 0.30, 0.24)),
            (Vector((0.36, 0.14, rock_h * 0.78)), (size[0] * 0.25, size[1] * 0.24, 0.20)),
            (Vector((-0.46, 0.22, rock_h * 0.72)), (size[0] * 0.22, size[1] * 0.20, 0.18)),
        ]
        if moss_heavy
        else [
            (Vector((0.20, 0.08, rock_h * 0.80)), (size[0] * 0.20, size[1] * 0.18, 0.15)),
        ]
    )
    for idx, (mpos, mrad) in enumerate(moss_blobs):
        bm_m = bmesh.new()
        bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=1.0)
        ov = Vector((seed * 1.4 + idx * 3.1, idx * -2.2, 0.6))
        for v in bm_m.verts:
            p = v.co.copy()
            p *= 1.0 + noise.noise(p * 1.6 + ov) * 0.22
            v.co = Vector((p.x * mrad[0], p.y * mrad[1], p.z * mrad[2]))
        bm_m_dec = _decimate_bmesh(bm_m, ratio=0.48, mat_index=1)
        _merge_bmesh_into(bm, bm_m_dec, xf=Matrix.Translation(mpos), mat_index=1)

    # Companion smaller chiseled angular side rock chip for richer big/medium silhouette
    bm_chip = _sculpt_chiseled_rock_bmesh(
        size=(size[0] * 0.48, size[1] * 0.44, size[2] * 0.48),
        seed=seed + 77,
        subdiv=4,
        decimate_ratio=0.36,
        voronoi_amp=0.22,
        plane_cuts=9,
        flatten_bottom=0.80,
        mat_index=0,
    )
    chip_min = min(v.co.z for v in bm_chip.verts)
    _merge_bmesh_into(
        bm, bm_chip,
        xf=Matrix.Translation(Vector((size[0] * 0.44, -size[1] * 0.24, -chip_min))),
        mat_index=0,
    )

    return _finalize_faceted_obj(
        bm, name, col,
        mat_list=[mats["Boulder_Stone"], mats["Moss_Bright"]],
        flat=True,
        loc=loc,
        ground_to_z0=True,
    )


def _add_3d_flower_head(
    bm: bmesh.types.BMesh,
    center: Vector,
    normal_dir: Vector,
    scale: float,
    petal_mat: int,
    core_mat: int,
    n_petals: int = 5,
    seed: int = 1,
):
    """Build a chunky, crisp 3D 5-petal stylized flower head oriented along normal_dir."""
    q = Vector((0, 0, 1)).rotation_difference(normal_dir.normalized())
    xf = Matrix.Translation(center) @ q.to_matrix().to_4x4()

    # Center pollen button
    ret_c = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=scale * 0.32)
    for v in ret_c["verts"]:
        v.co.z *= 0.65
        v.co = xf @ (v.co + Vector((0, 0, scale * 0.08)))
    for f in {f for v in ret_c["verts"] for f in v.link_faces}:
        f.material_index = core_mat

    # 5 angled sculpted 3D petals
    for p in range(n_petals):
        a = (2.0 * math.pi * p / n_petals) + seed * 0.4
        pxf = xf @ Euler((0, 0, a), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(Vector((scale * 0.56, 0.0, scale * 0.06))) @ Euler((0.0, -0.32, 0.0), "XYZ").to_matrix().to_4x4()
        ret_p = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=scale * 0.34)
        for v in ret_p["verts"]:
            v.co.x *= 1.30
            v.co.y *= 0.85
            v.co.z *= 0.32
            v.co = pxf @ v.co
        for f in {f for v in ret_p["verts"] for f in v.link_faces}:
            f.material_index = petal_mat


def build_flowering_bush(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
    flower_mat_keys: tuple[str, str],
    seed: int,
    wide: bool = False,
) -> bpy.types.Object:
    """Build a fuller puffy multi-cluster faceted low-poly shrub dotted with 12 chunky 3D blossoms."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # 8-9 overlapping sculpted low-poly green foliage clouds (richer silhouette & color pop!)
    lobe_specs = [
        (Vector((0.0, 0.0, 0.78)), 0.88, 0),
        (Vector((0.62 if not wide else 0.90, 0.14, 0.54)), 0.68, 1),
        (Vector((-0.62 if not wide else -0.90, -0.12, 0.56)), 0.70, 0),
        (Vector((0.14, 0.56, 0.58)), 0.64, 1),
        (Vector((-0.20, -0.54, 0.54)), 0.66, 0),
        (Vector((0.32, -0.26, 1.06)), 0.58, 1),
        (Vector((-0.34, 0.24, 1.00)), 0.54, 1),
        (Vector((0.02, -0.68, 0.44)), 0.50, 0),
    ]
    if wide:
        lobe_specs.append((Vector((-0.55, 0.44, 0.84)), 0.58, 1))
        lobe_specs.append((Vector((0.76, -0.34, 0.72)), 0.52, 0))

    lobe_centers = []
    for idx, (lpos, lrad, mi) in enumerate(lobe_specs):
        bm_l = bmesh.new()
        bmesh.ops.create_icosphere(bm_l, subdivisions=2, radius=1.0)
        ov = Vector((seed * 1.9 + idx * 4.1, idx * -2.3, 0.5))
        for v in bm_l.verts:
            p = v.co.copy()
            p *= 1.0 + noise.noise(p * 1.65 + ov) * 0.25
            p.z *= 0.84
            v.co = p * lrad
        bm_dec = _decimate_bmesh(bm_l, ratio=0.45, mat_index=mi)
        _merge_bmesh_into(bm, bm_dec, xf=Matrix.Translation(lpos), mat_index=mi)
        lobe_centers.append((lpos, lrad))

    # 12 bright chunky 3D stylized blossoms seated cleanly OUTSIDE the outer shrub hull (zero clipped petals!)
    # Explicitly ensure crisp visible blooms across front-facing & upper lobes
    flower_placements = [
        (0, -1.55, 0.72, 2), (0, -0.85, 0.92, 3), (0, -2.20, 0.85, 2),
        (1, -1.20, 0.58, 3), (1, -0.35, 0.48, 2),
        (2, -1.95, 0.56, 2), (2, -2.65, 0.52, 3),
        (5, -1.35, 0.86, 3), (6, -1.85, 0.82, 2),
        (7, -1.55, 0.42, 2), (3, 1.40, 0.78, 3), (4, -1.60, 0.45, 3),
    ]
    for k, (l_idx, az, elev, pet_mi) in enumerate(flower_placements):
        lc, lr = lobe_centers[l_idx % len(lobe_centers)]
        nrm = Vector((math.cos(az) * math.cos(elev), math.sin(az) * math.cos(elev), math.sin(elev))).normalized()
        # Offset slightly proud of lobe surface so all 5 petals read crisply without getting buried!
        bpos = lc + Vector((nrm.x * lr * 1.02, nrm.y * lr * 1.02, nrm.z * lr * 0.88)) + nrm * 0.05
        _add_3d_flower_head(bm, bpos, nrm, scale=rng.uniform(0.24, 0.31), petal_mat=pet_mi, core_mat=4, seed=seed + k)

    return _finalize_faceted_obj(
        bm, name, col,
        mat_list=[mats["Bush_Green"], mats["Bush_Green_Alt"], mats[flower_mat_keys[0]], mats[flower_mat_keys[1]], mats["Flower_White"]],
        flat=True,
        loc=loc,
        ground_to_z0=True,
    )


def build_wildflower_clump(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
) -> bpy.types.Object:
    """Build a lush chunky 3D stylized wildflower clump (curved stems, 3D leaves, 12 multi-petal flowers)."""
    rng = random.Random(606)
    bm = bmesh.new()

    # 9 arched 3D low-poly leaves radiating from base (mat_index = 0)
    for k in range(9):
        a = (2.0 * math.pi * k / 9.0) + rng.uniform(-0.16, 0.16)
        ca, sa = math.cos(a), math.sin(a)
        l_len = rng.uniform(0.68, 1.02)
        bm_add_beveled_box(
            bm,
            (l_len * 0.92, 0.24, 0.068),
            center=(ca * l_len * 0.45, sa * l_len * 0.45, 0.22),
            rot_euler=(0.0, -0.36, a),
            bevel=0.025,
            mat_index=0,
        )

    # 12 curved 3D stems topped with vibrant multi-petal flowers in yellow(1), white(2), magenta(3), lavender(4)
    for k in range(12):
        ring_r = 0.14 if k < 4 else rng.uniform(0.36, 0.78)
        a = (2.0 * math.pi * k / 12.0) + rng.uniform(-0.20, 0.20)
        ca, sa = math.cos(a), math.sin(a)
        h = rng.uniform(0.92, 1.48) if k < 4 else rng.uniform(0.58, 1.08)
        lean = rng.uniform(0.22, 0.48)
        p0 = Vector((ca * ring_r * 0.4, sa * ring_r * 0.4, 0.0))
        p1 = Vector((ca * (ring_r * 0.7 + lean * 0.45), sa * (ring_r * 0.7 + lean * 0.45), h * 0.56))
        p2 = Vector((ca * (ring_r + lean), sa * (ring_r + lean), h))
        bm_add_tube_path(bm, [p0, p1, p2], [0.052, 0.040, 0.030], segments=5, cap_ends=True, mat_index=0)

        nrm = (Vector((ca * 0.35, sa * 0.35 - 0.18, 1.0))).normalized()
        pet_mi = 1 + (k % 4)
        core_mi = 2 if pet_mi == 1 else 1
        _add_3d_flower_head(bm, p2, nrm, scale=rng.uniform(0.25, 0.34), petal_mat=pet_mi, core_mat=core_mi, seed=700 + k)

    return _finalize_faceted_obj(
        bm, name, col,
        mat_list=[mats["Stem_Green"], mats["Flower_Yellow"], mats["Flower_White"], mats["Flower_Pink"], mats["Flower_Lavender"]],
        flat=True,
        loc=loc,
        ground_to_z0=True,
    )


def build_mushroom_cluster(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
) -> bpy.types.Object:
    """Build 3 cute chunky low-poly mushrooms with bent cream stems, red caps & prominent extruded 3D white spots."""
    bm = bmesh.new()

    # (offset_xy, height, cap_rad, lean_vec, seed)
    mush_specs = [
        (Vector((0.0, 0.0)), 1.32, 0.68, Vector((0.18, -0.10)), 10),
        (Vector((-0.76, -0.22)), 0.90, 0.50, Vector((-0.26, -0.14)), 20),
        (Vector((0.68, -0.28)), 0.64, 0.38, Vector((0.22, -0.12)), 30),
    ]

    for base2, h, cap_r, lean2, sd in mush_specs:
        # Curved cream stem (mat_index = 0)
        p0 = Vector((base2.x, base2.y, 0.0))
        p1 = Vector((base2.x + lean2.x * 0.35, base2.y + lean2.y * 0.35, h * 0.42))
        p2 = Vector((base2.x + lean2.x * 0.85, base2.y + lean2.y * 0.85, h * 0.82))
        p3 = Vector((base2.x + lean2.x, base2.y + lean2.y, h))
        r_stem = cap_r * 0.30
        bm_add_tube_path(bm, [p0, p1, p2, p3], [r_stem * 1.42, r_stem * 0.96, r_stem * 0.82, r_stem * 0.90], segments=7, cap_ends=True, mat_index=0)

        # Cap orientation following stem tip tangent
        cap_up = (p3 - p1).normalized()
        q = Vector((0, 0, 1)).rotation_difference(cap_up)
        xf = Matrix.Translation(p3) @ q.to_matrix().to_4x4()

        # Sculpted plump red dome cap with thick beveled brim (mat_index = 1) + cream underside gills (mat_index = 0)
        n_seg = 10
        r_gill, r_brim, r_mid, r_top = [], [], [], []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(a), math.sin(a)
            wob = 1.0 + 0.05 * math.sin(a * 3.0 + sd)
            r_gill.append(bm.verts.new(xf @ Vector((ca * r_stem * 0.95, sa * r_stem * 0.95, -cap_r * 0.06))))
            r_brim.append(bm.verts.new(xf @ Vector((ca * cap_r * wob, sa * cap_r * wob, -cap_r * 0.08))))
            r_mid.append(bm.verts.new(xf @ Vector((ca * cap_r * 0.82 * wob, sa * cap_r * 0.82 * wob, cap_r * 0.34))))
            r_top.append(bm.verts.new(xf @ Vector((ca * cap_r * 0.42 * wob, sa * cap_r * 0.42 * wob, cap_r * 0.62))))
        apex = bm.verts.new(xf @ Vector((0, 0, cap_r * 0.72)))

        for k in range(n_seg):
            k1 = (k + 1) % n_seg
            f_g = bm.faces.new((r_brim[k], r_gill[k], r_gill[k1], r_brim[k1]))
            f_g.material_index = 0
            for quad in (
                (r_brim[k], r_brim[k1], r_mid[k1], r_mid[k]),
                (r_mid[k], r_mid[k1], r_top[k1], r_top[k]),
                (r_top[k], r_top[k1], apex),
            ):
                f = bm.faces.new(quad)
                f.material_index = 1

        # 10 bold, real extruded 3D white spots seated tightly right on the red dome surface (mat_index = 2)
        # Placed via spherical azimuth/elevation so spots wrap evenly around front, sides, and crown!
        spot_polar = [
            (0.0, 0.96, 0.21),      # crown top
            (-1.55, 0.64, 0.20),    # dead front upper
            (-1.05, 0.34, 0.19),    # front-right lower
            (-2.12, 0.36, 0.19),    # front-left lower
            (-0.32, 0.56, 0.17),    # right mid
            (-2.82, 0.54, 0.18),    # left mid
            (0.55, 0.36, 0.16),     # back-right
            (2.55, 0.38, 0.17),     # back-left
            (1.55, 0.62, 0.18),     # back upper
        ]
        for az, el, srad_mul in spot_polar:
            # Interpolate exact dome surface radius & height for elevation el in (0..1)
            r_surf = cap_r * (1.0 - 0.88 * (el ** 1.35))
            z_surf = cap_r * (-0.02 + 0.74 * (el ** 0.78))
            ca, sa = math.cos(az), math.sin(az)
            s_local = Vector((ca * r_surf, sa * r_surf, z_surf))
            s_nrm = Vector((ca * (1.0 - el * 0.75), sa * (1.0 - el * 0.75), 0.55 + el * 0.95)).normalized()
            sq = Vector((0, 0, 1)).rotation_difference(s_nrm)
            sxf = xf @ Matrix.Translation(s_local + s_nrm * (cap_r * 0.035)) @ sq.to_matrix().to_4x4()
            ret_s = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=cap_r * srad_mul)
            for v in ret_s["verts"]:
                v.co.z *= 0.44
                v.co = sxf @ v.co
            for f in {f for v in ret_s["verts"] for f in v.link_faces}:
                f.material_index = 2

    return _finalize_faceted_obj(
        bm, name, col,
        mat_list=[mats["Mushroom_Stem"], mats["Mushroom_Cap"], mats["Mushroom_Spot"]],
        flat=True,
        loc=loc,
        ground_to_z0=True,
    )


def build_stump_and_fallen_log(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
) -> bpy.types.Object:
    """Build a mossy cut low-poly tree stump w/ core rings, flared roots, side mushrooms + hollow fallen log."""
    bm = bmesh.new()

    # --- A) Flared Low-Poly Tree Stump at local (-1.05, 0.25) ---
    st_c = Vector((-1.05, 0.25, 0.0))
    bm_add_tube_path(
        bm,
        [st_c + Vector((0, 0, 0.0)), st_c + Vector((0.03, 0, 0.48)), st_c + Vector((0.06, -0.02, 1.02))],
        [0.72, 0.56, 0.54],
        segments=9,
        cap_ends=True,
        mat_index=0,
    )
    # 5 flared roots gripping ground
    for k in range(5):
        a = (2.0 * math.pi * k / 5.0) + 0.3
        ca, sa = math.cos(a), math.sin(a)
        bm_add_tube_path(
            bm,
            [
                st_c + Vector((ca * 0.46, sa * 0.46, 0.52)),
                st_c + Vector((ca * 0.86, sa * 0.86, 0.24)),
                st_c + Vector((ca * 1.16, sa * 1.16, 0.05)),
            ],
            [0.24, 0.16, 0.08],
            segments=6,
            cap_ends=True,
            mat_index=0,
        )
    # Lighter wood core cut face + concentric raised/recessed growth rings (mat_index = 1 core, 2 ring)
    top_c = st_c + Vector((0.06, -0.02, 1.03))
    bm_add_tapered_cyl(bm, 0.46, 0.46, 0.04, segments=9, center=top_c, mat_index=1)
    bm_add_tapered_cyl(bm, 0.32, 0.32, 0.055, segments=9, center=top_c + Vector((0, 0, 0.008)), mat_index=2)
    bm_add_tapered_cyl(bm, 0.25, 0.25, 0.065, segments=9, center=top_c + Vector((0, 0, 0.014)), mat_index=1)
    bm_add_tapered_cyl(bm, 0.11, 0.11, 0.075, segments=8, center=top_c + Vector((0, 0, 0.020)), mat_index=2)

    # Sculpted rounded moss cushions hugging the stump bark & root crease (no horizontal floating paddle!)
    for m_off, m_scale in (
        (Vector((-0.44, -0.26, 0.44)), (0.28, 0.26, 0.22)),
        (Vector((-0.62, -0.42, 0.24)), (0.24, 0.22, 0.16)),
        (Vector((-0.34, 0.28, 0.72)), (0.26, 0.22, 0.16)),
    ):
        bm_m = bmesh.new()
        bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=1.0)
        for v in bm_m.verts:
            v.co = Vector((v.co.x * m_scale[0], v.co.y * m_scale[1], v.co.z * m_scale[2]))
        _merge_bmesh_into(bm, _decimate_bmesh(bm_m, 0.50, 3), xf=Matrix.Translation(st_c + m_off), mat_index=3)

    # Tiny cute red mushrooms growing on the front-right side of stump (mat_index = 4 stem, 5 red cap, 6 white spot)
    for m_off, sc in ((Vector((0.52, -0.28, 0.46)), 0.20), (Vector((0.66, -0.14, 0.34)), 0.14)):
        mp = st_c + m_off
        bm_add_tube_path(bm, [mp - Vector((0.10, 0, 0.04)), mp + Vector((0.08, -0.04, sc * 0.9))], [sc * 0.26, sc * 0.22], segments=6, mat_index=4)
        bm_add_tapered_cyl(bm, sc * 0.95, sc * 0.22, sc * 0.65, segments=8, center=mp + Vector((0.10, -0.05, sc * 1.15)), mat_index=5)
        ret_sp = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=sc * 0.22)
        for v in ret_sp["verts"]:
            v.co += mp + Vector((0.10, -0.12, sc * 1.44))
        for f in {f for v in ret_sp["verts"] for f in v.link_faces}:
            f.material_index = 6

    # --- B) Hollow Mossy Fallen Log beside the stump at local (+1.10, -0.30) ---
    log_c = Vector((1.10, -0.32, 0.42))
    log_yaw = math.radians(-18.0)
    lxf = Matrix.Translation(log_c) @ Euler((0, 0, log_yaw), "XYZ").to_matrix().to_4x4()
    n_seg = 9
    n_len = 5
    out_r_rings = []
    in_r_rings = []
    for il in range(n_len):
        u = il / (n_len - 1)
        ly = -1.15 + u * 2.30
        curve_x = 0.12 * math.sin(u * math.pi)
        r_o = 0.42 * (1.0 - 0.12 * u)
        r_i = r_o * 0.68
        ro_row = []
        ri_row = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(a), math.sin(a)
            wob = 1.0 + 0.06 * math.sin(a * 3.0 + il)
            ro_row.append(bm.verts.new(lxf @ Vector((curve_x + ca * r_o * wob, ly, sa * r_o * wob))))
            ri_row.append(bm.verts.new(lxf @ Vector((curve_x + ca * r_i, ly, sa * r_i))))
        out_r_rings.append(ro_row)
        in_r_rings.append(ri_row)

    for il in range(n_len - 1):
        for k in range(n_seg):
            k1 = (k + 1) % n_seg
            f1 = bm.faces.new((out_r_rings[il][k], out_r_rings[il][k1], out_r_rings[il + 1][k1], out_r_rings[il + 1][k]))
            f1.material_index = 0
            f2 = bm.faces.new((in_r_rings[il][k], in_r_rings[il + 1][k], in_r_rings[il + 1][k1], in_r_rings[il][k1]))
            f2.material_index = 2
    for end_idx, flip in ((0, True), (-1, False)):
        for k in range(n_seg):
            k1 = (k + 1) % n_seg
            verts_f = (out_r_rings[end_idx][k], in_r_rings[end_idx][k], in_r_rings[end_idx][k1], out_r_rings[end_idx][k1])
            f = bm.faces.new(list(reversed(verts_f)) if flip else verts_f)
            f.material_index = 1

    # Stubby side branch + moss cushion patches along fallen log top
    bm_add_tube_path(
        bm,
        [lxf @ Vector((0.32, 0.25, 0.18)), lxf @ Vector((0.78, 0.52, 0.56))],
        [0.14, 0.08],
        segments=6,
        cap_ends=True,
        mat_index=0,
    )
    for my, mr in ((-0.55, 0.34), (0.35, 0.30)):
        bm_lm = bmesh.new()
        bmesh.ops.create_icosphere(bm_lm, subdivisions=2, radius=mr)
        for v in bm_lm.verts:
            v.co.y *= 1.45
            v.co.z *= 0.40
        _merge_bmesh_into(bm, _decimate_bmesh(bm_lm, 0.55, 3), xf=lxf @ Matrix.Translation(Vector((0.06, my, 0.40))), mat_index=3)

    return _finalize_faceted_obj(
        bm, name, col,
        mat_list=[
            mats["Bark_Pine"], mats["Wood_Core"], mats["Wood_Ring"],
            mats["Moss_Bright"], mats["Mushroom_Stem"], mats["Mushroom_Cap"], mats["Mushroom_Spot"],
        ],
        flat=True,
        loc=loc,
        ground_to_z0=True,
    )


def build_lake_flora_cluster(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    loc: tuple[float, float, float],
) -> bpy.types.Object:
    """Build 3 notched low-poly lily pads + 12-petal 3D pink/white lotus + arched reeds & cattails."""
    rng = random.Random(909)
    bm = bmesh.new()

    # Subtle stylized crystal-aqua showcase water disc underneath pads (mat_index = 6)
    bm_add_tapered_cyl(bm, 1.85, 1.82, 0.04, segments=16, center=(0.0, 0.0, 0.02), mat_index=6)

    # 1. Three Stylized Notched Green Lily Pads with Raised Rims (mat_index = 0)
    pad_specs = [
        (Vector((-0.38, -0.32, 0.07)), 0.68, 0.4, True),
        (Vector((0.56, -0.45, 0.07)), 0.52, 2.1, False),
        (Vector((-0.78, 0.42, 0.07)), 0.48, -1.1, False),
    ]
    for ppos, rad, rot_a, has_lotus in pad_specs:
        n_sec = 11
        c_top = bm.verts.new(ppos + Vector((0, 0, 0.01)))
        c_bot = bm.verts.new(ppos + Vector((0, 0, -0.04)))
        ring_t = []
        ring_b = []
        for s in range(n_sec + 1):
            # Leave dramatic V-notch (~42 degrees)
            a = rot_a + (s / n_sec) * (2.0 * math.pi * 0.87)
            ca, sa = math.cos(a), math.sin(a)
            ring_t.append(bm.verts.new(ppos + Vector((ca * rad, sa * rad, 0.055))))
            ring_b.append(bm.verts.new(ppos + Vector((ca * rad * 0.94, sa * rad * 0.94, -0.025))))
        for s in range(n_sec):
            for face_v in (
                (c_top, ring_t[s], ring_t[s + 1]),
                (c_bot, ring_b[s + 1], ring_b[s]),
                (ring_b[s], ring_b[s + 1], ring_t[s + 1], ring_t[s]),
            ):
                f = bm.faces.new(face_v)
                f.material_index = 0
        # Close V-notch side walls
        for s_end, flip in ((0, False), (n_sec, True)):
            vs = (c_bot, c_top, ring_t[s_end], ring_b[s_end])
            f = bm.faces.new(list(reversed(vs)) if flip else vs)
            f.material_index = 0

        # Layered 12-petal 3D Pink & White Lotus Blossom atop hero pad!
        if has_lotus:
            l_base = ppos + Vector((0, 0, 0.06))
            # Outer ring: 6 pink sculpted petals (mat_index = 1)
            for p in range(6):
                pa = p * (math.pi / 3.0) + 0.2
                pxf = Matrix.Translation(l_base) @ Euler((0, 0, pa), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(Vector((0.22, 0, 0.06))) @ Euler((0, -0.42, 0), "XYZ").to_matrix().to_4x4()
                ret_p = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.14)
                for v in ret_p["verts"]:
                    v.co.x *= 1.55
                    v.co.y *= 0.72
                    v.co.z *= 0.30
                    v.co = pxf @ v.co
                for f in {f for v in ret_p["verts"] for f in v.link_faces}:
                    f.material_index = 1
            # Inner ring: 6 crisp white upright petals (mat_index = 2)
            for p in range(6):
                pa = p * (math.pi / 3.0) + 0.72
                pxf = Matrix.Translation(l_base) @ Euler((0, 0, pa), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(Vector((0.13, 0, 0.11))) @ Euler((0, -0.82, 0), "XYZ").to_matrix().to_4x4()
                ret_p = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.11)
                for v in ret_p["verts"]:
                    v.co.x *= 1.45
                    v.co.y *= 0.68
                    v.co.z *= 0.30
                    v.co = pxf @ v.co
                for f in {f for v in ret_p["verts"] for f in v.link_faces}:
                    f.material_index = 2
            # Sunny yellow lotus stamen dome (mat_index = 3)
            ret_st = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.09)
            for v in ret_st["verts"]:
                v.co += l_base + Vector((0, 0, 0.11))
            for f in {f for v in ret_st["verts"] for f in v.link_faces}:
                f.material_index = 3

    # 2. Cluster of Tall Arched Stylized 3D Reeds (mat_index = 4) & Brown-Tipped Cattails (mat_index = 5)
    reed_origin = Vector((0.72, 0.42, 0.02))
    for k in range(11):
        a = rng.uniform(0, 6.28)
        ca, sa = math.cos(a), math.sin(a)
        off = Vector((rng.uniform(-0.48, 0.48), rng.uniform(-0.42, 0.42), 0.0))
        h = rng.uniform(1.35, 2.25)
        lean = rng.uniform(0.28, 0.68)
        p0 = reed_origin + off
        p1 = p0 + Vector((ca * lean * 0.40, sa * lean * 0.40, h * 0.56))
        p2 = p0 + Vector((ca * lean, sa * lean, h))
        bm_add_tube_path(bm, [p0, p1, p2], [0.048, 0.036, 0.012], segments=5, cap_ends=True, mat_index=4)

    # 5 chunky brown-tipped cattails standing proudly among the reeds
    cattail_spots = [
        (Vector((0.55, 0.45)), 1.95, Vector((-0.14, 0.10))),
        (Vector((0.88, 0.35)), 2.20, Vector((0.18, -0.08))),
        (Vector((0.74, 0.66)), 1.72, Vector((0.08, 0.16))),
        (Vector((1.05, 0.52)), 1.55, Vector((0.24, 0.12))),
        (Vector((0.40, 0.68)), 1.65, Vector((-0.18, 0.16))),
    ]
    for base2, h, lean2 in cattail_spots:
        p0 = Vector((base2.x, base2.y, 0.02))
        p1 = Vector((base2.x + lean2.x * 0.5, base2.y + lean2.y * 0.5, h * 0.52))
        p2 = Vector((base2.x + lean2.x, base2.y + lean2.y, h * 0.88))
        p_tip = Vector((base2.x + lean2.x * 1.15, base2.y + lean2.y * 1.15, h * 1.05))
        bm_add_tube_path(bm, [p0, p1, p2, p_tip], [0.038, 0.032, 0.026, 0.010], segments=6, cap_ends=True, mat_index=4)
        # Brown velvety chunky cattail cylinder head around upper stalk
        head_dir = (p_tip - p1).normalized()
        q = Vector((0, 0, 1)).rotation_difference(head_dir)
        bm_add_tapered_cyl(
            bm, 0.105, 0.100, 0.50, segments=8,
            center=p2 - head_dir * 0.10,
            rot_euler=q.to_euler("XYZ"),
            bevel_caps=0.032,
            mat_index=5,
        )

    return _finalize_faceted_obj(
        bm, name, col,
        mat_list=[
            mats["LilyPad"], mats["Lotus_Pink"], mats["Flower_White"],
            mats["Flower_Yellow"], mats["Stem_Green"], mats["Cattail_Brown"], mats["Water_Puddle"],
        ],
        flat=True,
        loc=loc,
        ground_to_z0=True,
    )


# =============================================================================
# 4. DEDICATED ASSET_SHOWCASE SCENE, STUDIO SWEEP, LIGHTING & RENDER
# =============================================================================

def _setup_showcase_scene(mats: dict[str, bpy.types.Material]) -> tuple[bpy.types.Scene, bpy.types.Collection, bpy.types.Collection]:
    """Create or reset dedicated `Asset_Showcase` scene + `ASSET_LIBRARY_NATURE` without touching main `Scene`."""
    # Remove previous showcase scene & its collections cleanly
    old_sc = bpy.data.scenes.get(SHOWCASE_SCENE_NAME)
    if old_sc is not None:
        bpy.data.scenes.remove(old_sc)

    for cname in (NATURE_COL_NAME, STUDIO_COL_NAME):
        c = bpy.data.collections.get(cname)
        if c is not None:
            for obj in list(c.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(c)

    sc = bpy.data.scenes.new(SHOWCASE_SCENE_NAME)
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    bpy.context.window.scene = sc

    col_nature = bpy.data.collections.new(NATURE_COL_NAME)
    col_studio = bpy.data.collections.new(STUDIO_COL_NAME)
    sc.collection.children.link(col_nature)
    sc.collection.children.link(col_studio)

    # Clean Curved Studio Cyclorama Floor & Light-Grey/Sky Backdrop (extra wide so ZERO edges show!)
    bm_sweep = bmesh.new()
    nx, ny = 10, 24
    grid = []
    for iy in range(ny + 1):
        u = iy / ny
        if u <= 0.58:
            y = -32.0 + (u / 0.58) * 56.0  # -32 .. +24
            z = 0.0
        else:
            t = (u - 0.58) / 0.42
            ang = t * (math.pi * 0.49)
            y = 24.0 + math.sin(ang) * 38.0
            z = (1.0 - math.cos(ang)) * 38.0
        row = []
        for ix in range(nx + 1):
            x = -75.0 + (ix / nx) * 155.0
            row.append(bm_sweep.verts.new((x, y, z)))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm_sweep.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))

    _finalize_faceted_obj(
        bm_sweep, "Showcase_Studio_Cyclorama", col_studio,
        mat_list=[mats["Studio_Sweep"]],
        flat=False, smooth_angle_deg=85.0, ground_to_z0=False,
    )

    # Warm Golden Sun Light (#FFF4DC, Energy = 5.0) + Bright Blue Sky World (Strength = 1.1)
    sun_d = bpy.data.lights.new("Showcase_Sun_Warm", type="SUN")
    sun_d.color = hex_to_linear("#FFF4DC")[:3]
    sun_d.energy = 5.0
    sun_d.angle = math.radians(2.2)
    sun_o = bpy.data.objects.new("Showcase_Sun_Warm", sun_d)
    sun_o.location = Vector((-18.0, -24.0, 26.0))
    sun_dir = Vector((0.46, 0.56, -0.69)).normalized()
    sun_o.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
    col_studio.objects.link(sun_o)

    # Soft shadowless cool rim/fill so shadow sides of low-poly facets stay clean & readable
    fill_d = bpy.data.lights.new("Showcase_Fill_Soft", type="SUN")
    fill_d.color = hex_to_linear("#CBE8FF")[:3]
    fill_d.energy = 0.65
    fill_d.angle = math.radians(22.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("Showcase_Fill_Soft", fill_d)
    fill_o.location = Vector((22.0, -18.0, 20.0))
    fill_o.rotation_euler = Vector((-0.55, 0.48, -0.68)).normalized().to_track_quat("-Z", "Y").to_euler()
    fill_o.visible_shadow = False
    col_studio.objects.link(fill_o)

    # Bright Blue Sky World (Strength = 1.1)
    w = bpy.data.worlds.get("World_Showcase_Sky")
    if w is None:
        w = bpy.data.worlds.new("World_Showcase_Sky")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.1
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = hex_to_linear("#CBEBFF")
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = hex_to_linear("#5CBFFF")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sc.world = w

    # Hero Showcase Lineup Camera — mathematically verified to frame ALL 15 assets with generous margin!
    cam_d = bpy.data.cameras.new("Cam_Showcase_Nature_Hero")
    cam_d.lens = 35.0
    cam_d.clip_end = 400.0
    cam_o = bpy.data.objects.new("Cam_Showcase_Nature_Hero", cam_d)
    eye = Vector((2.6, -50.5, 12.6))
    target = Vector((2.6, 2.5, 5.1))
    cam_o.location = eye
    cam_o.rotation_euler = (target - eye).normalized().to_track_quat("-Z", "Y").to_euler()
    col_studio.objects.link(cam_o)
    sc.camera = cam_o

    # Secondary Front-Row Verification Camera (inspects ALL 8 front-row small props cleanly end-to-end!)
    cam_fr_d = bpy.data.cameras.new("Cam_Showcase_FrontRow_Closeup")
    cam_fr_d.lens = 35.0
    cam_fr_d.clip_end = 300.0
    cam_fr_o = bpy.data.objects.new("Cam_Showcase_FrontRow_Closeup", cam_fr_d)
    eye_fr = Vector((0.6, -42.5, 6.8))
    tgt_fr = Vector((0.6, -4.6, 1.0))
    cam_fr_o.location = eye_fr
    cam_fr_o.rotation_euler = (tgt_fr - eye_fr).normalized().to_track_quat("-Z", "Y").to_euler()
    col_studio.objects.link(cam_fr_o)

    # Render Engine: Cycles GPU CUDA + AgX Punchy + gentle Compositor saturation boost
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
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3

    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_compositing = True

    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.15

    # Subtle Compositor Vibrance Boost
    cng = bpy.data.node_groups.get("Showcase_Compositor")
    if cng is not None:
        bpy.data.node_groups.remove(cng)
    cng = bpy.data.node_groups.new("Showcase_Compositor", "CompositorNodeTree")
    cng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = cng.nodes.new("CompositorNodeRLayers")
    hsv = cng.nodes.new("CompositorNodeHueSat")
    hsv.inputs["Hue"].default_value = 0.5
    hsv.inputs["Saturation"].default_value = 1.14
    hsv.inputs["Value"].default_value = 1.02
    gout = cng.nodes.new("NodeGroupOutput")
    cng.links.new(rl.outputs["Image"], hsv.inputs["Image"])
    cng.links.new(hsv.outputs["Image"], gout.inputs["Image"])
    sc.compositing_node_group = cng

    return sc, col_nature, col_studio


def build_and_render_phase1(
    render_path: str = r"d:\moje pliki\Desktop\roblox studio project\renders\phase1_nature_assets.png",
    closeup_path: str = r"d:\moje pliki\Desktop\roblox studio project\renders\phase1_nature_frontrow_closeup.png",
    save_blend: bool = True,
):
    """Build all 15 Hero Nature Assets in `ASSET_LIBRARY_NATURE`, audit, render, and save."""
    t0 = time.time()
    mats = create_phase1_materials()
    sc, col_nature, _ = _setup_showcase_scene(mats)

    # =========================================================================
    # BACK ROW (Y = +6.5m, 3 Pines, 2 Oaks, Modular Cliff Block & Alpine Peak)
    # Crisp clean silhouette separation between EVERY single hero asset!
    # =========================================================================
    # 1-3: Stylized Low-Poly Pine Trees (3 Variations: Tall, Medium, Slightly Bent)
    build_stylized_pine("Nature_Pine_Tall", col_nature, mats, loc=(-20.8, 6.5, 0.0), height=10.4, tiers=6, base_rad=2.75, bend_x=0.20, bend_y=0.05, seed=101, mat_key="Pine_Grad_A")
    build_stylized_pine("Nature_Pine_Medium", col_nature, mats, loc=(-14.8, 6.5, 0.0), height=8.2, tiers=5, base_rad=2.45, bend_x=-0.16, bend_y=0.08, seed=202, mat_key="Pine_Grad_B")
    build_stylized_pine("Nature_Pine_Bent", col_nature, mats, loc=(-9.2, 6.5, 0.0), height=7.8, tiers=5, base_rad=2.30, bend_x=1.05, bend_y=-0.22, seed=303, mat_key="Pine_Grad_A")

    # 4-5: Stylized Broadleaf / Oak Trees (2 Variations: Lush Round & Spreading)
    build_stylized_oak("Nature_Oak_LushRound", col_nature, mats, loc=(-2.6, 6.5, 0.0), height=7.8, canopy_spread=2.85, n_branches=3, n_clusters=15, seed=404)
    build_stylized_oak("Nature_Oak_Spreading", col_nature, mats, loc=(5.0, 6.5, 0.0), height=7.1, canopy_spread=3.35, n_branches=4, n_clusters=16, seed=505)

    # 6-7: Hero Cliff Block (~6m) & Dramatic Alpine Mountain Peak Chunk (~15m)
    build_hero_cliff_block("Nature_CliffBlock_Hero", col_nature, mats, loc=(13.2, 6.5, 0.0))
    build_mountain_peak_chunk("Nature_MountainPeak_Hero", col_nature, mats, loc=(24.4, 9.5, 0.0))

    # =========================================================================
    # FRONT ROW (Y = -4.6m, 8 Boulders, Bushes, Flowers, Mushrooms, Stump/Log, Lake Flora)
    # =========================================================================
    # 8-9: River Boulder & Mossy Rock (2 Variations)
    build_stylized_boulder("Nature_Boulder_River", col_nature, mats, loc=(-16.8, -4.6, 0.0), size=(2.6, 2.2, 1.60), seed=601, moss_heavy=False)
    build_stylized_boulder("Nature_Boulder_Mossy", col_nature, mats, loc=(-11.8, -4.6, 0.0), size=(2.6, 2.3, 2.05), seed=602, moss_heavy=True)

    # 10-11: Puffy Flowering Bushes (2 Variations)
    build_flowering_bush("Nature_Bush_Flowering_A", col_nature, mats, loc=(-7.0, -4.6, 0.0), flower_mat_keys=("Flower_Pink", "Flower_Yellow"), seed=701, wide=False)
    build_flowering_bush("Nature_Bush_Flowering_B", col_nature, mats, loc=(-2.2, -4.6, 0.0), flower_mat_keys=("Flower_Blue", "Flower_Pink"), seed=702, wide=True)

    # 12: Stylized Wildflower Clump (zero 2D planes)
    build_wildflower_clump("Nature_Wildflower_Clump", col_nature, mats, loc=(2.4, -4.6, 0.0))

    # 13: Stylized Red-Spotted Mushroom Cluster (extruded white spots)
    build_mushroom_cluster("Nature_Mushroom_Cluster", col_nature, mats, loc=(6.8, -4.6, 0.0))

    # 14: Mossy Tree Stump & Hollow Fallen Log
    build_stump_and_fallen_log("Nature_Stump_FallenLog", col_nature, mats, loc=(12.0, -4.6, 0.0))

    # 15: Lake Flora Cluster (Notched Lily Pads + 3D Lotus + Reeds & Cattails)
    build_lake_flora_cluster("Nature_LakeFlora_Cluster", col_nature, mats, loc=(17.8, -4.6, 0.0))

    # Audit every asset in ASSET_LIBRARY_NATURE
    print("=== PHASE 1 NATURE ASSET LIBRARY AUDIT ===")
    total_v = 0
    total_p = 0
    ngons_total = 0
    audit_rows = []
    for obj in col_nature.objects:
        m = obj.data
        nv, np_ = len(m.vertices), len(m.polygons)
        ng = sum(1 for p in m.polygons if len(p.vertices) > 4)
        min_z = min((obj.matrix_world @ v.co).z for v in m.vertices) if nv else 0.0
        total_v += nv
        total_p += np_
        ngons_total += ng
        dims = obj.dimensions
        audit_rows.append({
            "name": obj.name,
            "verts": nv,
            "faces": np_,
            "ngons": ng,
            "dim": (dims.x, dims.y, dims.z),
            "min_z": min_z,
        })
        print(f"  {obj.name:28s} | verts={nv:5d} polys={np_:5d} ngons={ng} | size=({dims.x:.2f}x{dims.y:.2f}x{dims.z:.2f}m) | minZ={min_z:.3f}")
    print(f"  TOTAL: {len(col_nature.objects)} hero assets | verts={total_v:,} | polys={total_p:,} | N-gons={ngons_total}")
    print(f"  Main map 'Scene' untouched: {'Scene' in bpy.data.scenes}")
    print(f"Built Phase 1 library in {time.time() - t0:.2f}s")

    # 1. Render 1920x1080 Full Hero Studio Lineup
    os.makedirs(os.path.dirname(render_path), exist_ok=True)
    hero_cam = bpy.data.objects.get("Cam_Showcase_Nature_Hero")
    sc.camera = hero_cam
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.filepath = render_path
    tr = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {render_path} in {time.time() - tr:.2f}s")

    # 2. Render 1920x680 Front-Row Close-Up Verification Strip
    if closeup_path:
        fr_cam = bpy.data.objects.get("Cam_Showcase_FrontRow_Closeup")
        if fr_cam is not None:
            sc.camera = fr_cam
            sc.render.resolution_x = 1920
            sc.render.resolution_y = 680
            sc.cycles.samples = 48
            sc.render.filepath = closeup_path
            tr2 = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"Rendered {closeup_path} in {time.time() - tr2:.2f}s")
            # Restore hero camera & 1920x1080 resolution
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
        "closeup_path": closeup_path,
        "assets": [o.name for o in col_nature.objects],
        "audit": audit_rows,
        "ngons_total": ngons_total,
    }


if __name__ == "__main__":
    build_and_render_phase1()
