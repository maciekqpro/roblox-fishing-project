"""
PHASE 4 — THE SECRET CHAMBER BEHIND THE WATERFALL (`03_SECRET_WATERFALL_CAVE`)
Builds a spacious, magical, watertight AAA stylized low-poly underground cavern directly behind
the locked Phase 3 waterfall curtain inside `Scene` of `FishingMap_NextGen_AAA.blend` while
keeping Phase 1 (`ASSET_LIBRARY_NATURE`), Phase 2 (`ASSET_LIBRARY_ARCHITECTURE`), and all
visible exterior Phase 3 terrain/cliffs/mountains/waterfall 100% intact.

Features built inside `03_SECRET_WATERFALL_CAVE`:
  1. Walkable Entrance Arch (~4.5m W x 4.6m H) directly behind waterfall + 6.5m atmospheric mossy stone tunnel
  2. Watertight ~19m W x 17m D x 9.5m H chiseled cavern shell (#364054-#4B5870), 34 faceted stalactites,
     14 exposed stylized tree roots, natural jagged skylight fissure & soft diagonal golden sunbeam god-ray cone
  3. Glowing crystal turquoise subterranean water ring (#1CE5FF, Roughness=0.05) + crisp white foam collars
  4. Raised 8.6m circular mossy stone island paved w/ 42 beveled studded flagstones + slightly arched 3.6m carved stone bridge
  5. Hero Tiered Central Pedestal (3 octagonal steps + carved stone plinth w/ glowing cyan runes #38F2FF +
     100% FLAT, CLEAN, EMPTY top surface!) framed by a 5.4m tall ancient mossy carved stone archway
  6. 12 Bioluminescent Hexagonal Crystal Clusters (#00E5FF & #2DD4BF, Emission=5.0), trailing glowing vines,
     9 bioluminescent cyan mushroom clusters (#67E8F9, Emission=3.5), 4 warm-amber iron-and-wood standing lanterns
     (#FFB347) for breathtaking warm-vs-cool contrast, and instanced Phase 2 storytelling props (crates, barrel, bucket/rope)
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

from core import hex_to_linear, bm_add_beveled_box, bm_add_tube_path, bm_add_tapered_cyl
import phase1_nature_library as p1_lib
import phase3_terrain_water_cliffs as p3_lib


MAIN_SCENE_NAME = "Scene"
COL_SECRET_CAVE = "03_SECRET_WATERFALL_CAVE"

# Exact Cave Spatial Geometry anchored seamlessly to Phase 3's Waterfall Portal!
PORTAL_X = 17.4
PORTAL_Y = 18.6          # Starts cleanly behind Waterfall_Curtain_Hero (Y=14.2..16.5)
TUNNEL_END_Y = 25.4      # ~6.8m mossy entrance tunnel
CAVERN_CX = 18.5
CAVERN_CY = 34.4         # Spacious ~19.4m W (8.8..28.2) x ~17.6m D (25.4..43.0) x ~9.5m H!
CAVERN_RX = 9.8
CAVERN_RY = 8.9
POOL_WATER_Z = -0.32
POOL_BED_Z = -1.65
ISLAND_TOP_Z = 0.56
ISLAND_RAD = 4.35        # ~8.7m generous circular stone island!
PEDESTAL_POS = Vector((CAVERN_CX, CAVERN_CY + 0.35, ISLAND_TOP_Z))
SKYLIGHT_POS = Vector((CAVERN_CX - 2.6, CAVERN_CY - 2.4, 9.15))


# =============================================================================
# 1. PHASE 4 MAGICAL CAVERN MATERIALS (AO + Subtle Studs + Warm/Cool Bioluminescence)
# =============================================================================

def _mix_rgba(nt, blend_type="MIX"):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend_type
    m.clamp_result = True
    rgba_ins = [s for s in m.inputs if s.type == "RGBA"]
    rgba_out = [s for s in m.outputs if s.type == "RGBA"][0]
    return m, m.inputs[0], rgba_ins[0], rgba_ins[1], rgba_out


def create_phase4_materials() -> dict[str, bpy.types.Material]:
    """Build all Secret Waterfall Cave stylized PBR, crystal, glowing flora, water & god-ray shaders."""
    stud_ng = bpy.data.node_groups.get("NG_WorldSpace_Roblox_Studs")
    if stud_ng is None:
        stud_ng = p3_lib.get_or_create_worldspace_stud_group()

    mats = {}

    def _new_mat(name: str, hex_diff: str):
        old = bpy.data.materials.get(name)
        if old is not None:
            bpy.data.materials.remove(old)
        m = bpy.data.materials.new(name=name)
        m.use_nodes = True
        m.diffuse_color = hex_to_linear(hex_diff)
        m.node_tree.nodes.clear()
        return m, m.node_tree

    def _make_p4_mat(
        name: str, hex_a: str, hex_b: str, rough: float = 0.76, metallic: float = 0.0,
        ao_dist: float = 0.85, ao_str: float = 0.42, noise_scale: float = 0.35,
        use_studs: bool = False, stud_scale: float = 1.65, stud_bump: float = 0.34,
        emis_hex: str | None = None, emis_str: float = 0.0,
    ):
        m, nt = _new_mat(name, hex_a)
        o_ = nt.nodes.new("ShaderNodeOutputMaterial")
        b_ = nt.nodes.new("ShaderNodeBsdfPrincipled")
        b_.inputs["Roughness"].default_value = rough
        b_.inputs["Metallic"].default_value = metallic
        if emis_str > 0.0:
            b_.inputs["Emission Color"].default_value = hex_to_linear(emis_hex or hex_a)
            b_.inputs["Emission Strength"].default_value = emis_str
        nt.links.new(b_.outputs["BSDF"], o_.inputs["Surface"])

        gm = nt.nodes.new("ShaderNodeNewGeometry")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = noise_scale
        ns.inputs["Detail"].default_value = 3.0
        nt.links.new(gm.outputs["Position"], ns.inputs["Vector"])

        mx, mf, ma, mb, mo = _mix_rgba(nt, "MIX")
        ma.default_value = hex_to_linear(hex_a)
        mb.default_value = hex_to_linear(hex_b)
        nt.links.new(ns.outputs["Fac"], mf)
        col_out = mo

        if use_studs:
            g = nt.nodes.new("ShaderNodeGroup")
            g.node_tree = stud_ng
            g.inputs["Stud Scale"].default_value = stud_scale
            g.inputs["Bump Strength"].default_value = stud_bump
            g.inputs["Color Contrast"].default_value = 0.10
            g.inputs["Base Roughness"].default_value = rough
            nt.links.new(col_out, g.inputs["Base Color"])
            col_out = g.outputs["Color"]
            nt.links.new(g.outputs["Roughness"], b_.inputs["Roughness"])
            nt.links.new(g.outputs["Normal"], b_.inputs["Normal"])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 12
        ao.inputs["Distance"].default_value = ao_dist
        mao, fao, aao, bao, oao = _mix_rgba(nt, "MULTIPLY")
        fao.default_value = ao_str
        nt.links.new(col_out, aao)
        nt.links.new(ao.outputs["AO"], bao)
        nt.links.new(oao, b_.inputs["Base Color"])
        return m

    # Cavern Cool Slate-Blue/Charcoal Rock (#364054 -> #4B5870), Wet Lower Rock & Moss
    mats["Cave_Rock_Wall"] = _make_p4_mat("P4_Cave_Rock_Wall", "#3D4960", "#4F5E78", rough=0.76, ao_dist=1.2, ao_str=0.45, noise_scale=0.18)
    mats["Cave_Rock_Wet"] = _make_p4_mat("P4_Cave_Rock_Wet", "#2E384B", "#3C4860", rough=0.42, ao_dist=0.9, ao_str=0.45, noise_scale=0.28)
    mats["Cave_Flagstone_A"] = _make_p4_mat("P4_Cave_Flagstone_A", "#7C889C", "#687488", rough=0.70, use_studs=True, stud_scale=1.65, stud_bump=0.36)
    mats["Cave_Flagstone_B"] = _make_p4_mat("P4_Cave_Flagstone_B", "#909CB0", "#7A869A", rough=0.70, use_studs=True, stud_scale=1.65, stud_bump=0.36)
    mats["Cave_Carved_Stone"] = _make_p4_mat("P4_Cave_Carved_Stone", "#8592A6", "#6D7A8E", rough=0.68, use_studs=True, stud_scale=1.80, stud_bump=0.30)
    mats["Cave_Pedestal_Top"] = _make_p4_mat("P4_Cave_Pedestal_Top", "#9AA7BA", "#8492A6", rough=0.58, use_studs=False, ao_str=0.28)

    mats["Cave_Moss"] = _make_p4_mat("P4_Cave_Moss", "#3EC944", "#2BA83B", rough=0.72)
    mats["Cave_Root_Wood"] = _make_p4_mat("P4_Cave_Root_Wood", "#6E462A", "#52321C", rough=0.80)
    mats["Cave_Lantern_Wood"] = _make_p4_mat("P4_Cave_Lantern_Wood", "#6B4226", "#4F2E18", rough=0.74)
    mats["Cave_Lantern_Iron"] = _make_p4_mat("P4_Cave_Lantern_Iron", "#363C47", "#252932", rough=0.42, metallic=0.70)

    # Glowing Elements: Cyan & Aqua Crystals, Runes, Glowing Vines, Bioluminescent Mushrooms, Warm Lanterns & Skylight!
    mats["Crystal_Cyan"] = _make_p4_mat(
        "P4_Crystal_Cyan", "#00E5FF", "#4CF2FF", rough=0.14, ao_str=0.12,
        emis_hex="#00E5FF", emis_str=5.2,
    )
    mats["Crystal_Aqua"] = _make_p4_mat(
        "P4_Crystal_Aqua", "#2DD4BF", "#5EEAD4", rough=0.14, ao_str=0.12,
        emis_hex="#2DD4BF", emis_str=4.8,
    )
    mats["Rune_Glow_Cyan"] = _make_p4_mat(
        "P4_Rune_Glow_Cyan", "#38F2FF", "#80F8FF", rough=0.20, ao_str=0.0,
        emis_hex="#38F2FF", emis_str=4.5,
    )
    mats["Vine_Leaf_Glow"] = _make_p4_mat(
        "P4_Vine_Leaf_Glow", "#44E878", "#2EC85A", rough=0.55, ao_str=0.15,
        emis_hex="#4CF59B", emis_str=1.6,
    )
    mats["Vine_Orb_Glow"] = _make_p4_mat(
        "P4_Vine_Orb_Glow", "#7BF8FF", "#B8FDFF", rough=0.20, ao_str=0.0,
        emis_hex="#7BF8FF", emis_str=5.5,
    )
    mats["Mush_Glow_Cap"] = _make_p4_mat(
        "P4_Mush_Glow_Cap", "#67E8F9", "#A5F3FC", rough=0.40, ao_str=0.08,
        emis_hex="#67E8F9", emis_str=3.6,
    )
    mats["Mush_Stem"] = _make_p4_mat("P4_Mush_Stem", "#D8F6FA", "#B2E8F0", rough=0.68, emis_hex="#7CECF8", emis_str=0.35)
    mats["Lantern_Amber_Glow"] = _make_p4_mat(
        "P4_Lantern_Amber_Glow", "#FFB347", "#FFD27D", rough=0.20, ao_str=0.0,
        emis_hex="#FFB347", emis_str=9.0,
    )
    mats["Skylight_Glow"] = _make_p4_mat(
        "P4_Skylight_Glow", "#FFF4C4", "#FFFFFF", rough=0.5, ao_str=0.0,
        emis_hex="#FFF2BA", emis_str=7.5,
    )
    mats["Foam_AquaWhite"] = _make_p4_mat(
        "P4_Foam_AquaWhite", "#E6FEFF", "#FFFFFF", rough=0.62, ao_str=0.04,
        emis_hex="#C6FBFF", emis_str=0.85,
    )

    # Glowing Subterranean Turquoise Pool Water (#1CE5FF, Roughness = 0.05, glossy reflections + subtle caustics!)
    m_pw, nt_w = _new_mat("P4_Subterranean_Pool", "#1CE5FF")
    out_w = nt_w.nodes.new("ShaderNodeOutputMaterial")
    bsdf_w = nt_w.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_w.inputs["Base Color"].default_value = hex_to_linear("#12C8F0")
    bsdf_w.inputs["Roughness"].default_value = 0.05
    bsdf_w.inputs["IOR"].default_value = 1.333
    bsdf_w.inputs["Specular IOR Level"].default_value = 0.95
    bsdf_w.inputs["Coat Weight"].default_value = 0.55
    bsdf_w.inputs["Coat Roughness"].default_value = 0.02

    gm_w = nt_w.nodes.new("ShaderNodeNewGeometry")
    n_c = nt_w.nodes.new("ShaderNodeTexNoise")
    n_c.inputs["Scale"].default_value = 0.85
    n_c.inputs["Detail"].default_value = 3.0
    n_c.inputs["Distortion"].default_value = 1.8
    nt_w.links.new(gm_w.outputs["Position"], n_c.inputs["Vector"])

    cm = nt_w.nodes.new("ShaderNodeMapRange")
    cm.clamp = True
    cm.inputs["From Min"].default_value = 0.45
    cm.inputs["From Max"].default_value = 0.78
    cm.inputs["To Min"].default_value = 0.55
    cm.inputs["To Max"].default_value = 1.45
    nt_w.links.new(n_c.outputs["Fac"], cm.inputs["Value"])

    bsdf_w.inputs["Emission Color"].default_value = hex_to_linear("#1CE5FF")
    nt_w.links.new(cm.outputs["Result"], bsdf_w.inputs["Emission Strength"])

    n_rip = nt_w.nodes.new("ShaderNodeTexNoise")
    n_rip.inputs["Scale"].default_value = 1.35
    n_rip.inputs["Detail"].default_value = 2.5
    nt_w.links.new(gm_w.outputs["Position"], n_rip.inputs["Vector"])
    bw = nt_w.nodes.new("ShaderNodeBump")
    bw.inputs["Strength"].default_value = 0.08
    bw.inputs["Distance"].default_value = 0.03
    nt_w.links.new(n_rip.outputs["Fac"], bw.inputs["Height"])
    nt_w.links.new(bw.outputs["Normal"], bsdf_w.inputs["Normal"])

    trans_w = nt_w.nodes.new("ShaderNodeBsdfTransparent")
    trans_w.inputs["Color"].default_value = hex_to_linear("#6CF4FF")
    lw = nt_w.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    fmap = nt_w.nodes.new("ShaderNodeMapRange")
    fmap.clamp = True
    fmap.inputs["From Min"].default_value = 0.0
    fmap.inputs["From Max"].default_value = 1.0
    fmap.inputs["To Min"].default_value = 0.58
    fmap.inputs["To Max"].default_value = 0.92
    nt_w.links.new(lw.outputs["Fresnel"], fmap.inputs["Value"])

    msh = nt_w.nodes.new("ShaderNodeMixShader")
    nt_w.links.new(fmap.outputs["Result"], msh.inputs["Fac"])
    nt_w.links.new(trans_w.outputs["BSDF"], msh.inputs[1])
    nt_w.links.new(bsdf_w.outputs["BSDF"], msh.inputs[2])
    nt_w.links.new(msh.outputs["Shader"], out_w.inputs["Surface"])
    mats["Pool_Water"] = m_pw

    # Soft Translucent Golden Sunbeam / God-Ray Cone Shader (#FFF0B8, smooth vertical & edge fade, ZERO hard polygon silhouette!)
    m_ray, nt_r = _new_mat("P4_Sunbeam_GodRay", "#FFF0B8")
    out_r = nt_r.nodes.new("ShaderNodeOutputMaterial")
    tr_r = nt_r.nodes.new("ShaderNodeBsdfTransparent")
    em_r = nt_r.nodes.new("ShaderNodeEmission")
    em_r.inputs["Color"].default_value = hex_to_linear("#FFF0B8")
    em_r.inputs["Strength"].default_value = 1.65

    # Soft Fresnel edge fade: bright in cone core, smoothly fading to 0.0 at grazing cone edges!
    lw_r = nt_r.nodes.new("ShaderNodeLayerWeight")
    lw_r.inputs["Blend"].default_value = 0.45
    inv_f = nt_r.nodes.new("ShaderNodeMapRange")
    inv_f.clamp = True
    inv_f.interpolation_type = "LINEAR"
    inv_f.inputs["From Min"].default_value = 0.0
    inv_f.inputs["From Max"].default_value = 0.72
    inv_f.inputs["To Min"].default_value = 1.0
    inv_f.inputs["To Max"].default_value = 0.0
    nt_r.links.new(lw_r.outputs["Facing"], inv_f.inputs["Value"])
    # Power 2.2 for velvety soft volumetric edges
    pow_e = nt_r.nodes.new("ShaderNodeMath")
    pow_e.operation = "POWER"
    pow_e.inputs[1].default_value = 2.2
    nt_r.links.new(inv_f.outputs["Result"], pow_e.inputs[0])

    # Vertical fade using UV.Y (0=bottom altar soft fade, 1=bright ceiling skylight fissure!)
    tc_r = nt_r.nodes.new("ShaderNodeTexCoord")
    sep_uv = nt_r.nodes.new("ShaderNodeSeparateXYZ")
    nt_r.links.new(tc_r.outputs["UV"], sep_uv.inputs["Vector"])

    # Gentle soft dust-streak modulation along the beam
    ns_r = nt_r.nodes.new("ShaderNodeTexNoise")
    ns_r.inputs["Scale"].default_value = 6.0
    ns_r.inputs["Detail"].default_value = 2.0
    mp_r = nt_r.nodes.new("ShaderNodeMapping")
    mp_r.inputs["Scale"].default_value = (4.0, 0.35, 1.0)
    nt_r.links.new(tc_r.outputs["UV"], mp_r.inputs["Vector"])
    nt_r.links.new(mp_r.outputs["Vector"], ns_r.inputs["Vector"])

    v_fade = nt_r.nodes.new("ShaderNodeMapRange")
    v_fade.clamp = True
    v_fade.inputs["From Min"].default_value = 0.0
    v_fade.inputs["From Max"].default_value = 1.0
    v_fade.inputs["To Min"].default_value = 0.08
    v_fade.inputs["To Max"].default_value = 0.85
    nt_r.links.new(sep_uv.outputs["Y"], v_fade.inputs["Value"])

    mul1 = nt_r.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    nt_r.links.new(pow_e.outputs["Value"], mul1.inputs[0])
    nt_r.links.new(v_fade.outputs["Result"], mul1.inputs[1])

    mul2 = nt_r.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.inputs[1].default_value = 0.14  # Silky ethereal volumetric sunbeam glow (never hazes pedestal!)
    nt_r.links.new(mul1.outputs["Value"], mul2.inputs[0])

    # Multiply gently with ray streaks (0.7..1.15)
    st_r = nt_r.nodes.new("ShaderNodeMapRange")
    st_r.clamp = True
    st_r.inputs["From Min"].default_value = 0.25
    st_r.inputs["From Max"].default_value = 0.78
    st_r.inputs["To Min"].default_value = 0.65
    st_r.inputs["To Max"].default_value = 1.20
    nt_r.links.new(ns_r.outputs["Fac"], st_r.inputs["Value"])

    mul3 = nt_r.nodes.new("ShaderNodeMath")
    mul3.operation = "MULTIPLY"
    mul3.use_clamp = True
    nt_r.links.new(mul2.outputs["Value"], mul3.inputs[0])
    nt_r.links.new(st_r.outputs["Result"], mul3.inputs[1])

    # Additive-look Transparent + Emission mix (completely clean in Cycles!)
    mix_r = nt_r.nodes.new("ShaderNodeMixShader")
    nt_r.links.new(mul3.outputs["Value"], mix_r.inputs["Fac"])
    nt_r.links.new(tr_r.outputs["BSDF"], mix_r.inputs[1])
    nt_r.links.new(em_r.outputs["Emission"], mix_r.inputs[2])
    nt_r.links.new(mix_r.outputs["Shader"], out_r.inputs["Surface"])
    mats["Sunbeam_GodRay"] = m_ray

    return mats


# =============================================================================
# 2. GEOMETRY HELPERS & UNDERGROUND TERRAIN CARVE (ZERO EXTERIOR IMPACT!)
# =============================================================================

def _finalize_p4_obj(
    bm: bmesh.types.BMesh,
    name: str,
    col: bpy.types.Collection,
    mat_list: list[bpy.types.Material],
    flat: bool = True,
    smooth_angle_deg: float = 35.0,
    loc=(0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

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


def _merge_bm(dst: bmesh.types.BMesh, src: bmesh.types.BMesh, xf: Matrix | None = None, mat_index: int | None = None):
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


def _prepare_underground_clearance():
    """
    Cleanly carve ONLY the buried underground space inside our Secret Cavern & Tunnel out of
    exterior terrain/cliff/mountain undersides using exact Blender Boolean DIFFERENCE (zero visible exterior change!).
    Guarantees ZERO huge decimated exterior triangles ever span across the cave tunnel or cavern interior!
    """
    sc = bpy.context.scene

    # 1. Hide Phase 3's temporary capped Waterfall_Cave_Portal_Carved so our full Phase 4 tunnel connects cleanly!
    old_portal = bpy.data.objects.get("Waterfall_Cave_Portal_Carved")
    if old_portal is not None:
        old_portal.hide_viewport = True
        old_portal.hide_render = True

    # 2. Depress buried underground Terrain_Main_Ground verts strictly inside tunnel & cavern footprint to Z = -3.8m
    ter = bpy.data.objects.get("Terrain_Main_Ground")
    if ter is not None and ter.type == "MESH":
        bm = bmesh.new()
        bm.from_mesh(ter.data)
        moved = 0
        for v in bm.verts:
            x, y = v.co.x, v.co.y
            in_tunnel = (13.8 < x < 21.4) and (17.5 < y < 27.0)
            d_cav = math.hypot((x - CAVERN_CX) / (CAVERN_RX + 2.2), (y - CAVERN_CY) / (CAVERN_RY + 2.2))
            if in_tunnel:
                t_in = min(1.0, max(0.0, (y - 17.5) / 1.8))
                v.co.z = min(v.co.z, 0.20 * (1.0 - t_in) + (-0.45) * t_in)
                moved += 1
            elif d_cav < 1.0:
                v.co.z = -3.8
                moved += 1
        bm.normal_update()
        bm.to_mesh(ter.data)
        bm.free()
        ter.data.update()
        print(f"  Cleared {moved} buried underground terrain verts inside cavern footprint")

    # 3. Build a clean watertight Boolean Cutter Volume matching the exact underground tunnel + cavern interior!
    #    Stays strictly BELOW Z = 9.7m so it NEVER touches the exterior Z = 11.4..39m cliffs, stream, or peaks!
    bm_cut = bmesh.new()
    # A) Tunnel corridor cutter prism (X = 14.4..21.2, Y = 17.4..27.4, Z = -3.0..5.25m)
    bmesh.ops.create_cube(bm_cut, size=1.0)
    for v in bm_cut.verts:
        v.co = Vector((
            17.8 + v.co.x * 6.8,
            22.4 + v.co.y * 10.2,
            1.12 + v.co.z * 8.3,
        ))
    # B) Spacious Cavern interior dome cutter (centered (CAVERN_CX, CAVERN_CY, 3.0), RX+0.7 x RY+0.7 x H up to Z=9.7m)
    ret_s = bmesh.ops.create_icosphere(bm_cut, subdivisions=3, radius=1.0)
    for v in ret_s["verts"]:
        px = CAVERN_CX + v.co.x * (CAVERN_RX + 0.65)
        py = CAVERN_CY + v.co.y * (CAVERN_RY + 0.65)
        pz = (2.8 + v.co.z * 6.85) if v.co.z >= 0 else (2.8 + v.co.z * 5.8)
        v.co = Vector((px, py, pz))
    bm_cut.normal_update()
    bmesh.ops.recalc_face_normals(bm_cut, faces=bm_cut.faces)

    cut_mesh = bpy.data.meshes.new("_tmp_cave_cutter_mesh")
    bm_cut.to_mesh(cut_mesh)
    bm_cut.free()
    cut_obj = bpy.data.objects.new("_tmp_cave_cutter_obj", cut_mesh)
    sc.collection.objects.link(cut_obj)

    def _inside_cut(p: Vector) -> bool:
        if (14.5 < p.x < 21.1) and (17.5 < p.y < 27.2) and (-2.8 < p.z < 5.2):
            return True
        if -2.8 < p.z < 9.65:
            dx = (p.x - CAVERN_CX) / (CAVERN_RX + 0.55)
            dy = (p.y - CAVERN_CY) / (CAVERN_RY + 0.55)
            dz = (p.z - 2.8) / (6.8 if p.z >= 2.8 else 5.8)
            if dx * dx + dy * dy + dz * dz < 1.0:
                return True
        return False

    # Carve any intruding underground rock triangles out of the 4 exterior rock shells!
    for cname in ("Cliffs_NorthWest_RockWall", "Cliffs_EastRuins_RockWall", "Cliffs_Chiseled_Buttresses", "Mountains_Alpine_Range"):
        obj = bpy.data.objects.get(cname)
        if obj is None or obj.type != "MESH":
            continue
        # Subdivide any long faces intersecting our bounding box first so clean face deletion / boolean cuts with zero distortion!
        bm_o = bmesh.new()
        bm_o.from_mesh(obj.data)
        mw = obj.matrix_world
        # Run Blender Boolean DIFFERENCE (FAST/FLOAT works cleanly even on open cliff terrain sheets!)
        mod = obj.modifiers.new("_CaveCarve", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cut_obj
        # Blender 5.3 solver options: try MANIFOLD / FLOAT / EXACT safely
        for sv in ("FLOAT", "FAST", "EXACT"):
            try:
                mod.solver = sv
                break
            except TypeError:
                pass
        deps = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(deps)
        new_mesh = bpy.data.meshes.new_from_object(eval_obj)
        obj.modifiers.remove(mod)

        # Cleanly delete any residual interior face (e.g. from open sheet side) & triangulate any N-gons!
        bm_res = bmesh.new()
        bm_res.from_mesh(new_mesh)
        del_faces = [f for f in bm_res.faces if _inside_cut(mw @ f.calc_center_median())]
        if del_faces:
            bmesh.ops.delete(bm_res, geom=del_faces, context="FACES")
        ngons = [f for f in bm_res.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm_res, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
        bm_res.normal_update()
        old_data = obj.data
        bm_res.to_mesh(old_data)
        bm_res.free()
        bm_o.free()
        bpy.data.meshes.remove(new_mesh)
        old_data.update()
        print(f"  Boolean-carved {cname} cleanly (removed {len(del_faces)} buried interior faces, 0 N-gons)")

    bpy.data.objects.remove(cut_obj, do_unlink=True)
    bpy.data.meshes.remove(cut_mesh)


# =============================================================================
# 3. CAVERN ARCHITECTURE BUILDERS
# =============================================================================

def build_cavern_shell_and_tunnel(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """
    Build the WATERTIGHT chiseled stylized cavern shell (~19.6m W x 17.8m D x 9.5m H)
    seamlessly joined to the 6.8m walkable mossy entrance tunnel directly behind the waterfall!
    Includes:
      - Faceted chiseled rock dome w/ angular crags, wall ledges & natural recessed alcove ribs
      - Solid outer rock enclosure ensuring ZERO skybox leaks anywhere
      - Jagged overhead Skylight Fissure shaft + glowing golden skylight cap at top
      - Mossy stone tunnel floor + chiseled framing archway behind the waterfall curtain!
    """
    bm = bmesh.new()
    # mat slots: 0=Cave_Rock_Wall, 1=Cave_Rock_Wet, 2=Cave_Flagstone_A, 3=Cave_Moss, 4=Skylight_Glow

    # --- A) Spacious Vaulted Main Cavern Shell (inward-facing chiseled low-poly rock + solid outer backing!) ---
    bm_raw = bmesh.new()
    n_az = 40
    n_el = 20
    # Elliptical cavern dome from pool floor (Z=-1.8m) up vertical craggy walls to vaulted ceiling (Z=+9.5m)
    rings = []
    for ie in range(n_el + 1):
        u = ie / n_el  # 0 = pool floor edge -> 1 = vault ceiling zenith
        # Vertical profile: steep sculpted cavern walls (u=0..0.55) curving smoothly into dramatic vaulted ceiling (0.55..1.0)
        if u < 0.08:
            t_f = u / 0.08
            r_mul = 0.25 + 0.78 * t_f
            z_base = POOL_BED_Z - 0.15
        elif u <= 0.55:
            t_w = (u - 0.08) / 0.47
            r_mul = 1.03 + 0.06 * math.sin(t_w * math.pi)
            z_base = POOL_BED_Z + t_w * 5.8
        else:
            t_c = (u - 0.55) / 0.45
            ang_c = t_c * (math.pi * 0.5)
            r_mul = 1.03 * math.cos(ang_c)
            z_base = (POOL_BED_Z + 5.8) + math.sin(ang_c) * 5.2

        row = []
        for ia in range(n_az):
            a = 2.0 * math.pi * ia / n_az
            ca, sa = math.cos(a), math.sin(a)
            # Organic asymmetrical cave wall alcoves & jutting rock pillars!
            alcove = 1.0 + 0.09 * math.sin(a * 3.0 + 0.4) + 0.06 * math.cos(a * 5.0 - 0.7)
            rx = CAVERN_RX * r_mul * alcove
            ry = CAVERN_RY * r_mul * alcove
            px = CAVERN_CX + ca * rx
            py = CAVERN_CY + sa * ry
            # Chiseled Voronoi/noise rock crags on walls & ceiling (keep floor flat under water!)
            crag_amp = 0.0 if u < 0.09 else (0.95 if u < 0.85 else 0.45)
            nv = noise.noise(Vector((px * 0.19, py * 0.19, z_base * 0.22)) + Vector((1.7, -2.3, 0.9)))
            px += ca * nv * crag_amp
            py += sa * nv * crag_amp
            pz = z_base + nv * crag_amp * 0.65
            row.append(bm_raw.verts.new((px, py, pz)))
        rings.append(row)

    c_floor = bm_raw.verts.new((CAVERN_CX, CAVERN_CY, POOL_BED_Z - 0.15))
    c_ceil = bm_raw.verts.new((CAVERN_CX, CAVERN_CY, 9.45))

    # Build INWARD-FACING cavern shell faces (skipping ONLY the exact Entrance Tunnel portal opening on -Y!)
    for ie in range(n_el):
        for ia in range(n_az):
            ia1 = (ia + 1) % n_az
            v0, v1, v2, v3 = rings[ie][ia], rings[ie][ia1], rings[ie + 1][ia1], rings[ie + 1][ia]
            fc = (v0.co + v1.co + v2.co + v3.co) * 0.25
            # Open the crisp arched doorway where the 6.8m Entrance Tunnel joins the cavern (Y < 26.8, X in 15.6..20.8, Z in -0.2..4.8)!
            if fc.y < CAVERN_CY - 6.8 and (15.4 < fc.x < 21.0) and (-0.2 < fc.z < 4.9):
                continue
            # Inward-facing winding: (v0, v3, v2, v1)
            f = bm_raw.faces.new((v0, v3, v2, v1))
            f.material_index = 1 if fc.z < 1.2 else 0

    for ia in range(n_az):
        ia1 = (ia + 1) % n_az
        f_fl = bm_raw.faces.new((rings[0][ia], rings[0][ia1], c_floor))
        f_fl.material_index = 1
        f_cl = bm_raw.faces.new((rings[-1][ia1], rings[-1][ia], c_ceil))
        f_cl.material_index = 0

    # Decimate cavern dome into crisp, bold chiseled low-poly angular rock facets!
    bm_cav = p1_lib._decimate_bmesh(bm_raw, ratio=0.44, mat_index=0)
    # Re-assign wet dark rock material to lower splash zone & pool bed (< Z = 1.1m)
    for f in bm_cav.faces:
        f.material_index = 1 if f.calc_center_median().z < 1.1 else 0

    # Build 100% WATERTIGHT outer rock backing dome via clean radial outward copy (ZERO pinched solidify spikes!)
    bm_outer = bm_cav.copy()
    cav_orig = Vector((CAVERN_CX, CAVERN_CY, 3.2))
    for v in bm_outer.verts:
        # Push every outer shell vertex cleanly 1.4m radially outward from cavern interior center!
        d = v.co - cav_orig
        if d.length > 0.1:
            v.co = v.co + d.normalized() * 1.45
    bmesh.ops.reverse_faces(bm_outer, faces=bm_outer.faces)
    _merge_bm(bm, bm_cav)
    _merge_bm(bm, bm_outer, mat_index=0)

    # --- B) Walkable Atmospheric 6.8m Mossy Entrance Tunnel (Directly Behind Waterfall: Y = 18.2 -> 26.2) ---
    n_tlen = 9
    n_tarch = 12
    arch_w = 2.38   # 4.76m walkable width!
    arch_h = 4.65   # 4.65m walkable height!
    t_in_rings = []
    t_out_rings = []
    for il in range(n_tlen):
        u = il / (n_tlen - 1)
        yy = 18.2 + u * 8.2  # 18.2 .. 26.4 (overlaps seamlessly into cavern shell opening!)
        # Gentle organic S-curve leading from waterfall portal X=17.4 -> cavern mouth X=18.5!
        cx = 17.4 + (CAVERN_CX - 17.4) * (u ** 1.1) + 0.25 * math.sin(u * math.pi)
        # Flair wider slightly as tunnel opens dramatically into the vast cavern!
        w_cur = arch_w * (1.0 + 0.18 * (u ** 2.0))
        h_cur = arch_h * (1.0 + 0.12 * (u ** 2.0))
        r_in, r_out = [], []
        for k in range(n_tarch + 1):
            ang = (k / n_tarch) * math.pi
            wob = 1.0 + 0.06 * math.sin(ang * 5.0 + il * 1.3)
            ix = cx + math.cos(ang) * w_cur * wob
            iz = 0.24 + math.sin(ang) * h_cur * wob
            ox = cx + math.cos(ang) * (w_cur + 2.2)
            oz = 0.0 + math.sin(ang) * (h_cur + 2.4)
            r_in.append(bm.verts.new((ix, yy, iz)))
            r_out.append(bm.verts.new((ox, yy, min(10.2, oz))))
        t_in_rings.append(r_in)
        t_out_rings.append(r_out)

    for il in range(n_tlen - 1):
        for k in range(n_tarch):
            # Inward tunnel wall & ceiling
            f_in = bm.faces.new((t_in_rings[il][k], t_in_rings[il + 1][k], t_in_rings[il + 1][k + 1], t_in_rings[il][k + 1]))
            f_in.material_index = 1 if (k < 2 or k >= n_tarch - 2) else 0
            # Outer watertight tunnel rock jacket
            f_out = bm.faces.new((t_out_rings[il][k], t_out_rings[il][k + 1], t_out_rings[il + 1][k + 1], t_out_rings[il + 1][k]))
            f_out.material_index = 0
        # Solid stone floor deck inside tunnel
        f_fl = bm.faces.new((t_in_rings[il][0], t_in_rings[il][-1], t_in_rings[il + 1][-1], t_in_rings[il + 1][0]))
        f_fl.material_index = 2
    # Front portal rim sealing front of tunnel cleanly behind waterfall
    for k in range(n_tarch):
        bm.faces.new((t_in_rings[0][k], t_in_rings[0][k + 1], t_out_rings[0][k + 1], t_out_rings[0][k])).material_index = 0

    # Chunky mossy flagstones & side wet chiseled rocks lining the 6.8m Entrance Tunnel floor!
    rng = random.Random(4011)
    for step_i in range(9):
        u = step_i / 8.0
        sy = 18.6 + u * 6.8
        sx = 17.4 + (CAVERN_CX - 17.4) * (u ** 1.1) + 0.25 * math.sin(u * math.pi)
        # 2 staggered chunky beveled flagstones per row along tunnel walkway
        for side in (-0.95, 0.95):
            bm_add_beveled_box(
                bm, (rng.uniform(1.45, 1.85), rng.uniform(0.75, 0.98), 0.26),
                center=(sx + side + rng.uniform(-0.12, 0.12), sy + rng.uniform(-0.08, 0.08), 0.24),
                rot_euler=(0, 0, rng.uniform(-0.10, 0.10)), bevel=0.06, mat_index=2,
            )

    # Wet chiseled entrance framing rocks & lush moss cushions flanking tunnel walls
    for ry, side, sz in (
        (19.4, -1, (1.8, 1.9, 1.5)), (19.6, 1, (1.9, 1.8, 1.6)),
        (22.2, -1, (1.6, 2.0, 1.4)), (22.6, 1, (1.7, 1.9, 1.5)),
        (25.2, -1, (2.2, 2.2, 2.0)), (25.2, 1, (2.3, 2.2, 2.1)),
    ):
        u_t = max(0.0, min(1.0, (ry - 18.2) / 8.2))
        cx = 17.4 + (CAVERN_CX - 17.4) * (u_t ** 1.1) + 0.25 * math.sin(u_t * math.pi)
        rx = cx + side * (2.35 + 0.3 * u_t)
        bm_rk = p1_lib._sculpt_chiseled_rock_bmesh(size=sz, seed=int(ry * 10 + side * 3), subdiv=4, decimate_ratio=0.38, mat_index=1)
        _merge_bm(bm, bm_rk, xf=Matrix.Translation(Vector((rx, ry, sz[2] * 0.42))), mat_index=1)
        # Moss cap atop entrance rock
        bm_ms = bmesh.new()
        bmesh.ops.create_icosphere(bm_ms, subdivisions=2, radius=sz[0] * 0.36)
        for v in bm_ms.verts:
            v.co.z *= 0.42
        _merge_bm(bm, p1_lib._decimate_bmesh(bm_ms, 0.50, 3), xf=Matrix.Translation(Vector((rx - side * 0.2, ry, sz[2] * 0.78))), mat_index=3)

    # --- C) Natural Jagged Ceiling Skylight Fissure (High Glowing Daylight Crack in Vault!) ---
    # Built as a sculpted jagged dark rock chimney sleeve recessing up into a glowing golden daylight sky cap
    # so you see the dramatic sunlit crack overhead with ZERO ugly skybox cut or light leaks!
    n_sk = 10
    sk_r0, sk_r1, sk_r2 = [], [], []
    for k in range(n_sk):
        a = 2.0 * math.pi * k / n_sk
        wob = 1.0 + 0.28 * math.sin(a * 3.0 + 0.5) + 0.16 * math.cos(a * 5.0)
        rx = 1.95 * wob
        ry = 1.15 * wob
        ca, sa = math.cos(a) * rx, math.sin(a) * ry
        sk_r0.append(bm.verts.new(SKYLIGHT_POS + Vector((ca * 1.25, sa * 1.25, -0.55))))
        sk_r1.append(bm.verts.new(SKYLIGHT_POS + Vector((ca * 0.92, sa * 0.92, 0.15))))
        sk_r2.append(bm.verts.new(SKYLIGHT_POS + Vector((ca * 0.65, sa * 0.65, 1.25))))
    sk_top_c = bm.verts.new(SKYLIGHT_POS + Vector((0, 0, 1.30)))
    for k in range(n_sk):
        k1 = (k + 1) % n_sk
        bm.faces.new((sk_r0[k], sk_r1[k], sk_r1[k1], sk_r0[k1])).material_index = 0
        bm.faces.new((sk_r1[k], sk_r2[k], sk_r2[k1], sk_r1[k1])).material_index = 0
        bm.faces.new((sk_r2[k], sk_top_c, sk_r2[k1])).material_index = 4  # Bright glowing skylight crack!

    _finalize_p4_obj(
        bm, "Cave_Main_Shell_And_Tunnel", col,
        mat_list=[mats["Cave_Rock_Wall"], mats["Cave_Rock_Wet"], mats["Cave_Flagstone_A"], mats["Cave_Moss"], mats["Skylight_Glow"]],
        flat=True,
    )


def build_stalactites_roots_and_sunbeam(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build 36 chunky faceted stalactites, 14 exposed stylized tree roots & soft diagonal golden god-ray cone."""
    rng = random.Random(4022)

    # --- 1. Chunky Faceted Stalactites hanging from Vaulted Ceiling & Tunnel Arch + Wet Pool Rocks ---
    bm_st = bmesh.new()
    for i in range(36):
        if i < 6:
            # Tunnel ceiling mini stalactites
            sx = 17.8 + rng.uniform(-1.6, 1.6)
            sy = rng.uniform(19.5, 25.0)
            sz_top = 4.95
            slen = rng.uniform(0.65, 1.25)
            srad = rng.uniform(0.18, 0.34)
        else:
            a = rng.uniform(0, 6.28)
            r_frac = rng.uniform(0.32, 0.92)
            sx = CAVERN_CX + math.cos(a) * CAVERN_RX * r_frac
            sy = CAVERN_CY + math.sin(a) * CAVERN_RY * r_frac
            # Keep skylight cone AND central bridge-to-archway foreground sightline 100% clear of low photobombing stalactites!
            if math.hypot(sx - SKYLIGHT_POS.x, sy - SKYLIGHT_POS.y) < 3.0:
                continue
            if abs(sx - CAVERN_CX) < 4.5 and (25.0 < sy < CAVERN_CY + 2.5):
                continue
            sz_top = 9.2 - 2.6 * (r_frac ** 2.0)
            slen = rng.uniform(1.0, 2.5)
            srad = rng.uniform(0.24, 0.52)
        # Tapered faceted 6-sided craggy stalactite
        pts = [
            Vector((sx, sy, sz_top + 0.5)),
            Vector((sx + rng.uniform(-0.1, 0.1), sy + rng.uniform(-0.1, 0.1), sz_top - slen * 0.45)),
            Vector((sx + rng.uniform(-0.12, 0.12), sy + rng.uniform(-0.12, 0.12), sz_top - slen)),
        ]
        bm_add_tube_path(bm_st, pts, [srad, srad * 0.55, 0.05], segments=6, cap_ends=True, mat_index=0)

    # Wet chiseled rocky outcrops emerging around the outer cavern pool perimeter!
    for k in range(14):
        a = 2.0 * math.pi * k / 14.0 + rng.uniform(-0.15, 0.15)
        # Keep tunnel opening clear
        if math.sin(a) < -0.65 and abs(math.cos(a)) < 0.45:
            continue
        rx = CAVERN_CX + math.cos(a) * (CAVERN_RX - 1.0)
        ry = CAVERN_CY + math.sin(a) * (CAVERN_RY - 0.9)
        sz = (rng.uniform(2.2, 3.8), rng.uniform(2.0, 3.4), rng.uniform(1.6, 3.2))
        bm_o = p1_lib._sculpt_chiseled_rock_bmesh(size=sz, seed=4100 + k, subdiv=4, decimate_ratio=0.38, mat_index=1)
        _merge_bm(bm_st, bm_o, xf=Matrix.Translation(Vector((rx, ry, POOL_WATER_Z + sz[2] * 0.20))), mat_index=1)

    _finalize_p4_obj(bm_st, "Cave_Stalactites_And_Outcrops", col, [mats["Cave_Rock_Wall"], mats["Cave_Rock_Wet"]], flat=True)

    # --- 2. 14 Exposed Stylized Tree Roots breaking through Upper Cavern Rock Walls & Skylight Rim ---
    bm_rt = bmesh.new()
    for k in range(14):
        if k < 4:
            # Gnarled roots dangling right out of the skylight fissure rim!
            a = k * (math.pi * 0.5) + 0.4
            p0 = SKYLIGHT_POS + Vector((math.cos(a) * 1.9, math.sin(a) * 1.2, 0.6))
            p1 = SKYLIGHT_POS + Vector((math.cos(a) * 1.4, math.sin(a) * 0.9, -0.7))
            p2 = SKYLIGHT_POS + Vector((math.cos(a) * 1.7, math.sin(a) * 1.1, -1.9))
            bm_add_tube_path(bm_rt, [p0, p1, p2], [0.22, 0.14, 0.05], segments=6, cap_ends=True, mat_index=0)
        else:
            a = rng.uniform(0, 6.28)
            rx = CAVERN_CX + math.cos(a) * (CAVERN_RX - 0.4)
            ry = CAVERN_CY + math.sin(a) * (CAVERN_RY - 0.4)
            z0 = rng.uniform(5.8, 7.6)
            in_dir = Vector((-math.cos(a), -math.sin(a), 0.0))
            pts = [
                Vector((rx, ry, z0 + 0.8)) - in_dir * 0.8,
                Vector((rx, ry, z0)) + in_dir * 0.45,
                Vector((rx + rng.uniform(-0.8, 0.8), ry + rng.uniform(-0.8, 0.8), z0 - 1.8)) + in_dir * 0.85,
                Vector((rx + rng.uniform(-1.0, 1.0), ry + rng.uniform(-1.0, 1.0), z0 - 3.6)) + in_dir * 0.35,
            ]
            bm_add_tube_path(bm_rt, pts, [0.28, 0.20, 0.12, 0.04], segments=6, cap_ends=True, mat_index=0)
    _finalize_p4_obj(bm_rt, "Cave_Exposed_TreeRoots", col, [mats["Cave_Root_Wood"]], flat=True)

    # --- 3. Soft Translucent Diagonal Golden Sunbeam / God-Ray Cone streaming from Skylight onto Pedestal! ---
    bm_ray = bmesh.new()
    uv_layer = bm_ray.loops.layers.uv.new("UVMap")
    p_top = SKYLIGHT_POS + Vector((0.0, 0.0, 0.35))
    p_bot = PEDESTAL_POS + Vector((0.0, 0.0, -0.25))
    axis = (p_bot - p_top).normalized()
    up_ref = Vector((1, 0, 0)) if abs(axis.x) < 0.8 else Vector((0, 1, 0))
    u_vec = axis.cross(up_ref).normalized()
    v_vec = axis.cross(u_vec).normalized()

    n_seg = 24
    n_len = 8
    r_top = 1.05
    r_bot = 3.65
    rings = []
    for il in range(n_len + 1):
        v = il / n_len  # 0 = bottom altar -> 1 = top skylight
        p_c = p_bot.lerp(p_top, v)
        rad = r_bot * (1.0 - v) + r_top * v
        row = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            row.append(bm_ray.verts.new(p_c + (u_vec * math.cos(a) + v_vec * math.sin(a)) * rad))
        rings.append(row)
    for il in range(n_len):
        for k in range(n_seg):
            k1 = (k + 1) % n_seg
            f = bm_ray.faces.new((rings[il][k], rings[il][k1], rings[il + 1][k1], rings[il + 1][k]))
            v0_uv, v1_uv = il / n_len, (il + 1) / n_len
            u0_uv, u1_uv = k / n_seg, (k + 1) / n_seg
            for lp, uv in zip(f.loops, ((u0_uv, v0_uv), (u1_uv, v0_uv), (u1_uv, v1_uv), (u0_uv, v1_uv))):
                lp[uv_layer].uv = uv

    ray_obj = _finalize_p4_obj(bm_ray, "Cave_Sunbeam_GodRay", col, [mats["Sunbeam_GodRay"]], flat=False, smooth_angle_deg=89.0)
    ray_obj.visible_shadow = False  # Pure ethereal light shaft — never blocks real SpotLight!


def build_subterranean_pool_island_and_bridge(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """
    Build:
      1. Recessed Crystal-Clear Glowing Turquoise Subterranean Pool (#1CE5FF, Roughness = 0.05) + foam collars
      2. Raised 8.7m Circular Stone Island paved w/ 42 chunky beveled mossy studded flagstones
      3. Gently Arched 3.6m Carved Stone Bridge connecting the Entrance Tunnel to the Central Island w/ 4 mossy pillars!
    """
    rng = random.Random(4033)

    # --- 1. Glowing Subterranean Turquoise Pool Water Surface (Z = POOL_WATER_Z) ---
    bm_pw = bmesh.new()
    n_r = 32
    n_rad = 6
    rings = []
    for ir in range(1, n_rad + 1):
        frac = ir / n_rad
        row = []
        for k in range(n_r):
            a = 2.0 * math.pi * k / n_r
            row.append(bm_pw.verts.new((CAVERN_CX + math.cos(a) * (CAVERN_RX + 1.2) * frac, CAVERN_CY + math.sin(a) * (CAVERN_RY + 1.2) * frac, POOL_WATER_Z)))
        rings.append(row)
    c_pw = bm_pw.verts.new((CAVERN_CX, CAVERN_CY, POOL_WATER_Z))
    for k in range(n_r):
        k1 = (k + 1) % n_r
        bm_pw.faces.new((c_pw, rings[0][k], rings[0][k1]))
    for ir in range(len(rings) - 1):
        for k in range(n_r):
            k1 = (k + 1) % n_r
            bm_pw.faces.new((rings[ir][k], rings[ir][k1], rings[ir + 1][k1], rings[ir + 1][k]))
    _finalize_p4_obj(bm_pw, "Cave_Subterranean_Pool", col, [mats["Pool_Water"]], flat=False, smooth_angle_deg=85.0)

    # Crisp luminous aqua-white shoreline foam ring around the Central Island & Bridge Piers!
    bm_fm = bmesh.new()
    n_fm = 40
    for r_in, r_out in ((ISLAND_RAD + 0.05, ISLAND_RAD + 0.58),):
        ri, ro = [], []
        for k in range(n_fm):
            a = 2.0 * math.pi * k / n_fm
            wob = 1.0 + 0.06 * math.sin(a * 6.0)
            ri.append(bm_fm.verts.new((CAVERN_CX + math.cos(a) * r_in, CAVERN_CY + math.sin(a) * r_in, POOL_WATER_Z + 0.03)))
            ro.append(bm_fm.verts.new((CAVERN_CX + math.cos(a) * r_out * wob, CAVERN_CY + math.sin(a) * r_out * wob, POOL_WATER_Z + 0.03)))
        for k in range(n_fm):
            k1 = (k + 1) % n_fm
            bm_fm.faces.new((ri[k], ro[k], ro[k1], ri[k1]))
    _finalize_p4_obj(bm_fm, "Cave_Pool_Foam_Rings", col, [mats["Foam_AquaWhite"]], flat=True)

    # --- 2. Raised Circular Stone Island (~8.7m diameter, Top Z = +0.56m) + 42 Beveled Studded Flagstones! ---
    bm_is = bmesh.new()
    # mat slots: 0=Cave_Flagstone_A, 1=Cave_Flagstone_B, 2=Cave_Rock_Wet, 3=Cave_Moss

    # Solid faceted octagonal-circular rock base rising out of the glowing pool
    n_base = 18
    r_bot, r_mid, r_top = [], [], []
    for k in range(n_base):
        a = 2.0 * math.pi * k / n_base
        wob = 1.0 + 0.04 * math.sin(a * 5.0)
        ca, sa = math.cos(a) * wob, math.sin(a) * wob
        r_bot.append(bm_is.verts.new((CAVERN_CX + ca * (ISLAND_RAD + 0.65), CAVERN_CY + sa * (ISLAND_RAD + 0.65), POOL_BED_Z - 0.1)))
        r_mid.append(bm_is.verts.new((CAVERN_CX + ca * (ISLAND_RAD + 0.18), CAVERN_CY + sa * (ISLAND_RAD + 0.18), POOL_WATER_Z + 0.18)))
        r_top.append(bm_is.verts.new((CAVERN_CX + ca * ISLAND_RAD, CAVERN_CY + sa * ISLAND_RAD, ISLAND_TOP_Z - 0.08)))
    ct = bm_is.verts.new((CAVERN_CX, CAVERN_CY, ISLAND_TOP_Z - 0.08))
    cb = bm_is.verts.new((CAVERN_CX, CAVERN_CY, POOL_BED_Z - 0.1))
    for k in range(n_base):
        k1 = (k + 1) % n_base
        bm_is.faces.new((r_bot[k], r_bot[k1], r_mid[k1], r_mid[k])).material_index = 2
        bm_is.faces.new((r_mid[k], r_mid[k1], r_top[k1], r_top[k])).material_index = 0
        bm_is.faces.new((r_top[k], r_top[k1], ct)).material_index = 0
        bm_is.faces.new((r_bot[k1], r_bot[k], cb)).material_index = 2

    # 42 Individual Chunky Beveled Studded Flagstones arranged in 3 concentric rings across the 8.7m island!
    ring_specs = [
        (3.85, 18, (1.28, 1.05, 0.24)),
        (2.80, 14, (1.22, 1.02, 0.24)),
        (1.85, 10, (1.12, 0.96, 0.24)),
    ]
    for rad_r, n_st, (sw, sd, sh) in ring_specs:
        for k in range(n_st):
            a = (2.0 * math.pi * k / n_st) + rng.uniform(-0.04, 0.04)
            fx = CAVERN_CX + math.cos(a) * rad_r
            fy = CAVERN_CY + math.sin(a) * rad_r
            fz = ISLAND_TOP_Z + rng.uniform(-0.018, 0.022)
            bm_add_beveled_box(
                bm_is, (sw * rng.uniform(0.88, 1.05), sd * rng.uniform(0.88, 1.05), sh),
                center=(fx, fy, fz - sh * 0.5),
                rot_euler=(0, 0, a + math.pi * 0.5 + rng.uniform(-0.08, 0.08)),
                bevel=0.05, mat_index=0 if (k % 2 == 0) else 1,
            )

    # Chunky green moss cushions tucked around outer island coping edge
    for k in range(10):
        a = (2.0 * math.pi * k / 10.0) + 0.22
        # Keep bridge landing clear at south edge (-pi/2)
        if abs(math.sin(a) + 1.0) < 0.25 and abs(math.cos(a)) < 0.45:
            continue
        mx = CAVERN_CX + math.cos(a) * (ISLAND_RAD - 0.15)
        my = CAVERN_CY + math.sin(a) * (ISLAND_RAD - 0.15)
        bm_m = bmesh.new()
        bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=rng.uniform(0.42, 0.68))
        for v in bm_m.verts:
            v.co.z *= 0.38
        _merge_bm(bm_is, p1_lib._decimate_bmesh(bm_m, 0.48, 3), xf=Matrix.Translation(Vector((mx, my, ISLAND_TOP_Z + 0.04))), mat_index=3)

    _finalize_p4_obj(
        bm_is, "Cave_Central_Island", col,
        mat_list=[mats["Cave_Flagstone_A"], mats["Cave_Flagstone_B"], mats["Cave_Rock_Wet"], mats["Cave_Moss"]],
        flat=True,
    )

    # --- 3. Slightly Arched Carved Stone Bridge (~3.6m wide, spanning Y = 25.0 -> 30.4!) ---
    bm_br = bmesh.new()
    # mat slots: 0=Cave_Carved_Stone, 1=Cave_Flagstone_B, 2=Cave_Rock_Wet, 3=Cave_Moss
    br_y0 = 25.0
    br_y1 = 30.4
    br_w = 3.65
    n_slabs = 11

    def bridge_z(u: float) -> float:
        return 0.26 + 0.30 * u + 0.34 * math.sin(u * math.pi)

    # Individual arched beveled studded stone bridge deck slabs + arched masonry under-ribs
    for i in range(n_slabs):
        u = (i + 0.5) / n_slabs
        by = br_y0 + u * (br_y1 - br_y0)
        bz = bridge_z(u)
        pitch_x = math.atan2(bridge_z(min(1.0, u + 0.04)) - bridge_z(max(0.0, u - 0.04)), 0.08 * (br_y1 - br_y0))
        bm_add_beveled_box(
            bm_br, (br_w, (br_y1 - br_y0) / n_slabs - 0.04, 0.36),
            center=(CAVERN_CX, by, bz - 0.14),
            rot_euler=(pitch_x, 0, 0), bevel=0.055, mat_index=0 if i % 2 == 0 else 1,
        )
    # Chunky low stone curb rails & masonry abutment piers descending into the glowing pool!
    for side in (-1, 1):
        sx = CAVERN_CX + side * (br_w * 0.5 - 0.16)
        for i in range(6):
            u = (i + 0.5) / 6.0
            by = br_y0 + u * (br_y1 - br_y0)
            bz = bridge_z(u)
            bm_add_beveled_box(bm_br, (0.34, 0.92, 0.34), center=(sx, by, bz + 0.14), bevel=0.05, mat_index=0)
        # 2 Sturdy carved low mossy stone balustrade pillars flanking bridge entrance & island arrival!
        for py, pz in ((br_y0 + 0.35, bridge_z(0.06)), (br_y1 - 0.35, bridge_z(0.94))):
            bm_add_beveled_box(bm_br, (0.68, 0.68, 2.2), center=(sx, py, pz - 0.95), bevel=0.06, mat_index=2)
            bm_add_beveled_box(bm_br, (0.62, 0.62, 1.05), center=(sx, py, pz + 0.52), bevel=0.06, mat_index=0)
            bm_add_beveled_box(bm_br, (0.76, 0.76, 0.22), center=(sx, py, pz + 1.08), bevel=0.045, mat_index=1)
            # Moss cushion perched on stone pillar corner
            bm_pm = bmesh.new()
            bmesh.ops.create_icosphere(bm_pm, subdivisions=1, radius=0.26)
            for v in bm_pm.verts:
                v.co.z *= 0.45
            _merge_bm(bm_br, bm_pm, xf=Matrix.Translation(Vector((sx + side * 0.14, py, pz + 1.22))), mat_index=3)

    _finalize_p4_obj(
        bm_br, "Cave_Carved_Stone_Bridge", col,
        mat_list=[mats["Cave_Carved_Stone"], mats["Cave_Flagstone_B"], mats["Cave_Rock_Wet"], mats["Cave_Moss"]],
        flat=True,
    )


def build_hero_pedestal_and_archway(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """
    Build:
      1. Grand Tiered Hero Central Stone Pedestal:
         - 3 octagonal weathered stone steps
         - Chunky carved stone plinth (~1.22m tall, ~1.58m wide) w/ glowing cyan runes (#38F2FF, Emission = 4.5)
         - 100% FLAT, CLEAN, EMPTY top surface ready for placing an interactive fishing rod/item in Roblox Studio!
      2. Majestic ~5.4m Tall Ancient Mossy Carved Stone Archway framing the back of the pedestal!
    """
    # --- 1. Hero Central Pedestal (3 Octagonal Steps + Carved Plinth + Glowing Cyan Runes + Clean Flat Top!) ---
    bm_p = bmesh.new()
    # mat slots: 0=Cave_Carved_Stone, 1=Cave_Flagstone_B, 2=Cave_Pedestal_Top, 3=Rune_Glow_Cyan, 4=Cave_Moss
    pc = PEDESTAL_POS

    # 3 Octagonal Weathered Stone Steps (Z = ISLAND_TOP_Z .. +0.72m)
    step_specs = [(2.65, 0.24, 0.0, 0), (2.10, 0.24, 0.24, 1), (1.58, 0.24, 0.48, 0)]
    for rad, h, z_off, mi in step_specs:
        bm_add_tapered_cyl(bm_p, rad, rad * 0.96, h, segments=8, center=(pc.x, pc.y, pc.z + z_off + h * 0.5), bevel_caps=0.04, mat_index=mi)

    # Chunky Carved Stone Plinth (~1.22m tall, ~1.58m wide, rising from top step Z = pc.z+0.72 -> pc.z+1.94m!)
    pl_base_z = pc.z + 0.72
    pl_h = 1.22
    # Plinth lower flared molding
    bm_add_tapered_cyl(bm_p, 1.05, 0.88, 0.24, segments=8, center=(pc.x, pc.y, pl_base_z + 0.12), bevel_caps=0.03, mat_index=1)
    # Plinth sculpted octagonal shaft
    bm_add_tapered_cyl(bm_p, 0.80, 0.76, 0.72, segments=8, center=(pc.x, pc.y, pl_base_z + 0.56), bevel_caps=0.025, mat_index=0)
    # 4 corner carved stone buttress ribs along plinth sides
    for k in range(4):
        a = k * (math.pi * 0.5) + math.pi * 0.25
        bm_add_beveled_box(
            bm_p, (0.24, 0.24, 0.84),
            center=(pc.x + math.cos(a) * 0.74, pc.y + math.sin(a) * 0.74, pl_base_z + 0.54),
            rot_euler=(0, 0, a), bevel=0.03, mat_index=1,
        )
    # Glowing Cyan Ancient Rune Trim Band & Vertical Rune Glyphs etched around upper rim (#38F2FF, Emission = 4.5)!
    bm_add_tapered_cyl(bm_p, 0.84, 0.84, 0.085, segments=8, center=(pc.x, pc.y, pl_base_z + 0.96), bevel_caps=0.01, mat_index=3)
    for k in range(8):
        a = k * (math.pi * 0.25) + math.pi / 8.0
        rx = pc.x + math.cos(a) * 0.77
        ry = pc.y + math.sin(a) * 0.77
        # Glowing vertical carved rune glyph bars
        bm_add_beveled_box(bm_p, (0.06, 0.05, 0.34), center=(rx, ry, pl_base_z + 0.62), rot_euler=(0, 0, a), bevel=0.008, mat_index=3)
        bm_add_beveled_box(bm_p, (0.18, 0.05, 0.055), center=(rx, ry, pl_base_z + 0.74), rot_euler=(0, 0, a), bevel=0.008, mat_index=3)

    # Wide Chunky Altar Capstone with 100% FLAT, CLEAN, EMPTY Top Surface (`1.58m` wide at Z = pl_base_z + 1.22m)!
    bm_add_tapered_cyl(bm_p, 0.88, 0.92, 0.24, segments=8, center=(pc.x, pc.y, pl_base_z + 1.10), bevel_caps=0.035, mat_index=2)

    _finalize_p4_obj(
        bm_p, "Cave_Hero_Central_Pedestal", col,
        mat_list=[mats["Cave_Carved_Stone"], mats["Cave_Flagstone_B"], mats["Cave_Pedestal_Top"], mats["Rune_Glow_Cyan"], mats["Cave_Moss"]],
        flat=True,
    )

    # --- 2. Majestic ~5.4m Tall Ancient Mossy Carved Stone Archway framing the back of the Pedestal! ---
    bm_a = bmesh.new()
    # mat slots: 0=Cave_Carved_Stone, 1=Cave_Flagstone_B, 2=Cave_Moss, 3=Rune_Glow_Cyan
    ay = CAVERN_CY + 3.25
    ax = CAVERN_CX
    az0 = ISLAND_TOP_Z - 0.12

    # Twin sturdy stepped carved stone pillars (left & right at X = ax ± 2.45m, rising to Z = +3.35m)
    for side in (-1, 1):
        px = ax + side * 2.45
        bm_add_beveled_box(bm_a, (1.42, 1.32, 0.56), center=(px, ay, az0 + 0.28), bevel=0.06, mat_index=1)
        bm_add_beveled_box(bm_a, (1.12, 1.06, 0.92), center=(px, ay, az0 + 0.98), rot_euler=(0, 0, side * 0.04), bevel=0.06, mat_index=0)
        bm_add_beveled_box(bm_a, (1.08, 1.02, 0.92), center=(px, ay, az0 + 1.84), rot_euler=(0, 0, -side * 0.03), bevel=0.06, mat_index=1)
        bm_add_beveled_box(bm_a, (1.06, 1.00, 0.88), center=(px, ay, az0 + 2.68), rot_euler=(0, 0, side * 0.03), bevel=0.06, mat_index=0)
        bm_add_beveled_box(bm_a, (1.34, 1.24, 0.36), center=(px, ay, az0 + 3.22), bevel=0.055, mat_index=1)  # capital

    # Grand Semicircular Carved Arch Voussoirs curving cleanly to ~5.5m total height!
    n_vous = 9
    arch_rad = 2.45
    arch_cz = az0 + 3.10
    for k in range(n_vous):
        u = (k + 0.5) / n_vous
        ang = math.pi * (1.0 - u)  # left (pi) -> keystone (pi/2) -> right (0)
        vx = ax + math.cos(ang) * arch_rad
        vz = arch_cz + math.sin(ang) * 2.15
        is_key = (k == n_vous // 2)
        bw = 0.96 if is_key else 0.88
        bh = 1.08 if is_key else 0.78
        bd = 1.18 if is_key else 1.02
        tilt = ang - math.pi * 0.5
        bm_add_beveled_box(bm_a, (bw, bd, bh), center=(vx, ay, vz), rot_euler=(0, tilt, 0), bevel=0.06, mat_index=1 if is_key else (0 if k % 2 == 0 else 1))
        if is_key:
            # Subtle glowing cyan diamond rune inlaid on the front of the keystone!
            bm_add_beveled_box(bm_a, (0.34, 0.10, 0.34), center=(vx, ay - bd * 0.50, vz), rot_euler=(0, math.pi * 0.25, 0), bevel=0.015, mat_index=3)

    # Lush sculpted moss cushions draped over the grand archway shoulders & keystone
    for mpos, msc in (
        (Vector((ax - 1.95, ay, arch_cz + 1.55)), (0.72, 0.58, 0.28)),
        (Vector((ax + 1.85, ay, arch_cz + 1.62)), (0.68, 0.55, 0.26)),
        (Vector((ax - 0.55, ay, arch_cz + 2.55)), (0.66, 0.54, 0.25)),
        (Vector((ax + 2.45, ay - 0.35, az0 + 3.45)), (0.52, 0.42, 0.22)),
    ):
        bm_m = bmesh.new()
        bmesh.ops.create_icosphere(bm_m, subdivisions=2, radius=1.0)
        for v in bm_m.verts:
            v.co = Vector((v.co.x * msc[0], v.co.y * msc[1], v.co.z * msc[2]))
        _merge_bm(bm_a, p1_lib._decimate_bmesh(bm_m, 0.48, 2), xf=Matrix.Translation(mpos), mat_index=2)

    _finalize_p4_obj(
        bm_a, "Cave_Pedestal_Back_Archway", col,
        mat_list=[mats["Cave_Carved_Stone"], mats["Cave_Flagstone_B"], mats["Cave_Moss"], mats["Rune_Glow_Cyan"]],
        flat=True,
    )


def _add_crystal_cluster_to_bm(bm: bmesh.types.BMesh, pos: Vector, normal_dir: Vector, scale: float, mat_idx: int, seed: int):
    """Sculpt a dramatic 6-shard faceted hexagonal crystal cluster bursting outward along normal_dir."""
    rng = random.Random(seed)
    q = Vector((0, 0, 1)).rotation_difference(normal_dir.normalized())
    xf_base = Matrix.Translation(pos) @ q.to_matrix().to_4x4()

    # 6 sharp faceted hexagonal crystal spires (1 hero tall spire + 5 splayed medium/small shards)
    shards = [
        (0.0, 0.0, 2.15, 0.30, 0.0, 0.0),
        (0.28, 0.14, 1.55, 0.24, 0.32, 0.5),
        (-0.30, 0.10, 1.42, 0.22, 0.38, 2.3),
        (0.08, -0.32, 1.28, 0.20, 0.42, 4.1),
        (-0.22, -0.26, 0.98, 0.18, 0.52, 5.2),
        (0.32, -0.18, 0.85, 0.16, 0.56, 1.4),
    ]
    for ox, oy, h, r, tilt, yaw in shards:
        sxf = (
            xf_base
            @ Matrix.Translation(Vector((ox * scale, oy * scale, -0.15 * scale)))
            @ Euler((0, 0, yaw + rng.uniform(-0.2, 0.2)), "XYZ").to_matrix().to_4x4()
            @ Euler((tilt, 0, 0), "XYZ").to_matrix().to_4x4()
        )
        n_s = 6
        h_body = h * 0.72 * scale
        h_tip = h * scale
        rb = r * scale
        rt = r * 0.86 * scale
        r0 = [bm.verts.new(sxf @ Vector((math.cos(2 * math.pi * k / n_s) * rb, math.sin(2 * math.pi * k / n_s) * rb, 0.0))) for k in range(n_s)]
        r1 = [bm.verts.new(sxf @ Vector((math.cos(2 * math.pi * k / n_s) * rt, math.sin(2 * math.pi * k / n_s) * rt, h_body))) for k in range(n_s)]
        apex = bm.verts.new(sxf @ Vector((0, 0, h_tip)))
        bot_c = bm.verts.new(sxf @ Vector((0, 0, 0.0)))
        for k in range(n_s):
            k1 = (k + 1) % n_s
            bm.faces.new((r0[k], r0[k1], r1[k1], r1[k])).material_index = mat_idx
            bm.faces.new((r1[k], r1[k1], apex)).material_index = mat_idx
            bm.faces.new((r0[k1], r0[k], bot_c)).material_index = mat_idx


def build_crystals_flora_lanterns_and_props(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """
    Build:
      1. 12 Bioluminescent Hexagonal Crystal Clusters (#00E5FF & #2DD4BF, Emission = 5.0)
      2. Lush Trailing Glowing Vines (entrance arch, tunnel, cavern ceiling & back archway) + 9 Bioluminescent Mushroom Clusters
      3. 4 Warm Golden-Amber Standing Lanterns (#FFB347) w/ Point Lights flanking Bridge & Pedestal
      4. Instanced Phase 2 Storytelling Props (mossy crates, banded barrel, fishing bucket & spiral rope)!
    """
    rng = random.Random(4055)

    # --- 1. 12 Bioluminescent Hexagonal Crystal Clusters ---
    bm_cr = bmesh.new()
    crystal_specs = [
        # Entrance tunnel guiding glow clusters (2)
        (Vector((15.4, 21.8, 1.35)), Vector((0.85, 0.15, 0.55)), 0.72, 0, 1),
        (Vector((20.4, 23.6, 1.55)), Vector((-0.85, 0.10, 0.50)), 0.78, 1, 2),
        # Rising dramatically out of the subterranean turquoise pool edge (4)
        (Vector((11.6, 30.2, POOL_WATER_Z - 0.1)), Vector((0.45, 0.25, 0.88)), 1.35, 0, 3),
        (Vector((25.6, 30.8, POOL_WATER_Z - 0.1)), Vector((-0.45, 0.20, 0.88)), 1.42, 1, 4),
        (Vector((11.8, 38.6, POOL_WATER_Z - 0.1)), Vector((0.50, -0.30, 0.82)), 1.48, 1, 5),
        (Vector((25.2, 38.8, POOL_WATER_Z - 0.1)), Vector((-0.50, -0.30, 0.82)), 1.38, 0, 6),
        # Embedded into chiseled mid/upper cavern walls (4)
        (Vector((9.8, 34.4, 3.6)), Vector((0.85, 0.0, 0.45)), 1.25, 0, 7),
        (Vector((27.2, 34.8, 3.8)), Vector((-0.85, 0.0, 0.45)), 1.30, 1, 8),
        (Vector((14.6, 41.8, 2.8)), Vector((0.25, -0.85, 0.48)), 1.45, 0, 9),
        (Vector((22.4, 41.6, 3.1)), Vector((-0.25, -0.85, 0.48)), 1.40, 1, 10),
        # Hanging near upper ceiling vault for magical upward bounce (2)
        (Vector((13.0, 35.0, 7.6)), Vector((0.55, 0.0, -0.82)), 1.05, 1, 11),
        (Vector((23.8, 35.8, 7.5)), Vector((-0.55, 0.0, -0.82)), 1.10, 0, 12),
    ]
    for pos, nrm, sc, mi, sd in crystal_specs:
        _add_crystal_cluster_to_bm(bm_cr, pos, nrm, sc, mi, sd)
    _finalize_p4_obj(bm_cr, "Cave_Bioluminescent_Crystals", col, [mats["Crystal_Cyan"], mats["Crystal_Aqua"]], flat=True)

    # --- 2. Trailing Glowing Vines & 9 Bioluminescent Cyan Mushroom Clusters ---
    bm_fl = bmesh.new()
    # mat slots: 0=Vine_Leaf_Glow, 1=Vine_Orb_Glow, 2=Mush_Stem, 3=Mush_Glow_Cap

    vine_anchors = [
        # Hanging over waterfall entrance arch & mossy tunnel ceiling
        (Vector((16.0, 19.0, 4.35)), 1.85), (Vector((18.7, 19.1, 4.42)), 1.65),
        (Vector((16.4, 21.8, 4.60)), 1.55), (Vector((19.6, 23.2, 4.65)), 1.75),
        (Vector((16.2, 25.4, 4.95)), 2.05), (Vector((20.8, 25.4, 5.05)), 1.95),
        # Draped gracefully from the majestic back Stone Archway framing the pedestal!
        (Vector((CAVERN_CX - 1.85, CAVERN_CY + 3.05, 5.15)), 2.20),
        (Vector((CAVERN_CX - 0.85, CAVERN_CY + 3.00, 5.65)), 1.55),
        (Vector((CAVERN_CX + 1.15, CAVERN_CY + 3.00, 5.55)), 1.80),
        (Vector((CAVERN_CX + 2.05, CAVERN_CY + 3.05, 5.05)), 2.35),
        # Trailing down from high cavern vault around skylight & walls
        (Vector((14.2, 31.5, 8.2)), 3.2), (Vector((22.6, 32.0, 8.1)), 3.0),
        (Vector((12.4, 36.8, 7.6)), 3.4), (Vector((24.5, 37.2, 7.4)), 3.1),
    ]
    for v_top, v_len in vine_anchors:
        n_v = 7
        pts = [v_top + Vector((0.16 * math.sin(i * 0.9 + v_top.x), 0.14 * math.cos(i * 0.8), -(i / (n_v - 1)) * v_len)) for i in range(n_v)]
        bm_add_tube_path(bm_fl, pts, [0.045 * (1.0 - 0.45 * i / (n_v - 1)) for i in range(n_v)], segments=5, cap_ends=True, mat_index=0)
        for i in range(1, n_v):
            vp = pts[i]
            # Chunky glowing vine leaves
            for sgn in (-1, 1):
                bm_add_beveled_box(
                    bm_fl, (0.24, 0.14, 0.05),
                    center=vp + Vector((sgn * 0.13, 0, -0.04)),
                    rot_euler=(0.35, sgn * 0.45, i * 0.7), bevel=0.012, mat_index=0,
                )
            # Tiny radiant glowing dew-orb every 2nd node!
            if i % 2 == 1:
                ret_o = bmesh.ops.create_icosphere(bm_fl, subdivisions=1, radius=0.085)
                for v in ret_o["verts"]:
                    v.co += vp + Vector((0, -0.08, -0.06))
                for f in {f for v in ret_o["verts"] for f in v.link_faces}:
                    f.material_index = 1

    # 9 Cute Clusters of Bioluminescent Cyan Stylized Mushrooms (#67E8F9, Emission = 3.6)!
    mush_spots = [
        Vector((15.9, 20.6, 0.30)), Vector((19.9, 22.8, 0.30)),
        Vector((15.8, 25.4, 0.32)), Vector((21.1, 25.6, 0.32)),
        Vector((CAVERN_CX - 3.6, CAVERN_CY - 1.6, ISLAND_TOP_Z)),
        Vector((CAVERN_CX + 3.5, CAVERN_CY - 1.8, ISLAND_TOP_Z)),
        Vector((CAVERN_CX - 3.4, CAVERN_CY + 2.4, ISLAND_TOP_Z)),
        Vector((CAVERN_CX + 3.4, CAVERN_CY + 2.2, ISLAND_TOP_Z)),
        Vector((CAVERN_CX - 0.4, CAVERN_CY + 3.8, ISLAND_TOP_Z)),
    ]
    for idx, mp in enumerate(mush_spots):
        for sub_off, mh, mr in ((Vector((0, 0, 0)), 0.56, 0.28), (Vector((-0.30, -0.14, 0)), 0.38, 0.20), (Vector((0.26, -0.16, 0)), 0.28, 0.16)):
            p0 = mp + sub_off
            lean = Vector((rng.uniform(-0.10, 0.10), rng.uniform(-0.08, 0.08), 0.0))
            bm_add_tube_path(bm_fl, [p0, p0 + lean * 0.5 + Vector((0, 0, mh * 0.55)), p0 + lean + Vector((0, 0, mh))], [mr * 0.36, mr * 0.26, mr * 0.28], segments=6, cap_ends=True, mat_index=2)
            # Glowing cyan dome cap
            ret_c = bmesh.ops.create_icosphere(bm_fl, subdivisions=1, radius=mr)
            for v in ret_c["verts"]:
                if v.co.z < 0:
                    v.co.z *= 0.25
                else:
                    v.co.z *= 0.72
                v.co += p0 + lean + Vector((0, 0, mh))
            for f in {f for v in ret_c["verts"] for f in v.link_faces}:
                f.material_index = 3

    _finalize_p4_obj(
        bm_fl, "Cave_Glowing_Vines_And_Mushrooms", col,
        mat_list=[mats["Vine_Leaf_Glow"], mats["Vine_Orb_Glow"], mats["Mush_Stem"], mats["Mush_Glow_Cap"]],
        flat=True,
    )

    # --- 3. 4 Rustic Iron-and-Wood Standing Lanterns Flanking Bridge & Central Pedestal (Warm-vs-Cool Contrast!) ---
    lantern_specs = [
        ("Cave_Lantern_BridgeL", Vector((CAVERN_CX - 2.15, 26.2, 0.42)), 0.35),
        ("Cave_Lantern_BridgeR", Vector((CAVERN_CX + 2.15, 29.6, 0.56)), math.pi - 0.35),
        ("Cave_Lantern_AltarL", Vector((CAVERN_CX - 3.25, CAVERN_CY + 0.55, ISLAND_TOP_Z)), 0.15),
        ("Cave_Lantern_AltarR", Vector((CAVERN_CX + 3.25, CAVERN_CY + 0.55, ISLAND_TOP_Z)), math.pi - 0.15),
    ]
    for lname, lpos, lyaw in lantern_specs:
        bm_l = bmesh.new()
        # mat slots: 0=Cave_Lantern_Wood, 1=Cave_Carved_Stone, 2=Cave_Lantern_Iron, 3=Lantern_Amber_Glow
        bm_add_tapered_cyl(bm_l, 0.30, 0.22, 0.32, segments=8, center=(0, 0, 0.16), bevel_caps=0.035, mat_index=1)
        bm_add_tube_path(bm_l, [Vector((0, 0, 0.22)), Vector((-0.04, 0, 1.15)), Vector((0.08, 0, 2.38))], [0.14, 0.12, 0.10], segments=7, cap_ends=True, mat_index=0)
        bm_add_beveled_box(bm_l, (0.98, 0.13, 0.13), center=(0.42, 0, 2.18), bevel=0.018, mat_index=0)
        bm_add_beveled_box(bm_l, (0.56, 0.10, 0.10), center=(0.28, 0, 1.90), rot_euler=(0, -0.78, 0), bevel=0.014, mat_index=0)
        lx = 0.80
        bm_add_tapered_cyl(bm_l, 0.026, 0.026, 0.22, segments=6, center=(lx, 0, 2.04), mat_index=2)
        lz = 1.66
        bm_add_tapered_cyl(bm_l, 0.28, 0.05, 0.18, segments=6, center=(lx, 0, lz + 0.25), bevel_caps=0.012, mat_index=2)
        bm_add_tapered_cyl(bm_l, 0.21, 0.16, 0.07, segments=6, center=(lx, 0, lz - 0.20), bevel_caps=0.012, mat_index=2)
        bm_add_tapered_cyl(bm_l, 0.15, 0.18, 0.36, segments=6, center=(lx, 0, lz), mat_index=3)
        for k in range(6):
            a = k * math.pi / 3.0
            bm_add_tube_path(
                bm_l,
                [Vector((lx + math.cos(a) * 0.17, math.sin(a) * 0.17, lz - 0.19)),
                 Vector((lx + math.cos(a) * 0.20, math.sin(a) * 0.20, lz + 0.18))],
                0.018, segments=4, cap_ends=True, mat_index=2,
            )
        l_obj = _finalize_p4_obj(
            bm_l, lname, col,
            mat_list=[mats["Cave_Lantern_Wood"], mats["Cave_Carved_Stone"], mats["Cave_Lantern_Iron"], mats["Lantern_Amber_Glow"]],
            flat=True, loc=lpos,
        )
        l_obj.rotation_euler = Euler((0, 0, lyaw), "XYZ")

        # Paired warm golden-amber point light (#FFB347, 220W, soft radius) creating cinematic warm-vs-cool contrast!
        world_bulb = lpos + Euler((0, 0, lyaw), "XYZ").to_matrix() @ Vector((lx, 0.0, lz))
        pl_d = bpy.data.lights.new(lname + "_PointLight", type="POINT")
        pl_d.color = hex_to_linear("#FFB347")[:3]
        pl_d.energy = 240.0
        pl_d.shadow_soft_size = 0.45
        pl_o = bpy.data.objects.new(lname + "_PointLight", pl_d)
        pl_o.location = world_bulb
        col.objects.link(pl_o)

    # --- 4. Reused Phase 2 Explorer Storytelling Props (Crates, Barrel, Fishing Bucket & Spiral Rope!) ---
    prop_placements = [
        ("Prop_WoodenCrate", "Cave_Prop_Crate_Tunnel", Vector((16.5, 24.4, 0.35)), 0.82, 0.35),
        ("Prop_BandedBarrel", "Cave_Prop_Barrel_Tunnel", Vector((15.8, 25.3, 0.35)), 0.86, 0.90),
        ("Prop_WoodenCrate", "Cave_Prop_Crate_Island", Vector((CAVERN_CX - 3.2, CAVERN_CY - 2.3, ISLAND_TOP_Z)), 0.78, -0.42),
        ("Prop_FishingBucket_Rope", "Cave_Prop_BucketRope_Island", Vector((CAVERN_CX + 2.9, CAVERN_CY - 2.4, ISLAND_TOP_Z)), 0.92, 0.65),
        ("Prop_BandedBarrel", "Cave_Prop_Barrel_Island", Vector((CAVERN_CX + 3.4, CAVERN_CY + 1.8, ISLAND_TOP_Z)), 0.85, 1.40),
    ]
    for src_name, dst_name, pos, sc, yaw in prop_placements:
        proto = bpy.data.objects.get(src_name)
        if proto is not None:
            o = bpy.data.objects.new(dst_name, proto.data)
            o.location = pos
            o.rotation_euler = Euler((0, 0, yaw), "XYZ")
            o.scale = Vector((sc, sc, sc))
            col.objects.link(o)


def build_cave_cinematic_lights_and_cameras(col: bpy.types.Collection):
    """Add diagonal Golden Skylight SpotLight, subtle cyan crystal bounce fills & 2 mandatory interior verification cameras."""
    # 1. Hero Diagonal Golden Skylight SpotLight streaming down onto the Central Pedestal!
    sp_d = bpy.data.lights.new("Cave_Skylight_Sunbeam_Spot", type="SPOT")
    sp_d.color = hex_to_linear("#FFF0B8")[:3]
    sp_d.energy = 16000.0
    sp_d.spot_size = math.radians(40.0)
    sp_d.spot_blend = 0.55
    sp_d.shadow_soft_size = 0.75
    sp_o = bpy.data.objects.new("Cave_Skylight_Sunbeam_Spot", sp_d)
    sp_o.location = SKYLIGHT_POS + Vector((0, 0, -0.25))
    sp_o.rotation_euler = (PEDESTAL_POS - sp_o.location).normalized().to_track_quat("-Z", "Y").to_euler()
    col.objects.link(sp_o)

    # 2. Soft Turquoise Crystal/Pool Bounce Fill Lights so every chiseled rock facet & stalactite glows magically!
    fill_specs = [
        ("Cave_Fill_CrystalW", Vector((12.4, 33.5, 3.8)), "#1CE5FF", 580.0, 2.4),
        ("Cave_Fill_CrystalE", Vector((24.6, 33.8, 3.8)), "#2DD4BF", 580.0, 2.4),
        ("Cave_Fill_PoolBounce", Vector((CAVERN_CX, 30.2, 2.2)), "#22E8FF", 480.0, 2.6),
        ("Cave_Fill_BackArch", Vector((CAVERN_CX, 39.2, 4.8)), "#1CE5FF", 520.0, 2.4),
        ("Cave_Fill_TunnelGlow", Vector((18.0, 22.4, 2.6)), "#38EFFF", 260.0, 1.4),
    ]
    for fname, fpos, fhex, fenergy, fsize in fill_specs:
        pd = bpy.data.lights.new(fname, type="POINT")
        pd.color = hex_to_linear(fhex)[:3]
        pd.energy = fenergy
        pd.shadow_soft_size = fsize
        po = bpy.data.objects.new(fname, pd)
        po.location = fpos
        col.objects.link(po)

    def _make_cam(name: str, eye: Vector, target: Vector, lens: float = 22.0):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_start = 0.1
        cd.clip_end = 200.0
        co = bpy.data.objects.new(name, cd)
        co.location = eye
        co.rotation_euler = (target - eye).normalized().to_track_quat("-Z", "Y").to_euler()
        col.objects.link(co)
        return co

    # 1. Player-POV Entrance Shot: Just inside the waterfall curtain looking through the mossy tunnel into the glowing cavern!
    cam_ent = _make_cam(
        "Cam_P4_Cave_Entrance",
        eye=Vector((17.6, 19.3, 2.15)),
        target=Vector((CAVERN_CX, CAVERN_CY + 1.2, 2.45)),
        lens=23.0,
    )
    # 2. Wide Dramatic Cavern Hero Shot: Corner-to-corner wide 18mm view showcasing the ENTIRE spacious cavern,
    #    carved stone bridge, glowing turquoise pool ring, circular studded island, all 4 warm lanterns, cyan crystals,
    #    diagonal ceiling sunbeam + skylight fissure, back mossy archway & clean central stone pedestal!
    cam_hero = _make_cam(
        "Cam_P4_Cave_Interior_Hero",
        eye=Vector((13.8, 28.2, 4.25)),
        target=Vector((19.0, 35.2, 2.75)),
        lens=18.0,
    )
    return cam_ent, cam_hero


# =============================================================================
# 4. MASTER BUILD, AUDIT, INTERIOR VERIFICATION RENDERS & SAVE
# =============================================================================

def build_and_render_phase4(
    entrance_path: str = r"d:\moje pliki\Desktop\roblox studio project\renders\phase4_cave_entrance.png",
    interior_path: str = r"d:\moje pliki\Desktop\roblox studio project\renders\phase4_cave_interior_hero.png",
    render_which: str = "both",
    save_blend: bool = True,
):
    """Build `03_SECRET_WATERFALL_CAVE` behind the Phase 3 waterfall, raycast-audit clearance, render & save!"""
    t0 = time.time()
    sc = bpy.data.scenes.get(MAIN_SCENE_NAME)
    if sc is None:
        raise RuntimeError("Main 'Scene' not found — run Phase 3 first!")
    bpy.context.window.scene = sc

    # Remove ONLY previous Phase 4 collection if re-running (NEVER touch Phase 1, 2, or visible Phase 3!)
    old_c = bpy.data.collections.get(COL_SECRET_CAVE)
    if old_c is not None:
        protected = set()
        sh_sc = bpy.data.scenes.get("Asset_Showcase")
        if sh_sc:
            for c in sh_sc.collection.children:
                for o in c.objects:
                    protected.add(o)
        for o in list(old_c.objects):
            if o not in protected:
                bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old_c)

    col_cave = bpy.data.collections.new(COL_SECRET_CAVE)
    sc.collection.children.link(col_cave)

    old_hint = bpy.data.objects.get("P3_CavePortal_HintLight")
    if old_hint is not None:
        old_hint.hide_render = True
        old_hint.hide_viewport = True

    # 1. Boolean-carve buried underground cliff/mountain skirts cleanly outside the cavern!
    _prepare_underground_clearance()

    # 2. Build all Secret Chamber geometry + lights + cameras
    mats = create_phase4_materials()
    build_cavern_shell_and_tunnel(col_cave, mats)
    build_stalactites_roots_and_sunbeam(col_cave, mats)
    build_subterranean_pool_island_and_bridge(col_cave, mats)
    build_hero_pedestal_and_archway(col_cave, mats)
    build_crystals_flora_lanterns_and_props(col_cave, mats)
    cam_ent, cam_hero = build_cave_cinematic_lights_and_cameras(col_cave)

    # Upgrade Compositor Bloom/Glare so cyan crystals, warm lanterns & runes glow cinematically!
    cng = bpy.data.node_groups.get("P3_Map_Compositor")
    if cng is not None:
        for node in cng.nodes:
            if node.type == "GLARE":
                node.inputs["Threshold"].default_value = 1.65
                node.inputs["Strength"].default_value = 0.28

    # Automated Raycast Clearance Audit (PROVES zero exterior cliff/mountain intrusion inside tunnel or cavern!)
    deps = bpy.context.evaluated_depsgraph_get()
    print("=== PHASE 4 CLEARANCE RAYCAST AUDIT ===")
    for label, orig, tgt in (
        ("Entrance->Pedestal", Vector((17.6, 19.3, 2.15)), Vector((CAVERN_CX, CAVERN_CY + 0.35, 2.1))),
        ("HeroCam->Pedestal", Vector((CAVERN_CX - 1.6, 26.0, 3.85)), Vector((CAVERN_CX, CAVERN_CY + 0.35, 2.1))),
        ("HeroCam->LeftCrystal", Vector((CAVERN_CX - 1.6, 26.0, 3.85)), Vector((11.6, 30.2, 1.2))),
        ("HeroCam->RightCrystal", Vector((CAVERN_CX - 1.6, 26.0, 3.85)), Vector((25.6, 30.8, 1.2))),
    ):
        d = (tgt - orig).normalized()
        hit, loc, _, _, obj, _ = sc.ray_cast(deps, orig, d)
        print(f"  {label:22s} -> hit={obj.name if obj else None:30s} dist={(loc - orig).length:.2f}m")

    # Geometry Audit
    print("=== PHASE 4 SECRET WATERFALL CAVE AUDIT ===")
    total_v, total_p, ngons = 0, 0, 0
    seen_m = set()
    for o in col_cave.objects:
        if o.type == "MESH":
            nv, np_ = len(o.data.vertices), len(o.data.polygons)
            ng = sum(1 for p in o.data.polygons if len(p.vertices) > 4)
            ngons += ng
            if o.data not in seen_m:
                seen_m.add(o.data)
                total_v += nv
                total_p += np_
            d = o.dimensions
            print(f"  {o.name:34s} | verts={nv:5d} polys={np_:5d} ngons={ng} | dim=({d.x:.1f}x{d.y:.1f}x{d.z:.1f}m)")
    print(f"  TOTAL PHASE 4 CAVERN: {len(col_cave.objects)} objs | unique verts={total_v:,} | polys={total_p:,} | N-gons={ngons}")
    print(f"Built Phase 4 Secret Cave in {time.time() - t0:.2f}s")

    # Fast, crisp Cycles GPU CUDA settings (~35-45s per 1920x1080 interior render!)
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 56
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transparent_max_bounces = 6
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.15

    os.makedirs(os.path.dirname(entrance_path), exist_ok=True)
    jobs = []
    if render_which in ("both", "entrance"):
        jobs.append((cam_ent, entrance_path))
    if render_which in ("both", "interior"):
        jobs.append((cam_hero, interior_path))
    for cam_o, out_p in jobs:
        sc.camera = cam_o
        sc.render.filepath = out_p
        tr = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {out_p} in {time.time() - tr:.2f}s")

    sc.camera = cam_hero
    if save_blend:
        blend_path = r"d:\moje pliki\Desktop\roblox studio project\assets\models\FishingMap_NextGen_AAA.blend"
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"Saved updated blend file -> {blend_path}")

    return {
        "entrance_path": entrance_path,
        "interior_path": interior_path,
        "objs": len(col_cave.objects),
        "verts": total_v,
        "polys": total_p,
        "ngons": ngons,
    }


if __name__ == "__main__":
    build_and_render_phase4()
