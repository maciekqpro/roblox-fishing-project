"""
PHASE 3 V2 (AAA OVERHAUL) — TERRAIN, UNIFIED CHISELED CLIFFS, ASYMMETRICAL ALPINE RANGE & CRYSTAL WATER
Builds a genuinely top-grossing stylized Roblox fishing valley inside main `Scene` of `FishingMap_NextGen_AAA.blend`
while preserving `Asset_Showcase` (`ASSET_LIBRARY_NATURE` & `ASSET_LIBRARY_ARCHITECTURE`) 100% intact.

Key AAA Upgrades over V1:
  1. ASYMMETRICAL CHISELED ALPINE MOUNTAIN RANGE (zero cones!): unified heightfield + curved knife-edge
     geological ridges + ridged multifractal crags + Decimate Collapse + asymmetrical snow caps w/ rocky outcrops!
  2. CONTINUOUS UNIFIED MULTI-TIERED CHISELED CLIFF WALLS (zero Mario pillars!): sculpted organic cliff strata
     w/ 3 rock tones, vertical cracks, overhanging shelves, seamless unified beveled turf cliff tops, embedded
     hillside stone staircase, and a clear walkable 4.4m x 4.6m arched cave portal directly behind the waterfall!
  3. ENCLOSED MULTI-TIERED ROLLING VALLEY TERRAIN & S-CURVING RIVERS (zero flat square, zero straight canal!):
     high-res 192x192 sculpted valley w/ rising stepped perimeter hills, natural S-curving outlet & inlet rivers,
     crisp non-blurry golden sand beaches & slightly recessed ochre dirt path, and subtle unstretched World-Space studs!
  4. NEXT-GEN CRYSTAL WATER (zero Voronoi bathroom tiles!): sculpted golden-to-deep-azure lakebed w/ 3D underwater
     rocks, dual-scale organic wave normals, whisper-soft caustics (0.14), Roughness 0.06, Fresnel transparency,
     chunky organic white shoreline foam wrapping around shoreline boulders, and lush layered 12m waterfall!
  5. MICRO-TERRAIN DETAILING: instanced Phase 1 `Nature_Boulder_River` & `Nature_Boulder_Mossy` assets tucked into
     shorelines, riverbanks, waterfall base, staircase flanks, and cliff-to-ground seams!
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

from core import hex_to_linear, bm_add_beveled_box, bm_add_tube_path
import phase1_nature_library as p1_lib


MAIN_SCENE_NAME = "Scene"
COL_TERRAIN_WATER = "00_TERRAIN_AND_WATER"
COL_CLIFFS_MTNS = "01_CLIFFS_AND_MOUNTAINS"
COL_CAM_LIGHT = "08_CAMERAS_AND_LIGHTING"

# Shared exact map coordinates exported for Phase 4 (Secret Cave) & Phase 5 (Full Assembly)
WATER_Z = 0.0
WATERFALL_LIP = Vector((17.5, 20.2, 12.2))
WATERFALL_LANDING = Vector((17.2, 14.0, 0.0))
CAVE_PORTAL_CENTER = Vector((17.4, 19.4, 0.25))  # Walkable 4.5m W x 4.6m H opening directly behind waterfall!
RUINS_PLATEAU_CENTER = Vector((33.5, 19.5, 11.4))
VILLAGE_CENTER = Vector((-29.5, 13.5, 1.85))
BRIDGE_CENTER = Vector((21.8, -21.2, 0.30))


# =============================================================================
# 1. ANALYTICAL VALLEY TERRAIN, S-CURVING RIVERS & CRISP BIOME MATH
# =============================================================================

def _smoothstep(e0: float, e1: float, x: float) -> float:
    """Hermite smoothstep supporting both ascending (e0 < e1) and descending (e0 > e1) ranges."""
    if abs(e1 - e0) < 1e-8:
        return 1.0 if x >= e1 else 0.0
    if e1 < e0:
        t = max(0.0, min(1.0, (e0 - x) / (e0 - e1)))
        return t * t * (3.0 - 2.0 * t)
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _sample_catmull_rom(ctrl_pts: list[tuple[float, float]], segs_per_span: int = 8) -> list[tuple[float, float]]:
    """Evaluate a buttery-smooth Catmull-Rom 2D spline through control points."""
    pts = [Vector(p) for p in ctrl_pts]
    n = len(pts)
    if n < 2:
        return ctrl_pts
    ext = [pts[0] * 2.0 - pts[1]] + pts + [pts[-1] * 2.0 - pts[-2]]
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        steps = segs_per_span if i < n - 2 else segs_per_span + 1
        for s in range(steps):
            t = s / segs_per_span
            t2, t3 = t * t, t * t * t
            q = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append((q.x, q.y))
    return out


def _dist_seg2(p: Vector, a: Vector, b: Vector) -> tuple[float, float]:
    ab = b - a
    l2 = ab.x * ab.x + ab.y * ab.y
    if l2 < 1e-8:
        return (p - a).length, 0.0
    t = max(0.0, min(1.0, ((p.x - a.x) * ab.x + (p.y - a.y) * ab.y) / l2))
    return (p - (a + ab * t)).length, t


def _polyline_sdf(x: float, y: float, pts: list[tuple[float, float]]) -> tuple[float, float]:
    p = Vector((x, y))
    best_d = 1e9
    best_u = 0.0
    n = len(pts) - 1
    for i in range(n):
        d, t = _dist_seg2(p, Vector(pts[i]), Vector(pts[i + 1]))
        if d < best_d:
            best_d = d
            best_u = (i + t) / max(1, n)
    return best_d, best_u


# Natural, gently S-curving rivers & dirt path (Catmull-Rom sampled for crisp smooth bends!)
INLET_CTRL = [
    (-26.0, 56.0), (-21.0, 44.0), (-24.0, 34.0), (-18.5, 25.0),
    (-14.5, 17.0), (-15.5, 11.5), (-13.0, 6.5),
]
INLET_PTS = _sample_catmull_rom(INLET_CTRL, segs_per_span=6)

# Genuine S-curving Bottom-Right Outlet River (varied width 4m-6m, organic bends — NOT a straight canal!)
OUTLET_CTRL = [
    (12.5, -10.5), (17.5, -14.8), (21.8, -21.2), (24.5, -28.5),
    (32.0, -32.8), (41.5, -33.2), (50.5, -39.5), (58.0, -49.5), (67.0, -58.0),
]
OUTLET_PTS = _sample_catmull_rom(OUTLET_CTRL, segs_per_span=6)

UPPER_STREAM_CTRL = [
    (25.5, 52.0), (22.0, 41.5), (23.2, 33.0), (19.6, 25.5), (17.6, 20.0),
]
UPPER_STREAM_PTS = _sample_catmull_rom(UPPER_STREAM_CTRL, segs_per_span=6)

DIRT_PATH_CTRL = [
    (-35.5, 16.5), (-29.5, 13.5), (-25.5, 6.0), (-26.2, -4.5),
    (-22.0, -15.5), (-12.5, -23.0), (-1.0, -25.8), (11.5, -25.0),
    (21.8, -21.2), (30.5, -14.8), (36.5, -6.5), (38.8, 1.5),
]
DIRT_PATH_PTS = _sample_catmull_rom(DIRT_PATH_CTRL, segs_per_span=6)


def lake_sdf(x: float, y: float) -> float:
    """Organic kidney/oval central lake basin (~46m x 36m) with natural coves & waterfall bay."""
    cx, cy = 0.0, -2.0
    dx, dy = x - cx, y - cy
    ang = math.atan2(dy, dx)
    rx, ry = 23.0, 17.8
    warp = (
        1.0
        + 0.085 * math.sin(ang * 2.0 - 0.55)
        + 0.060 * math.cos(ang * 3.0 + 0.85)
        - 0.055 * math.exp(-((ang - 1.55) ** 2) / 0.25)  # subtle north rocky headland
        + 0.105 * math.exp(-((ang - 0.72) ** 2) / 0.22)  # generous waterfall plunge cove
        + 0.055 * math.exp(-((ang + 2.35) ** 2) / 0.28)  # cozy SW fishing dock cove
    )
    ell = math.hypot(dx / (rx * warp), dy / (ry * warp))
    return (ell - 1.0) * 20.2


def inlet_sdf(x: float, y: float) -> tuple[float, float]:
    d, u = _polyline_sdf(x, y, INLET_PTS)
    half_w = 2.05 + 0.45 * math.sin(u * 9.0) + 0.65 * _smoothstep(0.76, 1.0, u)
    return d - half_w, u


def outlet_sdf(x: float, y: float) -> tuple[float, float]:
    d, u = _polyline_sdf(x, y, OUTLET_PTS)
    # Organic varied river width (~4.2m narrow at bridge -> ~6.2m wide at sandy coves!)
    half_w = 2.45 + 0.52 * math.sin(u * 10.5 - 0.8) + 0.45 * (1.0 - _smoothstep(0.0, 0.22, u))
    return d - half_w, u


def path_sdf(x: float, y: float) -> float:
    d, u = _polyline_sdf(x, y, DIRT_PATH_PTS)
    w_half = 1.65 + 2.75 * (1.0 - _smoothstep(0.0, 0.15, u))
    return d - w_half


def _village_flatness(x: float, y: float) -> float:
    d = math.hypot((x - VILLAGE_CENTER.x) / 14.2, (y - VILLAGE_CENTER.y) / 12.2)
    return 1.0 - _smoothstep(0.58, 1.15, d)


def _cave_approach_mask(x: float, y: float) -> float:
    d = math.hypot((x - CAVE_PORTAL_CENTER.x) / 4.8, (y - (CAVE_PORTAL_CENTER.y + 1.8)) / 7.2)
    return 1.0 - _smoothstep(0.50, 1.18, d)


def _staircase_hill_z(x: float, y: float) -> tuple[float, float]:
    """
    Smooth grassy/rocky hillside ramp on the right slope so EVERY stone step of the winding staircase
    sits 100% embedded inside real sloped earth (ZERO floating grey ramp!).
    Returns (target_z, blend_weight).
    """
    # Runs from east trail (37.5, -5.0, Z=2.0) smoothly up to Ruins Plateau lip (34.5, 11.8, Z=11.1)
    d, u = _polyline_sdf(x, y, [(37.5, -5.5), (39.6, 0.5), (38.8, 6.2), (35.0, 11.8)])
    w = (1.0 - _smoothstep(2.4, 7.2, d)) * _smoothstep(-10.0, -4.0, y)
    tz = 2.0 + 9.2 * (u ** 1.05)
    return tz, w


def terrain_eval(x: float, y: float) -> tuple[float, float, float, float, float]:
    """
    Evaluate multi-tiered enclosed valley terrain at (x, y):
    Returns (z, w_sand, w_path, w_bed, valley_shade).
    """
    lsdf = lake_sdf(x, y)
    isdf, iu = inlet_sdf(x, y)
    osdf, ou = outlet_sdf(x, y)
    psdf = path_sdf(x, y)

    # 1. Cozy Enclosed Multi-Tiered Rolling Valley Hills (NO flat square table!)
    roll = (
        0.95 * math.sin(x * 0.048 + 0.4) * math.cos(y * 0.052 - 0.3)
        + 0.52 * math.sin(x * 0.095 - y * 0.072 + 1.1)
        + 0.42 * noise.noise(Vector((x * 0.036, y * 0.036, 0.7)))
    )

    # Rising stepped/terraced grassy hills enclosing West, South-West, South, and East valley perimeters!
    r_oval = math.hypot((x + 1.5) / 42.0, (y + 5.0) / 39.0)
    raw_rim = 11.5 * (_smoothstep(0.76, 1.48, r_oval) ** 1.25)
    # Soft gentle stylized terracing on perimeter hills (creates charming cozy stepped hillside meadows!)
    step_h = 2.8
    stepped_rim = raw_rim - 0.36 * step_h * math.sin(2.0 * math.pi * (raw_rim / step_h)) / (2.0 * math.pi)
    # Add organic hill knolls on SW, W, S, SE-flank so the valley skyline feels sculpted & alive!
    knolls = (
        3.6 * math.exp(-((x + 48.0) ** 2 + (y + 24.0) ** 2) / 320.0)
        + 4.4 * math.exp(-((x + 44.0) ** 2 + (y - 34.0) ** 2) / 380.0)
        + 3.2 * math.exp(-((x + 12.0) ** 2 + (y + 48.0) ** 2) / 340.0)
        + 4.0 * math.exp(-((x - 52.0) ** 2 + (y + 10.0) ** 2) / 360.0)
        + 3.0 * math.exp(-((x - 16.0) ** 2 + (y + 50.0) ** 2) / 300.0)
    )
    rim_total = stepped_rim + knolls

    # Carve clean valley corridors through the hills for the S-curving SE outlet & NW inlet streams
    outlet_corr = 1.0 - _smoothstep(2.5, 11.5, osdf)
    rim_total *= (1.0 - 0.94 * outlet_corr)
    inlet_corr = 1.0 - _smoothstep(2.0, 9.5, isdf)
    rim_total *= (1.0 - 0.58 * inlet_corr)

    meadow_z = 1.55 + roll + rim_total

    # Flatten NW Village Terrace cleanly to Z = 1.85m for Phase 5 FISH SHOP + 2 cottages
    v_flat = _village_flatness(x, y)
    meadow_z = meadow_z * (1.0 - v_flat) + VILLAGE_CENTER.z * v_flat

    # Blend in the sloped East Staircase Hillside so stone steps sit 100% embedded in solid earth!
    st_z, st_w = _staircase_hill_z(x, y)
    meadow_z = meadow_z * (1.0 - st_w) + max(meadow_z, st_z) * st_w

    # 2. Central Lake Basin + Sculpted Underwater Shelves & Deep Center (-4.6m)
    t_land = _smoothstep(-0.7, 4.6, lsdf)
    depth_t = _smoothstep(0.0, -15.0, lsdf)
    # Sculpted underwater sandbars & undulating lakebed depth variation!
    bed_var = 0.42 * math.sin(x * 0.22 + y * 0.16) + 0.35 * noise.noise(Vector((x * 0.11, y * 0.11, 2.3)))
    basin_z = -4.65 * (depth_t ** 1.18) + bed_var * _smoothstep(-1.0, -6.0, lsdf)
    z = basin_z * (1.0 - t_land) + meadow_z * t_land

    # Sunny golden beach shelf sloping smoothly around shoreline (lsdf in 0..4.2m)
    beach_shelf = _smoothstep(-0.4, 0.8, lsdf) * (1.0 - _smoothstep(2.8, 6.2, lsdf))
    target_beach = 0.20 + 0.22 * max(0.0, lsdf)
    z = z * (1.0 - 0.72 * beach_shelf) + target_beach * (0.72 * beach_shelf)

    # Slight crisp elevation tuck along the curving dirt trail (-0.14m worn pathway!)
    path_dip = (1.0 - _smoothstep(-0.15, 0.75, psdf)) * _smoothstep(0.55, 1.25, z) * _smoothstep(0.8, 3.0, osdf)
    z -= 0.14 * path_dip

    # 3. Carve NW S-Curving Inlet Stream
    if isdf < 5.5 and lsdf > -4.0:
        inlet_w_z = 2.5 * ((1.0 - iu) ** 1.28)
        inlet_bed = inlet_w_z - 1.25
        inlet_c = 1.0 - _smoothstep(-0.4, 3.2, isdf)
        z = min(z, z * (1.0 - inlet_c) + inlet_bed * inlet_c)

    # 4. Carve SE S-Curving Outlet River (4m-6m wide, sandy coves on inner bends!)
    if osdf < 6.8 and lsdf > -5.0:
        out_bed = -1.65 - 0.28 * ou + 0.22 * math.sin(ou * 14.0)
        out_c = 1.0 - _smoothstep(-0.5, 3.4, osdf)
        z = min(z, z * (1.0 - out_c) + out_bed * out_c)

    # 5. Keep Waterfall Cave Entrance Approach cleanly carved at Z = +0.25m behind waterfall (Phase 4!)
    cave_m = _cave_approach_mask(x, y)
    if cave_m > 0.001:
        z = z * (1.0 - cave_m) + 0.25 * cave_m

    # 6. CRISP, NON-BLURRY BIOME WEIGHTS (tight 0.65m transition edges — NO mushy airbrushed blur!)
    w_sand_lake = (1.0 - _smoothstep(3.2, 4.1, lsdf)) * _smoothstep(-5.5, -1.2, lsdf)
    w_sand_in = (1.0 - _smoothstep(0.8, 1.8, isdf)) * _smoothstep(-1.8, 0.0, isdf)
    w_sand_out = (1.0 - _smoothstep(0.9, 2.1, osdf)) * _smoothstep(-2.0, 0.0, osdf)
    w_sand = min(1.0, max(w_sand_lake, w_sand_in * 0.90, w_sand_out * 0.92))

    # Deep underwater lakebed blue-turquoise shadow mask (strictly inside lake center!)
    w_bed = max(
        _smoothstep(-3.2, -10.5, lsdf),
        (1.0 - _smoothstep(-0.8, 0.2, osdf)) * 0.45,
    )

    # Crisp warm ochre dirt trail mask (tight 0.55m edge!)
    w_path = (1.0 - _smoothstep(-0.10, 0.55, psdf)) * _smoothstep(0.45, 0.95, z) * _smoothstep(0.6, 2.4, osdf)

    # Sunlit hilltop (#4CE038) vs rich valley emerald (#34C73A)
    valley = 1.0 - _smoothstep(1.6, 6.5, z)
    return z, w_sand, w_path, w_bed, valley


# =============================================================================
# 2. SUBTLE WORLD-SPACE STUD SHADER, 3-TONE CLIFF SHADER & NEXT-GEN CRYSTAL WATER
# =============================================================================

def _mix_rgba(nt, blend_type="MIX"):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend_type
    m.clamp_result = True
    rgba_ins = [s for s in m.inputs if s.type == "RGBA"]
    rgba_out = [s for s in m.outputs if s.type == "RGBA"][0]
    return m, m.inputs[0], rgba_ins[0], rgba_ins[1], rgba_out


def get_or_create_worldspace_stud_group() -> bpy.types.NodeTree:
    """
    Crisp, Subtle World-Space XY Roblox Stud Node Group (`NG_WorldSpace_Roblox_Studs`):
    - Projected strictly in World-Space XY (`Geometry -> Position`) so circular studs NEVER stretch on slopes.
    - Masked cleanly by `Geometry -> Normal.Z` (`0.58 .. 0.85 -> 0..1`) so steep cliff walls stay pure chiseled rock.
    - Refined subtle contrast & bump so studs look tactile & next-gen (NEVER noisy polka dots!).
    """
    ng_name = "NG_WorldSpace_Roblox_Studs"
    old = bpy.data.node_groups.get(ng_name)
    if old is not None:
        bpy.data.node_groups.remove(old)

    ng = bpy.data.node_groups.new(ng_name, "ShaderNodeTree")
    ng.interface.new_socket(name="Base Color", in_out="INPUT", socket_type="NodeSocketColor")
    s_scale = ng.interface.new_socket(name="Stud Scale", in_out="INPUT", socket_type="NodeSocketFloat")
    s_scale.default_value = 1.35
    s_bump = ng.interface.new_socket(name="Bump Strength", in_out="INPUT", socket_type="NodeSocketFloat")
    s_bump.default_value = 0.28
    s_con = ng.interface.new_socket(name="Color Contrast", in_out="INPUT", socket_type="NodeSocketFloat")
    s_con.default_value = 0.065
    s_rgh = ng.interface.new_socket(name="Base Roughness", in_out="INPUT", socket_type="NodeSocketFloat")
    s_rgh.default_value = 0.72

    ng.interface.new_socket(name="Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    ng.interface.new_socket(name="Roughness", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket(name="Normal", in_out="OUTPUT", socket_type="NodeSocketVector")

    gin = ng.nodes.new("NodeGroupInput")
    gout = ng.nodes.new("NodeGroupOutput")

    geom = ng.nodes.new("ShaderNodeNewGeometry")
    sep_pos = ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    comb_xy = ng.nodes.new("ShaderNodeCombineXYZ")
    ng.links.new(sep_pos.outputs["X"], comb_xy.inputs["X"])
    ng.links.new(sep_pos.outputs["Y"], comb_xy.inputs["Y"])
    comb_xy.inputs["Z"].default_value = 0.0

    sep_nrm = ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(geom.outputs["Normal"], sep_nrm.inputs["Vector"])

    top_mask = ng.nodes.new("ShaderNodeMapRange")
    top_mask.clamp = True
    top_mask.interpolation_type = "SMOOTHSTEP"
    top_mask.inputs["From Min"].default_value = 0.58
    top_mask.inputs["From Max"].default_value = 0.85
    top_mask.inputs["To Min"].default_value = 0.0
    top_mask.inputs["To Max"].default_value = 1.0
    ng.links.new(sep_nrm.outputs["Z"], top_mask.inputs["Value"])

    v_scale = ng.nodes.new("ShaderNodeVectorMath")
    v_scale.operation = "SCALE"
    ng.links.new(comb_xy.outputs["Vector"], v_scale.inputs[0])
    ng.links.new(gin.outputs["Stud Scale"], v_scale.inputs["Scale"])

    vor = ng.nodes.new("ShaderNodeTexVoronoi")
    vor.voronoi_dimensions = "2D"
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 1.0
    vor.inputs["Randomness"].default_value = 0.0
    ng.links.new(v_scale.outputs["Vector"], vor.inputs["Vector"])

    stud_disc = ng.nodes.new("ShaderNodeMapRange")
    stud_disc.clamp = True
    stud_disc.interpolation_type = "LINEAR"
    stud_disc.inputs["From Min"].default_value = 0.25
    stud_disc.inputs["From Max"].default_value = 0.33
    stud_disc.inputs["To Min"].default_value = 1.0
    stud_disc.inputs["To Max"].default_value = 0.0
    ng.links.new(vor.outputs["Distance"], stud_disc.inputs["Value"])

    # Subtle 1x1 beveled tile seam
    v_frac = ng.nodes.new("ShaderNodeVectorMath")
    v_frac.operation = "FRACTION"
    ng.links.new(v_scale.outputs["Vector"], v_frac.inputs[0])
    sep_f = ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(v_frac.outputs["Vector"], sep_f.inputs["Vector"])

    sub_x = ng.nodes.new("ShaderNodeMath")
    sub_x.operation = "SUBTRACT"
    sub_x.inputs[1].default_value = 0.5
    ng.links.new(sep_f.outputs["X"], sub_x.inputs[0])
    abs_x = ng.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    ng.links.new(sub_x.outputs["Value"], abs_x.inputs[0])

    sub_y = ng.nodes.new("ShaderNodeMath")
    sub_y.operation = "SUBTRACT"
    sub_y.inputs[1].default_value = 0.5
    ng.links.new(sep_f.outputs["Y"], sub_y.inputs[0])
    abs_y = ng.nodes.new("ShaderNodeMath")
    abs_y.operation = "ABSOLUTE"
    ng.links.new(sub_y.outputs["Value"], abs_y.inputs[0])

    max_xy = ng.nodes.new("ShaderNodeMath")
    max_xy.operation = "MAXIMUM"
    ng.links.new(abs_x.outputs["Value"], max_xy.inputs[0])
    ng.links.new(abs_y.outputs["Value"], max_xy.inputs[1])

    seam_dip = ng.nodes.new("ShaderNodeMapRange")
    seam_dip.clamp = True
    seam_dip.interpolation_type = "LINEAR"
    seam_dip.inputs["From Min"].default_value = 0.468
    seam_dip.inputs["From Max"].default_value = 0.495
    seam_dip.inputs["To Min"].default_value = 0.0
    seam_dip.inputs["To Max"].default_value = -0.20
    ng.links.new(max_xy.outputs["Value"], seam_dip.inputs["Value"])

    h_add = ng.nodes.new("ShaderNodeMath")
    h_add.operation = "ADD"
    ng.links.new(stud_disc.outputs["Result"], h_add.inputs[0])
    ng.links.new(seam_dip.outputs["Result"], h_add.inputs[1])

    h_masked = ng.nodes.new("ShaderNodeMath")
    h_masked.operation = "MULTIPLY"
    ng.links.new(h_add.outputs["Value"], h_masked.inputs[0])
    ng.links.new(top_mask.outputs["Result"], h_masked.inputs[1])

    stud_hi = ng.nodes.new("ShaderNodeMath")
    stud_hi.operation = "MULTIPLY"
    ng.links.new(stud_disc.outputs["Result"], stud_hi.inputs[0])
    ng.links.new(top_mask.outputs["Result"], stud_hi.inputs[1])

    hi_fac = ng.nodes.new("ShaderNodeMath")
    hi_fac.operation = "MULTIPLY"
    ng.links.new(stud_hi.outputs["Value"], hi_fac.inputs[0])
    ng.links.new(gin.outputs["Color Contrast"], hi_fac.inputs[1])

    m_hi, f_hi, a_hi, b_hi, o_hi = _mix_rgba(ng, "ADD")
    b_hi.default_value = (0.30, 0.30, 0.30, 1.0)
    ng.links.new(hi_fac.outputs["Value"], f_hi)
    ng.links.new(gin.outputs["Base Color"], a_hi)
    ng.links.new(o_hi, gout.inputs["Color"])

    r_sub_amt = ng.nodes.new("ShaderNodeMath")
    r_sub_amt.operation = "MULTIPLY"
    r_sub_amt.inputs[1].default_value = 0.12
    ng.links.new(stud_hi.outputs["Value"], r_sub_amt.inputs[0])

    r_out = ng.nodes.new("ShaderNodeMath")
    r_out.operation = "SUBTRACT"
    r_out.use_clamp = True
    ng.links.new(gin.outputs["Base Roughness"], r_out.inputs[0])
    ng.links.new(r_sub_amt.outputs["Value"], r_out.inputs[1])
    ng.links.new(r_out.outputs["Value"], gout.inputs["Roughness"])

    bump = ng.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.035
    ng.links.new(gin.outputs["Bump Strength"], bump.inputs["Strength"])
    ng.links.new(h_masked.outputs["Value"], bump.inputs["Height"])
    ng.links.new(bump.outputs["Normal"], gout.inputs["Normal"])
    return ng


def create_phase3_materials() -> dict[str, bpy.types.Material]:
    """Create AAA Phase 3 V2 Materials: Subtle Stud Terrain, 3-Tone Chiseled Cliff Stone, Alpine Snow & Real Crystal Water."""
    stud_ng = get_or_create_worldspace_stud_group()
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

    # -------------------------------------------------------------------------
    # 1. MASTER TERRAIN SHADER (Crisp Biomes + Golden Sand + Deep Turquoise Lakebed + Subtle Studs + AO)
    # -------------------------------------------------------------------------
    m_ter, nt = _new_mat("P3_Terrain_MasterStud", "#4CE038")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    n_world = nt.nodes.new("ShaderNodeTexNoise")
    n_world.inputs["Scale"].default_value = 0.08
    n_world.inputs["Detail"].default_value = 2.5
    nt.links.new(geom.outputs["Position"], n_world.inputs["Vector"])

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "BiomeBlend"
    sep_b = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr.outputs["Color"], sep_b.inputs["Color"])

    # Sunlit meadow emerald (#4CE038) blending naturally to lush valley green (#34C73A)
    m_gv, f_gv, a_gv, b_gv, o_gv = _mix_rgba(nt, "MIX")
    a_gv.default_value = hex_to_linear("#4CE038")
    b_gv.default_value = hex_to_linear("#34C73A")
    nt.links.new(attr.outputs["Alpha"], f_gv)

    m_gn, f_gn, a_gn, b_gn, o_gn = _mix_rgba(nt, "MIX")
    b_gn.default_value = hex_to_linear("#5CEB44")
    mul_n = nt.nodes.new("ShaderNodeMath")
    mul_n.operation = "MULTIPLY"
    mul_n.inputs[1].default_value = 0.22
    nt.links.new(n_world.outputs["Fac"], mul_n.inputs[0])
    nt.links.new(mul_n.outputs["Value"], f_gn)
    nt.links.new(o_gv, a_gn)

    # Crisp Warm Ochre Dirt Trail (#C9975B)
    m_path, f_p, a_p, b_p, o_p = _mix_rgba(nt, "MIX")
    b_p.default_value = hex_to_linear("#C9975B")
    nt.links.new(sep_b.outputs["Green"], f_p)
    nt.links.new(o_gn, a_p)

    # Warm Sunny Golden Sand Shoreline & Shallow Shelves (#FFE194 -> #E8C98A)
    m_sand, f_s, a_s, b_s, o_s = _mix_rgba(nt, "MIX")
    b_s.default_value = hex_to_linear("#FCE096")
    nt.links.new(sep_b.outputs["Red"], f_s)
    nt.links.new(o_p, a_s)

    # Sculpted Deep Lakebed Basin (#0A6ED1) visible right through the Fresnel crystal water!
    m_bed, f_bd, a_bd, b_bd, o_bed = _mix_rgba(nt, "MIX")
    b_bd.default_value = hex_to_linear("#0D7AD9")
    nt.links.new(sep_b.outputs["Blue"], f_bd)
    nt.links.new(o_s, a_bd)

    # Subtle Crisp World-Space XY Roblox Studs (zero stretching!)
    grp = nt.nodes.new("ShaderNodeGroup")
    grp.node_tree = stud_ng
    grp.inputs["Stud Scale"].default_value = 1.35
    grp.inputs["Bump Strength"].default_value = 0.28
    grp.inputs["Color Contrast"].default_value = 0.065
    grp.inputs["Base Roughness"].default_value = 0.72
    nt.links.new(o_bed, grp.inputs["Base Color"])

    # Mandatory AO depth in terrain crevices (Distance = 0.9 @ 0.32)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 12
    ao.inputs["Distance"].default_value = 0.90
    m_ao, f_ao, a_ao, b_ao, o_ao = _mix_rgba(nt, "MULTIPLY")
    f_ao.default_value = 0.32
    nt.links.new(grp.outputs["Color"], a_ao)
    nt.links.new(ao.outputs["AO"], b_ao)

    nt.links.new(o_ao, bsdf.inputs["Base Color"])
    nt.links.new(grp.outputs["Roughness"], bsdf.inputs["Roughness"])
    nt.links.new(grp.outputs["Normal"], bsdf.inputs["Normal"])
    mats["Terrain_Master"] = m_ter

    # -------------------------------------------------------------------------
    # 2. 3-TONE CHISELED CLIFF ROCK (#687487, #7A8699, #586375) + ALPINE ROCK/SNOW + STUDDED TURF
    # -------------------------------------------------------------------------
    def _make_rock_mat(name, hex_mid, hex_hi, hex_lo, rough=0.78, use_studs=False, stud_scale=1.35, stud_bump=0.28, ao_dist=0.85, ao_str=0.38, emis=0.0):
        m, nt_ = _new_mat(name, hex_mid)
        o_ = nt_.nodes.new("ShaderNodeOutputMaterial")
        b_ = nt_.nodes.new("ShaderNodeBsdfPrincipled")
        b_.inputs["Roughness"].default_value = rough
        if emis > 0.0:
            b_.inputs["Emission Color"].default_value = hex_to_linear(hex_mid)
            b_.inputs["Emission Strength"].default_value = emis
        nt_.links.new(b_.outputs["BSDF"], o_.inputs["Surface"])

        gm = nt_.nodes.new("ShaderNodeNewGeometry")
        sep_n = nt_.nodes.new("ShaderNodeSeparateXYZ")
        nt_.links.new(gm.outputs["Normal"], sep_n.inputs["Vector"])

        ns = nt_.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 0.16
        ns.inputs["Detail"].default_value = 3.0
        nt_.links.new(gm.outputs["Position"], ns.inputs["Vector"])

        # 3-tone stratified rock blend: base noise (#586375 <-> #687487), sunlit upward faces (#7A8699)!
        m1, f1, a1, b1, o1 = _mix_rgba(nt_, "MIX")
        a1.default_value = hex_to_linear(hex_lo)
        b1.default_value = hex_to_linear(hex_mid)
        nt_.links.new(ns.outputs["Fac"], f1)

        hi_m = nt_.nodes.new("ShaderNodeMapRange")
        hi_m.clamp = True
        hi_m.inputs["From Min"].default_value = 0.25
        hi_m.inputs["From Max"].default_value = 0.78
        hi_m.inputs["To Min"].default_value = 0.0
        hi_m.inputs["To Max"].default_value = 1.0
        nt_.links.new(sep_n.outputs["Z"], hi_m.inputs["Value"])

        m2, f2, a2, b2, col_out = _mix_rgba(nt_, "MIX")
        b2.default_value = hex_to_linear(hex_hi)
        nt_.links.new(hi_m.outputs["Result"], f2)
        nt_.links.new(o1, a2)

        if use_studs:
            g = nt_.nodes.new("ShaderNodeGroup")
            g.node_tree = stud_ng
            g.inputs["Stud Scale"].default_value = stud_scale
            g.inputs["Bump Strength"].default_value = stud_bump
            g.inputs["Color Contrast"].default_value = 0.07
            g.inputs["Base Roughness"].default_value = rough
            nt_.links.new(col_out, g.inputs["Base Color"])
            col_out = g.outputs["Color"]
            nt_.links.new(g.outputs["Roughness"], b_.inputs["Roughness"])
            nt_.links.new(g.outputs["Normal"], b_.inputs["Normal"])

        ao_ = nt_.nodes.new("ShaderNodeAmbientOcclusion")
        ao_.samples = 12
        ao_.inputs["Distance"].default_value = ao_dist
        mao, fao, aao, bao, oao = _mix_rgba(nt_, "MULTIPLY")
        fao.default_value = ao_str
        nt_.links.new(col_out, aao)
        nt_.links.new(ao_.outputs["AO"], bao)
        nt_.links.new(oao, b_.inputs["Base Color"])
        return m

    mats["Cliff_Stone"] = _make_rock_mat("P3_Cliff_Stone", "#687487", "#7A8699", "#586375", rough=0.78, ao_dist=1.1, ao_str=0.42)
    mats["Cliff_CaveDark"] = _make_rock_mat("P3_Cliff_CaveDark", "#313C4E", "#425066", "#222A38", rough=0.84, ao_str=0.48)
    mats["Cliff_GrassStud"] = _make_rock_mat("P3_Cliff_GrassStud", "#4CE038", "#58EB42", "#34C73A", rough=0.70, use_studs=True, stud_scale=1.35, stud_bump=0.28, ao_dist=0.75, ao_str=0.30)
    mats["Stair_StoneStud"] = _make_rock_mat("P3_Stair_StoneStud", "#8D97A8", "#A3ADBD", "#717B8C", rough=0.74, use_studs=True, stud_scale=1.55, stud_bump=0.30, ao_dist=0.65, ao_str=0.35)
    mats["Mountain_Rock"] = _make_rock_mat("P3_Mountain_Rock", "#768499", "#8B99AE", "#586478", rough=0.78, ao_dist=1.4, ao_str=0.40)
    mats["Mountain_Snow"] = _make_rock_mat("P3_Mountain_Snow", "#F5FAFF", "#FFFFFF", "#E2EEFA", rough=0.66, ao_str=0.16, emis=0.18)
    mats["Pebble_River"] = _make_rock_mat("P3_Pebble_River", "#9AA5B4", "#B8B0A0", "#76808F", rough=0.68)

    # -------------------------------------------------------------------------
    # 3. REAL NEXT-GEN CRYSTAL WATER SHADER (ZERO BATHROOM TILES! Dual-Scale Wave Normals + Fresnel + Soft Caustics!)
    # -------------------------------------------------------------------------
    m_wat, nt_w = _new_mat("P3_Crystal_Water", "#2AE2FF")
    out_w = nt_w.nodes.new("ShaderNodeOutputMaterial")

    bsdf_w = nt_w.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_w.inputs["Roughness"].default_value = 0.06
    bsdf_w.inputs["IOR"].default_value = 1.333
    bsdf_w.inputs["Specular IOR Level"].default_value = 0.90
    bsdf_w.inputs["Coat Weight"].default_value = 0.45
    bsdf_w.inputs["Coat Roughness"].default_value = 0.03

    trans_w = nt_w.nodes.new("ShaderNodeBsdfTransparent")
    trans_w.inputs["Color"].default_value = hex_to_linear("#9AF7FF")

    w_attr = nt_w.nodes.new("ShaderNodeAttribute")
    w_attr.attribute_name = "WaterDepth"

    # Vibrant Turquoise Shallows (#2AE2FF) -> Rich Deep Crystal Azure (#0B84FF)
    m_wc, f_wc, a_wc, b_wc, o_wc = _mix_rgba(nt_w, "MIX")
    a_wc.default_value = hex_to_linear("#2AE2FF")
    b_wc.default_value = hex_to_linear("#0B84FF")
    nt_w.links.new(w_attr.outputs["Fac"], f_wc)

    gm_w = nt_w.nodes.new("ShaderNodeNewGeometry")

    # Whisper-soft, organic underwater caustics (Opacity <= 0.15 — ZERO harsh Voronoi tile lines!)
    n_c1 = nt_w.nodes.new("ShaderNodeTexNoise")
    n_c1.inputs["Scale"].default_value = 0.55
    n_c1.inputs["Detail"].default_value = 3.0
    n_c1.inputs["Distortion"].default_value = 1.65
    nt_w.links.new(gm_w.outputs["Position"], n_c1.inputs["Vector"])

    caustic_soft = nt_w.nodes.new("ShaderNodeMapRange")
    caustic_soft.clamp = True
    caustic_soft.interpolation_type = "SMOOTHSTEP"
    caustic_soft.inputs["From Min"].default_value = 0.54
    caustic_soft.inputs["From Max"].default_value = 0.78
    caustic_soft.inputs["To Min"].default_value = 0.0
    caustic_soft.inputs["To Max"].default_value = 0.15  # Strictly subtle 0.15!
    nt_w.links.new(n_c1.outputs["Fac"], caustic_soft.inputs["Value"])

    m_caust, f_ca, a_ca, b_ca, o_ca = _mix_rgba(nt_w, "ADD")
    b_ca.default_value = hex_to_linear("#A6FAFF")
    nt_w.links.new(caustic_soft.outputs["Result"], f_ca)
    nt_w.links.new(o_wc, a_ca)
    nt_w.links.new(o_ca, bsdf_w.inputs["Base Color"])

    # Gentle radiant turquoise glow so water feels bright, luminous & alive
    bsdf_w.inputs["Emission Color"].default_value = hex_to_linear("#16D6FF")
    bsdf_w.inputs["Emission Strength"].default_value = 0.12

    # Blended Low-Contrast Dual-Scale Organic Wave Normal Map (broad gentle swells + crisp fine sun ripples!)
    n_broad = nt_w.nodes.new("ShaderNodeTexNoise")
    n_broad.inputs["Scale"].default_value = 0.34
    n_broad.inputs["Detail"].default_value = 2.0
    n_broad.inputs["Distortion"].default_value = 0.55
    nt_w.links.new(gm_w.outputs["Position"], n_broad.inputs["Vector"])

    n_fine = nt_w.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 1.45
    n_fine.inputs["Detail"].default_value = 3.0
    n_fine.inputs["Distortion"].default_value = 0.85
    nt_w.links.new(gm_w.outputs["Position"], n_fine.inputs["Vector"])

    bump_fine = nt_w.nodes.new("ShaderNodeBump")
    bump_fine.inputs["Strength"].default_value = 0.08
    bump_fine.inputs["Distance"].default_value = 0.025
    nt_w.links.new(n_fine.outputs["Fac"], bump_fine.inputs["Height"])

    bump_broad = nt_w.nodes.new("ShaderNodeBump")
    bump_broad.inputs["Strength"].default_value = 0.14
    bump_broad.inputs["Distance"].default_value = 0.06
    nt_w.links.new(n_broad.outputs["Fac"], bump_broad.inputs["Height"])
    nt_w.links.new(bump_fine.outputs["Normal"], bump_broad.inputs["Normal"])
    nt_w.links.new(bump_broad.outputs["Normal"], bsdf_w.inputs["Normal"])

    # Crisp Fresnel + Depth-Based Transparency!
    # Shallow edges stay crystal-clear turquoise (0.28..0.42), deeper center & grazing angles turn rich glossy azure (0.82)!
    fres = nt_w.nodes.new("ShaderNodeLayerWeight")
    fres.inputs["Blend"].default_value = 0.28

    depth_op = nt_w.nodes.new("ShaderNodeMapRange")
    depth_op.clamp = True
    depth_op.inputs["From Min"].default_value = 0.0
    depth_op.inputs["From Max"].default_value = 1.0
    depth_op.inputs["To Min"].default_value = 0.28
    depth_op.inputs["To Max"].default_value = 0.74
    nt_w.links.new(w_attr.outputs["Fac"], depth_op.inputs["Value"])

    fres_op = nt_w.nodes.new("ShaderNodeMapRange")
    fres_op.clamp = True
    fres_op.inputs["From Min"].default_value = 0.0
    fres_op.inputs["From Max"].default_value = 1.0
    fres_op.inputs["To Min"].default_value = 0.18
    fres_op.inputs["To Max"].default_value = 0.86
    nt_w.links.new(fres.outputs["Fresnel"], fres_op.inputs["Value"])

    op_comb = nt_w.nodes.new("ShaderNodeMath")
    op_comb.operation = "MAXIMUM"
    op_comb.use_clamp = True
    nt_w.links.new(depth_op.outputs["Result"], op_comb.inputs[0])
    nt_w.links.new(fres_op.outputs["Result"], op_comb.inputs[1])

    mix_sh = nt_w.nodes.new("ShaderNodeMixShader")
    nt_w.links.new(op_comb.outputs["Value"], mix_sh.inputs["Fac"])
    nt_w.links.new(trans_w.outputs["BSDF"], mix_sh.inputs[1])
    nt_w.links.new(bsdf_w.outputs["BSDF"], mix_sh.inputs[2])

    # Shadow-ray bypass so golden sunlight illuminates the sandy riverbed & underwater rocks cleanly!
    lp = nt_w.nodes.new("ShaderNodeLightPath")
    shadow_bypass = nt_w.nodes.new("ShaderNodeMixShader")
    nt_w.links.new(lp.outputs["Is Shadow Ray"], shadow_bypass.inputs["Fac"])
    nt_w.links.new(mix_sh.outputs["Shader"], shadow_bypass.inputs[1])
    nt_w.links.new(trans_w.outputs["BSDF"], shadow_bypass.inputs[2])
    nt_w.links.new(shadow_bypass.outputs["Shader"], out_w.inputs["Surface"])
    mats["Water_Crystal"] = m_wat

    # -------------------------------------------------------------------------
    # 4. WATERFALL RIBBON SHADER (Translucent Rushing Turquoise + Crisp White Vertical Foam Streaks)
    # -------------------------------------------------------------------------
    m_wf, nt_wf = _new_mat("P3_Waterfall_Ribbon", "#4AE4FF")
    out_wf = nt_wf.nodes.new("ShaderNodeOutputMaterial")
    b_wf = nt_wf.nodes.new("ShaderNodeBsdfPrincipled")
    b_wf.inputs["Roughness"].default_value = 0.12
    t_wf = nt_wf.nodes.new("ShaderNodeBsdfTransparent")
    t_wf.inputs["Color"].default_value = hex_to_linear("#A6F6FF")

    tc_wf = nt_wf.nodes.new("ShaderNodeTexCoord")
    mp_wf = nt_wf.nodes.new("ShaderNodeMapping")
    mp_wf.inputs["Scale"].default_value = (15.0, 1.8, 1.0)
    nt_wf.links.new(tc_wf.outputs["UV"], mp_wf.inputs["Vector"])

    ns_wf = nt_wf.nodes.new("ShaderNodeTexNoise")
    ns_wf.inputs["Scale"].default_value = 1.8
    ns_wf.inputs["Detail"].default_value = 3.0
    nt_wf.links.new(mp_wf.outputs["Vector"], ns_wf.inputs["Vector"])

    st_wf = nt_wf.nodes.new("ShaderNodeMapRange")
    st_wf.clamp = True
    st_wf.inputs["From Min"].default_value = 0.48
    st_wf.inputs["From Max"].default_value = 0.68
    st_wf.inputs["To Min"].default_value = 0.0
    st_wf.inputs["To Max"].default_value = 1.0
    nt_wf.links.new(ns_wf.outputs["Fac"], st_wf.inputs["Value"])

    m_wfc, f_wfc, a_wfc, b_wfc, o_wfc = _mix_rgba(nt_wf, "MIX")
    a_wfc.default_value = hex_to_linear("#26DAFF")
    b_wfc.default_value = hex_to_linear("#FFFFFF")
    nt_wf.links.new(st_wf.outputs["Result"], f_wfc)
    nt_wf.links.new(o_wfc, b_wf.inputs["Base Color"])
    nt_wf.links.new(o_wfc, b_wf.inputs["Emission Color"])
    b_wf.inputs["Emission Strength"].default_value = 0.36

    m_wf_sh = nt_wf.nodes.new("ShaderNodeMixShader")
    m_wf_sh.inputs["Fac"].default_value = 0.66
    nt_wf.links.new(t_wf.outputs["BSDF"], m_wf_sh.inputs[1])
    nt_wf.links.new(b_wf.outputs["BSDF"], m_wf_sh.inputs[2])
    nt_wf.links.new(m_wf_sh.outputs["Shader"], out_wf.inputs["Surface"])
    mats["Waterfall_Ribbon"] = m_wf

    # -------------------------------------------------------------------------
    # 5. CHUNKY PURE-WHITE STYLIZED FOAM & SPLASH CLOUDS (#FFFFFF)
    # -------------------------------------------------------------------------
    mats["Foam_White"] = _make_rock_mat(
        "P3_Foam_White", "#FFFFFF", "#FFFFFF", "#F0FAFF",
        rough=0.65, ao_str=0.05, emis=0.42,
    )
    return mats


# =============================================================================
# 3. MESH BUILDERS: HIGH-RES TERRAIN, CRYSTAL WATER, FOAM, UNIFIED CLIFFS,
#    ASYMMETRICAL ALPINE RANGE, EMBEDDED STAIRCASE & PHASE 1 BOULDER DETAILING
# =============================================================================

def _finalize_p3_obj(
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


def build_terrain_ground(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Build crisp high-resolution 192x192 sculpted valley terrain (~120m playable valley + enclosing stepped hills)."""
    bm = bmesh.new()
    nx, ny = 192, 192
    half_ext = 74.0
    grid = []
    weights = []

    for iy in range(ny + 1):
        y = -half_ext + (iy / ny) * (2.0 * half_ext)
        row_v, row_w = [], []
        for ix in range(nx + 1):
            x = -half_ext + (ix / nx) * (2.0 * half_ext)
            z, w_sand, w_path, w_bed, valley = terrain_eval(x, y)
            row_v.append(bm.verts.new((x, y, z)))
            row_w.append((w_sand, w_path, w_bed, valley))
        grid.append(row_v)
        weights.append(row_w)

    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))

    obj = _finalize_p3_obj(bm, "Terrain_Main_Ground", col, [mats["Terrain_Master"]], flat=False, smooth_angle_deg=55.0)
    ca = obj.data.color_attributes.new(name="BiomeBlend", type="FLOAT_COLOR", domain="POINT")
    idx = 0
    for iy in range(ny + 1):
        for ix in range(nx + 1):
            ca.data[idx].color = weights[iy][ix]
            idx += 1
    obj.data.update()
    return obj


def build_underwater_and_edge_pebbles(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Scatter ~260 stylized 3D underwater rocks, smooth riverbed pebbles & crisp path/sand-border stones."""
    rng = random.Random(3202)
    bm = bmesh.new()

    def add_pebble(x, y, z, rad, flat_z=0.52):
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad)
        sx, sy, sz = rng.uniform(0.85, 1.35), rng.uniform(0.78, 1.25), rng.uniform(flat_z * 0.85, flat_z * 1.15)
        xf = Matrix.Translation(Vector((x, y, z + rad * sz * 0.30))) @ Euler((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(0, 6.28)), "XYZ").to_matrix().to_4x4()
        for v in ret["verts"]:
            v.co = xf @ Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))

    # 1. ~190 underwater lakebed & S-riverbed stones visible through the crystal water!
    placed = 0
    tries = 0
    while placed < 190 and tries < 3200:
        tries += 1
        x = rng.uniform(-28.0, 56.0)
        y = rng.uniform(-48.0, 34.0)
        ls = lake_sdf(x, y)
        os_, _ = outlet_sdf(x, y)
        is_, _ = inlet_sdf(x, y)
        if not ((-16.0 < ls < 0.6) or (os_ < 1.0) or (is_ < 0.8)):
            continue
        z, _, _, _, _ = terrain_eval(x, y)
        if z > 0.30 or z < -4.2:
            continue
        add_pebble(x, y, z, rng.uniform(0.28, 0.88), flat_z=0.50)
        placed += 1

    # 2. ~80 crisp stylized edging pebbles hugging the sand-to-grass transition & dirt trail shoulders!
    n_ang = 56
    for k in range(n_ang):
        a = (2.0 * math.pi * k / n_ang) + rng.uniform(-0.04, 0.04)
        ca, sa = math.cos(a), math.sin(a)
        r_lo, r_hi = 12.0, 36.0
        for _ in range(12):
            rm = 0.5 * (r_lo + r_hi)
            if lake_sdf(ca * rm, -2.0 + sa * rm) < 3.5:
                r_lo = rm
            else:
                r_hi = rm
        r0 = 0.5 * (r_lo + r_hi)
        px, py = ca * r0, -2.0 + sa * r0
        os_, _ = outlet_sdf(px, py)
        is_, _ = inlet_sdf(px, py)
        if os_ < 1.5 or is_ < 1.5 or py > 13.5:
            continue
        pz, _, _, _, _ = terrain_eval(px, py)
        add_pebble(px, py, pz - 0.05, rng.uniform(0.22, 0.48), flat_z=0.45)

    return _finalize_p3_obj(bm, "Water_Riverbed_And_Edge_Pebbles", col, [mats["Pebble_River"]], flat=True)


def build_crystal_water_system(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    shoreline_rock_coords: list[tuple[Vector, float]],
):
    """
    Build:
      1. Central Lake + S-Curving Outlet River Crystal Water Surface (dual-scale waves + Fresnel + soft caustics)
      2. NW S-Curving Inlet Stream & Upper Waterfall Mountain Stream
      3. Chunky Organic Pure-White Stylized Shoreline Foam (`#FFFFFF`) hugging the shore AND wrapping shoreline rocks!
    """
    # --- 1. Central Lake + S-Curving Outlet River Surface ---
    bm_lake = bmesh.new()
    nx, ny = 128, 128
    x0, x1 = -28.0, 68.0
    y0, y1 = -62.0, 24.0
    v_grid = [[None] * (nx + 1) for _ in range(ny + 1)]
    v_depth = {}

    for iy in range(ny + 1):
        y = y0 + (iy / ny) * (y1 - y0)
        for ix in range(nx + 1):
            x = x0 + (ix / nx) * (x1 - x0)
            ls = lake_sdf(x, y)
            os_, ou = outlet_sdf(x, y)
            if ls < 2.6 or os_ < 2.8:
                tz, _, _, _, _ = terrain_eval(x, y)
                wz = WATER_Z - (0.28 * _smoothstep(0.22, 1.0, ou) if (os_ < 2.8 and ls > 1.0) else 0.0)
                v = bm_lake.verts.new((x, y, wz))
                v_grid[iy][ix] = v
                depth = max(0.0, min(1.0, (wz - tz) / 3.6))
                v_depth[v] = depth

    for iy in range(ny):
        for ix in range(nx):
            vs = (v_grid[iy][ix], v_grid[iy][ix + 1], v_grid[iy + 1][ix + 1], v_grid[iy + 1][ix])
            if all(v is not None for v in vs):
                bm_lake.faces.new(vs)

    bm_lake.verts.ensure_lookup_table()
    depth_list = [v_depth[v] for v in bm_lake.verts]
    lake_obj = _finalize_p3_obj(bm_lake, "Water_Lake_And_Outlet", col, [mats["Water_Crystal"]], flat=False, smooth_angle_deg=85.0)
    da = lake_obj.data.attributes.new(name="WaterDepth", type="FLOAT", domain="POINT")
    for idx, dv in enumerate(depth_list):
        da.data[idx].value = dv
    lake_obj.data.update()

    # --- 2. S-Curving NW Inlet & Upper Waterfall Mountain Stream Ribbons ---
    def _build_stream_ribbon(name: str, pts_2d: list[tuple[float, float]], half_w_fn, z_fn):
        bm_s = bmesh.new()
        n_pts = len(pts_2d)
        rows = []
        d_vals = []
        n_across = 6
        for i, p2 in enumerate(pts_2d):
            u = i / max(1, n_pts - 1)
            p = Vector(p2)
            t_vec = (Vector(pts_2d[min(n_pts - 1, i + 1)]) - Vector(pts_2d[max(0, i - 1)])).normalized()
            side = Vector((-t_vec.y, t_vec.x))
            wz = z_fn(p.x, p.y, u)
            w = half_w_fn(u)
            row = []
            for k in range(n_across + 1):
                s_u = (k / n_across) * 2.0 - 1.0
                q = p + side * (s_u * w)
                row.append(bm_s.verts.new((q.x, q.y, wz)))
                d_vals.append(0.12 + 0.36 * (1.0 - abs(s_u)))
            rows.append(row)
        for i in range(len(rows) - 1):
            for k in range(n_across):
                bm_s.faces.new((rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]))
        obj_s = _finalize_p3_obj(bm_s, name, col, [mats["Water_Crystal"]], flat=False, smooth_angle_deg=85.0)
        att = obj_s.data.attributes.new(name="WaterDepth", type="FLOAT", domain="POINT")
        for idx, dv in enumerate(d_vals):
            att.data[idx].value = dv
        obj_s.data.update()
        return obj_s

    _build_stream_ribbon(
        "Water_Inlet_Stream",
        INLET_PTS,
        lambda u: 2.75 + 0.45 * math.sin(u * 9.0) + 0.85 * _smoothstep(0.74, 1.0, u),
        lambda x, y, u: 2.45 * ((1.0 - u) ** 1.28) + 0.02,
    )
    _build_stream_ribbon(
        "Water_Upper_Waterfall_Stream",
        UPPER_STREAM_PTS,
        lambda u: 2.75 - 0.50 * u,
        lambda x, y, u: 13.5 - 1.45 * (u ** 0.95),
    )

    # --- 3. Chunky Organic Sculpted White Shoreline Foam (`#FFFFFF`) hugging shore + rocks! ---
    bm_foam = bmesh.new()
    n_ang = 180
    shore_pts = []
    for k in range(n_ang):
        a = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(a), math.sin(a)
        r_lo, r_hi = 8.0, 32.0
        for _ in range(15):
            r_mid = 0.5 * (r_lo + r_hi)
            tz, _, _, _, _ = terrain_eval(ca * r_mid, -2.0 + sa * r_mid)
            if tz < WATER_Z:
                r_lo = r_mid
            else:
                r_hi = r_mid
        r0 = 0.5 * (r_lo + r_hi)
        px, py = ca * r0, -2.0 + sa * r0
        os_, _ = outlet_sdf(px, py)
        is_, _ = inlet_sdf(px, py)
        d_wf = math.hypot(px - 17.5, py - 14.0)
        valid = (os_ > 0.3) and (is_ > 0.3) and (d_wf > 3.5)
        shore_pts.append((Vector((px, py, WATER_Z + 0.03)), Vector((ca, sa, 0.0)), valid))

    # Sculpted organic wavy foam strip with slight 3D pillow bevel along the wet shore!
    for k in range(n_ang):
        k1 = (k + 1) % n_ang
        p0, n0, v0 = shore_pts[k]
        p1, n1, v1 = shore_pts[k1]
        if not (v0 and v1):
            continue
        w0 = 0.36 + 0.24 * math.sin(k * 0.48) + 0.14 * math.cos(k * 1.15)
        w1 = 0.36 + 0.24 * math.sin(k1 * 0.48) + 0.14 * math.cos(k1 * 1.15)
        va = bm_foam.verts.new(p0 - n0 * w0)
        vb = bm_foam.verts.new(p0 + n0 * 0.06)
        vc = bm_foam.verts.new(p1 + n1 * 0.06)
        vd = bm_foam.verts.new(p1 - n1 * w1)
        bm_foam.faces.new((va, vb, vc, vd))

    # Organic bank foam hugging true wet banks of S-curving Inlet, Outlet & Upper Mountain Stream!
    for pts, u_min, u_max, z_eval, search_bank, fixed_hw in (
        (INLET_PTS, 0.02, 0.85, lambda u: 2.45 * ((1.0 - u) ** 1.28) + 0.05, True, 2.2),
        (OUTLET_PTS, 0.13, 0.98, lambda u: WATER_Z - 0.28 * _smoothstep(0.22, 1.0, u) + 0.04, True, 3.2),
        (UPPER_STREAM_PTS, 0.04, 0.92, lambda u: 13.5 - 1.45 * (u ** 0.95) + 0.05, False, 2.25),
    ):
        for side_s in (-1.0, 1.0):
            n_st = 36
            prev_pair = None
            for i in range(n_st + 1):
                u = u_min + (i / n_st) * (u_max - u_min)
                f_idx = u * (len(pts) - 1)
                i0 = min(len(pts) - 2, int(f_idx))
                t = f_idx - i0
                p = Vector(pts[i0]).lerp(Vector(pts[i0 + 1]), t)
                t_dir = (Vector(pts[i0 + 1]) - Vector(pts[i0])).normalized()
                sn = Vector((-t_dir.y, t_dir.x)) * side_s
                z = z_eval(u)
                hw = fixed_hw
                if search_bank:
                    lo, hi = 1.2, 5.2
                    for _ in range(10):
                        mid = 0.5 * (lo + hi)
                        tz, _, _, _, _ = terrain_eval(p.x + sn.x * mid, p.y + sn.y * mid)
                        if tz < z - 0.03:
                            lo = mid
                        else:
                            hi = mid
                    hw = 0.5 * (lo + hi)
                wf = 0.24 + 0.16 * math.sin(i * 0.85 + side_s * 1.4)
                vi = bm_foam.verts.new((p.x + sn.x * (hw - wf), p.y + sn.y * (hw - wf), z))
                vo = bm_foam.verts.new((p.x + sn.x * (hw + 0.05), p.y + sn.y * (hw + 0.05), z))
                if prev_pair is not None:
                    if side_s > 0:
                        bm_foam.faces.new((prev_pair[0], prev_pair[1], vo, vi))
                    else:
                        bm_foam.faces.new((prev_pair[1], prev_pair[0], vi, vo))
                prev_pair = (vi, vo)

    # Crisp, tight organic white foam collars hugging wet shoreline boulders (natural thin collar — NOT big O-rings!)
    for rpos, rrad in shoreline_rock_coords:
        if rpos.z > 0.25 or rpos.z < -0.95:
            continue
        n_r = 14
        r_in = rrad * 0.72
        r_out = rrad * 0.96
        ring_i, ring_o = [], []
        for k in range(n_r):
            a = 2.0 * math.pi * k / n_r
            wob = 1.0 + 0.16 * math.sin(a * 3.0 + rpos.x)
            ring_i.append(bm_foam.verts.new((rpos.x + math.cos(a) * r_in, rpos.y + math.sin(a) * r_in, WATER_Z + 0.032)))
            ring_o.append(bm_foam.verts.new((rpos.x + math.cos(a) * r_out * wob, rpos.y + math.sin(a) * r_out * wob, WATER_Z + 0.032)))
        for k in range(n_r):
            k1 = (k + 1) % n_r
            bm_foam.faces.new((ring_i[k], ring_o[k], ring_o[k1], ring_i[k1]))

    _finalize_p3_obj(bm_foam, "Water_Shoreline_Foam", col, [mats["Foam_White"]], flat=True)


def build_hero_waterfall(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build the Hero 12m Stylized Waterfall arching forward cleanly in front of the carved walkable cave portal!"""
    bm_wf = bmesh.new()
    uv_layer = bm_wf.loops.layers.uv.new("UVMap")

    curtain_specs = [
        (17.5, 5.1, 20.2, 14.2, 12.25, 2.45, 1),
        (15.4, 1.9, 20.0, 14.5, 12.15, 2.15, 2),
        (19.6, 1.9, 20.0, 14.5, 12.15, 2.25, 3),
    ]
    for cx, w, y_lip, y_land, z_top, bulge, sd in curtain_specs:
        nu, nv = 12, 18
        grid = []
        for iv in range(nv + 1):
            v = iv / nv
            z = z_top * (1.0 - (v ** 1.65)) - 0.35 * v
            y_base = y_lip - (y_lip - y_land) * (v ** 0.72) - bulge * math.sin(v * math.pi) * 0.45
            row = []
            for iu in range(nu + 1):
                u = iu / nu
                x = cx + (u - 0.5) * w * (1.0 + 0.14 * v)
                y_flute = 0.24 * math.sin(u * math.pi * 4.0 + sd) * math.sin(v * math.pi)
                row.append(bm_wf.verts.new((x, y_base + y_flute, z)))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                f = bm_wf.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
                for loop, (lu, lv) in zip(
                    f.loops,
                    ((iu / nu, iv / nv), ((iu + 1) / nu, iv / nv), ((iu + 1) / nu, (iv + 1) / nv), (iu / nu, (iv + 1) / nv)),
                ):
                    loop[uv_layer].uv = (lu, lv)

    _finalize_p3_obj(bm_wf, "Waterfall_Curtain_Hero", col, [mats["Waterfall_Ribbon"]], flat=False, smooth_angle_deg=85.0)

    rng = random.Random(3044)
    bm_sp = bmesh.new()

    # Rolling pure-white crest foam pillows along top lip
    for k in range(8):
        fx = 14.9 + k * 0.74
        bm_p = bmesh.new()
        bmesh.ops.create_icosphere(bm_p, subdivisions=2, radius=rng.uniform(0.58, 0.88))
        for v in bm_p.verts:
            v.co.x *= 1.15
            v.co.z *= 0.60
        _merge_bm(bm_sp, p1_lib._decimate_bmesh(bm_p, 0.52, 0), xf=Matrix.Translation(Vector((fx, 20.0 + rng.uniform(-0.2, 0.2), 12.15 + rng.uniform(-0.12, 0.12)))))

    # 7 sculpted 3D vertical white foam ribbons cascading down front of waterfall
    for k in range(7):
        fx = 15.0 + k * 0.82
        pts, rads = [], []
        for iv in range(12):
            v = iv / 11.0
            z = 12.2 * (1.0 - (v ** 1.65))
            y = 20.2 - 6.0 * (v ** 0.72) - 2.45 * math.sin(v * math.pi) * 0.45 - 0.14
            pts.append(Vector((fx + 0.14 * math.sin(v * 5.0 + k), y, z)))
            rads.append(0.14 + 0.08 * math.sin(v * math.pi + k))
        bm_add_tube_path(bm_sp, pts, rads, segments=5, cap_ends=True, mat_index=0)

    # Layered chunky stylized billowing splash clouds bursting at waterfall impact base
    splash_specs = [
        (Vector((17.5, 13.7, 0.85)), 1.75),
        (Vector((15.5, 14.0, 0.66)), 1.40),
        (Vector((19.5, 14.0, 0.70)), 1.44),
        (Vector((16.4, 12.6, 0.50)), 1.24),
        (Vector((18.6, 12.6, 0.54)), 1.28),
        (Vector((14.4, 14.6, 0.48)), 1.05),
        (Vector((20.6, 14.5, 0.52)), 1.10),
        (Vector((17.5, 14.5, 1.55)), 1.18),
        (Vector((16.1, 14.2, 1.28)), 0.96),
        (Vector((18.9, 14.2, 1.32)), 1.00),
        (Vector((17.4, 11.8, 0.30)), 1.02),
    ]
    for idx, (spos, srad) in enumerate(splash_specs):
        bm_c = bmesh.new()
        bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=1.0)
        ov = Vector((idx * 3.1, -idx * 2.4, 0.7))
        for v in bm_c.verts:
            p = v.co.copy()
            p *= 1.0 + noise.noise(p * 1.5 + ov) * 0.25
            p.z *= 0.80
            v.co = p * srad
        _merge_bm(bm_sp, p1_lib._decimate_bmesh(bm_c, 0.46, 0), xf=Matrix.Translation(spos))

    # Concentric frothy splash foam rings rippling out into the lake
    for rad_in, rad_out in ((3.0, 3.85), (4.65, 5.20)):
        n_s = 30
        for k in range(n_s):
            a0 = math.pi + 0.12 + (k / n_s) * (math.pi - 0.24)
            a1 = math.pi + 0.12 + ((k + 1) / n_s) * (math.pi - 0.24)
            wob0 = 1.0 + 0.08 * math.sin(k * 1.3)
            wob1 = 1.0 + 0.08 * math.sin((k + 1) * 1.3)
            va = bm_sp.verts.new((17.5 + math.cos(a0) * rad_in * wob0, 14.0 + math.sin(a0) * rad_in * 0.78 * wob0, 0.05))
            vb = bm_sp.verts.new((17.5 + math.cos(a0) * rad_out * wob0, 14.0 + math.sin(a0) * rad_out * 0.78 * wob0, 0.05))
            vc = bm_sp.verts.new((17.5 + math.cos(a1) * rad_out * wob1, 14.0 + math.sin(a1) * rad_out * 0.78 * wob1, 0.05))
            vd = bm_sp.verts.new((17.5 + math.cos(a1) * rad_in * wob1, 14.0 + math.sin(a1) * rad_in * 0.78 * wob1, 0.05))
            bm_sp.faces.new((va, vb, vc, vd))

    _finalize_p3_obj(bm_sp, "Waterfall_Splash_And_Foam", col, [mats["Foam_White"]], flat=True)


# =============================================================================
# 4. CONTINUOUS UNIFIED CHISELED CLIFF MASSIFS (ZERO MARIO PILLARS!)
# =============================================================================

def _point_in_poly_2d(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _poly_sdf_2d(x: float, y: float, poly: list[tuple[float, float]]) -> float:
    """Exact signed 2D distance to closed polygon: negative INSIDE plateau, positive OUTSIDE."""
    p = Vector((x, y))
    best = 1e9
    n = len(poly)
    for i in range(n):
        d, _ = _dist_seg2(p, Vector(poly[i]), Vector(poly[(i + 1) % n]))
        if d < best:
            best = d
    return -best if _point_in_poly_2d(x, y, poly) else best


def _build_smooth_contour_grass_cap(
    bm_g: bmesh.types.BMesh,
    poly: list[tuple[float, float]],
    height_fn,
    n_sub: int = 4,
    lip_out: float = 0.48,
    lip_thick: float = 0.62,
):
    """
    Build ONE RAZOR-SMOOTH, ZERO-SAWTOOTH beveled grassy cliff-top turf overhang directly from the
    exact smooth polygon contour (concentric inward rings + outer rounded beveled overhang lip!).
    Eliminates grid staircase zigzag artifacts 100%!
    """
    # Subdivide polygon smoothly using Catmull-Rom closed curve so cliff rim curves organically!
    pts = [Vector(p) for p in poly]
    n = len(pts)
    contour = []
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        for s in range(n_sub):
            t = s / n_sub
            t2, t3 = t * t, t * t * t
            q = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            contour.append(q)

    nc = len(contour)
    cx = sum(p.x for p in contour) / nc
    cy = sum(p.y for p in contour) / nc
    center_2d = Vector((cx, cy))

    # Compute smooth outward 2D normals along contour
    out_nrms = []
    for i in range(nc):
        t_v = (contour[(i + 1) % nc] - contour[(i - 1) % nc]).normalized()
        # Test orientation vs center to guarantee outward pointing!
        cand = Vector((t_v.y, -t_v.x))
        if cand.dot(contour[i] - center_2d) < 0:
            cand = -cand
        out_nrms.append(cand.normalized())

    # Concentric rings from outer tucked underside -> chunky overhanging turf rim -> beveled top shoulder -> interior lawn -> center!
    # Ring offsets: (outward_m, z_offset_m)
    rim_profile = [
        (-0.35, -lip_thick),              # tucked underside hugging rock face
        (lip_out * 0.95, -lip_thick * 0.38),  # lower chunky bevel lip
        (lip_out, 0.08),                  # widest lush overhanging turf nose
        (lip_out * 0.45, 0.34),           # beveled top turf shoulder
    ]
    rings = []
    for out_d, z_off in rim_profile:
        row = []
        for i in range(nc):
            q = contour[i] + out_nrms[i] * out_d
            h = height_fn(q.x, q.y)
            # Gentle organic turf wave along lower overhanging drip lip
            drip = (0.10 * math.sin(i * 0.9)) if z_off < 0 else 0.0
            row.append(bm_g.verts.new((q.x, q.y, h + z_off + drip)))
        rings.append(row)

    # 3 smooth interior concentric rings interpolating cleanly from contour -> center_2d (captures hill undulation cleanly!)
    for frac in (0.72, 0.44, 0.18):
        row = []
        for i in range(nc):
            q = center_2d.lerp(contour[i], frac)
            h = height_fn(q.x, q.y)
            row.append(bm_g.verts.new((q.x, q.y, h + 0.36)))
        rings.append(row)

    c_top = bm_g.verts.new((center_2d.x, center_2d.y, height_fn(center_2d.x, center_2d.y) + 0.36))
    c_bot = bm_g.verts.new((center_2d.x, center_2d.y, height_fn(center_2d.x, center_2d.y) - lip_thick))

    for ir in range(len(rings) - 1):
        for i in range(nc):
            i1 = (i + 1) % nc
            bm_g.faces.new((rings[ir][i], rings[ir][i1], rings[ir + 1][i1], rings[ir + 1][i]))
    for i in range(nc):
        i1 = (i + 1) % nc
        bm_g.faces.new((rings[-1][i], rings[-1][i1], c_top))
        bm_g.faces.new((rings[0][i1], rings[0][i], c_bot))


def _build_unified_cliff_massif(
    name_rock: str,
    name_grass: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    outer_poly: list[tuple[float, float]],
    height_fn,
    x_bounds: tuple[float, float],
    y_bounds: tuple[float, float],
    res_x: int = 56,
    res_y: int = 44,
    seed: int = 1,
    decimate_ratio: float = 0.42,
):
    """
    Build ONE CONTINUOUS, UNIFIED, MULTI-TIERED CHISELED CLIFF MASSIF (NO Mario pillars, NO sawtooth grass!):
      - Rock Wall Mesh: continuous steep sculpted cliff wall w/ angular crags, vertical cracks & overhanging shelves,
        explicitly carving out the walkable Waterfall Cave Portal clearance volume so ZERO rock blocks the tunnel!
      - Smooth Contour Grass Cap: ONE razor-smooth beveled turf overhang cap extruded directly from the exact cliff
        polygon contour (ZERO grid staircase zigzag edges!).
    """
    bm_r = bmesh.new()
    bm_g = bmesh.new()

    x0, x1 = x_bounds
    y0, y1 = y_bounds
    dx_s = (x1 - x0) / res_x
    dy_s = (y1 - y0) / res_y

    r_grid = [[None] * (res_x + 1) for _ in range(res_y + 1)]
    for iy in range(res_y + 1):
        y = y0 + iy * dy_s
        for ix in range(res_x + 1):
            x = x0 + ix * dx_s
            # CRITICAL: Keep the walkable Waterfall Cave Portal (X = 14.5..20.3, Y = 15..28) 100% clear of wall rock!
            if (14.4 < x < 20.4) and (15.0 < y < 28.5):
                continue
            sd = _poly_sdf_2d(x, y, outer_poly)
            if sd > 6.4:
                continue
            top_h = height_fn(x, y)
            wall_t = 1.0 - _smoothstep(-0.2, 4.2, sd)
            on_face = _smoothstep(-0.3, 0.5, sd) * (1.0 - _smoothstep(3.2, 4.4, sd))
            strata = 0.85 * math.sin(wall_t * math.pi * 3.0) * on_face
            crag_n = noise.noise(Vector((x * 0.20 + seed * 3.1, y * 0.20 - seed * 1.7, wall_t * 1.8)))
            crack = (1.0 - abs(noise.noise(Vector((x * 0.38, y * 0.38, 0.5))))) - 0.55
            z = -2.2 + (top_h + 2.2) * (wall_t ** 0.78) + strata + (crag_n * 1.55 + crack * 1.25) * on_face
            if sd < -0.35:
                z = top_h - 0.14
            ox = noise.noise(Vector((x * 0.18, y * 0.18, z * 0.25 + seed))) * 0.95 * on_face
            oy = noise.noise(Vector((x * 0.18 + 7.1, y * 0.18, z * 0.25 - seed))) * 0.95 * on_face
            # Prevent lateral rock jutting from encroaching into the waterfall cave opening
            px = x + ox
            if 14.5 < px < 20.3 and 15.0 < y < 28.0:
                px = 14.5 if x < 17.4 else 20.3
            r_grid[iy][ix] = bm_r.verts.new((px, y + oy, z))

    for iy in range(res_y):
        for ix in range(res_x):
            vs = (r_grid[iy][ix], r_grid[iy][ix + 1], r_grid[iy + 1][ix + 1], r_grid[iy + 1][ix])
            if all(v is not None for v in vs):
                bm_r.faces.new(vs)

    bm_r_dec = p1_lib._decimate_bmesh(bm_r, ratio=decimate_ratio, mat_index=0)
    _finalize_p3_obj(bm_r_dec, name_rock, col, [mats["Cliff_Stone"]], flat=True)

    # Smooth zero-sawtooth contour-extruded grass cap hugging outer_poly!
    _build_smooth_contour_grass_cap(bm_g, outer_poly, height_fn, n_sub=4, lip_out=0.52, lip_thick=0.65)
    _finalize_p3_obj(bm_g, name_grass, col, [mats["Cliff_GrassStud"]], flat=False, smooth_angle_deg=34.0)


def build_unified_cliffs_and_cave_portal(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """
    Build:
      1. Continuous Unified North-West Chiseled Cliff Massif + Seamless Grass Terrace + Stepped Lower Cliff Shelf
      2. Continuous Unified Upper-Right Chiseled Cliff Massif + Seamless Ruins Terrace + Stepped East Ledge
      3. Sculpted Overhanging Rock Buttresses & Dramatic Strata Crags
      4. 100% OPEN, UNOBSTRUCTED Walkable 4.76m x 4.75m Arched Cave Portal directly behind the Waterfall!
    """
    # --- A) Continuous Unified North-West Cliff Massif (X <= 13.8 so waterfall cave stays 100% wide open!) ---
    nw_poly = [
        (-16.5, 22.5), (-13.0, 17.8), (-6.2, 16.8), (0.8, 17.6),
        (7.5, 16.6), (13.2, 18.2), (13.8, 25.0), (15.8, 36.0),
        (12.5, 42.5), (-2.0, 43.0), (-15.0, 39.5), (-18.5, 30.5),
    ]
    def nw_height(x: float, y: float) -> float:
        base = 9.2 + 4.8 * _smoothstep(18.0, 34.0, y) + 1.2 * _smoothstep(-14.0, 10.0, x)
        return base + 0.60 * math.sin(x * 0.18 + y * 0.14)

    _build_unified_cliff_massif(
        "Cliffs_NorthWest_RockWall", "Cliffs_NorthWest_GrassTop",
        col, mats, nw_poly, nw_height,
        x_bounds=(-24.0, 21.0), y_bounds=(10.0, 48.0), res_x=64, res_y=50, seed=101, decimate_ratio=0.36,
    )

    # --- A2) Stepped Mid-Tier Scenic Ledge jutting organically out from front of North-West cliff! ---
    nw_ledge_poly = [
        (-12.5, 18.5), (-11.2, 14.2), (-4.5, 13.5), (3.5, 14.0), (8.2, 14.8), (8.8, 18.8), (-2.0, 19.8),
    ]
    _build_unified_cliff_massif(
        "Cliffs_NW_MidTier_Rock", "Cliffs_NW_MidTier_Grass",
        col, mats, nw_ledge_poly, lambda x, y: 4.8 + 0.8 * _smoothstep(-10.0, 6.0, x),
        x_bounds=(-17.0, 14.0), y_bounds=(10.0, 23.0), res_x=36, res_y=24, seed=155, decimate_ratio=0.38,
    )

    # --- B) Continuous Unified Upper-Right Ruins Cliff Massif (X >= 21.0 so waterfall cave stays 100% open!) ---
    ne_poly = [
        (21.2, 20.4), (22.8, 14.8), (26.8, 10.6), (33.5, 10.2),
        (39.8, 12.6), (45.5, 17.8), (47.5, 28.0), (42.0, 37.5),
        (29.0, 39.0), (23.4, 32.5), (21.6, 24.8),
    ]
    def ne_height(x: float, y: float) -> float:
        return 11.4 + 3.2 * _smoothstep(26.5, 37.0, y) - 0.25 * _smoothstep(13.5, 10.2, y) + 0.16 * math.sin(x * 0.25)

    _build_unified_cliff_massif(
        "Cliffs_EastRuins_RockWall", "Cliffs_EastRuins_GrassTop",
        col, mats, ne_poly, ne_height,
        x_bounds=(16.0, 54.0), y_bounds=(4.0, 44.0), res_x=58, res_y=52, seed=202, decimate_ratio=0.36,
    )

    # --- B2) Stepped Mid-Tier Scenic Ledge overlooking the East Cove & Waterfall! ---
    ne_ledge_poly = [
        (22.2, 14.8), (23.4, 9.8), (29.2, 7.6), (33.8, 8.8), (33.2, 13.8), (26.5, 15.2),
    ]
    _build_unified_cliff_massif(
        "Cliffs_East_MidTier_Rock", "Cliffs_East_MidTier_Grass",
        col, mats, ne_ledge_poly, lambda x, y: 5.2 + 0.5 * math.sin(x * 0.3),
        x_bounds=(19.0, 38.0), y_bounds=(4.0, 19.0), res_x=28, res_y=22, seed=255, decimate_ratio=0.38,
    )

    # --- C) Sculpted Jutting Angular Rock Buttresses & Dramatic Waterfall Framing Pillars ---
    bm_but = bmesh.new()
    buttress_specs = [
        # Left & right dramatic waterfall ravine pillars flanking the WIDE OPEN 4.8m cave arch!
        ((13.0, 17.6, 4.8), (4.6, 5.0, 10.2), (0, 0, 0.25), 311),
        ((22.0, 17.6, 4.8), (4.6, 5.0, 10.0), (0, 0, -0.22), 312),
        # Bold protruding chiseled rock crags along cliff bases & mid-walls for rich depth shadows!
        ((-9.2, 13.4, 2.2), (5.2, 4.2, 4.6), (0, 0, 0.18), 313),
        ((1.8, 13.5, 2.5), (5.8, 4.4, 5.2), (0, 0, -0.15), 314),
        ((9.6, 15.0, 3.4), (5.0, 4.4, 6.8), (0, 0, 0.30), 315),
        ((24.8, 10.6, 2.6), (5.2, 4.4, 5.4), (0, 0, -0.26), 316),
        ((31.0, 7.6, 2.2), (5.4, 4.2, 4.8), (0, 0, 0.20), 317),
        # Upper waterfall rock bridge tucked cleanly ABOVE cave arch (Z = 5.4 .. 11.1m) & BEHIND waterfall crest!
        ((17.5, 22.0, 8.3), (7.6, 4.6, 5.4), (0, 0, 0.0), 318),
    ]
    for pos, sz, rot, sd in buttress_specs:
        bm_b = p1_lib._sculpt_chiseled_rock_bmesh(
            size=sz, seed=sd, subdiv=5, decimate_ratio=0.34,
            voronoi_amp=0.26, plane_cuts=12, flatten_top=0.38, flatten_bottom=0.80, taper_top=0.78, mat_index=0,
        )
        _merge_bm(bm_but, bm_b, xf=Matrix.Translation(Vector(pos)) @ Euler(rot, "XYZ").to_matrix().to_4x4(), mat_index=0)

    # Upper waterfall ravine rock floor shelf under upper mountain stream
    bm_rav = bmesh.new()
    bm_add_beveled_box(bm_rav, (8.8, 24.0, 2.2), center=(20.6, 33.2, 11.05), rot_euler=(0.06, 0, -0.18), bevel=0.35, mat_index=0)
    _merge_bm(bm_but, bm_rav, mat_index=0)
    _finalize_p3_obj(bm_but, "Cliffs_Chiseled_Buttresses", col, [mats["Cliff_Stone"]], flat=True)

    # --- D) 100% OPEN, WALKABLE ARCHED CAVE PORTAL DIRECTLY BEHIND WATERFALL (4.76m W x 4.75m H!) ---
    bm_tunnel = bmesh.new()
    arch_w = 2.42   # 4.84m clear walkable width!
    arch_h = 4.75   # 4.75m clear walkable height!
    n_arch = 12
    n_depth = 6
    y_start = 18.8
    y_end = 28.5
    inner_rings, outer_rings = [], []
    for idp in range(n_depth):
        u = idp / (n_depth - 1)
        yy = y_start + u * (y_end - y_start)
        row_in, row_out = [], []
        for k in range(n_arch + 1):
            ang = (k / n_arch) * math.pi
            wob = 1.0 + 0.04 * math.sin(ang * 5.0 + idp * 1.4)
            ix = CAVE_PORTAL_CENTER.x + math.cos(ang) * arch_w * wob
            iz = 0.15 + math.sin(ang) * arch_h * wob
            ox = CAVE_PORTAL_CENTER.x + math.cos(ang) * (arch_w + 3.4)
            oz = 0.0 + math.sin(ang) * (arch_h + 5.2)
            row_in.append(bm_tunnel.verts.new((ix, yy, iz)))
            row_out.append(bm_tunnel.verts.new((ox, yy, min(10.5, oz))))
        inner_rings.append(row_in)
        outer_rings.append(row_out)

    for idp in range(n_depth - 1):
        for k in range(n_arch):
            bm_tunnel.faces.new((inner_rings[idp][k], inner_rings[idp + 1][k], inner_rings[idp + 1][k + 1], inner_rings[idp][k + 1])).material_index = 1
            bm_tunnel.faces.new((outer_rings[idp][k], outer_rings[idp][k + 1], outer_rings[idp + 1][k + 1], outer_rings[idp + 1][k])).material_index = 0
    for k in range(n_arch):
        bm_tunnel.faces.new((inner_rings[0][k], inner_rings[0][k + 1], outer_rings[0][k + 1], outer_rings[0][k])).material_index = 0
    c_back = bm_tunnel.verts.new((CAVE_PORTAL_CENTER.x, y_end, 2.2))
    for k in range(n_arch):
        bm_tunnel.faces.new((inner_rings[-1][k], inner_rings[-1][k + 1], c_back)).material_index = 1
    for idp in range(n_depth - 1):
        bm_tunnel.faces.new((inner_rings[idp][0], inner_rings[idp][-1], inner_rings[idp + 1][-1], inner_rings[idp + 1][0])).material_index = 1

    _finalize_p3_obj(bm_tunnel, "Waterfall_Cave_Portal_Carved", col, [mats["Cliff_Stone"], mats["Cliff_CaveDark"]], flat=True)


# =============================================================================
# 5. EMBEDDED HILLSIDE STONE STAIRCASE (ZERO FLOATING RAMP!)
# =============================================================================

def build_embedded_stone_staircase(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Build 19 chiseled beveled stone stair slabs deeply embedded into the sloped eastern grassy hillside!"""
    rng = random.Random(3388)
    bm = bmesh.new()

    ctrl = [
        Vector((37.6, -5.0, 2.05)),
        Vector((39.8, 0.8, 5.15)),
        Vector((38.6, 6.6, 8.35)),
        Vector((34.8, 11.6, 11.45)),
    ]

    def eval_curve(u: float) -> Vector:
        o = 1.0 - u
        return ctrl[0] * (o ** 3) + ctrl[1] * (3 * o * o * u) + ctrl[2] * (3 * o * u * u) + ctrl[3] * (u ** 3)

    n_steps = 19
    for i in range(n_steps):
        u = i / (n_steps - 1)
        p = eval_curve(u)
        p_next = eval_curve(min(1.0, u + 0.04))
        p_prev = eval_curve(max(0.0, u - 0.04))
        tang = p_next - p_prev
        yaw = math.atan2(tang.y, tang.x) - math.pi * 0.5
        # Anchor step cleanly to true hillside terrain elevation so every single step hugs the ground!
        tz, _, _, _, _ = terrain_eval(p.x, p.y)
        step_top_z = max(p.z, tz + 0.22)
        w = rng.uniform(3.3, 4.0)
        d = rng.uniform(1.18, 1.42)
        h = 1.85  # Deeply buried into the grassy earth underneath!
        bm_add_beveled_box(
            bm, (w, d, h),
            center=(p.x, p.y, step_top_z - h * 0.5),
            rot_euler=(0.0, 0.0, yaw + rng.uniform(-0.07, 0.07)),
            bevel=0.09, mat_index=0,
        )
        # Occasional chunky chiseled flanking curb stone embedded in hillside
        if i % 3 == 1:
            side_n = Vector((math.cos(yaw), math.sin(yaw), 0.0))
            for sgn in (-1.0, 1.0):
                bm_add_beveled_box(
                    bm, (0.82, 0.78, 1.15),
                    center=(p.x + side_n.x * sgn * (w * 0.54), p.y + side_n.y * sgn * (w * 0.54), step_top_z - 0.25),
                    rot_euler=(0.05 * sgn, 0.04, yaw + sgn * 0.28), bevel=0.10, mat_index=0,
                )

    return _finalize_p3_obj(bm, "Cliffs_Winding_Stone_Staircase", col, [mats["Stair_StoneStud"]], flat=True)


# =============================================================================
# 6. ASYMMETRICAL CHISELED ALPINE MOUNTAIN RANGE (ZERO IDENTICAL CONES!)
# =============================================================================

def build_asymmetrical_alpine_range(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """
    Build ONE sweeping, organic, ASYMMETRICAL stylized low-poly alpine mountain range wrapping naturally
    around the Upper-Right & North:
      - 1 Massive Hero Jagged Massif on the Upper-Right (peaking ~38m at (42, 46))
      - 2 Asymmetrical Flanking Ridges (Central-North hogback ~26m, Far-East dramatic crag spur ~25m)
      - Smaller jagged foothills (~14m-18m) blending organically down into the cliffs & NW hills
      - Carved deep alpine gorge channeling the upper waterfall stream
      - Sculpted via ridged multifractal noise + Decimate (Collapse) for bold angular rock faces
      - Asymmetrical ridge-hugging snow caps (#F5FAFF) with dramatic rocky outcrops poking right through!
    """
    bm_raw = bmesh.new()
    nx, ny = 88, 60
    x0, x1 = -44.0, 74.0
    y0, y1 = 10.0, 72.0

    # Curved geological mountain ridge spines: list of ([(x, y, peak_z, half_width), ...])
    ridges = [
        # 1. MASSIVE HERO UPPER-RIGHT ALPINE MASSIF (sweeping diagonal ridge!)
        [(26.0, 44.0, 23.0, 13.0), (36.0, 47.0, 34.5, 16.5), (45.0, 45.0, 39.0, 18.5), (56.0, 36.0, 28.5, 15.5), (64.0, 22.0, 17.0, 12.5)],
        # 2. DRAMATIC EAST SHOULDER SPUR behind the Ancient Ruins Plateau!
        [(44.0, 24.0, 18.5, 10.5), (52.0, 27.0, 26.5, 13.5), (58.0, 35.0, 29.0, 14.0)],
        # 3. MEDIUM NORTH-CENTRAL HOGBACK RIDGE (west of waterfall gorge!)
        [(-8.0, 46.0, 18.5, 12.0), (4.0, 50.0, 27.5, 15.5), (15.5, 48.0, 24.5, 13.0), (22.0, 55.0, 21.0, 12.5)],
        # 4. LOWER JAGGED NW FOOTHILLS tapering gently down toward the village forest!
        [(-34.0, 47.0, 11.5, 10.5), (-22.0, 49.0, 17.5, 12.5), (-11.0, 47.0, 19.0, 12.0)],
        # 5. MID-SLOPE ROCKY BUTTRESS RIBS jutting cleanly down into the upper cliffs
        [(33.0, 35.0, 21.0, 9.5), (41.0, 43.0, 32.0, 12.0)],
        [(9.0, 38.0, 19.5, 9.5), (4.0, 48.0, 26.0, 12.0)],
    ]

    def ridge_elevation(x: float, y: float) -> float:
        best_h = 0.0
        for r_pts in ridges:
            for i in range(len(r_pts) - 1):
                ax, ay, az, aw = r_pts[i]
                bx, by, bz, bw = r_pts[i + 1]
                d, t = _dist_seg2(Vector((x, y)), Vector((ax, ay)), Vector((bx, by)))
                h_seg = az * (1.0 - t) + bz * t
                w_seg = aw * (1.0 - t) + bw * t
                if d < w_seg * 1.45:
                    # Sharp concave alpine ridge profile (NOT round dome or symmetrical cone!)
                    u = max(0.0, 1.0 - d / (w_seg * 1.42))
                    contrib = h_seg * (u ** 1.32)
                    # Smooth-ish sharp crest union
                    best_h = max(best_h, contrib)
        return best_h

    grid = [[None] * (nx + 1) for _ in range(ny + 1)]
    for iy in range(ny + 1):
        y = y0 + (iy / ny) * (y1 - y0)
        for ix in range(nx + 1):
            x = x0 + (ix / nx) * (x1 - x0)
            base_h = ridge_elevation(x, y)
            if base_h < 0.8:
                continue

            # Carve the deep rocky alpine waterfall gorge where the upper stream flows down!
            ds_u, _ = _polyline_sdf(x, y, UPPER_STREAM_PTS)
            gorge_cut = 1.0 - _smoothstep(2.8, 9.2, ds_u)
            base_h = base_h * (1.0 - 0.65 * gorge_cut) + min(base_h, 11.8) * (0.65 * gorge_cut)

            # Sharp ridged multifractal Voronoi/Musgrave rock crags & diagonal geological striations!
            n1 = noise.noise(Vector((x * 0.055 + 2.1, y * 0.055 - 1.3, 0.6)))
            n2 = noise.noise(Vector((x * 0.13 - 4.2, y * 0.13 + 3.1, 1.4)))
            ridge_crag = (1.0 - abs(n1)) * 0.65 + (1.0 - abs(n2)) * 0.35
            z = base_h * (0.86 + 0.30 * ridge_crag) - 1.2
            # Subtle angular lateral shearing so faces feel chiseled by glaciers!
            ox = n2 * 1.65 * _smoothstep(4.0, 26.0, z)
            oy = n1 * 1.65 * _smoothstep(4.0, 26.0, z)
            grid[iy][ix] = bm_raw.verts.new((x + ox, y + oy, max(-1.5, z)))

    for iy in range(ny):
        for ix in range(nx):
            vs = (grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix])
            if all(v is not None for v in vs):
                bm_raw.faces.new(vs)

    # Decimate into dramatic, bold, chiseled low-poly alpine rock facets!
    bm_mtn = p1_lib._decimate_bmesh(bm_raw, ratio=0.22, mat_index=0)
    bm_mtn.normal_update()

    # Assign ASYMMETRICAL RIDGE-HUGGING SNOW CAPS (#F5FAFF) directly onto upper angular facets
    # while allowing steep vertical rock cliffs & asymmetric rocky outcrops to poke dramatically through!
    for f in bm_mtn.faces:
        c = f.calc_center_median()
        # Asymmetrical wind-drifted snowline: lower on upper-right hero massif, higher on NW foothills!
        wind_drift = (
            2.8 * math.sin(c.x * 0.09 + c.y * 0.07)
            + 3.2 * noise.noise(Vector((c.x * 0.06, c.y * 0.06, 2.1)))
        )
        snow_line = 20.5 - 3.2 * _smoothstep(18.0, 48.0, c.x) + wind_drift
        # Steep craggy rock outcrops (normal.z < 0.44) stay dramatic dark slate rock poking through the snow!
        outcrop = noise.noise(Vector((c.x * 0.14, c.y * 0.14, c.z * 0.12)))
        is_snow = (c.z > snow_line) and (f.normal.z > 0.36) and not (c.z < snow_line + 4.5 and outcrop > 0.32)
        f.material_index = 1 if is_snow else 0

    return _finalize_p3_obj(
        bm_mtn, "Mountains_Alpine_Range", col,
        mat_list=[mats["Mountain_Rock"], mats["Mountain_Snow"]],
        flat=True,
    )


# =============================================================================
# 7. MICRO-TERRAIN DETAILING: INSTANCE PHASE 1 BOULDERS ALONG SHORE & CLIFF SEAMS!
# =============================================================================

def scatter_phase1_boulders_and_seams(
    col_cliffs: bpy.types.Collection,
) -> list[tuple[Vector, float]]:
    """
    Reuse our approved Phase 1 `Nature_Boulder_River` & `Nature_Boulder_Mossy` meshes from `ASSET_LIBRARY_NATURE`
    (leaving originals in `Asset_Showcase` 100% untouched!) to detail shoreline coves, S-river banks, waterfall base,
    staircase flanks, and cliff-to-ground seams!
    Returns list of (pos, approx_rad) for wet shoreline boulders so crisp white foam wraps around them!
    """
    src_river = bpy.data.objects.get("Nature_Boulder_River")
    src_mossy = bpy.data.objects.get("Nature_Boulder_Mossy")
    if src_river is None or src_mossy is None:
        print("WARNING: Phase 1 boulder prototypes not found in ASSET_LIBRARY_NATURE!")
        return []

    rng = random.Random(3555)
    wet_rock_foam_list = []

    def place_boulder(proto: bpy.types.Object, x: float, y: float, z: float, scale: float, yaw: float, tilt: float = 0.0, tag: str = "B"):
        o = bpy.data.objects.new(f"Detail_{tag}_{len(col_cliffs.objects):03d}", proto.data)
        o.location = Vector((x, y, z))
        o.rotation_euler = Euler((rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), yaw), "XYZ")
        o.scale = Vector((scale * rng.uniform(0.88, 1.16), scale * rng.uniform(0.88, 1.16), scale * rng.uniform(0.82, 1.18)))
        col_cliffs.objects.link(o)
        return o

    # 1. Shoreline Boulders & Wet Cove Rocks (hugging lake edge & shallow water — wrapped in white foam!)
    shore_spots = [
        # (x, y, scale, use_mossy)
        (-19.8, 3.2, 0.85, False), (-22.6, -2.5, 0.72, True), (-18.5, -13.2, 0.92, False),
        (-11.2, -17.5, 0.68, False), (-3.5, -19.2, 0.82, True), (6.5, -18.0, 0.76, False),
        (14.8, -11.5, 0.88, True), (22.5, -4.5, 0.95, True), (23.2, 3.5, 1.05, True),
        (21.5, 10.5, 1.15, True), (13.0, 13.8, 1.10, True), (4.5, 14.5, 0.95, True),
        (-6.2, 14.6, 0.88, True), (-13.5, 11.2, 0.90, False),
        # Half-submerged shallow rocks inside the crystal turquoise lake edge!
        (-17.2, -7.8, 0.65, False), (8.2, -14.8, 0.70, False), (18.8, 4.2, 0.78, False),
        (-10.5, 11.8, 0.66, False), (14.2, 12.2, 0.74, False),
    ]
    for sx, sy, sc, mossy in shore_spots:
        tz, _, _, _, _ = terrain_eval(sx, sy)
        z_place = tz - 0.25 * sc
        place_boulder(src_mossy if mossy else src_river, sx, sy, z_place, sc, rng.uniform(0, 6.28), tilt=0.08, tag="ShoreRock")
        if tz < 0.32:
            wet_rock_foam_list.append((Vector((sx, sy, tz)), sc * 1.45))

    # 2. Waterfall Base & Cave Approach Framing Mossy Boulders
    wf_rocks = [
        (13.2, 14.8, 1.35, True), (14.4, 15.8, 1.05, False),
        (21.6, 14.6, 1.30, True), (22.4, 12.2, 1.15, True),
    ]
    for sx, sy, sc, mossy in wf_rocks:
        tz, _, _, _, _ = terrain_eval(sx, sy)
        place_boulder(src_mossy if mossy else src_river, sx, sy, max(-0.25, tz - 0.30), sc, rng.uniform(0, 6.28), tilt=0.10, tag="WaterfallRock")
        wet_rock_foam_list.append((Vector((sx, sy, 0.0)), sc * 1.35))

    # 3. S-Curving Outlet River & NW Inlet Stream Bank Boulders
    for i in range(6, len(OUTLET_PTS) - 4, 4):
        p = Vector(OUTLET_PTS[i])
        t_dir = (Vector(OUTLET_PTS[min(len(OUTLET_PTS) - 1, i + 1)]) - Vector(OUTLET_PTS[max(0, i - 1)])).normalized()
        side = Vector((-t_dir.y, t_dir.x))
        sgn = 1.0 if (i % 8 == 2) else -1.0
        # Keep bridge landing clear around (21.8, -21.2)
        if (p - Vector((21.8, -21.2))).length < 5.5:
            continue
        q = p + side * sgn * rng.uniform(2.8, 4.2)
        tz, _, _, _, _ = terrain_eval(q.x, q.y)
        sc = rng.uniform(0.65, 1.05)
        place_boulder(src_mossy if (i % 3 == 0) else src_river, q.x, q.y, tz - 0.25, sc, rng.uniform(0, 6.28), tilt=0.08, tag="RiverRock")
        if tz < 0.25:
            wet_rock_foam_list.append((Vector((q.x, q.y, tz)), sc * 1.3))

    for i in range(4, len(INLET_PTS) - 3, 5):
        p = Vector(INLET_PTS[i])
        t_dir = (Vector(INLET_PTS[min(len(INLET_PTS) - 1, i + 1)]) - Vector(INLET_PTS[max(0, i - 1)])).normalized()
        side = Vector((-t_dir.y, t_dir.x))
        sgn = -1.0 if (i % 10 < 5) else 1.0
        q = p + side * sgn * rng.uniform(2.5, 3.8)
        tz, _, _, _, _ = terrain_eval(q.x, q.y)
        place_boulder(src_mossy, q.x, q.y, tz - 0.25, rng.uniform(0.65, 0.98), rng.uniform(0, 6.28), tilt=0.08, tag="InletRock")

    # 4. Cliff-to-Ground Seam & Staircase Flank Mossy Boulders (seamless AAA grounding!)
    seam_spots = [
        (-15.5, 19.5, 1.45), (-11.2, 16.5, 1.25), (-4.0, 15.8, 1.30), (4.5, 15.6, 1.20),
        (25.2, 9.2, 1.35), (30.5, 7.6, 1.25), (34.8, 6.5, 1.15),
        # Flanking the winding stone staircase embedded into the right hillside!
        (35.2, -3.5, 0.92), (41.2, -1.5, 1.05), (36.4, 3.2, 0.95), (42.0, 4.8, 1.10),
        (35.8, 8.8, 0.88), (40.6, 9.6, 1.02),
    ]
    for sx, sy, sc in seam_spots:
        tz, _, _, _, _ = terrain_eval(sx, sy)
        place_boulder(src_mossy, sx, sy, tz - 0.35, sc, rng.uniform(0, 6.28), tilt=0.10, tag="CliffSeamRock")

    return wet_rock_foam_list


# =============================================================================
# 8. MAIN SCENE RESET, BRIGHT GOLDEN DAYLIGHT & VERIFICATION RENDERS
# =============================================================================

def _reset_main_scene_for_phase3():
    sc = bpy.data.scenes.get(MAIN_SCENE_NAME)
    if sc is None:
        sc = bpy.data.scenes.new(MAIN_SCENE_NAME)
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    bpy.context.window.scene = sc

    # Protect 100% of Asset_Showcase objects & mesh data!
    protected_objs = set()
    protected_cols = set()
    sh_sc = bpy.data.scenes.get("Asset_Showcase")
    if sh_sc is not None:
        def _mark(c):
            protected_cols.add(c)
            for o in c.objects:
                protected_objs.add(o)
            for ch in c.children:
                _mark(ch)
        _mark(sh_sc.collection)

    for o in list(sc.collection.objects):
        if o not in protected_objs:
            bpy.data.objects.remove(o, do_unlink=True)
    for col in list(sc.collection.children):
        if col in protected_cols:
            sc.collection.children.unlink(col)
            continue
        def _purge(c):
            for ch in list(c.children):
                _purge(ch)
            for o in list(c.objects):
                if o not in protected_objs:
                    bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(c)
        _purge(col)

    c_tw = bpy.data.collections.new(COL_TERRAIN_WATER)
    c_cm = bpy.data.collections.new(COL_CLIFFS_MTNS)
    c_cl = bpy.data.collections.new(COL_CAM_LIGHT)
    sc.collection.children.link(c_tw)
    sc.collection.children.link(c_cm)
    sc.collection.children.link(c_cl)
    return sc, c_tw, c_cm, c_cl


def _setup_daylight_and_cameras(sc: bpy.types.Scene, col_cl: bpy.types.Collection):
    # Warm Golden Daylight Sun (Energy = 5.5, #FFF5E0)
    sun_d = bpy.data.lights.new("P3_Sun_GoldenDaylight", type="SUN")
    sun_d.color = hex_to_linear("#FFF5E0")[:3]
    sun_d.energy = 5.5
    sun_d.angle = math.radians(1.6)
    sun_o = bpy.data.objects.new("P3_Sun_GoldenDaylight", sun_d)
    sun_o.location = Vector((-45.0, -40.0, 58.0))
    sun_o.rotation_euler = Vector((0.54, 0.42, -0.73)).normalized().to_track_quat("-Z", "Y").to_euler()
    col_cl.objects.link(sun_o)

    # Soft cool sky fill so cliff crevices stay clean, saturated & crisp
    fill_d = bpy.data.lights.new("P3_Sky_SoftFill", type="SUN")
    fill_d.color = hex_to_linear("#BBE5FF")[:3]
    fill_d.energy = 0.65
    fill_d.angle = math.radians(24.0)
    if hasattr(fill_d, "use_shadow"):
        fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("P3_Sky_SoftFill", fill_d)
    fill_o.location = Vector((40.0, -35.0, 42.0))
    fill_o.rotation_euler = Vector((-0.55, 0.42, -0.72)).normalized().to_track_quat("-Z", "Y").to_euler()
    fill_o.visible_shadow = False
    col_cl.objects.link(fill_o)

    # Subtle turquoise glow hint inside the carved Waterfall Cave mouth (clear luminous preview for Phase 4!)
    cave_l = bpy.data.lights.new("P3_CavePortal_HintLight", type="POINT")
    cave_l.color = hex_to_linear("#3CF2FF")[:3]
    cave_l.energy = 1400.0
    cave_l.shadow_soft_size = 1.6
    cave_lo = bpy.data.objects.new("P3_CavePortal_HintLight", cave_l)
    cave_lo.location = Vector((CAVE_PORTAL_CENTER.x, CAVE_PORTAL_CENTER.y + 3.8, 2.8))
    col_cl.objects.link(cave_lo)

    # Cheerful Bright Blue Sky World (#47B5FF zenith -> #A6E0FF horizon, Strength = 1.2)
    w = bpy.data.worlds.get("P3_World_CheerfulSky")
    if w is None:
        w = bpy.data.worlds.new("P3_World_CheerfulSky")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.2
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[0].color = hex_to_linear("#A6E2FF")
    ramp.color_ramp.elements[1].position = 0.58
    ramp.color_ramp.elements[1].color = hex_to_linear("#47B5FF")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sc.world = w

    def _make_cam(name: str, eye: Vector, target: Vector, lens: float = 30.0):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_end = 500.0
        co = bpy.data.objects.new(name, cd)
        co.location = eye
        co.rotation_euler = (target - eye).normalized().to_track_quat("-Z", "Y").to_euler()
        col_cl.objects.link(co)
        return co

    # 1. Main 3/4 Overview showing the enclosed valley, S-curving river, crystal lake, multi-tiered cliffs & full alpine skyline!
    cam_over = _make_cam("Cam_P3_Overview", Vector((-5.5, -80.0, 44.5)), Vector((5.8, 12.8, 10.6)), lens=28.0)
    # 2. Close-up on Waterfall, Multi-Tiered Chiseled Cliffs, Snow-Capped Alpine Range, Embedded Staircase & Shoreline Rocks!
    cam_wf = _make_cam("Cam_P3_Waterfall_Cliffs", Vector((-5.5, -20.5, 16.5)), Vector((22.0, 20.0, 8.8)), lens=30.0)
    # 3. Walk-behind check standing right behind the waterfall curtain looking directly into the wide open 4.84m x 4.75m cave arch!
    cam_cave = _make_cam("Cam_P3_CaveOpening_Check", Vector((18.2, 16.2, 2.3)), Vector((17.4, 24.0, 2.5)), lens=24.0)
    sc.camera = cam_over

    # Cycles GPU CUDA + AgX Punchy + gentle vibrancy & Fog Glow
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
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_compositing = True
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.10

    cng = bpy.data.node_groups.get("P3_Map_Compositor")
    if cng is not None:
        bpy.data.node_groups.remove(cng)
    cng = bpy.data.node_groups.new("P3_Map_Compositor", "CompositorNodeTree")
    cng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = cng.nodes.new("CompositorNodeRLayers")
    glare = cng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 2.0
    glare.inputs["Size"].default_value = 6
    glare.inputs["Strength"].default_value = 0.20
    hsv = cng.nodes.new("CompositorNodeHueSat")
    hsv.inputs["Hue"].default_value = 0.5
    hsv.inputs["Saturation"].default_value = 1.14
    hsv.inputs["Value"].default_value = 1.02
    gout = cng.nodes.new("NodeGroupOutput")
    cng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    cng.links.new(glare.outputs["Image"], hsv.inputs["Image"])
    cng.links.new(hsv.outputs["Image"], gout.inputs["Image"])
    sc.compositing_node_group = cng

    return cam_over, cam_wf, cam_cave


def build_and_render_phase3_v2(
    overview_path: str = r"d:\moje pliki\Desktop\roblox studio project\renders\phase3_terrain_water_v2.png",
    closeup_path: str = r"d:\moje pliki\Desktop\roblox studio project\renders\phase3_waterfall_cliffs_v2.png",
    cave_check_path: str = r"d:\moje pliki\Desktop\roblox studio project\renders\phase3_cave_opening_v2.png",
    save_blend: bool = True,
):
    """Build AAA Phase 3 V2 Valley Terrain, Unified Cliffs, Asymmetrical Alpine Range, Crystal Water & Rocks!"""
    t0 = time.time()
    sc, col_tw, col_cm, col_cl = _reset_main_scene_for_phase3()
    mats = create_phase3_materials()

    # 1. Terrain & Underwater Pebbles (`00_TERRAIN_AND_WATER`)
    build_terrain_ground(col_tw, mats)
    build_underwater_and_edge_pebbles(col_tw, mats)

    # 2. Unified Chiseled Cliffs, Embedded Staircase, Alpine Range & Phase 1 Boulders (`01_CLIFFS_AND_MOUNTAINS`)
    build_unified_cliffs_and_cave_portal(col_cm, mats)
    build_embedded_stone_staircase(col_cm, mats)
    build_asymmetrical_alpine_range(col_cm, mats)
    wet_rocks = scatter_phase1_boulders_and_seams(col_cm)

    # 3. Crystal Water System (wrapping foam around wet shoreline boulders!) & Hero Waterfall
    build_crystal_water_system(col_tw, mats, shoreline_rock_coords=wet_rocks)
    build_hero_waterfall(col_tw, mats)

    # 4. Golden Daylight & Verification Cameras (`08_CAMERAS_AND_LIGHTING`)
    cam_over, cam_wf, cam_cave = _setup_daylight_and_cameras(sc, col_cl)

    # Audit
    print("=== PHASE 3 V2 AAA TERRAIN, CLIFFS & WATER AUDIT ===")
    total_v, total_p, ngons = 0, 0, 0
    seen_meshes = set()
    for c in (col_tw, col_cm):
        for o in c.objects:
            if o.type == "MESH":
                nv, np_ = len(o.data.vertices), len(o.data.polygons)
                ng = sum(1 for p in o.data.polygons if len(p.vertices) > 4)
                ngons += ng
                if o.data not in seen_meshes:
                    seen_meshes.add(o.data)
                    total_v += nv
                    total_p += np_
                if not o.name.startswith("Detail_"):
                    d = o.dimensions
                    print(f"  [{c.name}] {o.name:32s} | verts={nv:6d} polys={np_:6d} ngons={ng} | dim=({d.x:.1f}x{d.y:.1f}x{d.z:.1f}m)")
    detail_cnt = sum(1 for o in col_cm.objects if o.name.startswith("Detail_"))
    print(f"  Instanced Phase 1 Boulders & Cliff Seam Rocks: {detail_cnt} objs (wet foam collars: {len(wet_rocks)})")
    print(f"  UNIQUE PHASE 3 V2 GEOMETRY: verts={total_v:,} | polys={total_p:,} | N-gons={ngons}")
    nat_cnt = len(bpy.data.collections["ASSET_LIBRARY_NATURE"].objects) if "ASSET_LIBRARY_NATURE" in bpy.data.collections else 0
    arch_cnt = len(bpy.data.collections["ASSET_LIBRARY_ARCHITECTURE"].objects) if "ASSET_LIBRARY_ARCHITECTURE" in bpy.data.collections else 0
    print(f"  Preserved Phase 1 Nature Library: {nat_cnt} objs | Phase 2 Arch Library: {arch_cnt} objs")
    print(f"Built Phase 3 V2 world in {time.time() - t0:.2f}s")

    os.makedirs(os.path.dirname(overview_path), exist_ok=True)
    for cam_obj, out_p, spp, res_y in (
        (cam_over, overview_path, 64, 1080),
        (cam_wf, closeup_path, 64, 1080),
        (cam_cave, cave_check_path, 36, 720),
    ):
        if not out_p:
            continue
        sc.camera = cam_obj
        sc.render.resolution_x = 1920
        sc.render.resolution_y = res_y
        sc.cycles.samples = spp
        sc.render.filepath = out_p
        tr = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {out_p} in {time.time() - tr:.2f}s")

    sc.camera = cam_over
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.cycles.samples = 64

    if save_blend:
        blend_path = r"d:\moje pliki\Desktop\roblox studio project\assets\models\FishingMap_NextGen_AAA.blend"
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"Saved updated blend file -> {blend_path}")

    return {
        "overview_path": overview_path,
        "closeup_path": closeup_path,
        "cave_check_path": cave_check_path,
        "verts": total_v,
        "polys": total_p,
        "ngons": ngons,
        "detail_boulders": detail_cnt,
        "nature_preserved": nat_cnt,
        "arch_preserved": arch_cnt,
    }


if __name__ == "__main__":
    build_and_render_phase3_v2()
