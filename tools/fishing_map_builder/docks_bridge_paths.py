"""Three wooden fishing docks, arched wooden footbridge, 3D cobblestone paths, and rustic fences."""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

from core import (
    finalize_bmesh,
    bm_add_beveled_box,
    bm_add_faceted_rock,
    bm_add_tapered_cyl,
    bm_add_tube_path,
    bm_add_catenary_rope,
    get_col,
)
import terrain_math as tm
from village import _add_crate, _add_barrel, _add_string_lights


def _build_single_dock(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    name: str,
    shore_pos_2d: Vector,
    yaw_rad: float,
    length: float,
    width: float,
    has_string_lights: bool,
    seed: int,
):
    """Build a detailed individual-plank cedar fishing dock extending from shore_pos_2d along +X rotated by yaw_rad."""
    rng = random.Random(seed)
    deck_z = 0.56
    xf = Matrix.Translation(Vector((shore_pos_2d.x, shore_pos_2d.y, 0.0))) @ Euler((0, 0, yaw_rad), "XYZ").to_matrix().to_4x4()

    def emit(bm, sub, mat):
        bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
        return finalize_bmesh(bm, f"{name}_{sub}", col, mat=mat, smooth_angle_deg=35.0)

    bm_plank = bmesh.new()
    bm_beam = bmesh.new()
    bm_rope = bmesh.new()
    bm_iron = bmesh.new()

    # Longitudinal stringer beams + cross-bearers
    for sy in (-width * 0.38, 0.0, width * 0.38):
        bm_add_beveled_box(bm_beam, (length, 0.18, 0.22), center=(length * 0.5, sy, deck_z - 0.16), bevel=0.02)

    # Pilings driven deep into lakebed (Z = -3.8m up to deck + mooring top)
    n_bents = 4
    pole_tops = []
    for i in range(n_bents):
        lx = 0.4 + (i / (n_bents - 1)) * (length - 0.75)
        for side_idx, sy in enumerate((-width * 0.46, width * 0.46)):
            is_end_pole = (i == n_bents - 1) or (i == 1 and has_string_lights)
            top_z = (deck_z + 2.15) if (has_string_lights and i in (1, n_bents - 1)) else (deck_z + 0.85 if i in (0, n_bents - 1) else deck_z + 0.04)
            bot_z = -3.8
            h = top_z - bot_z
            bm_add_tapered_cyl(bm_beam, 0.14, 0.125, h, segments=10, center=(lx, sy, bot_z + h * 0.5), bevel_caps=0.02)
            if has_string_lights and i in (1, n_bents - 1):
                pole_tops.append(xf @ Vector((lx, sy, top_z - 0.08)))
            # Helical coiled rope around front mooring bollards
            if i == n_bents - 1:
                r_pts = []
                for k in range(24):
                    a = k * math.pi * 0.45
                    z_r = deck_z + 0.18 + (k / 24.0) * 0.26
                    r_pts.append(Vector((lx + math.cos(a) * 0.15, sy + math.sin(a) * 0.15, z_r)))
                bm_add_tube_path(bm_rope, r_pts, 0.028, segments=5)

    # Individual beveled wooden deck planks across width with slight randomness
    n_planks = int(length / 0.33)
    plank_step = length / n_planks
    for i in range(n_planks):
        lx = (i + 0.5) * plank_step
        pw = plank_step * 0.90
        bm_add_beveled_box(
            bm_plank,
            (pw, width + rng.uniform(-0.04, 0.05), 0.095),
            center=(lx, rng.uniform(-0.02, 0.02), deck_z + rng.uniform(-0.008, 0.008)),
            rot_euler=(rng.uniform(-0.01, 0.01), 0.0, rng.uniform(-0.015, 0.015)),
            bevel=0.014,
        )

    # Partial side wooden railings along shore half of dock
    for sy in (-width * 0.46, width * 0.46):
        bm_add_beveled_box(bm_beam, (length * 0.42, 0.10, 0.10), center=(length * 0.24, sy, deck_z + 0.78), bevel=0.015)

    # Shore transition ramp plank apron onto beach
    bm_add_beveled_box(bm_plank, (1.4, width * 0.92, 0.10), center=(-0.55, 0.0, deck_z - 0.14), rot_euler=(0, -0.22, 0), bevel=0.015)

    # Cozy dock props tucked neatly near edge so center fishing lane stays clear
    _add_crate(bm_plank, Vector((length * 0.35, -width * 0.32, deck_z + 0.045)), size=0.52, yaw=0.22)
    _add_barrel(bm_plank, bm_iron, Vector((length * 0.72, width * 0.32, deck_z + 0.045)), scale=0.82)
    # Fishing bucket near tip
    bm_add_tapered_cyl(bm_plank, 0.16, 0.20, 0.34, segments=10, center=(length * 0.85, -width * 0.30, deck_z + 0.22), bevel_caps=0.01)
    # Coiled deck rope
    d_rope = []
    for k in range(32):
        t = k / 31.0
        a = t * 5.0 * math.pi
        rad = 0.10 + 0.14 * (1.0 - t * 0.35)
        d_rope.append(Vector((length * 0.80 + math.cos(a) * rad, -width * 0.18 + math.sin(a) * rad, deck_z + 0.07)))
    bm_add_tube_path(bm_rope, d_rope, 0.024, segments=5)

    emit(bm_plank, "Planks", mats["Wood_Cedar"])
    emit(bm_beam, "Timbers", mats["Wood_DarkTrim"])
    emit(bm_rope, "Ropes", mats["Rope"])
    emit(bm_iron, "Hardware", mats["Iron_Dark"])

    # Warm-white string lights suspended between the tall dock poles (matching Reference 1 & 2)
    if has_string_lights and len(pole_tops) == 4:
        # pole_tops: [0]=mid_L, [1]=mid_R, [2]=tip_L, [3]=tip_R
        warm_pal = ["Bulb_Warm"]
        _add_string_lights(col, mats, pole_tops[0], pole_tops[2], sag=0.35, n_bulbs=6, palette=warm_pal, name=f"{name}_Lights_L", add_point_light=True, light_energy=150.0)
        _add_string_lights(col, mats, pole_tops[1], pole_tops[3], sag=0.35, n_bulbs=6, palette=warm_pal, name=f"{name}_Lights_R", add_point_light=True, light_energy=150.0)


def _build_arched_bridge(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build the arched wooden footbridge over the bottom-right outlet stream at (24.5, -22.5)."""
    center = Vector((24.5, -22.5, 0.0))
    # Span across outlet stream (stream flows SE at ~-40 deg, so bridge runs NE at +45 deg)
    yaw = math.radians(45.0)
    xf = Matrix.Translation(center) @ Euler((0, 0, yaw), "XYZ").to_matrix().to_4x4()

    span = 8.6
    width = 3.0
    arch_rise = 1.15
    base_z = 0.65

    def arch_z(lx: float) -> float:
        u = lx / (span * 0.5)
        return base_z + arch_rise * max(0.0, 1.0 - u * u)

    bm_stone = bmesh.new()
    bm_plank = bmesh.new()
    bm_beam = bmesh.new()
    bm_rope = bmesh.new()

    # Mossy faceted stone abutments on both banks
    for side in (-1.0, 1.0):
        ax = side * (span * 0.5 + 0.35)
        for sy in (-1.05, 1.05):
            bm_add_faceted_rock(
                bm_stone,
                (1.15, 0.95, 1.05),
                center=(ax, sy, 0.18),
                rot_euler=(0, 0, side * 0.3),
                seed=700 + int(side * 10 + sy),
                subdiv=2,
                flatten_top=0.45,
                chisel=0.28,
            )

    # Curved deck planks (24 individual beveled planks following the parabolic arch)
    rng = random.Random(7788)
    n_planks = 24
    for i in range(n_planks):
        u = (i + 0.5) / n_planks
        lx = -span * 0.5 + u * span
        lz = arch_z(lx)
        slope = -2.0 * arch_rise * (lx / ((span * 0.5) ** 2))
        pitch = -math.atan(slope)
        bm_add_beveled_box(
            bm_plank,
            (span / n_planks * 0.88, width + rng.uniform(-0.03, 0.03), 0.10),
            center=(lx, 0.0, lz),
            rot_euler=(0.0, pitch, rng.uniform(-0.012, 0.012)),
            bevel=0.015,
        )

    # Twin arched stringer beams + side posts & curved handrails + sagging mid-ropes
    for sy in (-width * 0.46, width * 0.46):
        stringer_pts = []
        hand_pts = []
        post_xs = [-span * 0.46, -span * 0.23, 0.0, span * 0.23, span * 0.46]
        for s in range(17):
            lx = -span * 0.5 + (s / 16.0) * span
            lz = arch_z(lx)
            stringer_pts.append(Vector((lx, sy, lz - 0.16)))
            hand_pts.append(Vector((lx, sy, lz + 0.94)))
        bm_add_tube_path(bm_beam, stringer_pts, 0.12, segments=6)
        bm_add_tube_path(bm_beam, hand_pts, 0.07, segments=8)

        for k, px in enumerate(post_xs):
            pz = arch_z(px)
            bm_add_beveled_box(bm_beam, (0.16, 0.16, 1.18), center=(px, sy, pz + 0.48), bevel=0.02)
            bm_add_beveled_box(bm_beam, (0.22, 0.22, 0.08), center=(px, sy, pz + 1.10), bevel=0.015)
            if k < len(post_xs) - 1:
                nx = post_xs[k + 1]
                nz = arch_z(nx)
                bm_add_catenary_rope(bm_rope, Vector((px, sy, pz + 0.52)), Vector((nx, sy, nz + 0.52)), sag=0.14, radius=0.028, steps=8)

    for bm, sub, mat in (
        (bm_stone, "Abutments", mats["Mossy_Boulder"]),
        (bm_plank, "Planks", mats["Wood_Cedar"]),
        (bm_beam, "Rails_Timbers", mats["Wood_DarkTrim"]),
        (bm_rope, "Ropes", mats["Rope"]),
    ):
        bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
        finalize_bmesh(bm, f"Bridge_Outlet_{sub}", col, mat=mat, smooth_angle_deg=35.0)


def _build_cobblestone_paths_and_fences(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Lay ~320 individual 3D beveled cobblestone stepping stones & rustic split-rail fences."""
    rng = random.Random(5512)
    bm_stones = bmesh.new()

    polylines = [
        tm.MAIN_PATH_LOOP[:12],
        tm.MAIN_PATH_LOOP[12:],
        *tm.PATH_SPURS,
    ]

    placed: list[Vector] = []
    for poly in polylines:
        for i in range(len(poly) - 1):
            a, b = poly[i], poly[i + 1]
            seg_len = (b - a).length
            n_steps = max(2, int(seg_len / 0.85))
            dvec = (b - a).normalized()
            perp = Vector((-dvec.y, dvec.x))
            for s in range(n_steps):
                t = (s + 0.5) / n_steps
                base_p = a.lerp(b, t)
                # 2 staggered stones across path width
                for lat in (-0.48, 0.48):
                    p = base_p + perp * (lat + rng.uniform(-0.18, 0.18)) + dvec * rng.uniform(-0.14, 0.14)
                    if any((p - q).length < 0.62 for q in placed):
                        continue
                    tz = tm.get_terrain_z(p.x, p.y)
                    if tz < 0.15:
                        continue
                    placed.append(p)
                    nrm = tm.get_terrain_normal(p.x, p.y)
                    q_align = Vector((0, 0, 1)).rotation_difference(nrm)
                    rot_z = Quaternion = Euler((0, 0, rng.uniform(0, 6.28)), "XYZ").to_quaternion()
                    eul = (q_align @ rot_z).to_euler("XYZ")
                    sx = rng.uniform(0.55, 0.92)
                    sy = rng.uniform(0.45, 0.78)
                    sz = 0.14
                    bm_add_beveled_box(
                        bm_stones,
                        (sx, sy, sz),
                        center=(p.x, p.y, tz + 0.025),
                        rot_euler=eul,
                        bevel=0.035,
                        taper_top=0.86,
                    )

    finalize_bmesh(bm_stones, "Path_3D_Cobblestones", col, mat=mats["Cobblestone"], smooth_angle_deg=35.0)

    # Rustic wooden split-rail fences along key path bends (matching Reference 1)
    bm_fence = bmesh.new()
    fence_runs = [
        [Vector((-35.5, 6.8)), Vector((-33.0, 4.0)), Vector((-30.5, 0.5))],
        [Vector((-22.0, -24.5)), Vector((-17.5, -27.5)), Vector((-12.5, -29.0))],
        [Vector((4.0, -29.5)), Vector((9.5, -29.2)), Vector((14.8, -27.8))],
    ]
    for run in fence_runs:
        pts3 = []
        for p2 in run:
            pz = tm.get_terrain_z(p2.x, p2.y)
            pts3.append(Vector((p2.x, p2.y, pz)))
            bm_add_beveled_box(bm_fence, (0.14, 0.14, 1.0), center=(p2.x, p2.y, pz + 0.44), bevel=0.02)
        for i in range(len(pts3) - 1):
            a, b = pts3[i], pts3[i + 1]
            mid = (a + b) * 0.5
            vec = b - a
            yaw = math.atan2(vec.y, vec.x)
            pitch = -math.atan2(vec.z, vec.xy.length)
            for h_off in (0.35, 0.76):
                bm_add_beveled_box(bm_fence, (vec.length + 0.06, 0.08, 0.09), center=(mid.x, mid.y, mid.z + h_off), rot_euler=(0, pitch, yaw), bevel=0.015)

    finalize_bmesh(bm_fence, "Path_Rustic_Wooden_Fences", col, mat=mats["Wood_Cedar"], smooth_angle_deg=35.0)


def build_docks_bridges_paths(mats: dict[str, bpy.types.Material]):
    """Build 3 fishing docks, arched bridge, 3D cobblestones, and rustic fences."""
    col = get_col("05_Docks_Bridges_Paths")

    # 1. West Dock (pointing East/SE into lake)
    _build_single_dock(
        col, mats, "Dock_West",
        shore_pos_2d=Vector((-22.2, 3.8)),
        yaw_rad=math.radians(-12.0),
        length=7.4, width=3.4,
        has_string_lights=False, seed=11,
    )

    # 2. South-West Hero Dock (pointing NE into lake, draped warm string lights)
    _build_single_dock(
        col, mats, "Dock_SouthWest",
        shore_pos_2d=Vector((-16.5, -16.5)),
        yaw_rad=math.radians(42.0),
        length=8.4, width=3.7,
        has_string_lights=True, seed=22,
    )

    # 3. East Dock (pointing WNW into lake, draped warm string lights)
    _build_single_dock(
        col, mats, "Dock_East",
        shore_pos_2d=Vector((21.8, -11.5)),
        yaw_rad=math.radians(156.0),
        length=8.4, width=3.7,
        has_string_lights=True, seed=33,
    )

    # 4. Arched Wooden Footbridge (bottom-right outlet stream)
    _build_arched_bridge(col, mats)

    # 5. 3D Stylized Cobblestone Stepping Slabs & Rustic Fences
    _build_cobblestone_paths_and_fences(col, mats)
