"""Clean, sculpted, stepped/terraced Roblox Stud terrain, shoreline rocks, and aquatic flora."""

import math
import random
import bpy
import bmesh
from mathutils import Vector

from core import finalize_bmesh, bm_add_beveled_box, get_col
import terrain_math as tm


LAKE_BOULDERS: list[tuple[float, float, float]] = []


def _add_stepped_roblox_rock(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    yaw: float,
    seed: int,
):
    """Build a chunky, beveled 2-3 block stepped Roblox rock cluster (with crisp flat stud tops)."""
    rng = random.Random(seed)
    cx, cy, cz = center
    rx, ry, rz = radii
    # Main chunky beveled rock slab
    bm_add_beveled_box(
        bm,
        (rx * 1.85, ry * 1.75, rz * 1.35),
        center=(cx, cy, cz),
        rot_euler=(rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), yaw),
        bevel=min(0.10, min(rx, ry, rz) * 0.22),
        taper_top=0.90,
    )
    # Stepped upper rock block
    off_a = yaw + rng.uniform(0.4, 2.2)
    bm_add_beveled_box(
        bm,
        (rx * 1.15, ry * 1.05, rz * 0.95),
        center=(cx + math.cos(off_a) * rx * 0.32, cy + math.sin(off_a) * ry * 0.32, cz + rz * 0.52),
        rot_euler=(0.0, 0.0, yaw + rng.uniform(-0.25, 0.25)),
        bevel=min(0.08, min(rx, ry, rz) * 0.20),
        taper_top=0.92,
    )


def build_terrain(mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    """Create the clean sculpted & terraced 144m x 144m Roblox Stud landscape (ZERO 3D grass noise)."""
    col = get_col("00_Terrain_Ground")
    bm = bmesh.new()

    grid_n = 224
    half_span = 72.0
    step = (2.0 * half_span) / grid_n

    verts_grid: list[list[bmesh.types.BMVert]] = []
    for iy in range(grid_n + 1):
        y = -half_span + iy * step
        row_v = []
        for ix in range(grid_n + 1):
            x = -half_span + ix * step
            z = tm.get_terrain_z(x, y)
            row_v.append(bm.verts.new((x, y, z)))
        verts_grid.append(row_v)

    bm.verts.ensure_lookup_table()

    for iy in range(grid_n):
        for ix in range(grid_n):
            v00 = verts_grid[iy][ix]
            v10 = verts_grid[iy][ix + 1]
            v11 = verts_grid[iy + 1][ix + 1]
            v01 = verts_grid[iy + 1][ix]
            cx = 0.25 * (v00.co.x + v10.co.x + v11.co.x + v01.co.x)
            cy = 0.25 * (v00.co.y + v10.co.y + v11.co.y + v01.co.y)
            cz = 0.25 * (v00.co.z + v10.co.z + v11.co.z + v01.co.z)

            if tm.is_in_cave_mouth_cutout(cx, cy, cz):
                continue
            if tm.is_in_skylight_cutout(cx, cy):
                continue

            bm.faces.new((v00, v10, v11, v01))

    loose_verts = [v for v in bm.verts if not v.link_faces]
    if loose_verts:
        bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")

    terrain_obj = finalize_bmesh(
        bm,
        "Terrain_Main_Ground",
        col,
        mat=mats["Terrain_Blend"],
        smooth_angle_deg=52.0,
        triangulate_ngons=False,
    )

    mesh = terrain_obj.data
    col_attr = mesh.color_attributes.new(name="TerrainWeights", type="FLOAT_COLOR", domain="POINT")
    for i, v in enumerate(mesh.vertices):
        col_attr.data[i].color = tm.get_terrain_weights(v.co.x, v.co.y, v.co.z)
    mesh.color_attributes.active_color = col_attr
    mesh.update()

    _build_stepped_grass_terraces(col, mats)
    _build_shoreline_pebbles_and_boulders(col, mats)
    _build_submerged_aquatic_flora(col, mats)
    return terrain_obj


def _build_stepped_grass_terraces(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Add crisp, chunky stepped Roblox stud grass terrace ledges framing the meadows and hills."""
    bm_grass = bmesh.new()
    bm_rock = bmesh.new()

    # Stepped meadow terrace pads: (cx, cy, sx, sy, height_above_ground, yaw_deg)
    terrace_specs = [
        # Bottom-left lush stepped meadow risers (clean, joyful Roblox block terraces!)
        (-36.5, -23.0, 9.5, 7.5, 0.72, 24.0),
        (-39.5, -25.5, 6.2, 5.2, 1.38, 28.0),
        (-28.0, -32.5, 10.5, 6.8, 0.68, 12.0),
        (-15.5, -35.5, 11.0, 6.5, 0.72, -6.0),
        (2.0, -36.0, 11.5, 6.5, 0.70, 5.0),
        (16.5, -33.5, 9.5, 6.0, 0.68, 22.0),
        # Left meadow & behind cottages
        (-41.0, -6.0, 8.5, 10.5, 0.75, 82.0),
        (-44.0, 18.0, 9.5, 9.5, 0.85, 38.0),
        (-33.5, 26.5, 11.0, 8.0, 0.90, 18.0),
        # Right meadow & approach to stone steps
        (43.5, -16.0, 9.5, 8.5, 0.78, -32.0),
        (45.5, -2.0, 8.5, 9.0, 0.85, -75.0),
    ]
    for cx, cy, sx, sy, h_add, yaw_d in terrace_specs:
        tz = tm.get_terrain_z(cx, cy)
        yaw = math.radians(yaw_d)
        # Slate-stone base riser + bright green studded top turf cap (classic AAA Roblox layered terrain!)
        bm_add_beveled_box(
            bm_rock,
            (sx, sy, h_add + 1.4),
            center=(cx, cy, tz + (h_add - 1.4) * 0.5 - 0.16),
            rot_euler=(0.0, 0.0, yaw),
            bevel=0.10,
            taper_top=0.97,
        )
        bm_add_beveled_box(
            bm_grass,
            (sx + 0.35, sy + 0.35, 0.36),
            center=(cx, cy, tz + h_add - 0.06),
            rot_euler=(0.0, 0.0, yaw),
            bevel=0.08,
        )

    finalize_bmesh(bm_rock, "Terrain_Terrace_RockRisers", col, mat=mats["Cliff_Rock"], smooth_angle_deg=25.0)
    finalize_bmesh(bm_grass, "Terrain_Terrace_StudGrassCaps", col, mat=mats["Grass_Terrace"], smooth_angle_deg=25.0)


def _build_shoreline_pebbles_and_boulders(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Scatter chunky stepped Roblox boulders and crisp beveled river stones along beaches & water."""
    LAKE_BOULDERS.clear()
    rng = random.Random(2026)

    bm_boulders = bmesh.new()
    bm_pebbles = bmesh.new()

    dock_centers = [(-21.5, 4.0), (-14.5, -14.5), (19.0, -10.5)]

    def near_dock(px, py, rad=4.8):
        return any(math.hypot(px - dx, py - dy) < rad for dx, dy in dock_centers)

    protruding_angles = [0.20, 0.62, 1.38, 2.08, 2.60, 3.38, 3.95, 4.48, 5.15, 5.72]
    for idx, ang in enumerate(protruding_angles):
        r_mul = 0.89 if idx % 2 == 0 else 0.93
        px = tm.LAKE_CX + math.cos(ang) * (tm.LAKE_RX * r_mul)
        py = tm.LAKE_CY + math.sin(ang) * (tm.LAKE_RY * r_mul)
        if near_dock(px, py, 5.2) or math.hypot(px - 18.0, py - 15.0) < 4.8:
            continue
        tz = tm.get_terrain_z(px, py)
        if -1.8 < tz < -0.10:
            rx = rng.uniform(0.65, 1.15)
            ry = rng.uniform(0.58, 1.00)
            rz = rng.uniform(0.48, 0.82)
            z_pos = max(tz + rz * 0.4, -0.22)
            _add_stepped_roblox_rock(bm_boulders, (px, py, z_pos), (rx, ry, rz), rng.uniform(0, 6.28), seed=100 + idx)
            if z_pos + rz > 0.04:
                LAKE_BOULDERS.append((px, py, max(rx, ry) * 1.05))

    # Shoreline sandy beach rock clusters
    for idx in range(44):
        ang = (idx / 44.0) * 2.0 * math.pi + rng.uniform(-0.04, 0.04)
        r_mul = rng.uniform(1.01, 1.16)
        px = tm.LAKE_CX + math.cos(ang) * (tm.LAKE_RX * r_mul)
        py = tm.LAKE_CY + math.sin(ang) * (tm.LAKE_RY * r_mul)
        if near_dock(px, py, 4.6) or tm.path_dist(px, py) < 1.7:
            continue
        if tm.outlet_stream_dist(px, py) < 3.4 and py < -10:
            continue
        if math.hypot(px - 18.2, py - 15.2) < 4.4:
            continue
        tz = tm.get_terrain_z(px, py)
        if -0.1 < tz < 1.8:
            rx = rng.uniform(0.42, 0.88)
            ry = rng.uniform(0.38, 0.78)
            rz = rng.uniform(0.30, 0.62)
            _add_stepped_roblox_rock(bm_boulders, (px, py, tz + rz * 0.28), (rx, ry, rz), rng.uniform(0, 6.28), seed=500 + idx)

    # Underwater bright riverbed stones & shoreline pebbles
    for idx in range(90):
        ang = rng.uniform(0, 2.0 * math.pi)
        r_mul = rng.uniform(0.30, 1.08)
        px = tm.LAKE_CX + math.cos(ang) * (tm.LAKE_RX * r_mul)
        py = tm.LAKE_CY + math.sin(ang) * (tm.LAKE_RY * r_mul)
        tz = tm.get_terrain_z(px, py)
        if tz > 0.70:
            continue
        sx = rng.uniform(0.32, 0.72)
        sy = rng.uniform(0.28, 0.62)
        sz = rng.uniform(0.16, 0.34)
        bm_add_beveled_box(
            bm_pebbles,
            (sx, sy, sz),
            center=(px, py, tz + sz * 0.32),
            rot_euler=(0.0, 0.0, rng.uniform(0, 6.28)),
            bevel=0.05,
            taper_top=0.88,
        )

    # Stream bank stepped boulders
    for pts, s_base in ((tm.INLET_STREAM_PTS, 1400), (tm.OUTLET_STREAM_PTS[:4], 1600)):
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            perp = Vector((-(b.y - a.y), b.x - a.x)).normalized()
            for sub in range(3):
                t = (sub + 0.35) / 3.0
                for side in (-1.0, 1.0):
                    p = a.lerp(b, t) + perp * side * rng.uniform(2.0, 3.2)
                    if math.hypot(p.x - 24.5, p.y + 22.5) < 3.8:
                        continue
                    tz = tm.get_terrain_z(p.x, p.y)
                    _add_stepped_roblox_rock(
                        bm_boulders,
                        (p.x, p.y, tz + 0.18),
                        (rng.uniform(0.42, 0.76), rng.uniform(0.38, 0.68), rng.uniform(0.28, 0.52)),
                        rng.uniform(0, 6.28),
                        seed=s_base + i * 11 + sub * 3 + (0 if side < 0 else 1),
                    )

    finalize_bmesh(bm_boulders, "Shoreline_Stepped_Boulders", col, mat=mats["Mossy_Boulder"], smooth_angle_deg=25.0)
    finalize_bmesh(bm_pebbles, "Shoreline_River_Pebbles", col, mat=mats["River_Pebble"], smooth_angle_deg=28.0)


def _build_submerged_aquatic_flora(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build vibrant underwater aquatic flora visible through the crystal-turquoise water."""
    rng = random.Random(3311)
    bm = bmesh.new()

    for idx in range(55):
        ang = rng.uniform(0, 2.0 * math.pi)
        r_mul = rng.uniform(0.45, 0.88)
        px = tm.LAKE_CX + math.cos(ang) * (tm.LAKE_RX * r_mul)
        py = tm.LAKE_CY + math.sin(ang) * (tm.LAKE_RY * r_mul)
        tz = tm.get_terrain_z(px, py)
        if tz > -0.60 or tz < -3.3:
            continue
        for b in range(4):
            bang = (b / 4.0) * 6.28 + rng.uniform(-0.3, 0.3)
            bx = px + math.cos(bang) * 0.16
            by = py + math.sin(bang) * 0.16
            h = min(0.80, max(0.32, (-tz - 0.2) * 0.45))
            bm_add_beveled_box(
                bm,
                (0.11, 0.06, h),
                center=(bx, by, tz + h * 0.45),
                rot_euler=(rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), bang),
                bevel=0.02,
            )

    finalize_bmesh(bm, "Underwater_Aquatic_Flora", col, mat=mats["Reed_Green"], smooth_angle_deg=35.0)
