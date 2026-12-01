"""
BLENDER 5.3 HEADLESS BUILDER — AAA ROBLOX FISHING RNG CUTSCENE 3D ASSET PACK
Builds, audits, exports (.glb), and renders a studio verification showcase for:
  A. 6 Distinct Escalating Stylized Low-Poly Fish Models (1 BU = 1 stud, bottom-center pivot,
     0 N-gons, vertex-color + stylized PBR materials, Apply All Transforms):
       1. Fish_T1_CommonMinnow        (~1.25 studs)
       2. Fish_T2_UncommonBass        (~2.25 studs)
       3. Fish_T3_RareAnglerfish      (~3.55 studs, spiky + glowing lure)
       4. Fish_T4_EpicSwordfish       (~5.10 studs, blade rostrum + scythe tail)
       5. Fish_T5_LegendaryManta      (~6.85 studs, wide winged pectoral silhouette + crown spines)
       6. Fish_T6_CelestialKoi        (~8.60 studs, Hero Golden Koi Leviathan matching reference!)
  B. 7 Custom 3D Stylized VFX Meshes (.glb):
       - VFX_AuraPuddle, VFX_WaterSplashCrown, VFX_GodRayBeam,
         VFX_LightningSegment, VFX_ShockwaveRing, VFX_EnergyOrb, VFX_Star4Point

Usage:
  "D:\\SteamLibrary\\steamapps\\common\\Blender\\blender.exe" -b --factory-startup --python build_cutscene_assets_blender.py
"""

import os
import sys
import math
import time
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

ROOT_DIR = r"d:\moje pliki\Desktop\roblox studio project"
OUT_BLEND = os.path.join(ROOT_DIR, "assets", "models", "fishing_cutscene", "FishingCutscene_Assets_AAA.blend")
OUT_GLB_DIR = os.path.join(ROOT_DIR, "assets", "models", "fishing_cutscene", "glb")
OUT_RENDER_DIR = os.path.join(ROOT_DIR, "renders", "fishing_cutscene")


# =============================================================================
# 1. CORE COLOR, MATERIAL & ZERO-SLOP BMESH HELPERS
# =============================================================================

def srgb_to_lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = hex_str.strip().lstrip("#")
    return (
        srgb_to_lin(int(h[0:2], 16) / 255.0),
        srgb_to_lin(int(h[2:4], 16) / 255.0),
        srgb_to_lin(int(h[4:6], 16) / 255.0),
        alpha,
    )


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    return sc


def make_mat(name: str, hex_col: str, rough: float = 0.42, metallic: float = 0.0,
             emit_hex: str | None = None, emit_strength: float = 0.0,
             alpha: float = 1.0, rim_hex: str | None = "#FFF8DE", rim_amt: float = 0.14) -> bpy.types.Material:
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if emit_hex and emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_rgba(emit_hex)
        bsdf.inputs["Emission Strength"].default_value = emit_strength

    # Stylized AO crevice contrast + warm Layer Weight rim accent (also clean for glTF base color)
    base_col = hex_rgba(hex_col)
    if rim_hex and rim_amt > 0.0 and alpha >= 0.99 and emit_strength < 1.5:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.inputs["Distance"].default_value = 0.55
        ao.inputs["Color"].default_value = base_col
        dark_col = (base_col[0] * 0.58, base_col[1] * 0.56, base_col[2] * 0.68, 1.0)
        ao_mix = nt.nodes.new("ShaderNodeMix")
        ao_mix.data_type = "RGBA"
        nt.links.new(ao.outputs["AO"], ao_mix.inputs[0])
        ao_mix.inputs[6].default_value = dark_col
        ao_mix.inputs[7].default_value = base_col

        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.25
        rim_mix = nt.nodes.new("ShaderNodeMix")
        rim_mix.data_type = "RGBA"
        rim_mix.blend_type = "SCREEN"
        rim_ramp = nt.nodes.new("ShaderNodeValToRGB")
        rim_ramp.color_ramp.elements[0].position = 0.55
        rim_ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        rim_ramp.color_ramp.elements[1].position = 0.95
        rim_ramp.color_ramp.elements[1].color = (rim_amt, rim_amt, rim_amt, 1)
        nt.links.new(lw.outputs["Facing"], rim_ramp.inputs["Fac"])
        nt.links.new(rim_ramp.outputs["Color"], rim_mix.inputs[0])
        nt.links.new(ao_mix.outputs[2], rim_mix.inputs[6])
        rim_mix.inputs[7].default_value = hex_rgba(rim_hex)
        nt.links.new(rim_mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = base_col

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def bm_add_loft(bm: bmesh.types.BMesh, stations: list[tuple[float, float, float, float, float]],
                segs: int = 10, mat_index: int = 0, flat_belly: float = 0.0,
                cap_front: bool = True, cap_back: bool = True,
                mat_fn=None) -> list[bmesh.types.BMFace]:
    """
    Loft a sculpted stylized organic fish body along Y (head = +Y, tail = -Y):
    Each station = (y, x_offset, z_offset, half_width_x, half_height_z).
    """
    rings = []
    for (y, xo, zo, rx, rz) in stations:
        ring = []
        for s in range(segs):
            ang = (s / segs) * math.tau
            cx = math.sin(ang) * rx
            cz = math.cos(ang) * rz
            if flat_belly > 0.0 and cz < 0.0:
                cz *= (1.0 - flat_belly * 0.35)
            ring.append(bm.verts.new((xo + cx, y, zo + cz)))
        rings.append(ring)

    new_faces = []
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            try:
                f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.material_index = mat_fn(i, s, segs, f) if mat_fn else mat_index
                new_faces.append(f)
            except ValueError:
                pass

    # Clean quad/tri caps (0 N-gons!)
    if cap_front and rings:
        y0, x0, z0, _, _ = stations[0]
        vc = bm.verts.new((x0, y0 - 0.06, z0))
        r0 = rings[0]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((vc, r0[sn], r0[s]))
            f.material_index = mat_index
            new_faces.append(f)
    if cap_back and rings:
        yn, xn, zn, _, _ = stations[-1]
        vc = bm.verts.new((xn, yn + 0.08, zn))
        rn = rings[-1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((vc, rn[s], rn[sn]))
            f.material_index = mat_index
            new_faces.append(f)
    return new_faces


def bm_add_fin_ribbon(bm: bmesh.types.BMesh, root_pts: list[Vector], tip_pts: list[Vector],
                      thickness_root: float = 0.07, thickness_tip: float = 0.018,
                      mat_indices: list[int] | int = 0) -> list[bmesh.types.BMFace]:
    """Build a crisp, solid, tapered 3D stylized fin mesh between root and tip polylines (zero 2D planes!)."""
    n = len(root_pts)
    assert n == len(tip_pts) and n >= 2
    v_top_r, v_bot_r, v_top_t, v_bot_t = [], [], [], []
    for i in range(n):
        r = root_pts[i]
        t = tip_pts[i]
        span = (t - r)
        if i == 0:
            tang = (root_pts[1] - root_pts[0])
        elif i == n - 1:
            tang = (root_pts[-1] - root_pts[-2])
        else:
            tang = (root_pts[i + 1] - root_pts[i - 1])
        nrm = span.cross(tang)
        if nrm.length < 1e-5:
            nrm = Vector((1, 0, 0))
        else:
            nrm.normalize()
        v_top_r.append(bm.verts.new(r + nrm * thickness_root))
        v_bot_r.append(bm.verts.new(r - nrm * thickness_root))
        v_top_t.append(bm.verts.new(t + nrm * thickness_tip))
        v_bot_t.append(bm.verts.new(t - nrm * thickness_tip))

    faces = []
    for i in range(n - 1):
        mi = mat_indices[i % len(mat_indices)] if isinstance(mat_indices, list) else mat_indices
        quads = [
            (v_top_r[i], v_top_r[i + 1], v_top_t[i + 1], v_top_t[i]),
            (v_bot_r[i + 1], v_bot_r[i], v_bot_t[i], v_bot_t[i + 1]),
            (v_top_t[i], v_top_t[i + 1], v_bot_t[i + 1], v_bot_t[i]),
            (v_bot_r[i], v_bot_r[i + 1], v_top_r[i + 1], v_top_r[i]),
        ]
        for q in quads:
            try:
                f = bm.faces.new(q)
                f.material_index = mi
                faces.append(f)
            except ValueError:
                pass
    # End caps
    for q, mi in (
        ((v_bot_r[0], v_top_r[0], v_top_t[0], v_bot_t[0]), mat_indices[0] if isinstance(mat_indices, list) else mat_indices),
        ((v_top_r[-1], v_bot_r[-1], v_bot_t[-1], v_top_t[-1]), mat_indices[-1] if isinstance(mat_indices, list) else mat_indices),
    ):
        try:
            f = bm.faces.new(q)
            f.material_index = mi
            faces.append(f)
        except ValueError:
            pass
    return faces


def bm_add_tube(bm: bmesh.types.BMesh, pts: list[Vector], radii: list[float], segs: int = 6, mat_index: int = 0):
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        u = t.cross(up).normalized()
        v = t.cross(u).normalized()
        r = radii[i]
        ring = []
        for s in range(segs):
            a = (s / segs) * math.tau
            ring.append(bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_index
    # Cap tip cleanly with tris
    tip_c = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1] * 0.5)
    for s in range(segs):
        sn = (s + 1) % segs
        f = bm.faces.new((tip_c, rings[-1][s], rings[-1][sn]))
        f.material_index = mat_index


def bm_add_cone_spike(bm: bmesh.types.BMesh, base: Vector, tip: Vector, r_base: float, segs: int = 5, mat_index: int = 0):
    axis = (tip - base)
    if axis.length < 1e-5:
        return
    t = axis.normalized()
    up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
    u = t.cross(up).normalized()
    v = t.cross(u).normalized()
    ring = [bm.verts.new(base + (u * math.cos(s / segs * math.tau) + v * math.sin(s / segs * math.tau)) * r_base) for s in range(segs)]
    vt = bm.verts.new(tip)
    vb = bm.verts.new(base)
    for s in range(segs):
        sn = (s + 1) % segs
        f1 = bm.faces.new((ring[s], ring[sn], vt))
        f1.material_index = mat_index
        f2 = bm.faces.new((vb, ring[sn], ring[s]))
        f2.material_index = mat_index


def finalize_asset(bm: bmesh.types.BMesh, name: str, col: bpy.types.Collection,
                   mats: list[bpy.types.Material], bottom_center: bool = True,
                   smooth: bool = False) -> bpy.types.Object:
    """Clean normals, zero N-gons, seat pivot at bottom-center (0,0,0), bake vertex colors for Roblox GLB."""
    ng = [f for f in bm.faces if len(f.verts) > 4]
    if ng:
        bmesh.ops.triangulate(bm, faces=ng)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bottom_center and bm.verts:
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        min_z = min(zs)
        for v in bm.verts:
            v.co.x -= cx
            v.co.y -= cy
            v.co.z -= min_z

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()

    for m in mats:
        me.materials.append(m)

    # Bake per-face-corner vertex colors matching each polygon's assigned material base color
    # so Roblox Studio MeshParts look vibrant even if textures aren't unpacked separately!
    col_attr = me.color_attributes.new(name="Color", type="BYTE_COLOR", domain="CORNER")
    mat_rgb = []
    for m in mats:
        rgba = (1.0, 1.0, 1.0, 1.0)
        if m and m.use_nodes:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            ao = next((n for n in m.node_tree.nodes if n.type == "AMBIENT_OCCLUSION"), None)
            if ao is not None:
                rgba = tuple(ao.inputs["Color"].default_value)
            elif bsdf is not None:
                rgba = tuple(bsdf.inputs["Base Color"].default_value)
        mat_rgb.append(rgba)

    for poly in me.polygons:
        rgba = mat_rgb[poly.material_index] if poly.material_index < len(mat_rgb) else (1, 1, 1, 1)
        for li in poly.loop_indices:
            col_attr.data[li].color = rgba
    me.color_attributes.active_color_index = 0
    me.color_attributes.render_color_index = 0

    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    else:
        me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
    me.update()

    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    return obj


# =============================================================================
# 2. BUILD 6 DISTINCT ESCALATING STYLIZED LOW-POLY FISH MODELS
# =============================================================================

def build_t1_common_minnow(col):
    """Tier 1 (1/1): Small, compact cute perch/minnow (~1.25 studs long)."""
    mats = [
        make_mat("F1_BodyGreen",  "#5CD674", 0.42),
        make_mat("F1_BellyCream", "#F2F8E4", 0.45),
        make_mat("F1_FinMint",    "#8CE8B2", 0.38),
        make_mat("F1_EyeDark",    "#141824", 0.15, rim_hex="#FFFFFF", rim_amt=0.35),
    ]
    bm = bmesh.new()
    stations = [
        (-0.56, 0.0, 0.00, 0.03, 0.06),
        (-0.34, 0.0, 0.00, 0.09, 0.14),
        (-0.08, 0.0, 0.02, 0.21, 0.27),
        ( 0.22, 0.0, 0.02, 0.23, 0.29),
        ( 0.46, 0.0, 0.00, 0.15, 0.19),
        ( 0.62, 0.0, -0.02, 0.05, 0.07),
    ]
    bm_add_loft(bm, stations, segs=8, mat_fn=lambda i, s, segs, f: 1 if f.calc_center_median().z < -0.04 else 0)
    # Rounded dorsal fin
    bm_add_fin_ribbon(bm, [Vector((0, -0.18, 0.20)), Vector((0, 0.05, 0.26)), Vector((0, 0.24, 0.24))],
                      [Vector((0, -0.26, 0.42)), Vector((0, -0.02, 0.48)), Vector((0, 0.18, 0.40))], 0.035, 0.012, 2)
    # Forked tail
    bm_add_fin_ribbon(bm, [Vector((0, -0.52, -0.06)), Vector((0, -0.54, 0.0)), Vector((0, -0.52, 0.06))],
                      [Vector((0, -0.82, -0.24)), Vector((0, -0.70, 0.0)), Vector((0, -0.82, 0.24))], 0.03, 0.01, 2)
    # Pectoral fins & eyes
    for sgn in (-1, 1):
        bm_add_fin_ribbon(bm, [Vector((sgn * 0.18, 0.14, -0.06)), Vector((sgn * 0.16, 0.26, -0.05))],
                          [Vector((sgn * 0.40, -0.04, -0.16)), Vector((sgn * 0.36, 0.14, -0.14))], 0.025, 0.008, 2)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.055, matrix=Matrix.Translation((sgn * 0.16, 0.40, 0.06)))
        for f in bm.faces[-20:]:
            f.material_index = 3
    return finalize_asset(bm, "Fish_T1_CommonMinnow", col, mats)


def build_t2_uncommon_bass(col):
    """Tier 2 (1/10): Chunkier sporty bass/trout (~2.25 studs) with dual dorsals & swept tail."""
    mats = [
        make_mat("F2_BackEmerald", "#2EA854", 0.38),
        make_mat("F2_FlankGold",   "#92D862", 0.40),
        make_mat("F2_BellyLight",  "#EEF5D4", 0.45),
        make_mat("F2_FinAmber",    "#FF9436", 0.38),
        make_mat("F2_EyeGlow",     "#FFF28C", 0.18, emit_hex="#FFE866", emit_strength=1.2),
    ]
    bm = bmesh.new()
    stations = [
        (-0.98,  0.04, -0.02, 0.05, 0.11),
        (-0.62,  0.06,  0.00, 0.15, 0.24),
        (-0.18,  0.02,  0.04, 0.34, 0.44),
        ( 0.28, -0.03,  0.05, 0.38, 0.48),
        ( 0.72, -0.02,  0.00, 0.27, 0.34),
        ( 1.02,  0.00, -0.04, 0.11, 0.15),
    ]
    def _mat_bass(i, s, segs, f):
        cz = f.calc_center_median().z
        return 0 if cz > 0.16 else (2 if cz < -0.12 else 1)
    bm_add_loft(bm, stations, segs=10, mat_fn=_mat_bass)
    # Dual notched dorsal fins
    bm_add_fin_ribbon(bm, [Vector((0, 0.02, 0.42)), Vector((0, 0.24, 0.46)), Vector((0, 0.48, 0.42))],
                      [Vector((0, -0.10, 0.76)), Vector((0, 0.16, 0.84)), Vector((0, 0.40, 0.72))], 0.045, 0.014, 3)
    bm_add_fin_ribbon(bm, [Vector((0, -0.52, 0.24)), Vector((0, -0.22, 0.38))],
                      [Vector((0, -0.66, 0.56)), Vector((0, -0.32, 0.64))], 0.04, 0.012, 3)
    # Wide forked tail
    bm_add_fin_ribbon(bm, [Vector((0.04, -0.94, -0.14)), Vector((0.04, -0.98, 0.0)), Vector((0.04, -0.94, 0.14))],
                      [Vector((0.12, -1.48, -0.50)), Vector((0.08, -1.24, 0.0)), Vector((0.12, -1.48, 0.50))], 0.045, 0.014, 3)
    for sgn in (-1, 1):
        bm_add_fin_ribbon(bm, [Vector((sgn * 0.30, 0.24, -0.12)), Vector((sgn * 0.28, 0.48, -0.10))],
                          [Vector((sgn * 0.74, -0.10, -0.32)), Vector((sgn * 0.68, 0.28, -0.28))], 0.038, 0.012, 3)
        prev = set(bm.faces)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.09, matrix=Matrix.Translation((sgn * 0.24, 0.72, 0.10)))
        for f in bm.faces:
            if f not in prev:
                f.material_index = 4
    return finalize_asset(bm, "Fish_T2_UncommonBass", col, mats)


def build_t3_rare_anglerfish(col):
    """Tier 3 (1/100): Jagged spiky abyssal anglerfish (~3.55 studs) with gaping fangs & glowing lure!"""
    mats = [
        make_mat("F3_AbyssViolet", "#4A2078", 0.42),
        make_mat("F3_BellyPlum",   "#2B1248", 0.46),
        make_mat("F3_SpikeNeon",   "#D94BFF", 0.32, emit_hex="#C838FF", emit_strength=1.4),
        make_mat("F3_FangWhite",   "#F8FAFF", 0.25),
        make_mat("F3_LureCyan",    "#38F8FF", 0.15, emit_hex="#26F2FF", emit_strength=5.5),
    ]
    bm = bmesh.new()
    stations = [
        (-1.45, 0.0, -0.05, 0.08, 0.16),
        (-0.92, 0.0,  0.00, 0.28, 0.38),
        (-0.25, 0.0,  0.08, 0.72, 0.78),
        ( 0.45, 0.0,  0.05, 0.88, 0.92),
        ( 1.05, 0.0, -0.02, 0.68, 0.74),
        ( 1.42, 0.0, -0.10, 0.35, 0.32),
    ]
    bm_add_loft(bm, stations, segs=10, mat_fn=lambda i, s, segs, f: 1 if f.calc_center_median().z < -0.15 else 0)
    # Protruding lower jaw + sharp angled white fangs!
    bm_add_fin_ribbon(bm, [Vector((-0.52, 0.96, -0.45)), Vector((0.0, 1.15, -0.52)), Vector((0.52, 0.96, -0.45))],
                      [Vector((-0.46, 1.48, -0.34)), Vector((0.0, 1.72, -0.38)), Vector((0.46, 1.48, -0.34))], 0.10, 0.06, 1)
    for k in range(-3, 4):
        fx = k * 0.15
        fy = 1.62 - abs(k) * 0.07
        bm_add_cone_spike(bm, Vector((fx, fy, -0.34)), Vector((fx * 0.88, fy + 0.06, -0.04 + (abs(k) % 2) * 0.08)), 0.055, 5, 3)
        bm_add_cone_spike(bm, Vector((fx * 0.92, fy - 0.12, 0.12)), Vector((fx * 0.86, fy - 0.04, -0.14)), 0.048, 5, 3)
    # Jagged dorsal & flank spikes for dramatic silhouette!
    for y_sp, z_sp, h_sp in ((-0.75, 0.36, 0.65), (-0.30, 0.72, 0.92), (0.18, 0.86, 1.05), (0.65, 0.80, 0.88)):
        bm_add_cone_spike(bm, Vector((0, y_sp, z_sp)), Vector((0, y_sp - 0.25, z_sp + h_sp)), 0.14, 5, 2)
    for sgn in (-1, 1):
        for y_fl, z_fl in ((-0.15, 0.28), (0.35, 0.32), (0.72, -0.10)):
            bm_add_cone_spike(bm, Vector((sgn * 0.72, y_fl, z_fl)), Vector((sgn * 1.28, y_fl - 0.18, z_fl + 0.26)), 0.11, 5, 2)
        # Spiky pectoral fins
        bm_add_fin_ribbon(bm, [Vector((sgn * 0.74, 0.18, -0.22)), Vector((sgn * 0.68, 0.56, -0.18))],
                          [Vector((sgn * 1.45, -0.25, -0.50)), Vector((sgn * 1.38, 0.32, -0.38))], 0.06, 0.018, 2)
        prev = set(bm.faces)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.14, matrix=Matrix.Translation((sgn * 0.58, 1.04, 0.28)))
        for f in bm.faces:
            if f not in prev:
                f.material_index = 4
    # Sweeping glowing angler lure antenna arcing boldly over head!
    lure_pts = [Vector((0, 0.88, 0.74)), Vector((0, 1.18, 1.38)), Vector((0, 1.65, 1.56)), Vector((0, 2.02, 1.18))]
    bm_add_tube(bm, lure_pts, [0.065, 0.048, 0.036, 0.028], segs=6, mat_index=0)
    prev = set(bm.faces)
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.22, matrix=Matrix.Translation(lure_pts[-1] + Vector((0, 0.04, -0.12))))
    for f in bm.faces:
        if f not in prev:
            f.material_index = 4
    # Ragged spiky tail
    bm_add_fin_ribbon(bm, [Vector((0, -1.38, -0.20)), Vector((0, -1.45, 0.0)), Vector((0, -1.38, 0.20))],
                      [Vector((0, -2.18, -0.82)), Vector((0, -1.86, 0.0)), Vector((0, -2.18, 0.82))], 0.06, 0.016, 2)
    return finalize_asset(bm, "Fish_T3_RareAnglerfish", col, mats)


def build_t4_epic_swordfish(col):
    """Tier 4 (1/1,000): Sleek apex Swordfish/Shark predator (~5.1 studs) with razor rostrum & scythe tail."""
    mats = [
        make_mat("F4_CobaltTop",   "#1460E6", 0.30, metallic=0.12),
        make_mat("F4_CyanStripe",  "#24E0FF", 0.28, emit_hex="#1CD8FF", emit_strength=0.6),
        make_mat("F4_SilverBelly", "#E6F4FF", 0.32, metallic=0.15),
        make_mat("F4_GoldBlade",   "#FFD838", 0.24, metallic=0.35, emit_hex="#FFCE2E", emit_strength=0.9),
        make_mat("F4_EyeElectric", "#66F8FF", 0.15, emit_hex="#4AF4FF", emit_strength=4.8),
    ]
    bm = bmesh.new()
    stations = [
        (-1.85,  0.08,  0.00, 0.07, 0.14),
        (-1.20,  0.06,  0.04, 0.22, 0.30),
        (-0.35, -0.02,  0.08, 0.44, 0.56),
        ( 0.55, -0.04,  0.06, 0.52, 0.64),
        ( 1.28,  0.00,  0.00, 0.34, 0.40),
        ( 1.72,  0.00, -0.02, 0.14, 0.16),
    ]
    def _mat_sw(i, s, segs, f):
        cz = f.calc_center_median().z
        return 0 if cz > 0.16 else (2 if cz < -0.14 else 1)
    bm_add_loft(bm, stations, segs=10, mat_fn=_mat_sw)
    # Iconic long tapered razor sword rostrum jutting forward (+Y -> +3.25!)
    bm_add_cone_spike(bm, Vector((0, 1.66, 0.02)), Vector((0, 3.25, 0.08)), 0.13, 6, 3)
    # Towering swept sailfish/shark dorsal fin!
    bm_add_fin_ribbon(bm, [Vector((0, -0.55, 0.44)), Vector((0, 0.05, 0.58)), Vector((0, 0.65, 0.60)), Vector((0, 1.05, 0.46))],
                      [Vector((0, -0.92, 1.25)), Vector((0, -0.25, 1.88)), Vector((0, 0.38, 1.98)), Vector((0, 0.85, 1.40))],
                      0.07, 0.016, [0, 1, 3])
    # Huge sweeping crescent scythe tail!
    bm_add_fin_ribbon(bm, [Vector((0.08, -1.78, -0.18)), Vector((0.08, -1.85, 0.0)), Vector((0.08, -1.78, 0.18))],
                      [Vector((0.20, -2.75, -1.28)), Vector((0.12, -2.18, 0.0)), Vector((0.20, -2.75, 1.28))],
                      0.065, 0.018, [3, 1])
    # Swept bladed pectoral fins
    for sgn in (-1, 1):
        bm_add_fin_ribbon(bm, [Vector((sgn * 0.40, 0.32, -0.18)), Vector((sgn * 0.38, 0.84, -0.14))],
                          [Vector((sgn * 1.55, -0.58, -0.52)), Vector((sgn * 1.42, 0.18, -0.36))], 0.055, 0.015, [0, 3])
        prev = set(bm.faces)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.11, matrix=Matrix.Translation((sgn * 0.30, 1.24, 0.12)))
        for f in bm.faces:
            if f not in prev:
                f.material_index = 4
    return finalize_asset(bm, "Fish_T4_EpicSwordfish", col, mats)


def build_t5_legendary_manta(col):
    """Tier 5 (1/10,000): Towering winged Abyssal Manta-Leviathan (~6.85 studs, wide angular wing-fins & crown!)."""
    mats = [
        make_mat("F5_ObsidianIndigo", "#24164A", 0.34, metallic=0.18),
        make_mat("F5_VioletArmor",    "#6C28D9", 0.32),
        make_mat("F5_MagmaGold",      "#FF8418", 0.26, emit_hex="#FF7812", emit_strength=1.8),
        make_mat("F5_SunCrown",       "#FFE648", 0.22, emit_hex="#FFE038", emit_strength=3.6),
    ]
    bm = bmesh.new()
    stations = [
        (-2.65, 0.0, -0.25, 0.10, 0.14),
        (-1.65, 0.0, -0.10, 0.30, 0.36),
        (-0.55, 0.0,  0.12, 0.72, 0.72),
        ( 0.55, 0.0,  0.22, 1.05, 0.86),
        ( 1.55, 0.0,  0.14, 0.88, 0.72),
        ( 2.35, 0.0,  0.00, 0.44, 0.42),
    ]
    bm_add_loft(bm, stations, segs=10, mat_fn=lambda i, s, segs, f: 1 if f.calc_center_median().z > 0.22 else 0)
    # Massive sweeping angular wing-like pectoral fins (7.6 stud span — iconic silhouette!)
    for sgn in (-1, 1):
        bm_add_fin_ribbon(
            bm,
            [Vector((sgn * 0.62, -0.45, 0.04)), Vector((sgn * 0.92, 0.45, 0.12)), Vector((sgn * 0.78, 1.45, 0.08))],
            [Vector((sgn * 3.15, -1.65, 1.15)), Vector((sgn * 3.85, -0.15, 1.55)), Vector((sgn * 2.95, 1.20, 0.95))],
            0.14, 0.025, [0, 1, 2],
        )
        # Dramatic serrated wingtip spikes
        for k, (wy, wz) in enumerate(((-1.35, 1.05), (-0.40, 1.45), (0.65, 1.25))):
            bm_add_cone_spike(bm, Vector((sgn * 3.15, wy, wz)), Vector((sgn * 3.95, wy - 0.35, wz + 0.45)), 0.14, 5, 3)
        # Cephalic manta horns & glowing eyes
        bm_add_cone_spike(bm, Vector((sgn * 0.45, 2.05, 0.04)), Vector((sgn * 0.62, 2.95, 0.28)), 0.14, 5, 2)
        prev = set(bm.faces)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.16, matrix=Matrix.Translation((sgn * 0.64, 1.72, 0.32)))
        for f in bm.faces:
            if f not in prev:
                f.material_index = 3
    # Regal 3-prong dorsal crown spikes (matching the dramatic crowned silhouette!)
    bm_add_cone_spike(bm, Vector((0, 1.25, 0.78)), Vector((0, 1.15, 2.15)), 0.22, 6, 3)
    bm_add_cone_spike(bm, Vector((-0.38, 1.05, 0.70)), Vector((-0.68, 0.92, 1.85)), 0.16, 5, 2)
    bm_add_cone_spike(bm, Vector(( 0.38, 1.05, 0.70)), Vector(( 0.68, 0.92, 1.85)), 0.16, 5, 2)
    # Ornate dorsal spine ridge + twin flowing ribbon tail!
    bm_add_fin_ribbon(bm, [Vector((0, -1.55, 0.26)), Vector((0, -0.45, 0.64)), Vector((0, 0.65, 0.80))],
                      [Vector((0, -1.95, 1.05)), Vector((0, -0.78, 1.55)), Vector((0, 0.35, 1.72))], 0.09, 0.02, [1, 2, 3])
    bm_add_fin_ribbon(bm, [Vector((0, -2.55, -0.35)), Vector((0, -2.65, -0.22)), Vector((0, -2.55, -0.08))],
                      [Vector((0, -4.15, -1.45)), Vector((0, -3.25, -0.22)), Vector((0, -4.15, 1.25))], 0.08, 0.02, [2, 3])
    return finalize_asset(bm, "Fish_T5_LegendaryManta", col, mats)


def build_t6_celestial_koi(col):
    """
    Tier 6 (1/100,000 / CELESTIAL!!) — HERO CELESTIAL KOI / GOLDEN LEVIATHAN
    Directly modeled after reference image `watermarked_img_7478829569669355988.jpg`:
      - Massive ~8.6-stud stylized low-poly Koi dynamically arched in a mid-leap S-curve
      - Faceted golden-yellow body (#FFD83B -> #FFF199) with actual 3D overlapping diamond scales
      - Iridescent glowing cyan-turquoise dorsal scale shimmer (#1CE8FF)
      - Vibrant crimson-pink (#FF2A6D), electric sky-cyan (#00D4FF) & gold-orange (#FF8800)
        striped sweeping dorsal, pectoral, ventral, and huge twin-lobed flowing ribbon tail fins
      - Two sweeping curved golden Koi barbels (whiskers) + sculpted open koi mouth
      - Wide expressive glowing pure-white/cyan celestial eyes!
    """
    mats = [
        make_mat("F6_GoldMain",     "#FFBA14", 0.22, metallic=0.48, rim_hex="#FFF8C4", rim_amt=0.28),  # 0
        make_mat("F6_GoldBright",   "#FFE252", 0.18, metallic=0.38, emit_hex="#FFD838", emit_strength=0.45),  # 1
        make_mat("F6_BellyPearl",   "#EBF7FF", 0.34, metallic=0.10, rim_hex="#FFFFFF", rim_amt=0.18),  # 2
        make_mat("F6_CyanShimmer",  "#00DCFF", 0.18, metallic=0.25, emit_hex="#1CE8FF", emit_strength=1.85),  # 3
        make_mat("F6_FinCrimson",   "#FF1F62", 0.26, emit_hex="#FF2A6D", emit_strength=0.85),          # 4
        make_mat("F6_FinSkyCyan",   "#00CFFF", 0.22, emit_hex="#00D4FF", emit_strength=1.25),          # 5
        make_mat("F6_FinOrange",    "#FF7B00", 0.26, emit_hex="#FF8800", emit_strength=0.75),          # 6
        make_mat("F6_EyeCelestial", "#FFFFFF", 0.08, emit_hex="#E4FFFF", emit_strength=7.50),          # 7
        make_mat("F6_MouthDeep",    "#6E1428", 0.55, rim_hex="#FF5878", rim_amt=0.10),                 # 8
    ]
    bm = bmesh.new()

    # Dynamic mid-leap S-curve Koi body stations: (y, x_off, z_off, rx, rz)
    # Head elevated & slightly angled toward viewer, torso arching gracefully, tail sweeping back-down!
    stations = [
        (-2.55, -0.38, -0.45, 0.16, 0.28),
        (-1.85, -0.24, -0.20, 0.36, 0.50),
        (-1.05, -0.06,  0.08, 0.62, 0.80),
        (-0.15,  0.10,  0.34, 0.86, 1.06),
        ( 0.85,  0.16,  0.48, 0.98, 1.18),
        ( 1.85,  0.10,  0.42, 0.94, 1.08),
        ( 2.75, -0.02,  0.22, 0.72, 0.80),
        ( 3.38, -0.08,  0.04, 0.42, 0.44),
        ( 3.72, -0.10, -0.06, 0.22, 0.22),
    ]
    def _koi_body_mat(i, s, segs, f):
        c = f.calc_center_median()
        if i >= 7:
            return 8 if c.z < -0.04 else 0
        if c.z < -0.28 + (0.08 * i if i < 5 else 0.0):
            return 2  # pearl-white belly
        # Iridescent cyan dorsal patches along mid-back (just like reference!)
        if c.z > 0.72 and (1 <= i <= 5) and ((i + s) % 2 == 0):
            return 3
        return 1 if (i + s) % 3 == 0 else 0

    bm_add_loft(bm, stations, segs=12, flat_belly=0.35, mat_fn=_koi_body_mat)

    # Actual 3D Overlapping Faceted Diamond Koi Scales cascading down both flanks (Zero-Slop signature!)
    scale_rows = [
        (-1.60, -0.18, -0.14, 0.36, 0.48, 5, 0.18),
        (-0.85, -0.02,  0.14, 0.62, 0.78, 7, 0.24),
        ( 0.00,  0.12,  0.38, 0.86, 1.02, 8, 0.28),
        ( 0.88,  0.16,  0.48, 0.96, 1.12, 8, 0.30),
        ( 1.72,  0.10,  0.42, 0.92, 1.02, 7, 0.28),
    ]
    for r_idx, (sy, sx, sz, rx, rz, n_sc, sc_sz) in enumerate(scale_rows):
        for sgn in (-1, 1):
            for k in range(n_sc):
                # Distribute from upper dorsal ridge (+75 deg) down to lower flank (-25 deg)
                ang = math.radians(-22 + (k / max(1, n_sc - 1)) * 96)
                px = sx + sgn * math.cos(ang) * (rx * 0.96)
                pz = sz + math.sin(ang) * (rz * 0.96)
                py = sy + ((k % 2) * 0.16)
                # Alternate shimmering cyan dorsal scales & radiant bright/rich gold flank scales!
                if k >= n_sc - 2 and r_idx in (1, 2, 3):
                    m_sc = 3  # iridescent cyan dorsal shimmer!
                elif (k + r_idx) % 2 == 0:
                    m_sc = 1  # bright sunlit gold
                else:
                    m_sc = 0  # rich golden-yellow
                prev = set(bm.faces)
                xf = (
                    Matrix.Translation((px, py, pz))
                    @ Euler((0.0, sgn * (math.pi * 0.5 - ang), sgn * 0.18), "XYZ").to_matrix().to_4x4()
                    @ Matrix.Diagonal((sc_sz * 0.32, sc_sz * 1.15, sc_sz * 0.95, 1.0))
                )
                bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=xf)
                for f in bm.faces:
                    if f not in prev:
                        f.material_index = m_sc

    # Sculpted Chunky Koi Mouth Rim + Open Crimson Cavity + Glowing Gill Plates!
    bm_add_tube(bm, [
        Vector((-0.34, 3.55, -0.02)), Vector((-0.24, 3.78, 0.10)),
        Vector((-0.10, 3.84,  0.14)), Vector(( 0.04, 3.78, 0.10)),
        Vector(( 0.14, 3.55, -0.02)),
    ], [0.09, 0.11, 0.12, 0.11, 0.09], segs=6, mat_index=0)
    bm_add_tube(bm, [
        Vector((-0.30, 3.50, -0.14)), Vector((-0.10, 3.72, -0.22)), Vector((0.10, 3.50, -0.14)),
    ], [0.08, 0.09, 0.08], segs=6, mat_index=1)

    # Two Flowing S-Curved Golden Koi Barbels (Whiskers) sweeping dramatically back from mouth!
    for sgn in (-1, 1):
        barbel = [
            Vector((-0.10 + sgn * 0.28, 3.52, -0.08)),
            Vector((-0.05 + sgn * 0.68, 3.22, -0.34)),
            Vector(( 0.02 + sgn * 1.02, 2.72, -0.62)),
            Vector(( 0.05 + sgn * 1.18, 2.20, -0.82)),
            Vector(( 0.04 + sgn * 1.10, 1.82, -0.96)),
        ]
        bm_add_tube(bm, barbel, [0.075, 0.060, 0.045, 0.030, 0.014], segs=6, mat_index=1)
        # Decorative cyan + crimson gill-plate accent crescent behind head (matching reference!)
        gill_r = [Vector((0.08 + sgn * 0.86, 2.38, -0.22)), Vector((0.10 + sgn * 0.96, 2.18, 0.25)), Vector((0.06 + sgn * 0.82, 2.32, 0.72))]
        gill_t = [Vector((0.08 + sgn * 0.96, 2.18, -0.30)), Vector((0.10 + sgn * 1.08, 1.92, 0.24)), Vector((0.06 + sgn * 0.94, 2.08, 0.76))]
        bm_add_fin_ribbon(bm, gill_r, gill_t, 0.045, 0.015, [4, 5])

    # Expressive Wide Glowing Celestial Eyes (pure white/cyan Neon core + crisp golden orbital ring!)
    for sgn in (-1, 1):
        ep = Vector((-0.04 + sgn * 0.56, 2.94, 0.36))
        prev = set(bm.faces)
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.23, matrix=Matrix.Translation(ep))
        for f in bm.faces:
            if f not in prev:
                f.material_index = 7

    # Tall Majestic Striped Dorsal Sail Fin (Crimson / Sky-Cyan / Gold-Orange stripes!)
    dorsal_r = [
        Vector((-0.18, -1.45, 0.28)), Vector((-0.04, -0.55, 0.82)),
        Vector(( 0.12,  0.42, 1.38)), Vector(( 0.14,  1.32, 1.48)),
        Vector(( 0.08,  2.05, 1.24)),
    ]
    dorsal_t = [
        Vector((-0.26, -1.98, 1.10)), Vector((-0.12, -1.02, 2.05)),
        Vector(( 0.06, -0.05, 2.75)), Vector(( 0.12,  0.92, 2.65)),
        Vector(( 0.08,  1.65, 2.10)),
    ]
    bm_add_fin_ribbon(bm, dorsal_r, dorsal_t, 0.085, 0.020, [4, 5, 6, 4])

    # Sweeping Broad Ribbon Pectoral Wing-Fins (multi-striped crimson / cyan / sunburst gold!)
    for sgn in (-1, 1):
        pec_r = [
            Vector((0.10 + sgn * 0.86, 1.98, -0.20)),
            Vector((0.14 + sgn * 0.90, 1.42, -0.24)),
            Vector((0.12 + sgn * 0.84, 0.85, -0.22)),
            Vector((0.06 + sgn * 0.72, 0.35, -0.18)),
        ]
        pec_t = [
            Vector((0.10 + sgn * 2.15,  1.42, -0.82)),
            Vector((0.14 + sgn * 2.55,  0.45, -1.12)),
            Vector((0.12 + sgn * 2.28, -0.45, -1.05)),
            Vector((0.06 + sgn * 1.65, -0.98, -0.78)),
        ]
        bm_add_fin_ribbon(bm, pec_r, pec_t, 0.075, 0.018, [5, 4, 6])
        # Smaller ventral / pelvic ribbon fins
        bm_add_fin_ribbon(
            bm,
            [Vector((0.0 + sgn * 0.48, -0.25, -0.58)), Vector((-0.08 + sgn * 0.38, -0.95, -0.56))],
            [Vector((0.0 + sgn * 1.10, -0.95, -1.18)), Vector((-0.10 + sgn * 0.88, -1.55, -1.06))],
            0.055, 0.015, [4, 5],
        )

    # Massive Flowing Twin-Lobed Celestial Ribbon Tail Fin (sweeping grand silhouette!)
    tail_upper_r = [Vector((-0.36, -2.42, -0.22)), Vector((-0.38, -2.56, -0.45))]
    tail_upper_t = [Vector((-0.72, -4.65,  1.32)), Vector((-0.62, -4.15,  0.42))]
    bm_add_fin_ribbon(bm, tail_upper_r, tail_upper_t, 0.085, 0.020, [4, 5, 6])
    # Extra central ribbon vane bridging upper & lower lobes seamlessly
    bm_add_fin_ribbon(
        bm,
        [Vector((-0.38, -2.46, -0.20)), Vector((-0.38, -2.58, -0.44)), Vector((-0.38, -2.46, -0.68))],
        [Vector((-0.78, -4.85,  1.15)), Vector((-0.54, -3.65, -0.42)), Vector((-0.78, -4.75, -1.85))],
        0.08, 0.018, [5, 6, 4],
    )

    return finalize_asset(bm, "Fish_T6_CelestialKoi", col, mats)


# =============================================================================
# 3. BUILD 7 CUSTOM STYLIZED LOW-POLY 3D VFX MESHES (.GLB)
# =============================================================================

def build_vfx_meshes(col):
    rng = random.Random(777)
    out_objs = []

    # 1. VFX_AuraPuddle (irregular stylized liquid splatter disc with 12 radiating tendrils + droplets!)
    mat_pud_core = make_mat("VFX_PuddleCore",  "#FF38EE", 0.20, emit_hex="#FF2AE8", emit_strength=3.2)
    mat_pud_rim  = make_mat("VFX_PuddleOuter", "#8B38FF", 0.25, emit_hex="#7A28FF", emit_strength=1.8)
    bm = bmesh.new()
    n_seg = 36
    # Inner bright core + outer irregular splatter ring (layered flat beveled slab, 0 N-gons)
    c_top = bm.verts.new((0, 0, 0.10))
    c_bot = bm.verts.new((0, 0, 0.00))
    in_t, in_b, out_t, out_b = [], [], [], []
    for i in range(n_seg):
        a = (i / n_seg) * math.tau
        wob = 1.0 + 0.24 * math.sin(a * 5.0 + 0.4) + 0.18 * math.cos(a * 9.0 - 0.8) + 0.14 * math.sin(a * 12.0)
        r_in = 2.6 * (0.92 + 0.08 * math.sin(a * 4.0))
        r_out = 4.9 * wob
        in_t.append(bm.verts.new((math.cos(a) * r_in, math.sin(a) * r_in, 0.11)))
        in_b.append(bm.verts.new((math.cos(a) * r_in, math.sin(a) * r_in, 0.00)))
        out_t.append(bm.verts.new((math.cos(a) * r_out, math.sin(a) * r_out, 0.06)))
        out_b.append(bm.verts.new((math.cos(a) * r_out, math.sin(a) * r_out, 0.00)))
    for i in range(n_seg):
        ni = (i + 1) % n_seg
        f1 = bm.faces.new((c_top, in_t[i], in_t[ni])); f1.material_index = 0
        f2 = bm.faces.new((c_bot, in_b[ni], in_b[i])); f2.material_index = 0
        f3 = bm.faces.new((in_t[i], out_t[i], out_t[ni], in_t[ni])); f3.material_index = 1
        f4 = bm.faces.new((in_b[ni], out_b[ni], out_b[i], in_b[i])); f4.material_index = 1
        f5 = bm.faces.new((out_b[i], out_t[i], out_t[ni], out_b[ni])); f5.material_index = 1
    # Detached outer splatter droplets around puddle rim!
    for k in range(10):
        a = (k / 10.0) * math.tau + rng.uniform(-0.18, 0.18)
        d = rng.uniform(5.4, 6.8)
        rx = rng.uniform(0.35, 0.72)
        prev = set(bm.faces)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0,
                                   matrix=Matrix.Translation((math.cos(a) * d, math.sin(a) * d, 0.05))
                                   @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((rx * 1.45, rx * 0.75, 0.07, 1.0)))
        for f in bm.faces:
            if f not in prev:
                f.material_index = 1
    out_objs.append(finalize_asset(bm, "VFX_AuraPuddle", col, [mat_pud_core, mat_pud_rim]))

    # 2. VFX_WaterSplashCrown (360-deg sculpted stylized low-poly water splash crown + curling spikes!)
    mat_wat = make_mat("VFX_SplashCyan",  "#3CE6FF", 0.14, emit_hex="#1ED8FF", emit_strength=0.65)
    mat_fom = make_mat("VFX_SplashWhite", "#F4FCFF", 0.22, emit_hex="#FFFFFF", emit_strength=1.25)
    bm = bmesh.new()
    for layer, (n_spikes, r_base, h_min, h_max, flare, mi_tip) in enumerate((
        (16, 3.0, 1.8, 3.3, 1.45, 1),
        (12, 2.2, 1.2, 2.4, 1.20, 0),
    )):
        for i in range(n_spikes):
            a = (i / n_spikes) * math.tau + layer * 0.22
            h = rng.uniform(h_min, h_max)
            r0 = r_base * rng.uniform(0.88, 1.12)
            r1 = r0 + flare * rng.uniform(0.75, 1.25)
            # Curling wave crest ribbon spike
            w = 0.55 if layer == 0 else 0.42
            perp = Vector((-math.sin(a), math.cos(a), 0))
            rad = Vector((math.cos(a), math.sin(a), 0))
            p_b0 = rad * r0 - perp * w
            p_b1 = rad * r0 + perp * w
            p_m0 = rad * (r0 + (r1 - r0) * 0.55) + Vector((0, 0, h * 0.62)) - perp * (w * 0.65)
            p_m1 = rad * (r0 + (r1 - r0) * 0.55) + Vector((0, 0, h * 0.62)) + perp * (w * 0.65)
            p_tip = rad * r1 + Vector((0, 0, h))
            bm_add_fin_ribbon(bm, [p_b0, p_b1], [p_m0, p_m1], 0.16, 0.10, 0)
            bm_add_cone_spike(bm, (p_m0 + p_m1) * 0.5, p_tip, w * 0.58, 5, mi_tip)
    # Orbiting water splash droplets bursting outward
    for _ in range(28):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(3.4, 5.4)
        z = rng.uniform(0.6, 3.6)
        r = rng.uniform(0.10, 0.24)
        prev = set(bm.faces)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0,
                                   matrix=Matrix.Translation((math.cos(a) * d, math.sin(a) * d, z))
                                   @ Matrix.Diagonal((r, r, r * 1.4, 1.0)))
        for f in bm.faces:
            if f not in prev:
                f.material_index = 1 if z > 2.2 else 0
    out_objs.append(finalize_asset(bm, "VFX_WaterSplashCrown", col, [mat_wat, mat_fom]))

    # 3. VFX_GodRayBeam (5 overlapping angled tapered hollow heavenly shafts descending from upper sky!)
    mat_ray = bpy.data.materials.new("VFX_GodRayGold")
    mat_ray.use_nodes = True
    rnt = mat_ray.node_tree; rnt.nodes.clear()
    r_out = rnt.nodes.new("ShaderNodeOutputMaterial")
    r_mix = rnt.nodes.new("ShaderNodeMixShader")
    r_tr = rnt.nodes.new("ShaderNodeBsdfTransparent")
    r_em = rnt.nodes.new("ShaderNodeEmission")
    r_em.inputs["Color"].default_value = hex_rgba("#FFF2A6")
    r_em.inputs["Strength"].default_value = 2.4
    r_lw = rnt.nodes.new("ShaderNodeLayerWeight"); r_lw.inputs["Blend"].default_value = 0.55
    r_sub = rnt.nodes.new("ShaderNodeMath"); r_sub.operation = "SUBTRACT"; r_sub.inputs[0].default_value = 1.0
    r_mul = rnt.nodes.new("ShaderNodeMath"); r_mul.operation = "MULTIPLY"; r_mul.inputs[1].default_value = 0.20
    rnt.links.new(r_lw.outputs["Facing"], r_sub.inputs[1])
    rnt.links.new(r_sub.outputs["Value"], r_mul.inputs[0])
    rnt.links.new(r_mul.outputs["Value"], r_mix.inputs["Fac"])
    rnt.links.new(r_tr.outputs["BSDF"], r_mix.inputs[1])
    rnt.links.new(r_em.outputs["Emission"], r_mix.inputs[2])
    rnt.links.new(r_mix.outputs["Shader"], r_out.inputs["Surface"])
    bm = bmesh.new()
    ray_specs = [
        ( 0.0,  0.0, 24.0, 1.8, 3.6,  0.00,  0.00),
        (-2.2,  0.8, 25.0, 1.2, 2.7,  0.14,  0.06),
        ( 2.4,  0.6, 25.0, 1.3, 2.8, -0.15,  0.05),
        (-1.1, -1.4, 23.0, 1.0, 2.2,  0.08, -0.10),
        ( 1.4, -1.2, 23.5, 1.1, 2.4, -0.09, -0.08),
    ]
    for (ox, oy, h, rb, rt, tx, ty) in ray_specs:
        segs = 12
        r_bot, r_top = [], []
        for s in range(segs):
            a = (s / segs) * math.tau
            r_bot.append(bm.verts.new((ox + math.cos(a) * rb, oy + math.sin(a) * rb, 0.0)))
            r_top.append(bm.verts.new((ox + tx * h + math.cos(a) * rt, oy + ty * h + math.sin(a) * rt, h)))
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r_bot[s], r_bot[sn], r_top[sn], r_top[s]))
            f.material_index = 0
    out_objs.append(finalize_asset(bm, "VFX_GodRayBeam", col, [mat_ray], smooth=True))

    # 4. VFX_LightningSegment (chunky 3D low-poly zig-zag bolt + 2 branching forks!)
    mat_bolt = make_mat("VFX_LightningNeon", "#FFF699", 0.1, emit_hex="#FFE866", emit_strength=8.5, rim_hex=None)
    bm = bmesh.new()
    trunk = [
        Vector(( 0.0,  0.0,  0.0)),
        Vector(( 0.8, -0.3,  3.2)),
        Vector((-0.9,  0.4,  6.5)),
        Vector(( 1.2, -0.2, 10.2)),
        Vector((-0.7,  0.5, 14.0)),
        Vector(( 1.4, -0.4, 17.8)),
        Vector((-0.5,  0.2, 21.5)),
        Vector(( 0.4,  0.0, 24.5)),
    ]
    bm_add_tube(bm, trunk, [0.18, 0.24, 0.28, 0.30, 0.32, 0.34, 0.36, 0.40], segs=6, mat_index=0)
    # Branch fork 1 & 2
    fork1 = [trunk[3], trunk[3] + Vector((1.6, 0.4, -1.8)), trunk[3] + Vector((2.6, 0.9, -4.4))]
    fork2 = [trunk[5], trunk[5] + Vector((-1.9, -0.5, -2.0)), trunk[5] + Vector((-3.1, -0.8, -4.8))]
    bm_add_tube(bm, fork1, [0.22, 0.14, 0.06], segs=5, mat_index=0)
    bm_add_tube(bm, fork2, [0.24, 0.15, 0.06], segs=5, mat_index=0)
    out_objs.append(finalize_asset(bm, "VFX_LightningSegment", col, [mat_bolt]))

    # 5. VFX_ShockwaveRing (crisp beveled horizontal torus shockwave ring)
    mat_ring = make_mat("VFX_ShockwaveNeon", "#FF68FF", 0.15, emit_hex="#FF48FF", emit_strength=4.5, rim_hex=None)
    bm = bmesh.new()
    maj_segs, min_segs = 28, 6
    R_maj, r_w, r_h = 3.0, 0.42, 0.14
    rings = []
    for i in range(maj_segs):
        a = (i / maj_segs) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j in range(min_segs):
            b = (j / min_segs) * math.tau
            rad = R_maj + math.cos(b) * r_w
            z = math.sin(b) * r_h + r_h
            ring.append(bm.verts.new((ca * rad, sa * rad, z)))
        rings.append(ring)
    for i in range(maj_segs):
        ni = (i + 1) % maj_segs
        for j in range(min_segs):
            nj = (j + 1) % min_segs
            f = bm.faces.new((rings[i][j], rings[ni][j], rings[ni][nj], rings[i][nj]))
            f.material_index = 0
    out_objs.append(finalize_asset(bm, "VFX_ShockwaveRing", col, [mat_ring]))

    # 6. VFX_EnergyOrb (faceted glowing low-poly energy sphere)
    mat_orb = make_mat("VFX_EnergyOrbMagenta", "#D400FF", 0.12, emit_hex="#E038FF", emit_strength=5.2, rim_hex=None)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.55)
    out_objs.append(finalize_asset(bm, "VFX_EnergyOrb", col, [mat_orb]))

    # 7. VFX_Star4Point (chunky 3D 4-point cartoon sparkle star!)
    mat_star = make_mat("VFX_StarGold", "#FFEE55", 0.12, emit_hex="#FFF278", emit_strength=6.5, rim_hex=None)
    bm = bmesh.new()
    vf = bm.verts.new((0,  0.14, 0.55))
    vb = bm.verts.new((0, -0.14, 0.55))
    pts8 = []
    for i in range(8):
        a = (i / 8.0) * math.tau
        r = 0.55 if (i % 2 == 0) else 0.16
        pts8.append(bm.verts.new((math.cos(a) * r, 0.0, 0.55 + math.sin(a) * r)))
    for i in range(8):
        ni = (i + 1) % 8
        bm.faces.new((vf, pts8[i], pts8[ni])).material_index = 0
        bm.faces.new((vb, pts8[ni], pts8[i])).material_index = 0
    out_objs.append(finalize_asset(bm, "VFX_Star4Point", col, [mat_star]))

    return out_objs


# =============================================================================
# 4. EXPORT ALL 13 CLEAN .GLB FILES + RENDER STUDIO VERIFICATION SHOWCASE
# =============================================================================

def export_glb(obj: bpy.types.Object, out_path: str):
    """Export a single object at world origin (0,0,0) as a clean Studio-ready .glb."""
    orig_loc = obj.location.copy()
    orig_rot = obj.rotation_euler.copy()
    obj.location = Vector((0, 0, 0))
    obj.rotation_euler = Euler((0, 0, 0), "XYZ")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_attributes=True,
        export_materials="EXPORT",
    )
    obj.location = orig_loc
    obj.rotation_euler = orig_rot


def render_verification_previews(sc, fish_objs, vfx_objs):
    """Render two crisp studio renders verifying the Hero Celestial Koi + VFX diorama & all 6 silhouettes!"""
    col_st = bpy.data.collections.new("Showcase_Studio")
    sc.collection.children.link(col_st)

    # 1. Arrange Hero Celestial Koi + VFX Diorama right at origin (matching reference Image 5!)
    # Clone VFX + Koi into a dramatic showcase diorama at (0, 0, 0) while keeping clean lineup at X=+30
    # First move original 6 fish into clean left-to-right progression lineup at Y = +28
    lineup_x = [-16.0, -12.0, -7.2, -0.5, 8.0, 18.0]
    for obj, lx in zip(fish_objs, lineup_x):
        obj.location = Vector((lx, 28.0, 0.5))
        obj.rotation_euler = Euler((0, 0, math.radians(-90)), "XYZ")  # full side profile facing -Y camera!

    # Move original 7 VFX to lineup at Y = +46
    for i, obj in enumerate(vfx_objs):
        obj.location = Vector((-18.0 + i * 7.0, 46.0, 0.0))

    # Build Hero Climax Diorama at (0, 0, 0) using linked duplicates of our exported meshes!
    def _dup(src, name, loc, rot=(0, 0, 0), scale=1.0):
        o = bpy.data.objects.new(name, src.data)
        o.location = Vector(loc)
        o.rotation_euler = Euler(rot, "XYZ")
        o.scale = Vector((scale, scale, scale)) if isinstance(scale, (int, float)) else Vector(scale)
        col_st.objects.link(o)
        return o

    koi = fish_objs[5]
    vfx_map = {o.name: o for o in vfx_objs}
    _dup(koi, "Hero_CelestialKoi", (0.0, -0.4, 1.55), (0.0, math.radians(-10), math.radians(-82)), 1.05)
    _dup(vfx_map["VFX_AuraPuddle"],       "Hero_Puddle",    (0.0, 0.0, 0.02), (0, 0, 0.3), 1.05)
    _dup(vfx_map["VFX_WaterSplashCrown"], "Hero_Splash",    (0.0, 0.0, 0.05), (0, 0, 0.1), 1.05)
    gr = _dup(vfx_map["VFX_GodRayBeam"],  "Hero_GodRays",   (0.0, 4.2, 0.2),  (0, 0, 0.2), 1.05)
    gr.visible_shadow = False
    _dup(vfx_map["VFX_ShockwaveRing"],    "Hero_ShockRing", (0.0, 0.0, 0.12), (0, 0, 0.0), 1.45)
    _dup(vfx_map["VFX_LightningSegment"], "Hero_BoltL",     (-4.2, 2.8, 1.0), (0, 0.12, 0.4), 0.72)
    _dup(vfx_map["VFX_LightningSegment"], "Hero_BoltR",     ( 4.4, 2.6, 0.8), (0, -0.14, -0.5), 0.78)
    for ox, oy, oz, os_ in ((-3.0, -1.8, 0.7, 0.9), (2.4, -2.0, 0.65, 1.1), (3.8, -1.1, 1.1, 0.8), (-1.4, -2.6, 0.55, 0.7)):
        _dup(vfx_map["VFX_EnergyOrb"], "Hero_Orb", (ox, oy, oz), (0, 0, 0), os_)
    for sx, sy, sz, ss in ((-2.4, -0.4, 5.2, 0.75), (2.6, -0.2, 5.8, 0.85), (0.4, -0.8, 6.4, 0.65), (-4.2, 0.2, 3.8, 0.6), (4.0, 0.4, 4.1, 0.7)):
        _dup(vfx_map["VFX_Star4Point"], "Hero_Star", (sx, sy, sz), (0, 0, 0.2), ss)

    # Clean light studio floor plane
    bm_fl = bmesh.new()
    bmesh.ops.create_grid(bm_fl, x_segments=2, y_segments=2, size=80.0, matrix=Matrix.Translation((0, 15, -0.02)))
    me_fl = bpy.data.meshes.new("Studio_Floor")
    bm_fl.to_mesh(me_fl); bm_fl.free()
    me_fl.materials.append(make_mat("Studio_FloorMat", "#EBF4FF", 0.72, rim_hex=None))
    col_st.objects.link(bpy.data.objects.new("Studio_Floor", me_fl))

    # Vibrant Azure Roblox Sky + Golden Sun + Rim Light
    w = bpy.data.worlds.new("Showcase_Sky")
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = 1.25
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -0.15; mr.inputs["From Max"].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hex_rgba("#8AE0FF")
    ramp.color_ramp.elements[1].color = hex_rgba("#1280FF")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sc.world = w

    sun_d = bpy.data.lights.new("Showcase_Sun", type="SUN")
    sun_d.color = hex_rgba("#FFF2CC")[:3]; sun_d.energy = 5.5; sun_d.angle = math.radians(2.0)
    sun_o = bpy.data.objects.new("Showcase_Sun", sun_d)
    sun_o.rotation_euler = Vector((0.55, 0.50, -0.66)).normalized().to_track_quat("-Z", "Y").to_euler()
    col_st.objects.link(sun_o)

    def _cam(nm, eye, tgt, lens=32.0):
        cd = bpy.data.cameras.new(nm); cd.lens = lens; cd.clip_end = 400.0
        co = bpy.data.objects.new(nm, cd); co.location = Vector(eye)
        co.rotation_euler = (Vector(tgt) - Vector(eye)).normalized().to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(co)
        return co

    cam_hero = _cam("Cam_Hero_CelestialKoi", (0.0, -14.2, 3.6), (0.0, 0.0, 3.8), lens=28.0)
    cam_line = _cam("Cam_All6_Fish_Lineup",  (1.5,  10.5, 4.8), (1.5, 28.0, 2.3), lens=26.0)

    # Cycles GPU CUDA + AgX Punchy + Fog Glow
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
    sc.cycles.samples = 40
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 900
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_compositing = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.15

    cng = bpy.data.node_groups.new("Cutscene_Verify_Comp", "CompositorNodeTree")
    cng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = cng.nodes.new("CompositorNodeRLayers")
    gl = cng.nodes.new("CompositorNodeGlare")
    gl.inputs["Type"].default_value = "Fog Glow"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = 1.4
    gl.inputs["Size"].default_value = 7
    gl.inputs["Strength"].default_value = 0.30
    go = cng.nodes.new("NodeGroupOutput")
    cng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    cng.links.new(gl.outputs["Image"], go.inputs["Image"])
    sc.compositing_node_group = cng

    os.makedirs(OUT_RENDER_DIR, exist_ok=True)
    for cam, fname in (
        (cam_hero, "01_celestial_koi_and_vfx_verify.png"),
        (cam_line, "02_all_6_fish_lineup_verify.png"),
    ):
        sc.camera = cam
        out_p = os.path.join(OUT_RENDER_DIR, fname)
        sc.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"Rendered -> {out_p}")
    sc.camera = cam_hero


def main():
    t0 = time.time()
    sc = clear_scene()
    col_fish = bpy.data.collections.new("Cutscene_Fish_Models")
    col_vfx = bpy.data.collections.new("Cutscene_VFX_Meshes")
    sc.collection.children.link(col_fish)
    sc.collection.children.link(col_vfx)

    fish_objs = [
        build_t1_common_minnow(col_fish),
        build_t2_uncommon_bass(col_fish),
        build_t3_rare_anglerfish(col_fish),
        build_t4_epic_swordfish(col_fish),
        build_t5_legendary_manta(col_fish),
        build_t6_celestial_koi(col_fish),
    ]
    vfx_objs = build_vfx_meshes(col_vfx)

    print("=== FISHING CUTSCENE 3D ASSET AUDIT & GLB EXPORT ===")
    total_ngons = 0
    for obj in fish_objs + vfx_objs:
        me = obj.data
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        ngons = sum(1 for p in me.polygons if len(p.vertices) > 4)
        total_ngons += ngons
        d = obj.dimensions
        glb_path = os.path.join(OUT_GLB_DIR, f"{obj.name}.glb")
        export_glb(obj, glb_path)
        fsize = os.path.getsize(glb_path)
        print(f"  {obj.name:28s} | tris={tris:5d} | ngons={ngons} | dim=({d.x:.2f}x{d.y:.2f}x{d.z:.2f} studs) | GLB={fsize:,} B")

    assert total_ngons == 0, f"Found {total_ngons} N-gons!"
    render_verification_previews(sc, fish_objs, vfx_objs)

    os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"Saved {OUT_BLEND} | Built, exported 13 GLBs & rendered 2 previews in {time.time() - t0:.2f}s")


if __name__ == "__main__":
    main()
