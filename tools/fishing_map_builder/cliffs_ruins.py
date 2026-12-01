"""Layered, chunky, stepped Roblox-style cliffs, stepped mountain massifs, stone steps, and ruins."""

import math
import random
import bpy
import bmesh
from mathutils import Vector

from core import (
    finalize_bmesh,
    bm_add_beveled_box,
    bm_add_tapered_cyl,
    get_col,
)
import terrain_math as tm


def _add_stepped_cliff_section(
    bm_rock: bmesh.types.BMesh,
    bm_cap: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z_top: float,
    width: float,
    depth: float,
    yaw_deg: float,
    seed: int,
    has_mid_grass_ledge: bool = True,
):
    """
    Build a chunky, horizontal-stepped 3-tier Roblox cliff massif (NO vertical grey bars!).
    Local +Y points inward into cliff, -Y faces outward toward the lake.
    """
    rng = random.Random(seed)
    yaw = math.radians(yaw_deg)
    fwd_out = Vector((math.sin(yaw), -math.cos(yaw), 0.0))  # outward toward lake
    right = Vector((math.cos(yaw), math.sin(yaw), 0.0))

    # Tier 1: Wide chunky lower stepped rock bench (projects boldly forward!)
    t1_h = z_top * 0.36
    p1 = Vector((cx, cy, 0.0)) + fwd_out * (depth * 0.56) + right * rng.uniform(-0.35, 0.35)
    bm_add_beveled_box(
        bm_rock,
        (width * 1.06, depth * 0.96, t1_h + 1.0),
        center=(p1.x, p1.y, (t1_h - 1.0) * 0.5),
        rot_euler=(0.0, 0.0, yaw + rng.uniform(-0.10, 0.10)),
        bevel=0.18,
        taper_top=0.95,
    )
    if has_mid_grass_ledge:
        p1_cap = p1 + fwd_out * (depth * 0.16)
        bm_add_beveled_box(
            bm_cap,
            (width * 0.85, depth * 0.56, 0.42),
            center=(p1_cap.x, p1_cap.y, t1_h + 0.14),
            rot_euler=(0.0, 0.0, yaw + rng.uniform(-0.08, 0.08)),
            bevel=0.10,
        )

    # Tier 2: Chunky stepped middle stratum (set back cleanly from Tier 1)
    t2_bot = t1_h - 0.35
    t2_top = z_top * 0.70
    p2 = Vector((cx, cy, 0.0)) + fwd_out * (depth * 0.26) + right * rng.uniform(-0.45, 0.45)
    bm_add_beveled_box(
        bm_rock,
        (width * 1.02, depth * 0.92, t2_top - t2_bot),
        center=(p2.x, p2.y, 0.5 * (t2_bot + t2_top)),
        rot_euler=(0.0, 0.0, yaw + rng.uniform(-0.14, 0.14)),
        bevel=0.18,
        taper_top=0.96,
    )
    if not has_mid_grass_ledge:
        p2_cap = p2 + fwd_out * (depth * 0.18)
        bm_add_beveled_box(
            bm_cap,
            (width * 0.70, depth * 0.46, 0.40),
            center=(p2_cap.x, p2_cap.y, t2_top + 0.12),
            rot_euler=(0.0, 0.0, yaw + rng.uniform(-0.06, 0.06)),
            bevel=0.09,
        )

    # Secondary side boulder outcrop breaking up horizontal symmetry
    side_sign = 1.0 if (seed % 2 == 0) else -1.0
    p_sub = p2 + right * (side_sign * width * 0.36) + fwd_out * (depth * 0.14)
    bm_add_beveled_box(
        bm_rock,
        (width * 0.48, depth * 0.56, (z_top * 0.58)),
        center=(p_sub.x, p_sub.y, z_top * 0.29),
        rot_euler=(0.0, 0.0, yaw + side_sign * 0.22),
        bevel=0.14,
        taper_top=0.93,
    )

    # Tier 3: Upper cliff wall + Thick Overhanging Studded Grass Turf Block
    t3_bot = t2_top - 0.35
    p3 = Vector((cx, cy, 0.0))
    bm_add_beveled_box(
        bm_rock,
        (width * 1.04, depth * 0.95, z_top - t3_bot),
        center=(p3.x, p3.y, 0.5 * (t3_bot + z_top)),
        rot_euler=(0.0, 0.0, yaw + rng.uniform(-0.07, 0.07)),
        bevel=0.15,
        taper_top=0.98,
    )
    bm_add_beveled_box(
        bm_cap,
        (width * 1.12, depth * 1.04, 0.56),
        center=(p3.x, p3.y, z_top + 0.16),
        rot_euler=(0.0, 0.0, yaw + rng.uniform(-0.05, 0.05)),
        bevel=0.11,
    )


def _add_stepped_mountain_massif(
    bm_mtn: bmesh.types.BMesh,
    bm_snow: bmesh.types.BMesh,
    bm_grass: bmesh.types.BMesh,
    cx: float,
    cy: float,
    base_z: float,
    width: float,
    depth: float,
    height: float,
    has_snow: bool,
    seed: int,
):
    """
    Build a multi-tiered, chunky stepped Roblox mountain massif (ZERO ugly cones!).
    Stacked offset beveled rectangular/polygonal rock tiers with crisp stud tops & snow ledges.
    """
    rng = random.Random(seed)
    n_tiers = 5
    cur_x, cur_y = cx, cy
    base_yaw = rng.uniform(0.0, math.pi)

    for t in range(n_tiers):
        u0 = t / n_tiers
        u1 = (t + 1) / n_tiers
        scale = 1.0 - 0.68 * (u0 ** 0.92)
        w = width * scale * rng.uniform(0.94, 1.08)
        d = depth * scale * rng.uniform(0.94, 1.08)
        z0 = base_z - 1.2 + u0 * height
        z1 = base_z + u1 * height + (0.4 if t < n_tiers - 1 else 0.0)
        th = z1 - z0
        yaw = base_yaw + t * 0.42 + rng.uniform(-0.15, 0.15)

        bm_add_beveled_box(
            bm_mtn,
            (w, d, th),
            center=(cur_x, cur_y, 0.5 * (z0 + z1)),
            rot_euler=(0.0, 0.0, yaw),
            bevel=0.22,
            taper_top=0.92,
        )

        # Flanking shoulder rock block on lower 3 tiers for rich craggy silhouette
        if t < 3:
            ang_s = yaw + (1.1 if t % 2 == 0 else -1.2)
            sx = cur_x + math.cos(ang_s) * (w * 0.44)
            sy = cur_y + math.sin(ang_s) * (d * 0.44)
            bm_add_beveled_box(
                bm_mtn,
                (w * 0.56, d * 0.54, th * 0.85),
                center=(sx, sy, z0 + th * 0.38),
                rot_euler=(0.0, 0.0, yaw + 0.35),
                bevel=0.18,
                taper_top=0.92,
            )
            if t == 0 and not has_snow:
                bm_add_beveled_box(
                    bm_grass,
                    (w * 0.58, d * 0.56, 0.44),
                    center=(sx, sy, z0 + th * 0.80 + 0.14),
                    rot_euler=(0.0, 0.0, yaw + 0.35),
                    bevel=0.09,
                )

        # Crisp bright white Roblox snow caps on top 2 tiers!
        if has_snow and t >= n_tiers - 2:
            snow_h = 0.55 if t == n_tiers - 2 else 0.72
            bm_add_beveled_box(
                bm_snow,
                (w * 0.98, d * 0.98, snow_h),
                center=(cur_x, cur_y, z1 + snow_h * 0.36),
                rot_euler=(0.0, 0.0, yaw),
                bevel=0.14,
                taper_top=0.94,
            )

        cur_x += rng.uniform(-0.55, 0.55)
        cur_y += rng.uniform(-0.45, 0.55)


def build_cliffs_mountains_ruins(mats: dict[str, bpy.types.Material]):
    """Build chunky stepped Roblox cliffs, waterfall arch, stepped mountains, stairs, and ruins."""
    col = get_col("02_Cliffs_Mountains_Ruins")

    bm_cliff = bmesh.new()
    bm_caps = bmesh.new()

    # 1. Northern Stepped Cliff Massifs (X in [-11, +13.5], Y ~ +22.5, facing South yaw=0)
    north_sections = [
        # (cx, cy, z_top, width, depth, yaw_deg, seed, mid_grass)
        (-9.8, 23.4, 11.2, 6.2, 4.6, -10.0, 101, True),
        (-3.6, 22.8, 12.0, 6.6, 4.8, -3.0, 102, True),
        (3.0, 22.6, 12.1, 6.8, 4.8, 2.0, 103, False),
        (9.6, 22.2, 12.2, 6.6, 4.8, -8.0, 104, True),
    ]
    for cx, cy, zt, w, d, yaw_d, sd, mg in north_sections:
        _add_stepped_cliff_section(bm_cliff, bm_caps, cx, cy, zt, w, d, yaw_d, sd, has_mid_grass_ledge=mg)

    # 2. Waterfall Flanking Stepped Rock Piers & Recessed Spillway Lintel
    # Clear 4.2m walkable arch behind waterfall curtain at (19.5, 17.0)!
    _add_stepped_cliff_section(bm_cliff, bm_caps, 15.0, 19.8, 12.5, 4.6, 4.4, -38.0, 210, has_mid_grass_ledge=False)
    _add_stepped_cliff_section(bm_cliff, bm_caps, 23.4, 13.4, 12.4, 4.6, 4.4, -46.0, 211, has_mid_grass_ledge=False)

    # Recessed Spillway Rock Lintel strictly behind waterfall sheet (Z = 5.6..12.2m)
    bm_add_beveled_box(
        bm_cliff,
        (6.4, 3.6, 6.4),
        center=(21.6, 19.2, 8.9),
        rot_euler=(0.0, 0.0, math.radians(-42.0)),
        bevel=0.18,
    )

    # 3. Upper-Right Ruins Plateau Stepped Cliffs (West face & South face)
    ruins_sections = [
        (24.6, 9.2, 12.1, 5.8, 4.5, -82.0, 301, True),
        (26.8, 4.8, 12.0, 6.2, 4.6, -24.0, 302, False),
        (32.8, 4.4, 12.1, 6.4, 4.6, -4.0, 303, True),
        (37.2, 5.2, 11.6, 4.6, 4.0, 14.0, 304, False),
    ]
    for cx, cy, zt, w, d, yaw_d, sd, mg in ruins_sections:
        _add_stepped_cliff_section(bm_cliff, bm_caps, cx, cy, zt, w, d, yaw_d, sd, has_mid_grass_ledge=mg)

    finalize_bmesh(bm_cliff, "Cliffs_Stepped_RockBlocks", col, mat=mats["Cliff_Rock"], smooth_angle_deg=24.0)
    finalize_bmesh(bm_caps, "Cliffs_Stepped_StudGrassCaps", col, mat=mats["Cliff_MossCap"], smooth_angle_deg=24.0)

    # 4. Chunky Stepped Stylized Mountain Massifs (NO cones!)
    _build_stepped_mountains(col, mats)

    # 5. Winding Studded Stone Steps climbing right grassy slope to Ruins Terrace
    _build_stone_steps(col, mats)

    # 6. Ancient Studded Stone Ruins & Wooden Cliff Fences
    _build_ancient_mossy_ruins(col, mats)


def _build_stepped_mountains(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build multi-tiered stepped blocky Roblox mountain massifs with crisp white snow ledges."""
    bm_mtn = bmesh.new()
    bm_snow = bmesh.new()
    bm_grass = bmesh.new()

    massifs = [
        # (cx, cy, base_z, width, depth, height, has_snow, seed)
        (24.5, 48.5, 12.0, 19.0, 15.0, 18.5, True, 401),
        (43.5, 44.5, 12.5, 21.0, 17.0, 21.5, True, 402),
        (52.5, 25.5, 11.0, 19.0, 17.5, 18.5, True, 403),
        (50.5, 8.5, 8.5, 15.5, 14.0, 12.5, False, 404),
        (7.0, 47.5, 9.5, 16.5, 13.5, 13.0, False, 405),
    ]
    for cx, cy, bz, w, d, h, snow, sd in massifs:
        _add_stepped_mountain_massif(bm_mtn, bm_snow, bm_grass, cx, cy, bz, w, d, h, snow, sd)

    # Clean stepped rock terrace sealing the ridge behind the north-east waterfall valley
    for idx, (rx, ry, rz, rw, rd) in enumerate([
        (18.5, 29.0, 12.6, 8.5, 7.5),
        (23.5, 35.5, 14.2, 8.0, 7.5),
        (37.5, 35.5, 14.5, 8.0, 7.5),
    ]):
        bm_add_beveled_box(bm_mtn, (rw, rd, 5.2), center=(rx, ry, rz), rot_euler=(0, 0, idx * 0.4), bevel=0.18)
        bm_add_beveled_box(bm_grass, (rw * 0.96, rd * 0.96, 0.44), center=(rx, ry, rz + 2.75), rot_euler=(0, 0, idx * 0.4), bevel=0.10)

    # Low stepped rock collar around the cavern skylight at (31.5, 31.5)
    sky_c = tm.SKYLIGHT_POS
    for k in range(8):
        ang = (2.0 * math.pi * k) / 8.0
        px = sky_c.x + math.cos(ang) * 2.85
        py = sky_c.y + math.sin(ang) * 2.45
        tz = tm.get_terrain_z(px, py)
        bm_add_beveled_box(bm_mtn, (2.2, 1.8, 2.2), center=(px, py, tz + 0.4), rot_euler=(0, 0, ang), bevel=0.14)

    finalize_bmesh(bm_mtn, "Mountains_Stepped_Massifs", col, mat=mats["Cliff_Rock"], smooth_angle_deg=22.0)
    finalize_bmesh(bm_snow, "Mountains_Stepped_SnowCaps", col, mat=mats["Mountain_Snow"], smooth_angle_deg=22.0)
    finalize_bmesh(bm_grass, "Mountains_Stepped_GrassLedges", col, mat=mats["Cliff_MossCap"], smooth_angle_deg=22.0)


def _build_stone_steps(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build 16 chunky beveled stud-topped stone steps climbing the east grassy slope."""
    bm = bmesh.new()
    rng = random.Random(5050)
    n_steps = 16
    p_start = Vector((38.4, -4.4))
    p_end = Vector((38.0, 6.8))

    for i in range(n_steps):
        t = i / (n_steps - 1)
        curve_x = 0.65 * math.sin(t * math.pi)
        px = tm.lerp(p_start.x, p_end.x, t) + curve_x
        py = tm.lerp(p_start.y, p_end.y, t)
        tz = tm.get_terrain_z(px, py)
        z_top = tm.lerp(2.25, 12.25, tm.smoothstep(0.0, 1.0, t))
        z_center = max(tz, z_top) - 0.10
        yaw = math.atan2(p_end.y - p_start.y, p_end.x - p_start.x) - math.pi * 0.5
        bm_add_beveled_box(
            bm,
            (rng.uniform(2.85, 3.25), rng.uniform(0.84, 0.98), 0.62),
            center=(px, py, z_center),
            rot_euler=(0.0, 0.0, yaw + rng.uniform(-0.08, 0.08)),
            bevel=0.08,
            segments=1,
            taper_top=0.95,
        )

    finalize_bmesh(bm, "Ruins_Stone_Staircase", col, mat=mats["Cobblestone"], smooth_angle_deg=28.0)


def _build_ancient_mossy_ruins(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build crisp studded stone archway, crumbling low walls, pillar, and cliff overlook fences."""
    bm_ruins = bmesh.new()
    rng = random.Random(6120)

    arch_center = Vector((33.2, 13.4))
    arch_z = tm.get_terrain_z(arch_center.x, arch_center.y) - 0.05
    arch_yaw = math.radians(-35.0)
    fwd = Vector((-math.sin(arch_yaw), math.cos(arch_yaw), 0.0))
    right = Vector((math.cos(arch_yaw), math.sin(arch_yaw), 0.0))

    def to_world(lx, ly, lz):
        return Vector((arch_center.x, arch_center.y, arch_z)) + right * lx + fwd * ly + Vector((0, 0, lz))

    for side in (-1.0, 1.0):
        bm_add_beveled_box(bm_ruins, (1.20, 1.10, 0.38), center=to_world(side * 1.45, 0.0, 0.19), rot_euler=(0, 0, arch_yaw), bevel=0.05)
        for row in range(5):
            bm_add_beveled_box(
                bm_ruins,
                (0.90 + rng.uniform(-0.03, 0.03), 0.82, 0.50),
                center=to_world(side * 1.45, 0.0, 0.62 + row * 0.50),
                rot_euler=(0, 0, arch_yaw + rng.uniform(-0.02, 0.02)),
                bevel=0.05,
            )
        bm_add_beveled_box(bm_ruins, (1.12, 1.00, 0.28), center=to_world(side * 1.45, 0.0, 3.00), rot_euler=(0, 0, arch_yaw), bevel=0.05)

    arch_r = 1.45
    base_z = 3.12
    for k in range(7):
        ang = math.pi * (0.08 + 0.84 * (k / 6.0))
        lx = math.cos(ang) * arch_r
        lz = base_z + math.sin(ang) * arch_r
        is_key = (k == 3)
        bm_add_beveled_box(
            bm_ruins,
            (0.64 if not is_key else 0.74, 0.86 if not is_key else 0.94, 0.60 if not is_key else 0.76),
            center=to_world(lx, 0.0, lz),
            rot_euler=(0.0, -(ang - math.pi * 0.5), arch_yaw),
            bevel=0.045,
        )

    wall_blocks = [
        (-2.7, -0.3, 0.34, 1.35, 0.70, 0.58, 0.1),
        (-2.9, -0.35, 0.88, 0.95, 0.66, 0.52, -0.05),
        (-4.0, -0.8, 0.32, 1.25, 0.70, 0.54, 0.25),
        (2.7, -0.2, 0.34, 1.30, 0.70, 0.58, -0.12),
        (2.9, -0.25, 0.88, 0.90, 0.64, 0.50, 0.08),
        (3.9, -0.9, 0.32, 1.20, 0.68, 0.52, -0.22),
        (1.8, -3.6, 0.32, 1.45, 0.70, 0.54, -0.7),
        (2.7, -4.4, 0.32, 1.15, 0.70, 0.52, -0.5),
    ]
    for lx, ly, lz, sx, sy, sz, dyaw in wall_blocks:
        w_pos = to_world(lx, ly, 0.0)
        gz = tm.get_terrain_z(w_pos.x, w_pos.y)
        bm_add_beveled_box(
            bm_ruins,
            (sx, sy, sz),
            center=(w_pos.x, w_pos.y, gz + lz - 0.06),
            rot_euler=(0.0, 0.0, arch_yaw + dyaw),
            bevel=0.05,
        )

    for idx in range(14):
        px = 29.0 + rng.uniform(0.0, 9.0)
        py = 7.0 + rng.uniform(0.0, 8.0)
        tz = tm.get_terrain_z(px, py)
        bm_add_beveled_box(
            bm_ruins,
            (rng.uniform(0.65, 1.15), rng.uniform(0.55, 0.95), 0.16),
            center=(px, py, tz + 0.04),
            rot_euler=(0, 0, rng.uniform(0, 6.28)),
            bevel=0.035,
        )

    finalize_bmesh(bm_ruins, "Ruins_Mossy_Archway_Walls", col, mat=mats["Ruins_Stone"], smooth_angle_deg=28.0)

    bm_fence = bmesh.new()
    fence_runs = [
        [Vector((25.8, 10.6)), Vector((26.2, 7.6)), Vector((26.8, 5.5))],
        [Vector((28.2, 5.2)), Vector((31.5, 5.0)), Vector((34.8, 5.4))],
    ]
    for run in fence_runs:
        post_pts = []
        for p2 in run:
            pz = tm.get_terrain_z(p2.x, p2.y)
            post_pts.append(Vector((p2.x, p2.y, pz)))
            bm_add_beveled_box(bm_fence, (0.18, 0.18, 1.08), center=(p2.x, p2.y, pz + 0.46), bevel=0.025)
        for i in range(len(post_pts) - 1):
            a, b = post_pts[i], post_pts[i + 1]
            mid = (a + b) * 0.5
            vec = b - a
            yaw = math.atan2(vec.y, vec.x)
            pitch = -math.atan2(vec.z, vec.xy.length)
            for h_off in (0.36, 0.78):
                bm_add_beveled_box(
                    bm_fence,
                    (vec.length + 0.08, 0.10, 0.11),
                    center=(mid.x, mid.y, mid.z + h_off),
                    rot_euler=(0.0, pitch, yaw),
                    bevel=0.02,
                )

    finalize_bmesh(bm_fence, "Ruins_Cliff_Wooden_Fences", col, mat=mats["Wood_Cedar"], smooth_angle_deg=30.0)
