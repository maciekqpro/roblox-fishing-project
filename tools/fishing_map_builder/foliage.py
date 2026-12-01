"""Vibrant, chunky stylized Roblox trees, colorful bushes, flower patches, and lake flora (ZERO 3D grass!)."""

import math
import random
import bpy
import bmesh
from mathutils import Vector

from core import (
    finalize_bmesh,
    bm_add_beveled_box,
    bm_add_tapered_cyl,
    bm_add_tube_path,
    get_col,
)
import terrain_math as tm


def _create_chunky_roblox_pine(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    height: float,
    tiers: int,
    base_width: float,
    seed: int,
) -> bpy.types.Object:
    """
    Create a bright, chunky, beveled layered Roblox evergreen tree (NO dark pointy cones!).
    Uses rotated overlapping beveled star/octagonal foliage tiers with crisp stud highlights.
    """
    rng = random.Random(seed)
    bm = bmesh.new()

    # Warm saturated cedar trunk + chunky root base blocks (mat_index = 0)
    trunk_h = height * 0.42
    bm_add_beveled_box(
        bm,
        (base_width * 0.28, base_width * 0.28, trunk_h),
        center=(0.0, 0.0, trunk_h * 0.48),
        bevel=0.06,
        taper_top=0.78,
        mat_index=0,
    )
    for k in range(2):
        bm_add_beveled_box(
            bm,
            (base_width * 0.46 if k == 0 else base_width * 0.22, base_width * 0.22 if k == 0 else base_width * 0.46, 0.36),
            center=(0.0, 0.0, 0.16),
            bevel=0.05,
            mat_index=0,
        )

    # Chunky beveled overlapping star-tiers (2 crossed 45-deg beveled tapered blocks per tier!)
    z0 = height * 0.22
    span_z = height - z0
    for t in range(tiers):
        u = t / max(1, tiers - 1)
        w = base_width * tm.lerp(1.0, 0.36, u ** 0.92)
        th = (span_z / tiers) * 1.38
        zc = z0 + u * (span_z * 0.78) + th * 0.35
        tilt_x = rng.uniform(-0.045, 0.045)
        tilt_y = rng.uniform(-0.045, 0.045)
        yaw_base = t * 0.38 + rng.uniform(-0.08, 0.08)
        mi = 1 if (t % 2 == 0) else 2

        for cross in (0.0, math.pi * 0.25):
            bm_add_beveled_box(
                bm,
                (w, w, th),
                center=(0.0, 0.0, zc),
                rot_euler=(tilt_x, tilt_y, yaw_base + cross),
                bevel=min(0.18, w * 0.14),
                taper_top=0.52 if t < tiers - 1 else 0.32,
                mat_index=mi,
            )

    obj = finalize_bmesh(bm, name, col, mat=mats["Tree_Bark"], smooth_angle_deg=28.0)
    obj.data.materials.append(mats["Pine_Deep"])
    obj.data.materials.append(mats["Pine_Bright"])
    return obj


def _create_chunky_roblox_broadleaf(
    name: str,
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    height: float,
    canopy_r: float,
    seed: int,
) -> bpy.types.Object:
    """Create a joyful, chunky beveled cloud-block Roblox broadleaf tree with sunlit lime canopy."""
    rng = random.Random(seed)
    bm = bmesh.new()

    # Chunky beveled trunk + 3 sturdy angled Roblox limbs (mat_index = 0)
    trunk_h = height * 0.46
    bm_add_beveled_box(
        bm,
        (canopy_r * 0.34, canopy_r * 0.34, trunk_h),
        center=(0.0, 0.0, trunk_h * 0.48),
        rot_euler=(0.03, -0.02, 0.2),
        bevel=0.07,
        taper_top=0.80,
        mat_index=0,
    )

    limb_tops = [Vector((0.0, 0.0, trunk_h + canopy_r * 0.45))]
    for b in range(3):
        a = (2.0 * math.pi * b / 3.0) + 0.4
        mid = Vector((math.cos(a) * canopy_r * 0.32, math.sin(a) * canopy_r * 0.32, trunk_h + canopy_r * 0.12))
        tip = Vector((math.cos(a) * canopy_r * 0.62, math.sin(a) * canopy_r * 0.62, trunk_h + canopy_r * 0.34))
        limb_tops.append(tip)
        bm_add_beveled_box(
            bm,
            (canopy_r * 0.18, canopy_r * 0.18, canopy_r * 0.72),
            center=mid,
            rot_euler=(math.sin(a) * -0.52, math.cos(a) * 0.52, a),
            bevel=0.04,
            mat_index=0,
        )

    # 8 overlapping chunky beveled Roblox foliage blocks!
    blocks = [
        (limb_tops[0] + Vector((0, 0, canopy_r * 0.26)), (canopy_r * 1.18, canopy_r * 1.14, canopy_r * 0.88), 1),
        (limb_tops[0] + Vector((0.35, 0.25, 0.52)), (canopy_r * 0.82, canopy_r * 0.80, canopy_r * 0.65), 2),
    ]
    for idx, tip in enumerate(limb_tops[1:]):
        blocks.append((tip, (canopy_r * 0.98, canopy_r * 0.94, canopy_r * 0.76), 2 if idx % 2 == 0 else 1))
        blocks.append((tip + Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), canopy_r * 0.28)), (canopy_r * 0.72, canopy_r * 0.70, canopy_r * 0.58), 1))

    for idx, (bc, bsz, mi) in enumerate(blocks):
        bm_add_beveled_box(
            bm,
            bsz,
            center=bc,
            rot_euler=(rng.uniform(-0.10, 0.10), rng.uniform(-0.10, 0.10), rng.uniform(0, 3.14)),
            bevel=min(bsz) * 0.24,
            taper_top=0.92,
            mat_index=mi,
        )

    obj = finalize_bmesh(bm, name, col, mat=mats["Tree_Bark"], smooth_angle_deg=32.0)
    obj.data.materials.append(mats["Broadleaf_A"])
    obj.data.materials.append(mats["Broadleaf_B"])
    return obj


def _spawn_tree_instances(col: bpy.types.Collection, pine_protos: list[bpy.types.Object], broad_protos: list[bpy.types.Object]):
    """Place chunky bright Roblox pines and broadleaf trees cleanly around perimeter hills & village."""
    rng = random.Random(4242)

    def can_place_tree(x: float, y: float) -> bool:
        if tm.lake_norm_radius(x, y) < 1.25:
            return False
        if tm.inlet_stream_dist(x, y) < 4.2 and y > 10.0:
            return False
        if tm.outlet_stream_dist(x, y) < 5.2 and y < -10.0:
            return False
        if tm.upper_stream_dist(x, y) < 4.2 and x > 18.0 and y > 12.0:
            return False
        if tm.path_dist(x, y) < 3.5:
            return False
        if tm.dist_to_polyline_2d(x, y, tm.RUINS_STEP_PATH) < 3.6:
            return False
        for cx, cy, rx, ry in tm.BUILDING_PADS:
            if math.hypot(x - cx, y - cy) < max(rx, ry) + 2.5:
                return False
        if 25.0 <= x <= 41.0 and 5.0 <= y <= 18.0:
            return False
        if math.hypot(x - 18.5, y - 15.5) < 7.5:
            return False
        if math.hypot(x - tm.SKYLIGHT_POS.x, y - tm.SKYLIGHT_POS.y) < 5.5:
            return False
        # Keep main overview & closeup camera sightlines unobstructed
        if -30.0 <= x <= -8.0 and -66.0 <= y <= -30.0:
            return False
        tz = tm.get_terrain_z(x, y)
        if tz < 0.7 or tz > 16.5:
            return False
        if tm.get_terrain_normal(x, y).z < 0.70:
            return False
        return True

    hero_broadleaf = [
        (-28.0, 26.5, 1.05), (-13.5, 29.0, 0.95), (-4.0, 27.5, 1.10),
        (5.5, 27.0, 1.15), (11.5, 33.0, 1.05), (42.5, -2.5, 1.05),
        (43.5, 12.5, 0.95), (-42.0, -3.5, 1.12), (-36.5, -28.5, 1.05),
        (18.5, -35.5, 1.12), (45.0, -14.0, 1.05), (-35.5, 21.5, 0.92),
    ]
    placed_trees: list[Vector] = []

    for idx, (x, y, sc) in enumerate(hero_broadleaf):
        if not can_place_tree(x, y):
            continue
        proto = broad_protos[idx % len(broad_protos)]
        ob = bpy.data.objects.new(f"Tree_Broadleaf_{idx:02d}", proto.data)
        ob.location = (x, y, tm.get_terrain_z(x, y) - 0.08)
        ob.rotation_euler = (0.0, 0.0, rng.uniform(0, 6.28))
        ob.scale = (sc, sc, sc * rng.uniform(0.95, 1.08))
        col.objects.link(ob)
        placed_trees.append(Vector((x, y)))

    pine_candidates = [
        (-42, 19), (-37, 25), (-31, 29), (-25, 31), (-20, 34), (-16, 36),
        (-48, 34), (-54, 24), (-44, 38), (-55, 10), (-54, -8),
        (-45, 12), (-46, 4), (-44, -12), (-42, -20), (-39, -25),
        (-46, -29), (-42, -35), (-36, -39), (-31, -43), (-5, -43),
        (6, -42), (14, -40), (36, -38), (44, -29), (47, -21),
        (52, 16), (56, 4), (54, -10), (50, -28),
        (-9, 32), (-2, 35), (3, 38), (9, 39), (15, 36), (20, 39),
        (26, 28), (37, 22), (43, 19), (47, 5), (48, -6),
    ]
    for _ in range(140):
        a = rng.uniform(0, 6.283)
        r = rng.uniform(36.0, 58.0)
        pine_candidates.append((math.cos(a) * r, math.sin(a) * r))

    p_idx = 0
    for px, py in pine_candidates:
        if p_idx >= 78:
            break
        px, py = float(px), float(py)
        if not can_place_tree(px, py):
            continue
        if any(math.hypot(px - q.x, py - q.y) < 5.0 for q in placed_trees):
            continue
        proto = pine_protos[p_idx % len(pine_protos)]
        sc = rng.uniform(0.86, 1.22)
        ob = bpy.data.objects.new(f"Tree_Pine_{p_idx:02d}", proto.data)
        ob.location = (px, py, tm.get_terrain_z(px, py) - 0.08)
        ob.rotation_euler = (0.0, 0.0, rng.uniform(0, 6.28))
        ob.scale = (sc, sc, sc * rng.uniform(0.94, 1.12))
        col.objects.link(ob)
        placed_trees.append(Vector((px, py)))
        p_idx += 1


def _build_chunky_bushes_flowers_stumps_mushrooms(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build bright chunky Roblox bushes, crisp flower pops, fallen log, stumps, and mushrooms."""
    rng = random.Random(6677)
    bm_bush = bmesh.new()
    bm_fl = {k: bmesh.new() for k in ("Flower_Pink", "Flower_Yellow", "Flower_Blue", "Flower_Purple", "Flower_White")}

    def add_chunky_blossom_bush(pos: Vector, rad: float, seed: int):
        r_loc = random.Random(seed)
        # 3 overlapping beveled emerald Roblox bush cubes
        for k in range(3):
            a = k * 2.1 + r_loc.uniform(-0.3, 0.3)
            off = Vector((math.cos(a) * rad * 0.32, math.sin(a) * rad * 0.32, rad * 0.38))
            s = rad * r_loc.uniform(1.15, 1.45)
            bm_add_beveled_box(
                bm_bush,
                (s, s * 0.94, s * 0.78),
                center=pos + off,
                rot_euler=(r_loc.uniform(-0.08, 0.08), r_loc.uniform(-0.08, 0.08), r_loc.uniform(0, 3.14)),
                bevel=s * 0.24,
            )
        fl_keys = list(bm_fl.keys())
        bm_target = bm_fl[fl_keys[seed % len(fl_keys)]]
        for k in range(10):
            a = r_loc.uniform(0, 6.28)
            elev = r_loc.uniform(0.35, 1.15)
            bp = pos + Vector((math.cos(a) * rad * 0.74 * math.cos(elev), math.sin(a) * rad * 0.74 * math.cos(elev), rad * (0.42 + 0.48 * math.sin(elev))))
            bm_add_beveled_box(bm_target, (0.15, 0.15, 0.09), center=bp, rot_euler=(0, 0, a), bevel=0.03)

    bush_spots = [
        (-33.5, 8.2, 0.85), (-27.8, 10.2, 0.80), (-19.0, 12.2, 0.88),
        (-36.2, 2.5, 0.92), (-32.0, -5.5, 0.95), (-29.5, -14.5, 0.90),
        (-25.0, -23.0, 1.02), (-21.0, -28.0, 0.98), (-15.5, -29.5, 0.92),
        (-8.5, -31.5, 0.95), (-1.5, -31.0, 0.90), (5.5, -31.5, 0.98),
        (13.5, -29.5, 0.95), (29.5, -20.5, 0.92), (35.5, -15.5, 0.95),
        (39.0, -10.5, 0.90), (32.5, -6.5, 0.85), (12.0, 23.5, 0.92),
        (1.0, 24.5, 0.90), (-7.0, 24.5, 0.88), (28.5, 16.5, 0.88),
        (37.5, 16.0, 0.90), (35.5, 8.0, 0.82), (-31.0, -21.5, 1.00),
        (-34.5, -18.0, 0.95), (-26.5, -26.5, 0.90), (22.0, -28.5, 0.88),
    ]
    for idx, (bx, by, br) in enumerate(bush_spots):
        tz = tm.get_terrain_z(bx, by)
        add_chunky_blossom_bush(Vector((bx, by, tz)), br, seed=800 + idx)

    # Clean, crisp stylized Roblox flower patches (NO grass blades — just joyful bright flower pops!)
    fl_keys = list(bm_fl.keys())
    for idx in range(95):
        a = rng.uniform(0, 6.283)
        r = rng.uniform(22.0, 46.0)
        px = math.cos(a) * r
        py = math.sin(a) * r
        if tm.lake_norm_radius(px, py) < 1.22 or tm.path_dist(px, py) < 1.8:
            continue
        if tm.inlet_stream_dist(px, py) < 3.5 or tm.outlet_stream_dist(px, py) < 4.2:
            continue
        tz = tm.get_terrain_z(px, py)
        if tz < 0.65 or tz > 13.0 or tm.get_terrain_normal(px, py).z < 0.82:
            continue
        m_key = fl_keys[idx % len(fl_keys)]
        # Small bright green stud base pad + 3 crisp flower blossoms
        bm_add_beveled_box(bm_bush, (0.52, 0.52, 0.10), center=(px, py, tz + 0.03), rot_euler=(0, 0, idx * 0.5), bevel=0.03)
        for sub in range(3):
            sa = sub * 2.1 + idx
            fp = Vector((px + math.cos(sa) * 0.16, py + math.sin(sa) * 0.16, tz + 0.14))
            bm_add_beveled_box(bm_fl[m_key], (0.18, 0.18, 0.10), center=fp, rot_euler=(0, 0, sa), bevel=0.035)

    finalize_bmesh(bm_bush, "Foliage_Chunky_Blossom_Bushes", col, mat=mats["Bush_Green"], smooth_angle_deg=30.0)
    for k, bm_f in bm_fl.items():
        if len(bm_f.verts) > 0:
            finalize_bmesh(bm_f, f"Foliage_{k}", col, mat=mats[k], smooth_angle_deg=35.0)
        else:
            bm_f.free()

    # Fallen Log + 6 Tree Stumps + Spotted Mushrooms
    bm_stump = bmesh.new()
    bm_moss = bmesh.new()
    log_pos = Vector((-21.0, 10.6, tm.get_terrain_z(-21.0, 10.6)))
    log_yaw = math.radians(52)
    log_dir = Vector((-math.sin(log_yaw), math.cos(log_yaw), 0.0))
    bm_add_beveled_box(bm_stump, (0.72, 2.75, 0.68), center=log_pos + Vector((0, 0, 0.30)), rot_euler=(0.0, 0.0, log_yaw), bevel=0.16)
    for m_off in (-0.65, 0.15, 0.78):
        bm_add_beveled_box(bm_moss, (0.56, 0.58, 0.18), center=log_pos + log_dir * m_off + Vector((0, 0, 0.66)), rot_euler=(0, 0, log_yaw), bevel=0.06)

    stump_spots = [(-22.8, 9.6), (-33.8, 6.2), (-29.8, -19.5), (14.5, -26.5), (34.2, -9.2), (3.5, 22.8)]
    for idx, (sx, sy) in enumerate(stump_spots):
        sz = tm.get_terrain_z(sx, sy)
        h = rng.uniform(0.55, 0.80)
        bm_add_beveled_box(bm_stump, (0.78, 0.78, h), center=(sx, sy, sz + h * 0.45), rot_euler=(0, 0, idx * 0.4), bevel=0.14, taper_top=0.86)

    finalize_bmesh(bm_stump, "Foliage_Stumps_FallenLog", col, mat=mats["Tree_Bark"], smooth_angle_deg=30.0)
    finalize_bmesh(bm_moss, "Foliage_Log_MossPatch", col, mat=mats["Cliff_MossCap"], smooth_angle_deg=30.0)

    bm_m_red = bmesh.new()
    bm_m_stem = bmesh.new()
    mush_spots = [
        (-23.2, 9.2), (-33.4, 5.8), (-28.5, -21.0), (-20.0, -25.5),
        (36.2, -7.8), (37.0, 2.0), (28.5, 8.5), (-35.0, 12.2),
        (11.5, -26.8), (-12.5, -27.5),
    ]
    for idx, (mx, my) in enumerate(mush_spots):
        mz = tm.get_terrain_z(mx, my)
        for m in range(3):
            ox, oy = rng.uniform(-0.34, 0.34), rng.uniform(-0.34, 0.34)
            sc = rng.uniform(0.85, 1.40)
            h = 0.22 * sc
            r_cap = 0.28 * sc
            p = Vector((mx + ox, my + oy, mz))
            bm_add_beveled_box(bm_m_stem, (0.10 * sc, 0.10 * sc, h), center=p + Vector((0, 0, h * 0.5)), bevel=0.02)
            bm_add_beveled_box(bm_m_red, (r_cap, r_cap, r_cap * 0.55), center=p + Vector((0, 0, h + r_cap * 0.24)), bevel=0.06, taper_top=0.75)
            bm_add_beveled_box(bm_m_stem, (0.07 * sc, 0.07 * sc, 0.03 * sc), center=p + Vector((0, 0, h + r_cap * 0.52)), bevel=0.01)

    finalize_bmesh(bm_m_red, "Foliage_Mushrooms_Caps", col, mat=mats["Mushroom_Red"], smooth_angle_deg=32.0)
    finalize_bmesh(bm_m_stem, "Foliage_Mushrooms_StemsSpots", col, mat=mats["Mushroom_Stem"], smooth_angle_deg=32.0)


def _build_lake_flora_and_cliff_vines(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build bright studded lily pads, pink/white lotuses, reeds, cattails, and chunky cliff vines."""
    rng = random.Random(7182)
    bm_pads = bmesh.new()
    bm_lotus_w = bmesh.new()
    bm_lotus_p = bmesh.new()
    bm_reeds = bmesh.new()
    bm_cattail = bmesh.new()

    dock_centers = [(-21.5, 4.0), (-14.5, -14.5), (19.0, -10.5)]

    def near_dock(px, py):
        return any(math.hypot(px - dx, py - dy) < 4.5 for dx, dy in dock_centers)

    lily_angles = [0.22, 0.72, 1.48, 1.88, 2.35, 3.05, 3.72, 4.25, 4.92, 5.45, 5.88]
    for idx, ang in enumerate(lily_angles):
        cx = tm.LAKE_CX + math.cos(ang) * (tm.LAKE_RX * rng.uniform(0.76, 0.88))
        cy = tm.LAKE_CY + math.sin(ang) * (tm.LAKE_RY * rng.uniform(0.76, 0.88))
        if near_dock(cx, cy) or math.hypot(cx - 17.5, cy - 14.5) < 4.8:
            continue
        for k in range(rng.randint(3, 5)):
            px = cx + rng.uniform(-1.3, 1.3)
            py = cy + rng.uniform(-1.3, 1.3)
            if tm.get_terrain_z(px, py) > -0.22:
                continue
            rad = rng.uniform(0.30, 0.48)
            rot_a = rng.uniform(0, 6.28)
            c_v = bm_pads.verts.new((px, py, 0.025))
            ring = []
            for s in range(11):
                a = rot_a + (s / 11.0) * (2.0 * math.pi * 0.88)
                ring.append(bm_pads.verts.new((px + math.cos(a) * rad, py + math.sin(a) * rad, 0.028)))
            for s in range(10):
                bm_pads.faces.new((c_v, ring[s], ring[s + 1]))

            if k == 0 or (idx % 2 == 0 and k == 2):
                target_l = bm_lotus_w if (idx + k) % 2 == 0 else bm_lotus_p
                for pet in range(6):
                    pa = pet * (math.pi / 3.0) + rot_a
                    bm_add_beveled_box(
                        target_l,
                        (0.16, 0.10, 0.05),
                        center=(px + math.cos(pa) * 0.09, py + math.sin(pa) * 0.09, 0.075),
                        rot_euler=(0.0, -0.45, pa),
                        bevel=0.015,
                    )

    for idx in range(26):
        ang = (2.0 * math.pi * idx / 26.0) + rng.uniform(-0.08, 0.08)
        cx = tm.LAKE_CX + math.cos(ang) * (tm.LAKE_RX * rng.uniform(0.92, 1.03))
        cy = tm.LAKE_CY + math.sin(ang) * (tm.LAKE_RY * rng.uniform(0.92, 1.03))
        if near_dock(cx, cy) or math.hypot(cx - 17.5, cy - 14.5) < 4.6:
            continue
        tz = tm.get_terrain_z(cx, cy)
        if tz < -1.1 or tz > 0.55:
            continue
        for b in range(6):
            ba = rng.uniform(0, 6.28)
            bx = cx + rng.uniform(-0.45, 0.45)
            by = cy + rng.uniform(-0.45, 0.45)
            h = rng.uniform(1.0, 1.65)
            bm_add_beveled_box(
                bm_reeds,
                (0.07, 0.07, h),
                center=(bx, by, tz + h * 0.45),
                rot_euler=(rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), ba),
                bevel=0.015,
            )
            if b < 2:
                bm_add_beveled_box(bm_cattail, (0.11, 0.11, 0.30), center=(bx, by, tz + h * 0.85), bevel=0.03)

    finalize_bmesh(bm_pads, "Lake_LilyPads", col, mat=mats["LilyPad"], smooth_angle_deg=45.0)
    finalize_bmesh(bm_lotus_w, "Lake_Lotus_White", col, mat=mats["Flower_White"], smooth_angle_deg=35.0)
    finalize_bmesh(bm_lotus_p, "Lake_Lotus_Pink", col, mat=mats["Lotus_Pink"], smooth_angle_deg=35.0)
    finalize_bmesh(bm_reeds, "Lake_Bank_Reeds", col, mat=mats["Reed_Green"], smooth_angle_deg=35.0)
    finalize_bmesh(bm_cattail, "Lake_Bank_Cattails", col, mat=mats["Cattail_Brown"], smooth_angle_deg=35.0)

    # Chunky Roblox Blocky Hanging Vines on Stepped Cliffs
    bm_vines = bmesh.new()
    vine_tops = [
        (-8.5, 20.6, 11.4), (-3.5, 20.2, 11.9), (2.2, 20.0, 11.9),
        (8.2, 19.9, 11.8), (12.8, 19.4, 12.0), (22.2, 9.5, 11.8),
        (29.2, 2.5, 11.8), (34.2, 2.6, 11.8),
    ]
    for idx, (vx, vy, vz) in enumerate(vine_tops):
        n_blocks = rng.randint(4, 6)
        for s in range(n_blocks):
            bm_add_beveled_box(
                bm_vines,
                (0.34, 0.28, 0.46),
                center=(vx + 0.14 * math.sin(s + idx), vy, vz - s * 0.48),
                rot_euler=(0, 0, s * 0.3),
                bevel=0.07,
            )
    finalize_bmesh(bm_vines, "Cliffs_Hanging_Vines", col, mat=mats["Bush_Green"], smooth_angle_deg=30.0)


def build_foliage(mats: dict[str, bpy.types.Material], terrain_obj: bpy.types.Object):
    """Build chunky vibrant Roblox trees, blossom bushes, flower pops, and lake flora (NO 3D grass!)."""
    col = get_col("06_Foliage_Trees_Grass")
    proto_col = get_col("_Prototypes")

    pine_protos = [
        _create_chunky_roblox_pine("_Proto_Pine_Tall", proto_col, mats, height=11.4, tiers=5, base_width=4.2, seed=101),
        _create_chunky_roblox_pine("_Proto_Pine_Medium", proto_col, mats, height=9.2, tiers=4, base_width=3.7, seed=202),
        _create_chunky_roblox_pine("_Proto_Pine_Stout", proto_col, mats, height=7.8, tiers=4, base_width=3.9, seed=303),
    ]
    broad_protos = [
        _create_chunky_roblox_broadleaf("_Proto_Broadleaf_Lush", proto_col, mats, height=8.2, canopy_r=2.5, seed=404),
        _create_chunky_roblox_broadleaf("_Proto_Broadleaf_Spreading", proto_col, mats, height=7.2, canopy_r=2.7, seed=505),
    ]
    _spawn_tree_instances(col, pine_protos, broad_protos)

    _build_chunky_bushes_flowers_stumps_mushrooms(col, mats)
    _build_lake_flora_and_cliff_vines(col, mats)
