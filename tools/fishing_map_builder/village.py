"""Fishing Village ("FISH SHOP" hero building + 2 cozy stylized cottages + festival lights)."""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

from core import (
    finalize_bmesh,
    bm_add_beveled_box,
    bm_add_tapered_cyl,
    bm_add_tube_path,
    bm_add_catenary_rope,
    get_col,
    hex_to_linear,
)
import terrain_math as tm


def _add_shingle_slope(
    bm: bmesh.types.BMesh,
    width_x: float,
    slope_len: float,
    z_eave: float,
    y_eave: float,
    pitch_rad: float,
    rows: int = 8,
    cols: int = 13,
    seed: int = 1,
    mat_index: int = 0,
    x_offset: float = 0.0,
    flip_y: bool = False,
):
    """Populate a roof slope with overlapping 3D beveled shingles."""
    rng = random.Random(seed)
    sign_y = -1.0 if flip_y else 1.0
    for r in range(rows):
        u = (r + 0.45) / rows
        dist_along = u * slope_len
        ly = y_eave + sign_y * dist_along * math.cos(pitch_rad)
        lz = z_eave + dist_along * math.sin(pitch_rad) + 0.06
        shingle_w = width_x / cols
        shingle_d = (slope_len / rows) * 1.24
        stagger = (0.5 * shingle_w) if (r % 2 == 1) else 0.0
        n_cols = cols - (1 if r % 2 == 1 else 0)
        for c in range(n_cols):
            lx = x_offset - width_x * 0.5 + shingle_w * 0.5 + stagger + c * shingle_w
            bm_add_beveled_box(
                bm,
                (shingle_w * 0.985, shingle_d, 0.065),
                center=(lx, ly, lz + rng.uniform(-0.008, 0.01)),
                rot_euler=(sign_y * (pitch_rad + 0.05), 0.0, rng.uniform(-0.015, 0.015)),
                bevel=0.010,
                mat_index=mat_index,
            )


def _add_barrel(bm_wood: bmesh.types.BMesh, bm_iron: bmesh.types.BMesh, pos: Vector, scale: float = 1.0, yaw: float = 0.0):
    """Build a bulged wooden barrel with 2 iron hoops."""
    h = 0.88 * scale
    r_end = 0.28 * scale
    r_mid = 0.35 * scale
    bm_add_tapered_cyl(bm_wood, r_end, r_mid, h * 0.5, segments=12, center=pos + Vector((0, 0, h * 0.25)), rot_euler=(0, 0, yaw), bevel_caps=0.02)
    bm_add_tapered_cyl(bm_wood, r_mid, r_end, h * 0.5, segments=12, center=pos + Vector((0, 0, h * 0.75)), rot_euler=(0, 0, yaw), bevel_caps=0.02)
    for hz, hr in ((0.22 * h, r_end * 1.11), (0.78 * h, r_end * 1.11)):
        bm_add_tapered_cyl(bm_iron, hr, hr, 0.055 * scale, segments=12, center=pos + Vector((0, 0, hz)), rot_euler=(0, 0, yaw))


def _add_crate(bm_wood: bmesh.types.BMesh, pos: Vector, size: float = 0.65, yaw: float = 0.0):
    """Build a framed stylized wooden crate with recessed panels and cross-brace."""
    s = size
    # Outer frame core
    bm_add_beveled_box(bm_wood, (s * 0.88, s * 0.88, s * 0.88), center=pos + Vector((0, 0, s * 0.5)), rot_euler=(0, 0, yaw), bevel=0.015)
    # 12 edge frame battens
    t = s * 0.10
    m = Matrix.Translation(pos + Vector((0, 0, s * 0.5))) @ Euler((0, 0, yaw), "XYZ").to_matrix().to_4x4()
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = m @ Vector((sx * s * 0.44, sy * s * 0.44, 0.0))
            bm_add_beveled_box(bm_wood, (t, t, s), center=p, rot_euler=(0, 0, yaw), bevel=0.012)
    for sz in (-1, 1):
        for sy in (-1, 1):
            p = m @ Vector((0.0, sy * s * 0.44, sz * s * 0.44))
            bm_add_beveled_box(bm_wood, (s, t, t), center=p, rot_euler=(0, 0, yaw), bevel=0.012)
        for sx in (-1, 1):
            p = m @ Vector((sx * s * 0.44, 0.0, sz * s * 0.44))
            bm_add_beveled_box(bm_wood, (t, s, t), center=p, rot_euler=(0, 0, yaw), bevel=0.012)


def _add_string_lights(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    p0: Vector,
    p1: Vector,
    sag: float,
    n_bulbs: int,
    palette: list[str],
    name: str,
    add_point_light: bool = True,
    light_energy: float = 160.0,
):
    """Create catenary wire + glowing colored bulbs + optional warm fill point light."""
    bm_wire = bmesh.new()
    pts = bm_add_catenary_rope(bm_wire, p0, p1, sag=sag, radius=0.018, steps=max(12, n_bulbs * 2), segments=5)
    finalize_bmesh(bm_wire, name + "_Cable", col, mat=mats["Iron_Dark"], smooth_angle_deg=45.0)

    # Bulbs grouped by material
    bm_bulbs_by_mat: dict[str, bmesh.types.BMesh] = {m: bmesh.new() for m in set(palette)}
    for k in range(n_bulbs):
        u = (k + 0.5) / n_bulbs
        idx = min(len(pts) - 1, int(u * (len(pts) - 1)))
        pos = pts[idx] + Vector((0, 0, -0.09))
        m_key = palette[k % len(palette)]
        bm_b = bm_bulbs_by_mat[m_key]
        ret = bmesh.ops.create_icosphere(bm_b, subdivisions=1, radius=0.085)
        for v in ret["verts"]:
            v.co += pos

    for m_key, bm_b in bm_bulbs_by_mat.items():
        if len(bm_b.verts) > 0:
            finalize_bmesh(bm_b, f"{name}_Bulbs_{m_key}", col, mat=mats[m_key], smooth_angle_deg=60.0)
        else:
            bm_b.free()

    if add_point_light:
        mid = pts[len(pts) // 2] + Vector((0, 0, -0.35))
        ld = bpy.data.lights.new(name=name + "_Light", type="POINT")
        ld.color = hex_to_linear("#FFCF78")[:3]
        ld.energy = light_energy
        ld.shadow_soft_size = 0.65
        lo = bpy.data.objects.new(name + "_Light", ld)
        lo.location = mid
        col.objects.link(lo)


def build_village_fishshop(mats: dict[str, bpy.types.Material]):
    """Build the main FISH SHOP, Cottage 1, Cottage 2, festival lights, and village props."""
    col = get_col("04_Village_FishShop")

    _build_fish_shop(col, mats)
    _build_cottage_1(col, mats)
    _build_cottage_2(col, mats)


def _build_fish_shop(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build the hero FISH SHOP building facing SE (+30 deg) toward the central lake."""
    base_pos = Vector((-20.5, 19.5, tm.get_terrain_z(-20.5, 19.5)))
    yaw = math.radians(30.0)  # Local -Y faces SE (+0.5, -0.866)
    xf = Matrix.Translation(base_pos) @ Euler((0, 0, yaw), "XYZ").to_matrix().to_4x4()

    def build_obj_from_bm(bm, name, mat, smooth=35.0):
        bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
        return finalize_bmesh(bm, name, col, mat=mat, smooth_angle_deg=smooth)

    # 1. Raised Timber Deck (9.2m x 7.0m, deck top at local Z = +0.52m) + Steps + Pilings
    bm_deck = bmesh.new()
    bm_trim = bmesh.new()
    deck_z = 0.50

    # Pilings & frame beams
    for sx in (-4.2, -1.4, 1.4, 4.2):
        for sy in (-3.2, 0.0, 2.8):
            bm_add_beveled_box(bm_trim, (0.28, 0.28, 1.6), center=(sx, sy, deck_z - 0.8), bevel=0.025)
    bm_add_beveled_box(bm_trim, (9.1, 6.8, 0.18), center=(0, -0.2, deck_z - 0.14), bevel=0.02)

    # Individual beveled cedar deck planks along X (with slight variation)
    rng = random.Random(101)
    n_planks = 18
    for i in range(n_planks):
        py = -3.45 + (i + 0.5) * (6.7 / n_planks)
        # Split planks at middle joint
        for seg, cx, w in ((0, -2.28, 4.46), (1, 2.28, 4.46)):
            bm_add_beveled_box(
                bm_deck,
                (w, 0.34, 0.09),
                center=(cx, py, deck_z + rng.uniform(-0.008, 0.008)),
                bevel=0.015,
            )

    # 3 wide front wooden steps down from deck (y = -3.65 to -4.75)
    for st in range(3):
        sy = -3.72 - st * 0.38
        sz = deck_z - 0.16 - st * 0.17
        bm_add_beveled_box(bm_deck, (3.8, 0.42, 0.14), center=(0.0, sy, sz), bevel=0.015)

    # 2. Cabin Walls, Timber Framing, Open Shop Counter & Interior Shelves
    bm_wall = bmesh.new()
    # Cabin sits from x = -3.8..+3.8 (7.6m wide), y = -1.6..+2.8 (4.4m deep)
    # Back wall, left wall, right wall (with horizontal clapboard trim)
    bm_add_beveled_box(bm_wall, (7.4, 0.28, 3.2), center=(0.0, 2.65, deck_z + 1.6), bevel=0.02)
    bm_add_beveled_box(bm_wall, (0.28, 4.3, 3.2), center=(-3.65, 0.55, deck_z + 1.6), bevel=0.02)
    bm_add_beveled_box(bm_wall, (0.28, 4.3, 3.2), center=(3.65, 0.55, deck_z + 1.6), bevel=0.02)
    # Front wall flanks & lower counter apron (leaving wide open shop counter x in [-1.8, +2.6], z in [1.45, 2.95])
    bm_add_beveled_box(bm_wall, (1.8, 0.26, 3.2), center=(-2.8, -1.5, deck_z + 1.6), bevel=0.02)
    bm_add_beveled_box(bm_wall, (1.1, 0.26, 3.2), center=(3.2, -1.5, deck_z + 1.6), bevel=0.02)
    bm_add_beveled_box(bm_wall, (4.4, 0.26, 0.96), center=(0.4, -1.5, deck_z + 0.48), bevel=0.02)
    bm_add_beveled_box(bm_wall, (4.4, 0.26, 0.72), center=(0.4, -1.5, deck_z + 2.86), bevel=0.02)

    # Heavy Dark Timber Posts, Porch Columns & Cross-Beams
    for px in (-3.75, -1.85, 2.65, 3.75):
        bm_add_beveled_box(bm_trim, (0.24, 0.24, 3.4), center=(px, -1.55, deck_z + 1.7), bevel=0.02)
    for px in (-3.75, 3.75):
        bm_add_beveled_box(bm_trim, (0.24, 0.24, 3.4), center=(px, 2.7, deck_z + 1.7), bevel=0.02)
    # Front porch deck posts holding overhanging roof eave at y = -3.25
    for px in (-4.1, -2.0, 2.0, 4.1):
        bm_add_beveled_box(bm_trim, (0.22, 0.22, 3.15), center=(px, -3.22, deck_z + 1.56), bevel=0.02)
    bm_add_beveled_box(bm_trim, (8.6, 0.24, 0.24), center=(0.0, -3.22, deck_z + 3.05), bevel=0.02)

    # Rustic Shop Countertop + Interior Stocked Shelves
    bm_add_beveled_box(bm_deck, (4.65, 0.72, 0.12), center=(0.4, -1.55, deck_z + 1.02), bevel=0.02)
    for sh_z in (deck_z + 1.0, deck_z + 1.75, deck_z + 2.45):
        bm_add_beveled_box(bm_deck, (6.2, 0.55, 0.08), center=(0.0, 2.25, sh_z), bevel=0.015)

    # Glowing interior shelf jars & side glowing window
    bm_jars = bmesh.new()
    for jx in (-2.4, -1.6, -0.9, 0.2, 1.1, 2.1):
        bm_add_tapered_cyl(bm_jars, 0.11, 0.09, 0.28, segments=8, center=(jx, 2.25, deck_z + 1.94))
        bm_add_tapered_cyl(bm_jars, 0.10, 0.10, 0.24, segments=8, center=(jx + 0.26, 2.25, deck_z + 2.62))
    build_obj_from_bm(bm_jars, "FishShop_Interior_Jars", mats["Jar_Glass"], smooth=45.0)

    # Glowing interior lantern & left side window
    bm_win = bmesh.new()
    bm_add_beveled_box(bm_win, (0.12, 1.0, 0.9), center=(-3.72, 0.6, deck_z + 1.75), bevel=0.01)
    bm_add_beveled_box(bm_win, (0.45, 0.45, 0.35), center=(0.2, 0.5, deck_z + 2.6), bevel=0.02)
    build_obj_from_bm(bm_win, "FishShop_Glow_Windows", mats["Window_Glow"], smooth=35.0)

    # Window frame mullions on left side wall + horizontal exterior clapboard trim slats
    bm_add_beveled_box(bm_trim, (0.20, 1.18, 0.10), center=(-3.75, 0.6, deck_z + 1.26), bevel=0.015)
    bm_add_beveled_box(bm_trim, (0.20, 1.18, 0.10), center=(-3.75, 0.6, deck_z + 2.24), bevel=0.015)
    bm_add_beveled_box(bm_trim, (0.18, 0.08, 0.96), center=(-3.75, 0.6, deck_z + 1.75), bevel=0.01)
    for cl_z in (0.45, 0.95, 1.45, 2.35, 2.85):
        bm_add_beveled_box(bm_deck, (0.08, 4.15, 0.10), center=(-3.78, 0.55, deck_z + cl_z), bevel=0.01)
        bm_add_beveled_box(bm_deck, (0.08, 4.15, 0.10), center=(3.78, 0.55, deck_z + cl_z), bevel=0.01)

    # 3. Striped Awning over shop counter (blue & cream alternating panels)
    bm_awn_b = bmesh.new()
    bm_awn_c = bmesh.new()
    n_stripes = 10
    awn_w = 5.0 / n_stripes
    for i in range(n_stripes):
        lx = -2.1 + (i + 0.5) * awn_w
        target = bm_awn_b if (i % 2 == 0) else bm_awn_c
        bm_add_beveled_box(
            target,
            (awn_w * 0.98, 1.45, 0.08),
            center=(lx, -2.15, deck_z + 2.52),
            rot_euler=(math.radians(24.0), 0, 0),
            bevel=0.012,
        )
        # Scalloped front valence flap
        bm_add_beveled_box(
            target,
            (awn_w * 0.96, 0.07, 0.24),
            center=(lx, -2.82, deck_z + 2.12),
            bevel=0.012,
        )
    build_obj_from_bm(bm_awn_b, "FishShop_Awning_Blue", mats["Awning_Blue"])
    build_obj_from_bm(bm_awn_c, "FishShop_Awning_Cream", mats["Awning_Cream"])

    # 4. Slanted Shingled Roof + Rafters + Signboard Backdrop
    bm_roof = bmesh.new()
    pitch = math.radians(24.0)
    # Main roof deck slab & 3D shingled slope rising from front eave (y=-3.55, z=deck_z+3.1) up toward back (y=3.1)
    bm_add_beveled_box(
        bm_roof,
        (8.9, 6.9, 0.18),
        center=(0.0, -0.25, deck_z + 4.35),
        rot_euler=(pitch, 0, 0),
        bevel=0.02,
    )
    _add_shingle_slope(bm_roof, 8.8, 6.8, deck_z + 3.02, -3.45, pitch, rows=9, cols=14, seed=210, flip_y=False)
    build_obj_from_bm(bm_roof, "FishShop_Shingled_Roof", mats["Roof_Slate"], smooth=34.0)

    # Exposed timber fascia & rafters
    bm_add_beveled_box(bm_trim, (9.05, 0.16, 0.24), center=(0.0, -3.45, deck_z + 3.05), bevel=0.02)

    # Prominent Dark-Wood Signboard mounted cleanly on front roof edge
    sign_z = deck_z + 3.72
    sign_y = -3.38
    bm_add_beveled_box(bm_trim, (4.85, 0.18, 1.06), center=(0.0, sign_y, sign_z), bevel=0.03)
    bm_add_beveled_box(bm_deck, (4.55, 0.14, 0.84), center=(0.0, sign_y - 0.04, sign_z), bevel=0.02)
    # Support brackets behind signboard
    for sx in (-1.75, 1.75):
        bm_add_beveled_box(bm_trim, (0.16, 0.55, 0.65), center=(sx, sign_y + 0.26, sign_z - 0.1), bevel=0.015)

    # Crates, barrels, rustic table & stools on deck & plaza
    bm_iron = bmesh.new()
    _add_crate(bm_deck, Vector((-3.1, -2.55, deck_z + 0.04)), size=0.66, yaw=0.18)
    _add_crate(bm_deck, Vector((-3.15, -2.58, deck_z + 0.70)), size=0.48, yaw=-0.25)
    _add_crate(bm_deck, Vector((3.25, -2.45, deck_z + 0.04)), size=0.62, yaw=-0.12)
    _add_barrel(bm_deck, bm_iron, Vector((3.35, -3.1, deck_z + 0.04)), scale=0.95)
    _add_barrel(bm_deck, bm_iron, Vector((-4.55, -2.1, -0.02)), scale=1.0)
    _add_crate(bm_deck, Vector((-4.65, -3.0, -0.02)), size=0.68, yaw=0.32)
    # Rustic outdoor table & 3 stools to the right of Fish Shop steps
    tbl_c = Vector((3.6, -4.65, -0.02))
    bm_add_tapered_cyl(bm_deck, 0.68, 0.68, 0.09, segments=12, center=tbl_c + Vector((0, 0, 0.72)), bevel_caps=0.015)
    bm_add_tapered_cyl(bm_trim, 0.14, 0.18, 0.70, segments=8, center=tbl_c + Vector((0, 0, 0.35)))
    for sa in (0.4, 2.5, 4.6):
        sp = tbl_c + Vector((math.cos(sa) * 0.92, math.sin(sa) * 0.92, 0.0))
        bm_add_tapered_cyl(bm_deck, 0.22, 0.22, 0.07, segments=10, center=sp + Vector((0, 0, 0.44)), bevel_caps=0.01)
        bm_add_tapered_cyl(bm_trim, 0.07, 0.09, 0.42, segments=6, center=sp + Vector((0, 0, 0.21)))

    build_obj_from_bm(bm_deck, "FishShop_Deck_Counter_Props", mats["Wood_Cedar"])
    build_obj_from_bm(bm_trim, "FishShop_Timber_Frame_Signboard", mats["Wood_DarkTrim"])
    build_obj_from_bm(bm_wall, "FishShop_Walls", mats["Wall_Cream"])
    build_obj_from_bm(bm_iron, "FishShop_Barrel_Bands", mats["Iron_Dark"])

    # 5. Extruded 3D "FISH SHOP" Signboard Lettering
    txt_data = bpy.data.curves.new(name="FishShop_SignText_Curve", type="FONT")
    txt_data.body = "FISH SHOP"
    txt_data.align_x = "CENTER"
    txt_data.align_y = "CENTER"
    txt_data.size = 0.72
    txt_data.extrude = 0.065
    txt_data.bevel_depth = 0.016
    txt_data.bevel_resolution = 1
    txt_data.materials.append(mats["Sign_Letters"])
    txt_obj = bpy.data.objects.new("FishShop_SignText_3D", txt_data)
    # Local text facing -Y in FishShop frame, upright along +Z, left-to-right along +X
    local_mat = Matrix.Translation(Vector((0.0, sign_y - 0.12, sign_z))) @ Euler((math.radians(90.0), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
    txt_obj.matrix_world = xf @ local_mat
    col.objects.link(txt_obj)

    # 6. Colorful Festival String Lights under shop eaves & stretching across the inlet stream!
    fest_pal = ["Bulb_Yellow", "Bulb_Pink", "Bulb_Cyan", "Bulb_Orange", "Bulb_Warm"]
    p_eave_l = xf @ Vector((-4.15, -3.28, deck_z + 2.95))
    p_eave_r = xf @ Vector((4.15, -3.28, deck_z + 2.95))
    _add_string_lights(col, mats, p_eave_l, p_eave_r, sag=0.38, n_bulbs=11, palette=fest_pal, name="FishShop_EaveLights", add_point_light=True, light_energy=240.0)

    # Cross-stream festival light pole on east bank of inlet stream (-9.8, 17.8)
    pole_pos = Vector((-9.8, 17.8, tm.get_terrain_z(-9.8, 17.8)))
    bm_pole = bmesh.new()
    bm_add_tapered_cyl(bm_pole, 0.14, 0.11, 3.8, segments=8, center=pole_pos + Vector((0, 0, 1.85)), bevel_caps=0.02)
    finalize_bmesh(bm_pole, "FishShop_StreamLight_Pole", col, mat=mats["Wood_DarkTrim"])
    _add_string_lights(
        col, mats, p_eave_r, pole_pos + Vector((0, 0, 3.55)),
        sag=0.85, n_bulbs=9, palette=fest_pal, name="FishShop_StreamLights", add_point_light=True, light_energy=180.0
    )


def _build_cottage_1(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build Cottage 1: Warm cream plaster, half-timber framing, terracotta 3D shingled roof & brick chimney."""
    base_pos = Vector((-30.8, 16.0, tm.get_terrain_z(-30.8, 16.0)))
    yaw = math.radians(36.0)
    xf = Matrix.Translation(base_pos) @ Euler((0, 0, yaw), "XYZ").to_matrix().to_4x4()

    def emit(bm, name, mat):
        bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
        return finalize_bmesh(bm, name, col, mat=mat, smooth_angle_deg=35.0)

    bm_stone = bmesh.new()
    bm_wall = bmesh.new()
    bm_trim = bmesh.new()
    bm_roof = bmesh.new()
    bm_brick = bmesh.new()
    bm_win = bmesh.new()
    bm_door = bmesh.new()

    # Stone foundation plinth & front steps
    bm_add_beveled_box(bm_stone, (5.4, 4.6, 0.50), center=(0, 0, 0.18), bevel=0.04)
    bm_add_beveled_box(bm_stone, (1.6, 0.9, 0.25), center=(0, -2.55, 0.10), bevel=0.03)

    # Cream plaster body (5.0m x 4.2m x 2.75m)
    bm_add_beveled_box(bm_wall, (4.9, 4.1, 2.75), center=(0, 0, 1.78), bevel=0.02)
    # Gable triangles front & back (approximate stepped/tapered gable walls cleanly)
    for gy in (-1.92, 1.92):
        bm_add_beveled_box(bm_wall, (4.8, 0.24, 1.45), center=(0, gy, 3.62), bevel=0.02, taper_top=0.05)

    # Honey-wood half-timber corner posts, belt beam, door & windows
    for sx in (-2.42, 2.42):
        for sy in (-2.02, 2.02):
            bm_add_beveled_box(bm_trim, (0.22, 0.22, 2.85), center=(sx, sy, 1.82), bevel=0.02)
    bm_add_beveled_box(bm_trim, (5.08, 4.28, 0.18), center=(0, 0, 3.12), bevel=0.02)

    # Wooden front door + raised plank panels + brass/iron handle + porch hood
    bm_add_beveled_box(bm_door, (1.05, 0.14, 1.95), center=(-0.45, -2.06, 1.38), bevel=0.02)
    bm_add_beveled_box(bm_trim, (0.76, 0.06, 0.65), center=(-0.45, -2.13, 1.82), bevel=0.012)
    bm_add_beveled_box(bm_trim, (0.76, 0.06, 0.62), center=(-0.45, -2.13, 0.98), bevel=0.012)
    bm_add_beveled_box(bm_trim, (0.08, 0.10, 0.22), center=(-0.10, -2.16, 1.38), bevel=0.015)
    bm_add_beveled_box(bm_trim, (1.28, 0.20, 2.08), center=(-0.45, -2.04, 1.42), bevel=0.02)
    bm_add_beveled_box(bm_trim, (1.55, 0.85, 0.12), center=(-0.45, -2.42, 2.52), rot_euler=(0.24, 0, 0), bevel=0.02)

    # Warm glowing paned windows (front right + east side)
    bm_add_beveled_box(bm_win, (0.95, 0.10, 0.95), center=(1.25, -2.06, 1.75), bevel=0.01)
    bm_add_beveled_box(bm_trim, (1.15, 0.18, 0.10), center=(1.25, -2.08, 1.24), bevel=0.01)
    bm_add_beveled_box(bm_trim, (1.15, 0.18, 0.10), center=(1.25, -2.08, 2.26), bevel=0.01)
    bm_add_beveled_box(bm_trim, (0.08, 0.16, 0.96), center=(1.25, -2.08, 1.75), bevel=0.01)

    bm_add_beveled_box(bm_win, (0.10, 1.05, 0.95), center=(2.46, 0.0, 1.75), bevel=0.01)
    bm_add_beveled_box(bm_trim, (0.18, 1.25, 0.10), center=(2.48, 0.0, 1.24), bevel=0.01)

    # Terracotta 3D Shingled Gable Roof (ridge along Y so eaves are on -X and +X)
    # Build two roof slabs tilted along X + overlapping shingle rows rotated along X!
    pitch = math.radians(34.0)
    slope_len = 3.25
    # Left & right roof underlay slabs
    bm_add_beveled_box(bm_roof, (3.25, 4.75, 0.16), center=(-1.32, 0.0, 3.85), rot_euler=(0, -pitch, 0), bevel=0.02)
    bm_add_beveled_box(bm_roof, (3.25, 4.75, 0.16), center=(1.32, 0.0, 3.85), rot_euler=(0, pitch, 0), bevel=0.02)
    bm_add_beveled_box(bm_trim, (0.28, 4.90, 0.24), center=(0.0, 0.0, 4.80), bevel=0.025)

    # 3D Terracotta shingle rows on both sides
    rng = random.Random(301)
    for side in (-1.0, 1.0):
        for r in range(7):
            u = (r + 0.45) / 7.0
            d = u * slope_len
            lx = side * (2.68 - d * math.cos(pitch))
            lz = 2.98 + d * math.sin(pitch) + 0.06
            for c in range(8):
                ly = -2.1 + c * 0.58 + (0.28 if r % 2 else 0.0)
                if ly > 2.2:
                    continue
                bm_add_beveled_box(
                    bm_roof,
                    (slope_len / 7.0 * 1.22, 0.56, 0.06),
                    center=(lx, ly, lz + rng.uniform(-0.008, 0.008)),
                    rot_euler=(0, side * (pitch + 0.05), rng.uniform(-0.015, 0.015)),
                    bevel=0.010,
                )

    # Brick Chimney on right slope
    bm_add_beveled_box(bm_brick, (0.72, 0.72, 2.2), center=(1.35, 1.0, 4.45), bevel=0.03)
    bm_add_beveled_box(bm_stone, (0.90, 0.90, 0.18), center=(1.35, 1.0, 5.58), bevel=0.03)

    emit(bm_stone, "Cottage1_Foundation_Caps", mats["Masonry_Grey"])
    emit(bm_wall, "Cottage1_Walls_Cream", mats["Wall_Cream"])
    emit(bm_trim, "Cottage1_Timber_Trim", mats["Wood_Honey"])
    emit(bm_door, "Cottage1_Door", mats["Wood_DarkTrim"])
    emit(bm_roof, "Cottage1_Roof_Terracotta", mats["Roof_Terracotta"])
    emit(bm_brick, "Cottage1_Chimney", mats["Brick_Chimney"])
    emit(bm_win, "Cottage1_Windows_Glow", mats["Window_Glow"])


def _build_cottage_2(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build Cottage 2: Forest-green wood siding, teal 3D shingle roof, shutters & flower boxes."""
    base_pos = Vector((-37.8, 10.0, tm.get_terrain_z(-37.8, 10.0)))
    yaw = math.radians(48.0)
    xf = Matrix.Translation(base_pos) @ Euler((0, 0, yaw), "XYZ").to_matrix().to_4x4()

    def emit(bm, name, mat):
        bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
        return finalize_bmesh(bm, name, col, mat=mat, smooth_angle_deg=35.0)

    bm_stone = bmesh.new()
    bm_wall = bmesh.new()
    bm_trim = bmesh.new()
    bm_roof = bmesh.new()
    bm_win = bmesh.new()
    bm_door = bmesh.new()
    bm_fl_p = bmesh.new()
    bm_fl_y = bmesh.new()

    # Stone foundation & porch steps
    bm_add_beveled_box(bm_stone, (5.2, 4.4, 0.48), center=(0, 0, 0.16), bevel=0.04)
    bm_add_beveled_box(bm_stone, (1.5, 0.85, 0.22), center=(0.55, -2.45, 0.08), bevel=0.03)

    # Forest green siding body
    bm_add_beveled_box(bm_wall, (4.8, 4.0, 2.65), center=(0, 0, 1.70), bevel=0.02)
    for gy in (-1.88, 1.88):
        bm_add_beveled_box(bm_wall, (4.7, 0.24, 1.40), center=(0, gy, 3.45), bevel=0.02, taper_top=0.05)

    for sx in (-2.36, 2.36):
        for sy in (-1.96, 1.96):
            bm_add_beveled_box(bm_trim, (0.22, 0.22, 2.75), center=(sx, sy, 1.75), bevel=0.02)

    # Front door (right) with paneled wood detail + shuttered window + flower box (left)
    bm_add_beveled_box(bm_door, (1.00, 0.14, 1.90), center=(0.85, -2.02, 1.32), bevel=0.02)
    bm_add_beveled_box(bm_trim, (0.72, 0.06, 0.62), center=(0.85, -2.09, 1.74), bevel=0.012)
    bm_add_beveled_box(bm_trim, (0.72, 0.06, 0.58), center=(0.85, -2.09, 0.92), bevel=0.012)
    bm_add_beveled_box(bm_trim, (1.22, 0.18, 2.02), center=(0.85, -2.00, 1.36), bevel=0.02)

    # Glowing window + wooden shutters + window flower box
    bm_add_beveled_box(bm_win, (0.92, 0.10, 0.90), center=(-1.05, -2.02, 1.72), bevel=0.01)
    for sh_x in (-1.68, -0.42):
        bm_add_beveled_box(bm_trim, (0.28, 0.08, 0.92), center=(sh_x, -2.04, 1.72), bevel=0.015)
    # Flower box
    bm_add_beveled_box(bm_trim, (1.25, 0.34, 0.26), center=(-1.05, -2.18, 1.12), bevel=0.02)
    rng = random.Random(402)
    for k in range(10):
        fx = -1.55 + k * 0.11
        fy = -2.20 + rng.uniform(-0.08, 0.08)
        fz = 1.32 + rng.uniform(0.0, 0.08)
        target_fl = bm_fl_p if (k % 2 == 0) else bm_fl_y
        ret = bmesh.ops.create_icosphere(target_fl, subdivisions=1, radius=0.095)
        for v in ret["verts"]:
            v.co += Vector((fx, fy, fz))

    # East-facing glowing window
    bm_add_beveled_box(bm_win, (0.10, 0.96, 0.92), center=(2.41, 0.0, 1.72), bevel=0.01)
    bm_add_beveled_box(bm_trim, (0.18, 1.16, 0.10), center=(2.42, 0.0, 1.22), bevel=0.01)

    # Teal Shingled Gable Roof + small front dormer gable
    pitch = math.radians(33.0)
    slope_len = 3.15
    bm_add_beveled_box(bm_roof, (3.15, 4.65, 0.16), center=(-1.28, 0.0, 3.72), rot_euler=(0, -pitch, 0), bevel=0.02)
    bm_add_beveled_box(bm_roof, (3.15, 4.65, 0.16), center=(1.28, 0.0, 3.72), rot_euler=(0, pitch, 0), bevel=0.02)
    bm_add_beveled_box(bm_trim, (0.26, 4.80, 0.22), center=(0.0, 0.0, 4.65), bevel=0.025)
    for side in (-1.0, 1.0):
        for r in range(7):
            u = (r + 0.45) / 7.0
            d = u * slope_len
            lx = side * (2.60 - d * math.cos(pitch))
            lz = 2.86 + d * math.sin(pitch) + 0.06
            for c in range(8):
                ly = -2.05 + c * 0.56 + (0.26 if r % 2 else 0.0)
                if ly > 2.15:
                    continue
                bm_add_beveled_box(
                    bm_roof,
                    (slope_len / 7.0 * 1.22, 0.55, 0.06),
                    center=(lx, ly, lz + rng.uniform(-0.008, 0.008)),
                    rot_euler=(0, side * (pitch + 0.05), rng.uniform(-0.015, 0.015)),
                    bevel=0.010,
                )

    emit(bm_stone, "Cottage2_Foundation", mats["Masonry_Grey"])
    emit(bm_wall, "Cottage2_Walls_Green", mats["Wall_ForestGreen"])
    emit(bm_trim, "Cottage2_Timber_Trim", mats["Wood_Honey"])
    emit(bm_door, "Cottage2_Door", mats["Wood_DarkTrim"])
    emit(bm_roof, "Cottage2_Roof_Teal", mats["Roof_Teal"])
    emit(bm_win, "Cottage2_Windows_Glow", mats["Window_Glow"])
    emit(bm_fl_p, "Cottage2_FlowerBox_Pink", mats["Flower_Pink"])
    emit(bm_fl_y, "Cottage2_FlowerBox_Yellow", mats["Flower_Yellow"])
