"""Crystal-blue Next-Gen lake, streams, hero waterfall curtains, foam rings, and splash mist."""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler

from core import finalize_bmesh, get_col
import terrain_math as tm
import terrain as terrain_mod


def _build_stream_ribbon(
    bm: bmesh.types.BMesh,
    pts_3d: list[Vector],
    half_widths: list[float],
    subdiv_along: int = 24,
    subdiv_across: int = 4,
    ripple_amp: float = 0.02,
):
    """Build a smooth subdivided water ribbon mesh along a 3D polyline."""
    # Sample uniform-ish along polyline
    sampled_pts = []
    sampled_w = []
    segs = len(pts_3d) - 1
    for i in range(subdiv_along + 1):
        u = (i / subdiv_along) * segs
        idx = min(segs - 1, int(u))
        frac = u - idx
        p = pts_3d[idx].lerp(pts_3d[idx + 1], frac)
        w = tm.lerp(half_widths[idx], half_widths[idx + 1], frac)
        sampled_pts.append(p)
        sampled_w.append(w)

    grid = []
    for i, p in enumerate(sampled_pts):
        if i == 0:
            t = (sampled_pts[1] - sampled_pts[0]).xy.normalized()
        elif i == len(sampled_pts) - 1:
            t = (sampled_pts[-1] - sampled_pts[-2]).xy.normalized()
        else:
            t = (sampled_pts[i + 1] - sampled_pts[i - 1]).xy.normalized()
        perp = Vector((-t.y, t.x, 0.0))
        hw = sampled_w[i]
        row = []
        for j in range(subdiv_across + 1):
            s = (j / subdiv_across) * 2.0 - 1.0
            pos = Vector((p.x + perp.x * hw * s, p.y + perp.y * hw * s, p.z))
            pos.z += ripple_amp * math.sin(i * 0.9 + j * 1.1)
            row.append(bm.verts.new(pos))
        grid.append(row)

    for i in range(len(grid) - 1):
        for j in range(subdiv_across):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))


def build_water_system(mats: dict[str, bpy.types.Material]):
    """Build crystal-blue lake, inlet/outlet streams, hero waterfall, foam rings, and splash mist."""
    col = get_col("01_Water_System")

    # 1. Central Crystal-Blue Lake Surface
    bm_lake = bmesh.new()
    rings = 48
    sectors = 96
    center_v = bm_lake.verts.new((tm.LAKE_CX, tm.LAKE_CY, tm.WATER_Z))

    ring_verts: list[list[bmesh.types.BMVert]] = []
    for r_idx in range(1, rings + 1):
        r_frac = (r_idx / rings) * 1.06  # extend slightly into beach sand edge
        row = []
        for s_idx in range(sectors):
            ang = (2.0 * math.pi * s_idx) / sectors
            # Compute radial distance where lake_norm_radius == r_frac
            dir_x = math.cos(ang) * tm.LAKE_RX
            dir_y = math.sin(ang) * tm.LAKE_RY
            # Iterative solve (3 steps is super accurate since warp varies gently with angle)
            scale = r_frac
            for _ in range(3):
                tx = tm.LAKE_CX + dir_x * scale
                ty = tm.LAKE_CY + dir_y * scale
                cur_r = tm.lake_norm_radius(tx, ty)
                if cur_r > 1e-4:
                    scale *= (r_frac / cur_r)
            wx = tm.LAKE_CX + dir_x * scale
            wy = tm.LAKE_CY + dir_y * scale
            wz = tm.WATER_Z + 0.018 * math.sin(wx * 0.45 + wy * 0.35) * (1.0 - max(0.0, r_frac - 0.85))
            row.append(bm_lake.verts.new((wx, wy, wz)))
        ring_verts.append(row)

    # Inner fan
    for s_idx in range(sectors):
        s_next = (s_idx + 1) % sectors
        bm_lake.faces.new((center_v, ring_verts[0][s_idx], ring_verts[0][s_next]))
    # Quad rings
    for r_idx in range(rings - 1):
        for s_idx in range(sectors):
            s_next = (s_idx + 1) % sectors
            bm_lake.faces.new((
                ring_verts[r_idx][s_idx],
                ring_verts[r_idx + 1][s_idx],
                ring_verts[r_idx + 1][s_next],
                ring_verts[r_idx][s_next],
            ))

    lake_obj = finalize_bmesh(
        bm_lake,
        "Lake_Crystal_Surface",
        col,
        mat=mats["Water_Crystal"],
        smooth_angle_deg=80.0,
        triangulate_ngons=False,
    )

    # Bake WaterDepth vertex color (0.0 at shoreline/boulders -> 1.0 deep lake center)
    l_mesh = lake_obj.data
    w_attr = l_mesh.color_attributes.new(name="WaterDepth", type="FLOAT_COLOR", domain="POINT")
    for i, v in enumerate(l_mesh.vertices):
        tz = tm.get_terrain_z(v.co.x, v.co.y)
        depth_val = max(0.0, min(1.0, (-tz) / 3.6))
        # Also brighten near protruding boulders
        for bx, by, br in terrain_mod.LAKE_BOULDERS:
            if math.hypot(v.co.x - bx, v.co.y - by) < br + 1.4:
                depth_val *= 0.25
        w_attr.data[i].color = (depth_val, depth_val, depth_val, 1.0)
    l_mesh.color_attributes.active_color = w_attr
    l_mesh.update()

    # 2. Inlet Stream (NW forest -> NW cove)
    bm_inlet = bmesh.new()
    inlet_3d = [
        Vector((-24.0, 38.0, 1.05)),
        Vector((-20.5, 30.0, 0.72)),
        Vector((-16.5, 23.0, 0.36)),
        Vector((-13.2, 18.0, 0.14)),
        Vector((-10.5, 13.5, 0.01)),
    ]
    _build_stream_ribbon(bm_inlet, inlet_3d, [1.8, 1.9, 2.0, 2.2, 2.6], subdiv_along=28, subdiv_across=5)
    inlet_obj = finalize_bmesh(bm_inlet, "Stream_Inlet_NW", col, mat=mats["Water_Crystal"], smooth_angle_deg=80.0)
    inlet_attr = inlet_obj.data.color_attributes.new(name="WaterDepth", type="FLOAT_COLOR", domain="POINT")
    for i in range(len(inlet_obj.data.vertices)):
        inlet_attr.data[i].color = (0.18, 0.18, 0.18, 1.0)

    # 3. Outlet River (SE cove -> under arched bridge -> SE exit)
    bm_outlet = bmesh.new()
    outlet_3d = [
        Vector((15.5, -13.5, -0.01)),
        Vector((19.8, -17.4, -0.03)),
        Vector((24.5, -22.5, -0.06)),
        Vector((30.8, -28.4, -0.10)),
        Vector((39.5, -35.8, -0.15)),
        Vector((52.0, -45.5, -0.22)),
        Vector((66.0, -56.0, -0.28)),
    ]
    _build_stream_ribbon(bm_outlet, outlet_3d, [3.6, 3.1, 2.75, 3.0, 3.3, 3.5, 3.8], subdiv_along=44, subdiv_across=6)
    outlet_obj = finalize_bmesh(bm_outlet, "Stream_Outlet_SE", col, mat=mats["Water_Crystal"], smooth_angle_deg=80.0)
    out_attr = outlet_obj.data.color_attributes.new(name="WaterDepth", type="FLOAT_COLOR", domain="POINT")
    for i in range(len(outlet_obj.data.vertices)):
        # Bright aqua edges, deeper azure down center
        col_row = i % 7
        edge_t = abs(col_row / 6.0 - 0.5) * 2.0
        d_val = tm.lerp(0.62, 0.15, edge_t)
        out_attr.data[i].color = (d_val, d_val, d_val, 1.0)

    # 4. Upper Mountain Waterfall Stream (feeding waterfall lip at Z = 12.45m)
    bm_up = bmesh.new()
    up_3d = [
        Vector((34.0, 29.0, 13.75)),
        Vector((28.0, 24.0, 13.15)),
        Vector((23.0, 20.0, 12.68)),
        Vector((19.5, 17.0, 12.45)),
    ]
    _build_stream_ribbon(bm_up, up_3d, [2.1, 2.0, 1.95, 2.1], subdiv_along=20, subdiv_across=4)
    up_obj = finalize_bmesh(bm_up, "Stream_Waterfall_Upper", col, mat=mats["Water_Crystal"], smooth_angle_deg=80.0)
    up_attr = up_obj.data.color_attributes.new(name="WaterDepth", type="FLOAT_COLOR", domain="POINT")
    for i in range(len(up_obj.data.vertices)):
        up_attr.data[i].color = (0.22, 0.22, 0.22, 1.0)

    # 5. Hero Multi-Layered Waterfall Curtain (with clear walkable gap behind!)
    _build_waterfall_curtain_and_mist(col, mats)

    # 6. Stylized Shoreline, Rock & Waterfall Base Foam Rings
    _build_stylized_foam(col, mats)


def _build_waterfall_curtain_and_mist(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build 5 curved overlapping translucent waterfall ribbons + 28 billowing splash mist clouds."""
    lip_center = Vector((19.5, 17.0, 12.45))
    fwd_dir = Vector((-0.68, -0.733, 0.0)).normalized()  # Out into the NE cove
    side_dir = Vector((-fwd_dir.y, fwd_dir.x, 0.0)).normalized()

    # 5 layered curved ribbon sheets: clear walkable tunnel starts right behind lip_center
    layers = [
        # (name, width, forward_throw, forward_offset, z_top, z_bot, amp_wave)
        ("Waterfall_Curtain_Main", 4.3, 2.75, 0.05, 12.48, -0.25, 0.14),
        ("Waterfall_Curtain_Inner", 3.9, 2.45, -0.12, 12.40, -0.25, 0.11),
        ("Waterfall_Curtain_FoamL", 1.8, 2.90, 0.18, 12.42, -0.25, 0.18),
        ("Waterfall_Curtain_FoamR", 1.9, 2.88, 0.16, 12.42, -0.25, 0.16),
        ("Waterfall_Curtain_Crest", 4.4, 2.95, 0.22, 12.50, -0.25, 0.10),
    ]

    for idx, (lname, width, throw, fwd_off, z_top, z_bot, amp_w) in enumerate(layers):
        bm = bmesh.new()
        n_v = 22
        n_u = 14
        lat_shift = -0.9 if idx == 2 else (0.95 if idx == 3 else 0.0)
        grid = []
        for iv in range(n_v + 1):
            v = iv / n_v  # 0 at top lip, 1 at lake splash
            z = tm.lerp(z_top, z_bot, v)
            # Parabolic forward arc so bottom clears the rock cave mouth cleanly
            fwd_dist = fwd_off + throw * (v ** 0.58)
            # Slight flare wider at bottom splash
            cur_half_w = (width * 0.5) * (0.92 + 0.16 * v)
            row = []
            for iu in range(n_u + 1):
                u = (iu / n_u) * 2.0 - 1.0
                # Gentle arched bow across width (centers slightly forward)
                arch_fwd = 0.28 * (1.0 - u * u)
                wave = amp_w * math.sin(u * 4.5 + idx * 1.3 + v * 3.0) * math.sin(v * math.pi)
                pos = (
                    Vector((lip_center.x, lip_center.y, z))
                    + fwd_dir * (fwd_dist + arch_fwd + wave)
                    + side_dir * (u * cur_half_w + lat_shift)
                )
                row.append(bm.verts.new(pos))
            grid.append(row)

        for iv in range(n_v):
            for iu in range(n_u):
                bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))

        finalize_bmesh(bm, lname, col, mat=mats["Waterfall_Ribbon"], smooth_angle_deg=85.0)

    # Billowing stylized 3D splash mist clouds around waterfall impact at ~(17.6, 15.0, 0.35)
    splash_center = Vector((lip_center.x, lip_center.y, 0.45)) + fwd_dir * 2.75
    bm_mist = bmesh.new()
    rng = random.Random(7701)
    for i in range(28):
        u = rng.uniform(-2.6, 2.6)
        f = rng.uniform(-0.7, 1.4)
        z = rng.uniform(0.18, 1.55) * (1.0 - 0.18 * abs(u))
        rad = rng.uniform(0.55, 1.15)
        pos = splash_center + side_dir * u + fwd_dir * f + Vector((0, 0, z))
        ret = bmesh.ops.create_icosphere(bm_mist, subdivisions=2, radius=rad)
        for v in ret["verts"]:
            v.co.x *= rng.uniform(0.9, 1.25)
            v.co.y *= rng.uniform(0.9, 1.25)
            v.co.z *= rng.uniform(0.65, 0.92)
            v.co += pos
    finalize_bmesh(bm_mist, "Waterfall_Splash_Mist", col, mat=mats["Waterfall_Mist"], smooth_angle_deg=85.0)


def _add_foam_ring_strip(bm: bmesh.types.BMesh, pts: list[Vector], widths: list[float], closed: bool = True):
    n = len(pts)
    inner_v = []
    outer_v = []
    for i, p in enumerate(pts):
        p_prev = pts[(i - 1) % n] if closed else pts[max(0, i - 1)]
        p_next = pts[(i + 1) % n] if closed else pts[min(n - 1, i + 1)]
        t = (p_next - p_prev).xy.normalized()
        perp = Vector((-t.y, t.x, 0.0))
        hw = widths[i] * 0.5
        inner_v.append(bm.verts.new(p - perp * hw))
        outer_v.append(bm.verts.new(p + perp * hw))

    count = n if closed else n - 1
    for i in range(count):
        i1 = (i + 1) % n
        bm.faces.new((inner_v[i], outer_v[i], outer_v[i1], inner_v[i1]))


def _build_stylized_foam(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build crisp white shoreline foam band, boulder foam rings, and waterfall splash churn."""
    bm = bmesh.new()

    # 1. Lake shoreline foam band (organic scalloped white foam hugging shoreline at Z = +0.026m)
    sectors = 160
    shore_pts = []
    shore_w = []
    for s in range(sectors):
        ang = (2.0 * math.pi * s) / sectors
        dir_x = math.cos(ang) * tm.LAKE_RX
        dir_y = math.sin(ang) * tm.LAKE_RY
        scale = 0.994
        for _ in range(3):
            tx = tm.LAKE_CX + dir_x * scale
            ty = tm.LAKE_CY + dir_y * scale
            cur_r = tm.lake_norm_radius(tx, ty)
            if cur_r > 1e-4:
                scale *= (0.994 / cur_r)
        wx = tm.LAKE_CX + dir_x * scale
        wy = tm.LAKE_CY + dir_y * scale
        shore_pts.append(Vector((wx, wy, tm.WATER_Z + 0.026)))
        shore_w.append(0.42 + 0.20 * math.sin(ang * 15.0) + 0.10 * math.cos(ang * 23.0))
    _add_foam_ring_strip(bm, shore_pts, shore_w, closed=True)

    # 2. Tight organic white foam collars hugging protruding boulders (no wide floating circles!)
    for idx, (bx, by, br) in enumerate(terrain_mod.LAKE_BOULDERS):
        pts = []
        ws = []
        segs = 20
        for k in range(segs):
            a = (2.0 * math.pi * k) / segs
            rad = br * 0.86 + 0.08 * math.sin(a * 4.0 + idx)
            pts.append(Vector((bx + math.cos(a) * rad, by + math.sin(a) * rad, tm.WATER_Z + 0.028)))
            ws.append(0.22 + 0.10 * abs(math.cos(a * 3.0 + idx)))
        _add_foam_ring_strip(bm, pts, ws, closed=True)

    # 3. Waterfall base churning foam rings
    splash_c = Vector((17.6, 15.0, tm.WATER_Z + 0.035))
    for ring_idx, (rx, ry, width) in enumerate([(2.7, 2.0, 0.65), (3.8, 2.8, 0.42), (4.8, 3.5, 0.28)]):
        pts = []
        ws = []
        segs = 28
        for k in range(segs):
            a = (2.0 * math.pi * k) / segs
            rot_a = a - 0.78  # align ellipse with waterfall direction
            lx = math.cos(a) * rx
            ly = math.sin(a) * ry
            wx = splash_c.x + lx * math.cos(-0.78) - ly * math.sin(-0.78)
            wy = splash_c.y + lx * math.sin(-0.78) + ly * math.cos(-0.78)
            pts.append(Vector((wx, wy, tm.WATER_Z + 0.035 + (2 - ring_idx) * 0.01)))
            ws.append(width * (0.85 + 0.3 * math.sin(a * 7.0 + ring_idx)))
        _add_foam_ring_strip(bm, pts, ws, closed=True)

    # 4. Inlet & outlet stream organic wavy foam patches (avoid rigid parallel lines)
    for pts_2d, z0, z1 in ((tm.INLET_STREAM_PTS[1:], 0.62, 0.05), (tm.OUTLET_STREAM_PTS[:4], 0.02, -0.06)):
        for side in (-1.0, 1.0):
            s_pts = []
            s_ws = []
            for i in range(len(pts_2d) - 1):
                a = pts_2d[i]
                b = pts_2d[i + 1]
                t = (b - a).normalized()
                perp = Vector((-t.y, t.x))
                for sub in range(4):
                    frac = (i + sub / 4.0) / max(1, len(pts_2d) - 1)
                    lat_jiggle = 1.65 + 0.35 * math.sin(frac * 18.0 + side * 1.4)
                    p2 = a.lerp(b, sub / 4.0) + perp * side * lat_jiggle
                    s_pts.append(Vector((p2.x, p2.y, tm.lerp(z0, z1, frac))))
                    s_ws.append(0.16 + 0.12 * abs(math.sin(sub * 1.7 + i)))
            if len(s_pts) >= 2:
                _add_foam_ring_strip(bm, s_pts, s_ws, closed=False)

    finalize_bmesh(bm, "Lake_Waterfall_Foam", col, mat=mats["Water_Foam"], smooth_angle_deg=50.0)
