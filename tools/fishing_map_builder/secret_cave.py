"""Spacious, magical Secret Chamber hidden directly behind the Waterfall."""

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
    fbm3,
    get_col,
    hex_to_linear,
)
import terrain_math as tm


def _add_crystal_cluster(
    bm_cyan: bmesh.types.BMesh,
    bm_aqua: bmesh.types.BMesh,
    pos: Vector,
    normal_dir: Vector,
    scale: float,
    seed: int,
    use_aqua: bool = False,
):
    """Add a cluster of 4-6 faceted hexagonal crystal spires pointing roughly along normal_dir."""
    rng = random.Random(seed)
    target_bm = bm_aqua if use_aqua else bm_cyan
    up = normal_dir.normalized()
    ref = Vector((0, 0, 1)) if abs(up.z) < 0.88 else Vector((1, 0, 0))
    t1 = up.cross(ref).normalized()
    t2 = up.cross(t1).normalized()

    n_spires = rng.randint(4, 6)
    for k in range(n_spires):
        spread = 0.0 if k == 0 else rng.uniform(0.22, 0.55)
        phi = rng.uniform(0, 6.28)
        dir_v = (up + (t1 * math.cos(phi) + t2 * math.sin(phi)) * spread).normalized()
        h = scale * (rng.uniform(0.95, 1.30) if k == 0 else rng.uniform(0.50, 0.90))
        rad = scale * (0.20 if k == 0 else rng.uniform(0.11, 0.16))
        base = pos + (t1 * math.cos(phi) + t2 * math.sin(phi)) * (scale * 0.14 * (0 if k == 0 else 1))

        # Build 6-sided pointed crystal spire directly along dir_v
        q = Vector((0, 0, 1)).rotation_difference(dir_v)
        m = Matrix.Translation(base) @ q.to_matrix().to_4x4()

        ring_bot = []
        ring_mid = []
        segs = 6
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            ring_bot.append(target_bm.verts.new(m @ Vector((ca * rad, sa * rad, -h * 0.15))))
            ring_mid.append(target_bm.verts.new(m @ Vector((ca * rad * 0.85, sa * rad * 0.85, h * 0.72))))
        tip = target_bm.verts.new(m @ Vector((0, 0, h)))
        bot_c = target_bm.verts.new(m @ Vector((0, 0, -h * 0.15)))

        for i in range(segs):
            i1 = (i + 1) % segs
            target_bm.faces.new((ring_bot[i], ring_bot[i1], ring_mid[i1], ring_mid[i]))
            target_bm.faces.new((ring_mid[i], ring_mid[i1], tip))
            target_bm.faces.new((ring_bot[i1], ring_bot[i], bot_c))


def _add_cave_lantern(
    bm_wood: bmesh.types.BMesh,
    bm_iron: bmesh.types.BMesh,
    bm_glow: bmesh.types.BMesh,
    col: bpy.types.Collection,
    pos: Vector,
    yaw: float,
    name: str,
    light_energy: float = 420.0,
):
    """Add a rustic iron-and-wood standing lantern with warm golden point light."""
    # Wooden base plinth & upright post
    bm_add_beveled_box(bm_wood, (0.42, 0.42, 0.16), center=pos + Vector((0, 0, 0.08)), rot_euler=(0, 0, yaw), bevel=0.03)
    bm_add_beveled_box(bm_wood, (0.16, 0.16, 1.85), center=pos + Vector((0, 0, 1.0)), rot_euler=(0, 0, yaw), bevel=0.025)
    # Cross arm & brace
    arm_dir = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    bm_add_beveled_box(bm_wood, (0.58, 0.12, 0.12), center=pos + arm_dir * 0.22 + Vector((0, 0, 1.86)), rot_euler=(0, 0, yaw), bevel=0.02)
    bm_add_beveled_box(bm_wood, (0.36, 0.09, 0.09), center=pos + arm_dir * 0.14 + Vector((0, 0, 1.66)), rot_euler=(0, -0.78, yaw), bevel=0.015)

    # Hanging iron cage + glowing warm core
    lan_c = pos + arm_dir * 0.44 + Vector((0, 0, 1.54))
    bm_add_tapered_cyl(bm_iron, 0.018, 0.018, 0.22, segments=6, center=lan_c + Vector((0, 0, 0.23)))
    bm_add_tapered_cyl(bm_iron, 0.18, 0.06, 0.12, segments=6, center=lan_c + Vector((0, 0, 0.12)), bevel_caps=0.01)
    bm_add_tapered_cyl(bm_iron, 0.14, 0.16, 0.06, segments=6, center=lan_c + Vector((0, 0, -0.13)), bevel_caps=0.01)
    for k in range(4):
        a = yaw + k * math.pi * 0.5 + math.pi * 0.25
        strut = lan_c + Vector((math.cos(a) * 0.12, math.sin(a) * 0.12, 0.0))
        bm_add_tapered_cyl(bm_iron, 0.014, 0.014, 0.22, segments=5, center=strut)

    bm_add_tapered_cyl(bm_glow, 0.09, 0.10, 0.19, segments=8, center=lan_c)

    # Point light inside lantern
    ldata = bpy.data.lights.new(name=name + "_Light", type="POINT")
    ldata.color = hex_to_linear("#FFB347")[:3]
    ldata.energy = light_energy
    ldata.shadow_soft_size = 0.26
    lobj = bpy.data.objects.new(name + "_Light", ldata)
    lobj.location = lan_c
    col.objects.link(lobj)


def build_secret_waterfall_cave(mats: dict[str, bpy.types.Material]):
    """Build the watertight tunnel, spacious 19m x 17m x 9.2m cavern, pool, bridge, pedestal, crystals, and lights."""
    col = get_col("03_Secret_Waterfall_Cave")
    cc = Vector((tm.CAVE_CENTER.x, tm.CAVE_CENTER.y, 0.0))

    # =========================================================================
    # 1. WATERTIGHT CAVERN & TUNNEL ENCLOSURE (Double-walled shell = 0 light leaks)
    # =========================================================================
    _build_watertight_cavern_shell(col, mats)

    # =========================================================================
    # 2. SUBTERRANEAN GLOWING TURQUOISE POOL & CENTRAL FLAGSTONE ISLAND
    # =========================================================================
    # Glowing pool water disc (Z = -0.15m) covering cavern floor outside island
    bm_pool = bmesh.new()
    segs_p = 48
    rings_p = 8
    pool_rings = []
    for ir in range(rings_p + 1):
        rad_t = tm.lerp(4.1, 9.8, ir / rings_p)
        row = []
        for s in range(segs_p):
            a = 2.0 * math.pi * s / segs_p
            px = cc.x + math.cos(a) * rad_t
            py = cc.y + math.sin(a) * rad_t * 0.90
            pz = -0.14 + 0.015 * math.sin(px * 0.9 + py * 0.7)
            row.append(bm_pool.verts.new((px, py, pz)))
        pool_rings.append(row)
    for ir in range(rings_p):
        for s in range(segs_p):
            s1 = (s + 1) % segs_p
            bm_pool.faces.new((pool_rings[ir][s], pool_rings[ir + 1][s], pool_rings[ir + 1][s1], pool_rings[ir][s1]))
    finalize_bmesh(bm_pool, "SecretCave_Subterranean_Pool", col, mat=mats["Cave_Pool_Water"], smooth_angle_deg=75.0)

    # Central Raised Circular Island Plinth + Beveled Curb Stones + Individual Flagstones
    bm_island = bmesh.new()
    bm_add_tapered_cyl(bm_island, 4.95, 4.65, 1.85, segments=28, center=(cc.x, cc.y, -0.42), bevel_caps=0.06)
    rng = random.Random(8842)
    # Perimeter stone curb blocks (leaving SW gap for bridge landing around angle -130 deg)
    bridge_ang = math.atan2(tm.CAVE_TUNNEL_END.y - cc.y, tm.CAVE_TUNNEL_END.x - cc.x)
    for k in range(28):
        a = 2.0 * math.pi * k / 28.0
        # Leave 36-degree opening facing bridge
        diff = abs(((a - bridge_ang + math.pi) % (2 * math.pi)) - math.pi)
        if diff < 0.34:
            continue
        bx = cc.x + math.cos(a) * 4.42
        by = cc.y + math.sin(a) * 4.42
        bm_add_beveled_box(
            bm_island,
            (0.92, 0.56, 0.26),
            center=(bx, by, 0.55 + rng.uniform(-0.02, 0.02)),
            rot_euler=(0, 0, a + math.pi * 0.5),
            bevel=0.04,
        )

    # ~56 individual slightly cracked mossy flagstones across island top (Z = 0.55m)
    for ring_r, count in [(3.85, 22), (3.05, 18), (2.25, 14)]:
        for k in range(count):
            a = (2.0 * math.pi * k / count) + ring_r * 0.37
            px = cc.x + math.cos(a) * (ring_r + rng.uniform(-0.14, 0.14))
            py = cc.y + math.sin(a) * (ring_r + rng.uniform(-0.14, 0.14))
            bm_add_beveled_box(
                bm_island,
                (rng.uniform(0.68, 0.92), rng.uniform(0.58, 0.80), 0.14),
                center=(px, py, 0.51 + rng.uniform(-0.015, 0.02)),
                rot_euler=(rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), a + rng.uniform(-0.2, 0.2)),
                bevel=0.035,
            )

    # =========================================================================
    # 3. CARVED STONE BRIDGE + TUNNEL STEPPING PATH
    # =========================================================================
    b_start = Vector((25.0, 23.6, 0.0))  # Tunnel end
    b_end = Vector((28.6, 28.0, 0.0))    # Island SW edge
    b_vec = b_end - b_start
    b_len = b_vec.length
    b_dir = b_vec.normalized()
    b_perp = Vector((-b_dir.y, b_dir.x, 0.0))
    b_yaw = math.atan2(b_dir.y, b_dir.x)

    # Bridge main arch structural slab + 10 individual deck flagstones
    for i in range(10):
        t = (i + 0.5) / 10.0
        p2 = b_start.lerp(b_end, t)
        arch_z = 0.42 + 0.24 * math.sin(t * math.pi)
        bm_add_beveled_box(
            bm_island,
            (b_len / 9.2, 2.75, 0.38),
            center=(p2.x, p2.y, arch_z - 0.18),
            rot_euler=(0, 0, b_yaw),
            bevel=0.035,
        )
        # Split deck flagstones left/right for rich detail
        for s_side in (-0.66, 0.66):
            sp = p2 + b_perp * s_side
            bm_add_beveled_box(
                bm_island,
                (b_len / 10.2, 1.24, 0.12),
                center=(sp.x, sp.y, arch_z + 0.06 + rng.uniform(-0.01, 0.01)),
                rot_euler=(0, 0, b_yaw + rng.uniform(-0.03, 0.03)),
                bevel=0.03,
            )

    # 4 low carved stone bridge corner pillars
    for pt_b in (b_start + b_dir * 0.25, b_end - b_dir * 0.25):
        for s_side in (-1.38, 1.38):
            pp = pt_b + b_perp * s_side
            bm_add_beveled_box(bm_island, (0.44, 0.44, 0.92), center=(pp.x, pp.y, 0.85), rot_euler=(0, 0, b_yaw), bevel=0.035)
            bm_add_beveled_box(bm_island, (0.54, 0.54, 0.14), center=(pp.x, pp.y, 1.34), rot_euler=(0, 0, b_yaw), bevel=0.03)

    # Tunnel floor flagstones leading from waterfall mouth (18.4, 15.4) to bridge start (25.0, 23.6)
    t_start = Vector((18.2, 15.2, 0.0))
    n_tstones = 14
    for i in range(n_tstones):
        u = i / (n_tstones - 1)
        tp = t_start.lerp(b_start, u)
        tz = tm.lerp(0.06, 0.42, u)
        for offset_perp in (-0.75, 0.15, 0.82):
            if i == 0 and abs(offset_perp) > 0.5:
                continue
            sp = tp + b_perp * (offset_perp + rng.uniform(-0.15, 0.15))
            bm_add_beveled_box(
                bm_island,
                (rng.uniform(0.75, 1.05), rng.uniform(0.68, 0.95), 0.22),
                center=(sp.x, sp.y, tz - 0.04 + rng.uniform(-0.02, 0.02)),
                rot_euler=(0, 0, b_yaw + rng.uniform(-0.25, 0.25)),
                bevel=0.04,
            )

    # =========================================================================
    # 4. CENTRAL HERO TIERED ANCIENT STONE PEDESTAL + FRAMING ARCHWAY
    # =========================================================================
    # 3 octagonal stepped base tiers (Pedestal top will be strictly clear, flat at Z = 1.90m)
    ped_steps = [
        (2.68, 2.52, 0.24, 0.68),
        (2.14, 2.00, 0.24, 0.92),
        (1.66, 1.54, 0.24, 1.16),
    ]
    for r1, r2, h, zc in ped_steps:
        bm_add_tapered_cyl(bm_island, r1, r2, h, segments=8, center=(cc.x, cc.y, zc), rot_euler=(0, 0, math.pi / 8.0), bevel_caps=0.03)

    # Carved octagonal stone plinth (Z = 1.28 to 1.88, completely clear flat top!)
    bm_add_tapered_cyl(bm_island, 1.12, 1.02, 0.52, segments=8, center=(cc.x, cc.y, 1.54), rot_euler=(0, 0, math.pi / 8.0), bevel_caps=0.025)
    bm_add_tapered_cyl(bm_island, 1.10, 1.14, 0.12, segments=8, center=(cc.x, cc.y, 1.84), rot_euler=(0, 0, math.pi / 8.0), bevel_caps=0.025)

    # Glowing Rune Trim Strips etched around the 8 faces of the plinth
    bm_runes = bmesh.new()
    for k in range(8):
        a = (2.0 * math.pi * k / 8.0) + math.pi / 8.0
        face_normal = Vector((math.cos(a), math.sin(a), 0.0))
        rune_pos = Vector((cc.x, cc.y, 1.54)) + face_normal * 0.99
        # Horizontal glowing glyph bar + center diamond on each plinth face
        bm_add_beveled_box(bm_runes, (0.04, 0.44, 0.06), center=rune_pos, rot_euler=(0, 0, a), bevel=0.008)
        bm_add_beveled_box(bm_runes, (0.045, 0.14, 0.14), center=rune_pos + Vector((0, 0, 0.12)), rot_euler=(0.785, 0, a), bevel=0.008)
    finalize_bmesh(bm_runes, "SecretCave_Pedestal_GlowingRunes", col, mat=mats["Cave_Rune_Glow"], smooth_angle_deg=35.0)

    # Grand Framing Mossy Carved Stone Archway directly behind pedestal (NE side of island)
    arch_c = Vector((cc.x, cc.y, 0.54)) + b_dir * 3.15
    for side in (-1.0, 1.0):
        p_base = arch_c + b_perp * (side * 1.95)
        bm_add_beveled_box(bm_island, (1.10, 1.10, 0.42), center=p_base + Vector((0, 0, 0.21)), rot_euler=(0, 0, b_yaw), bevel=0.04)
        for row in range(6):
            bm_add_beveled_box(
                bm_island,
                (0.76, 0.86, 0.56),
                center=p_base + Vector((0, 0, 0.70 + row * 0.56)),
                rot_euler=(0, 0, b_yaw + rng.uniform(-0.02, 0.02)),
                bevel=0.04,
            )
        bm_add_beveled_box(bm_island, (1.02, 1.06, 0.26), center=p_base + Vector((0, 0, 4.02)), rot_euler=(0, 0, b_yaw), bevel=0.045)

    # Radial arch voussoirs spanning 3.9m wide up to Z ~ 5.8m
    for k in range(9):
        ang = math.pi * (0.07 + 0.86 * (k / 8.0))
        lx = math.cos(ang) * 1.95
        lz = 4.15 + math.sin(ang) * 1.75
        is_key = (k == 4)
        v_pos = arch_c + b_perp * lx + Vector((0, 0, lz))
        # Rotate voussoir along arch plane (b_perp-Z plane)
        rot_q = Euler((0, 0, b_yaw), "XYZ").to_quaternion() @ Euler((-(ang - math.pi * 0.5), 0, 0), "XYZ").to_quaternion()
        bm_add_beveled_box(
            bm_island,
            (0.84 if not is_key else 0.94, 0.62 if not is_key else 0.72, 0.64 if not is_key else 0.84),
            center=v_pos,
            rot_euler=rot_q.to_euler("XYZ"),
            bevel=0.04,
        )

    finalize_bmesh(bm_island, "SecretCave_Bridge_Island_Pedestal", col, mat=mats["Cave_Flagstone"], smooth_angle_deg=36.0)

    # =========================================================================
    # 5. BIOLUMINESCENT CRYSTALS, GLOWING VINES, MUSHROOMS, LANTERNS & GOD-RAY
    # =========================================================================
    bm_cryst_cyan = bmesh.new()
    bm_cryst_aqua = bmesh.new()

    # Place 22 crystal clusters along walls, ledges, tunnel, and pool rim
    crystal_spots = []
    for k in range(16):
        a = (2.0 * math.pi * k / 16.0)
        # Skip bridge/tunnel sector directly
        diff = abs(((a - bridge_ang + math.pi) % (2 * math.pi)) - math.pi)
        if diff < 0.42:
            continue
        r_wall = 8.4 if k % 2 == 0 else 7.1
        cx = cc.x + math.cos(a) * r_wall
        cy = cc.y + math.sin(a) * r_wall * 0.88
        cz = 0.25 if r_wall < 7.6 else rng.uniform(1.4, 5.2)
        inward = Vector((-math.cos(a), -math.sin(a), 0.38 if cz < 1.0 else 0.12)).normalized()
        crystal_spots.append((Vector((cx, cy, cz)), inward, rng.uniform(1.05, 1.85), k % 2 == 1))

    # Add tunnel framing crystals sprouting upward along outer rock bases (100% clear of doorway & camera!)
    tunnel_crysts = [
        (Vector((18.9, 18.8, 0.4)), Vector((0.45, -0.35, 0.82)), 0.72, False),
        (Vector((22.4, 17.9, 0.4)), Vector((-0.45, 0.35, 0.82)), 0.78, True),
        (Vector((21.9, 22.8, 0.8)), Vector((0.55, -0.45, 0.70)), 0.82, False),
        (Vector((25.2, 21.0, 0.6)), Vector((-0.45, 0.55, 0.70)), 0.90, True),
        (Vector((24.1, 25.8, 0.6)), Vector((0.55, -0.55, 0.55)), 1.15, False),
        (Vector((28.0, 23.6, 0.5)), Vector((-0.50, 0.65, 0.55)), 1.10, True),
    ]
    crystal_spots.extend(tunnel_crysts)

    for idx, (pos, nrm, sc, is_aqua) in enumerate(crystal_spots):
        _add_crystal_cluster(bm_cryst_cyan, bm_cryst_aqua, pos, nrm, sc, seed=9100 + idx, use_aqua=is_aqua)

    finalize_bmesh(bm_cryst_cyan, "SecretCave_Crystals_Cyan", col, mat=mats["Cave_Crystal_Cyan"], smooth_angle_deg=18.0)
    finalize_bmesh(bm_cryst_aqua, "SecretCave_Crystals_Aqua", col, mat=mats["Cave_Crystal_Aqua"], smooth_angle_deg=18.0)

    # Cyan/Aqua crystal bounce Point Lights (7 strategic pools including bright waterfall-arch portal glow!)
    crystal_light_coords = [
        (cc + Vector((-6.8, 3.2, 1.8)), "#00F0FF", 420.0),
        (cc + Vector((6.8, 2.8, 1.8)), "#18FFD0", 420.0),
        (cc + Vector((2.5, 6.8, 2.4)), "#00F0FF", 450.0),
        (cc + Vector((6.2, -5.0, 1.6)), "#18FFD0", 380.0),
        (Vector((19.5, 16.6, 2.5)), "#00F0FF", 1500.0),  # Luminous portal glow behind waterfall curtain!
        (Vector((22.2, 19.6, 2.0)), "#00F0FF", 420.0),
        (Vector((25.4, 23.6, 2.5)), "#18FFD0", 380.0),
    ]
    for idx, (lpos, hcol, energy) in enumerate(crystal_light_coords):
        ld = bpy.data.lights.new(name=f"Cave_CrystalLight_{idx}", type="POINT")
        ld.color = hex_to_linear(hcol)[:3]
        ld.energy = energy
        ld.shadow_soft_size = 0.6
        lo = bpy.data.objects.new(f"Cave_CrystalLight_{idx}", ld)
        lo.location = lpos
        col.objects.link(lo)

    # 4 Rustic Warm Iron-and-Wood Standing Lanterns flanking bridge & pedestal
    bm_lwood = bmesh.new()
    bm_liron = bmesh.new()
    bm_lglow = bmesh.new()

    lantern_specs = [
        (b_start + b_perp * -1.7 + Vector((0, 0, 0.35)), b_yaw + 0.8, "Cave_Lantern_Bridge_L", 440.0),
        (b_start + b_perp * 1.7 + Vector((0, 0, 0.35)), b_yaw - 2.3, "Cave_Lantern_Bridge_R", 440.0),
        (Vector((cc.x, cc.y, 0.55)) - b_dir * 2.5 + b_perp * -2.2, b_yaw + 0.5, "Cave_Lantern_Altar_L", 520.0),
        (Vector((cc.x, cc.y, 0.55)) - b_dir * 2.5 + b_perp * 2.2, b_yaw - 2.0, "Cave_Lantern_Altar_R", 520.0),
    ]
    for lpos, lyaw, lname, lenergy in lantern_specs:
        _add_cave_lantern(bm_lwood, bm_liron, bm_lglow, col, lpos, lyaw, lname, lenergy)

    finalize_bmesh(bm_lwood, "SecretCave_Lantern_Posts", col, mat=mats["Wood_DarkTrim"], smooth_angle_deg=35.0)
    finalize_bmesh(bm_liron, "SecretCave_Lantern_Cages", col, mat=mats["Iron_Dark"], smooth_angle_deg=35.0)
    finalize_bmesh(bm_lglow, "SecretCave_Lantern_Cores", col, mat=mats["Lantern_Glow"], smooth_angle_deg=45.0)

    # Hanging Glowing Vines (tunnel mouth, archway, cavern ceiling) & Glowing Mushrooms
    _build_cave_vines_mushrooms_roots_props(col, mats, cc, arch_c, b_dir, b_perp, b_yaw)

    # Skylight God-Ray Sunbeam Cone + Sun Spot Light + Floating Golden Dust Motes
    _build_skylight_godray(col, mats, cc)


def _build_watertight_cavern_shell(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]):
    """Build thick, watertight faceted cave + tunnel rock shell plus stalactites & wall boulders."""
    cc = tm.CAVE_CENTER
    bm = bmesh.new()

    # Build a thick vaulted dome shell for the main cavern (inner cavity Rx=9.6, Ry=8.6, H=9.2; outer thickness +1.8m)
    # Leave skylight chimney hole around top (ir == 0..1) and bridge entrance cleanly
    n_u = 36
    n_v = 18  # from skylight rim down to floor basin (-1.4m)
    inner_grid = []
    outer_grid = []

    for iv in range(n_v + 1):
        # phi from 0.18 rad (skylight rim) to 0.58 * pi (recessed floor rim)
        phi = tm.lerp(0.19, math.pi * 0.60, iv / n_v)
        sin_p = math.sin(phi)
        cos_p = math.cos(phi)
        row_in = []
        row_out = []
        for iu in range(n_u):
            ang = 2.0 * math.pi * iu / n_u
            ca, sa = math.cos(ang), math.sin(ang)

            # Organic faceted cavern radius
            rx = tm.CAVE_RX * (1.0 + 0.08 * math.sin(ang * 3.0 + phi * 2.0))
            ry = tm.CAVE_RY * (1.0 + 0.08 * math.cos(ang * 4.0 - phi * 1.5))
            h = tm.CAVE_CEIL_Z

            # Inner surface point
            ix = cc.x + ca * rx * sin_p
            iy = cc.y + sa * ry * sin_p
            iz = 1.6 + cos_p * (h - 1.6)
            if iv >= n_v - 2:
                iz = tm.lerp(iz, -1.45, (iv - (n_v - 3)) / 3.0)

            p_in = Vector((ix, iy, iz))
            # Subtle angular displacement for chiseled rock wall
            if 1 <= iv <= n_v - 2:
                disp = fbm3(p_in * 0.45, seed=707, octaves=2)
                radial = Vector((ca, sa, 0.25)).normalized()
                p_in += radial * (disp.x * 0.48)

            # Outer shell point (1.8m thicker outward so zero light leaks!)
            n_out = Vector((ca * sin_p, sa * sin_p, max(0.0, cos_p))).normalized()
            p_out = p_in + n_out * 1.85
            if iv == 0:
                # Raise skylight chimney collar up into mountain terrain
                p_in.z = 11.4
                p_out.z = 12.2

            row_in.append(bm.verts.new(p_in))
            row_out.append(bm.verts.new(p_out))
        inner_grid.append(row_in)
        outer_grid.append(row_out)

    # Bottom cavern floor basin disc (Z = -1.45m)
    bot_in_c = bm.verts.new((cc.x, cc.y, -1.45))
    bot_out_c = bm.verts.new((cc.x, cc.y, -2.6))

    # Connect walls: skip the tunnel doorway sector on inner & outer walls cleanly up to Z ~ 6.8m!
    tunnel_ang = math.atan2(tm.CAVE_TUNNEL_END.y - cc.y, tm.CAVE_TUNNEL_END.x - cc.x)
    door_iu_set = set()
    for iu in range(n_u):
        ang = 2.0 * math.pi * iu / n_u
        diff = abs(((ang - tunnel_ang + math.pi) % (2 * math.pi)) - math.pi)
        if diff < 0.34:
            door_iu_set.add(iu)

    for iv in range(n_v):
        is_door_h = (iv >= n_v - 13)  # opens doorway cleanly up past tunnel ceiling arch!
        for iu in range(n_u):
            iu1 = (iu + 1) % n_u
            if is_door_h and (iu in door_iu_set):
                continue
            bm.faces.new((inner_grid[iv][iu], inner_grid[iv][iu1], inner_grid[iv + 1][iu1], inner_grid[iv + 1][iu]))
            bm.faces.new((outer_grid[iv][iu], outer_grid[iv + 1][iu], outer_grid[iv + 1][iu1], outer_grid[iv][iu1]))

    # Cap skylight rim (iv == 0) and bottom basin caps
    for iu in range(n_u):
        iu1 = (iu + 1) % n_u
        bm.faces.new((inner_grid[0][iu], outer_grid[0][iu], outer_grid[0][iu1], inner_grid[0][iu1]))
        bm.faces.new((bot_in_c, inner_grid[n_v][iu1], inner_grid[n_v][iu]))
        bm.faces.new((bot_out_c, outer_grid[n_v][iu], outer_grid[n_v][iu1]))

    # Build thick vaulted Tunnel tube from waterfall entry (18.4, 15.4) into cavern door (26.2, 24.9)
    t_start = Vector((18.4, 15.4))
    t_end = Vector((26.2, 24.9))
    t_dir = (t_end - t_start).normalized()
    t_perp = Vector((-t_dir.y, t_dir.x, 0.0))
    t_segs = 10
    ring_segs = 14
    t_in_rings = []
    t_out_rings = []

    for it in range(t_segs + 1):
        u = it / t_segs
        base_2d = t_start.lerp(t_end, u)
        z_floor = tm.lerp(-0.1, 0.35, u)
        rx = tm.lerp(2.35, 3.05, u)
        rz = tm.lerp(4.75, 5.45, u)
        r_in = []
        r_out = []
        for k in range(ring_segs):
            a = tm.lerp(-0.18 * math.pi, 1.18 * math.pi, k / (ring_segs - 1))
            ca, sa = math.cos(a), math.sin(a)
            off = t_perp * (ca * rx) + Vector((0, 0, max(-0.45, sa * rz)))
            p_in = Vector((base_2d.x, base_2d.y, z_floor)) + off
            n_out = (t_perp * ca + Vector((0, 0, sa))).normalized()
            p_out = p_in + n_out * 1.45
            r_in.append(bm.verts.new(p_in))
            r_out.append(bm.verts.new(p_out))
        t_in_rings.append(r_in)
        t_out_rings.append(r_out)

    for it in range(t_segs):
        for k in range(ring_segs):
            k1 = (k + 1) % ring_segs
            bm.faces.new((t_in_rings[it][k], t_in_rings[it][k1], t_in_rings[it + 1][k1], t_in_rings[it + 1][k]))
            bm.faces.new((t_out_rings[it][k], t_out_rings[it + 1][k], t_out_rings[it + 1][k1], t_out_rings[it][k1]))

    for k in range(ring_segs):
        k1 = (k + 1) % ring_segs
        bm.faces.new((t_in_rings[0][k], t_out_rings[0][k], t_out_rings[0][k1], t_in_rings[0][k1]))
        bm.faces.new((t_in_rings[-1][k], t_in_rings[-1][k1], t_out_rings[-1][k1], t_out_rings[-1][k]))

    # Stepped chunky Roblox rock ribs lining tunnel walls cleanly outside walkway (|perp| >= 2.35m)
    rng = random.Random(7521)
    for it in range(5):
        u = (it + 0.5) / 5.0
        base_2d = t_start.lerp(t_end, u)
        for side in (-1.0, 1.0):
            r_pos = Vector((base_2d.x, base_2d.y, 1.55)) + t_perp * (side * 2.65)
            bm_add_beveled_box(
                bm,
                (1.85, 1.55, 3.4),
                center=r_pos,
                rot_euler=(0, 0, rng.uniform(0, 3.14)),
                bevel=0.14,
                taper_top=0.92,
            )

    # Interior stepped Roblox rock wall buttresses, stud ledges & 30 hanging stalactites
    for k in range(24):
        a = 2.0 * math.pi * k / 24.0
        diff = abs(((a - tunnel_ang + math.pi) % (2 * math.pi)) - math.pi)
        if diff < 0.40:
            continue
        rx = tm.CAVE_RX * 0.94
        ry = tm.CAVE_RY * 0.94
        px = cc.x + math.cos(a) * rx
        py = cc.y + math.sin(a) * ry
        pz = rng.uniform(0.8, 4.4)
        bm_add_beveled_box(
            bm,
            (rng.uniform(2.2, 3.4), rng.uniform(2.0, 3.0), rng.uniform(2.4, 4.6)),
            center=(px, py, pz),
            rot_euler=(0.0, 0.0, a + rng.uniform(-0.2, 0.2)),
            bevel=0.16,
            taper_top=0.94,
        )

    # 34 Hanging faceted stalactites from ceiling (avoiding central skylight shaft r < 2.6m)
    for k in range(34):
        a = rng.uniform(0, 6.28)
        r_frac = rng.uniform(0.36, 0.88)
        px = cc.x + math.cos(a) * (tm.CAVE_RX * r_frac)
        py = cc.y + math.sin(a) * (tm.CAVE_RY * r_frac)
        z_ceil = 1.6 + math.sqrt(max(0.1, 1.0 - r_frac * r_frac)) * (tm.CAVE_CEIL_Z - 1.6)
        len_s = rng.uniform(1.1, 2.7)
        rad_s = rng.uniform(0.22, 0.45)
        bm_add_tapered_cyl(
            bm,
            0.03,
            rad_s,
            len_s,
            segments=6,
            center=(px, py, z_ceil - len_s * 0.42),
            rot_euler=(rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), rng.uniform(0, 6.28)),
        )

    finalize_bmesh(bm, "SecretCave_Cavern_RockShell", col, mat=mats["Cave_Rock"], smooth_angle_deg=22.0)


def _build_cave_vines_mushrooms_roots_props(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    cc: Vector,
    arch_c: Vector,
    b_dir: Vector,
    b_perp: Vector,
    b_yaw: float,
):
    """Add trailing glowing vines, glowing mushrooms, ancient ceiling roots, and cave props."""
    rng = random.Random(8199)
    bm_vines = bmesh.new()
    bm_mush = bmesh.new()
    bm_roots = bmesh.new()
    bm_crates = bmesh.new()
    bm_rope = bmesh.new()

    # 1. Trailing glowing vines tucked along upper side walls & archway (never blocking walkway center!)
    vine_anchors = [
        Vector((18.6, 17.5, 4.3)), Vector((20.4, 15.6, 4.3)), Vector((21.1, 20.3, 4.6)),
        Vector((23.4, 19.2, 4.7)), Vector((24.1, 24.4, 5.2)), Vector((26.4, 22.8, 5.2)),
        arch_c + b_perp * -1.7 + Vector((0, 0, 5.0)),
        arch_c + b_perp * 1.7 + Vector((0, 0, 5.0)),
        arch_c + Vector((0, 0, 5.65)),
    ]
    for k in range(12):
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0.50, 0.86)
        vx = cc.x + math.cos(a) * tm.CAVE_RX * r
        vy = cc.y + math.sin(a) * tm.CAVE_RY * r
        vz = 1.8 + math.sqrt(max(0.1, 1.0 - r * r)) * (tm.CAVE_CEIL_Z - 1.8)
        vine_anchors.append(Vector((vx, vy, vz)))

    for idx, top_p in enumerate(vine_anchors):
        v_len = rng.uniform(1.1, 2.3)
        pts = []
        for s in range(7):
            u = s / 6.0
            sway_x = 0.14 * math.sin(u * 4.0 + idx)
            sway_y = 0.14 * math.cos(u * 3.5 - idx)
            pts.append(top_p + Vector((sway_x, sway_y, -u * v_len)))
        radii = [0.028 * (1.0 - 0.55 * (s / 6.0)) for s in range(7)]
        bm_add_tube_path(bm_vines, pts, radii, segments=5)
        for s in (2, 4, 5):
            ret_lf = bmesh.ops.create_icosphere(bm_vines, subdivisions=1, radius=0.065)
            for v in ret_lf["verts"]:
                v.co.z *= 1.5
                v.co += pts[s] + Vector((0.04, 0, -0.02))

    finalize_bmesh(bm_vines, "SecretCave_Glowing_Vines", col, mat=mats["Cave_GlowVine"], smooth_angle_deg=45.0)

    # 2. Clusters of tiny bioluminescent aqua mushrooms on wet stones & island rim
    mush_spots = [
        Vector((25.2, 22.8, 0.45)), Vector((26.8, 25.0, 0.52)),
        Vector((cc.x - 3.6, cc.y + 1.8, 0.56)), Vector((cc.x + 3.4, cc.y - 2.2, 0.56)),
        Vector((cc.x + 1.5, cc.y + 3.8, 0.56)), Vector((cc.x - 2.2, cc.y - 3.3, 0.56)),
        Vector((21.2, 18.8, 0.35)), Vector((22.8, 17.6, 0.35)),
    ]
    for idx, mp in enumerate(mush_spots):
        for m in range(rng.randint(3, 5)):
            off = Vector((rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28), 0.0))
            mh = rng.uniform(0.10, 0.22)
            mr = rng.uniform(0.05, 0.11)
            bm_add_tapered_cyl(bm_mush, 0.018, 0.012, mh, segments=6, center=mp + off + Vector((0, 0, mh * 0.5)))
            bm_add_tapered_cyl(bm_mush, mr, mr * 0.25, mr * 0.75, segments=7, center=mp + off + Vector((0, 0, mh + mr * 0.22)))

    finalize_bmesh(bm_mush, "SecretCave_Glow_Mushrooms", col, mat=mats["Cave_GlowMush"], smooth_angle_deg=45.0)

    # 3. Ancient gnarled tree roots curving smoothly through upper cave crevices
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0 + 0.3
        p0 = Vector((cc.x + math.cos(a) * 5.6, cc.y + math.sin(a) * 5.2, 8.6))
        pts = []
        radii = []
        for s in range(9):
            u = s / 8.0
            rad_in = math.sin(u * math.pi) * 0.9
            twist = 0.35 * math.sin(u * 4.5 + k)
            px = p0.x - math.cos(a) * rad_in * 0.6 + math.sin(a) * twist
            py = p0.y - math.sin(a) * rad_in * 0.6 - math.cos(a) * twist
            pz = p0.z - (u ** 1.15) * 3.8
            pts.append(Vector((px, py, pz)))
            radii.append(0.22 * (1.0 - 0.82 * u))
        bm_add_tube_path(bm_roots, pts, radii, segments=7)
    finalize_bmesh(bm_roots, "SecretCave_Ancient_Roots", col, mat=mats["Tree_Bark"], smooth_angle_deg=60.0)

    # 4. Storytelling perimeter props (crates, barrel, coiled rope near tunnel landing)
    prop_spot = Vector((26.2, 22.0, 0.44))
    bm_add_beveled_box(bm_crates, (0.72, 0.72, 0.68), center=prop_spot + Vector((0, 0, 0.34)), rot_euler=(0, 0, 0.4), bevel=0.03)
    bm_add_beveled_box(bm_crates, (0.56, 0.56, 0.52), center=prop_spot + Vector((0.55, 0.35, 0.26)), rot_euler=(0, 0, -0.3), bevel=0.025)
    bm_add_tapered_cyl(bm_crates, 0.34, 0.34, 0.86, segments=10, center=prop_spot + Vector((-0.78, 0.42, 0.43)), bevel_caps=0.03)
    finalize_bmesh(bm_crates, "SecretCave_Story_Crates_Barrel", col, mat=mats["Wood_Cedar"], smooth_angle_deg=36.0)

    # Coiled rope next to crate
    rope_pts = []
    for i in range(42):
        t = i / 41.0
        ang = t * 6.0 * math.pi
        rad = 0.12 + 0.18 * (1.0 - t * 0.4)
        rope_pts.append(prop_spot + Vector((0.0, 0.75, 0.06 + 0.03 * (i // 14))) + Vector((math.cos(ang) * rad, math.sin(ang) * rad, 0.0)))
    bm_add_tube_path(bm_rope, rope_pts, 0.032, segments=6)
    finalize_bmesh(bm_rope, "SecretCave_Story_CoiledRope", col, mat=mats["Rope"], smooth_angle_deg=45.0)


def _build_skylight_godray(col: bpy.types.Collection, mats: dict[str, bpy.types.Material], cc: Vector):
    """Create the golden sunbeam cone & warm spot light pouring down from ceiling fissure onto pedestal."""
    # Sunbeam Spot Light above skylight opening shining straight down onto pedestal
    sdata = bpy.data.lights.new(name="Cave_Skylight_Sunbeam", type="SPOT")
    sdata.color = hex_to_linear("#FFE39C")[:3]
    sdata.energy = 24000.0
    sdata.spot_size = math.radians(38.0)
    sdata.spot_blend = 0.58
    sdata.shadow_soft_size = 0.75
    sobj = bpy.data.objects.new("Cave_Skylight_Sunbeam", sdata)
    sobj.location = Vector((cc.x - 0.6, cc.y - 0.4, 13.8))
    # Point slightly tilted toward pedestal center (cc.x, cc.y, 1.8)
    direction = (Vector((cc.x, cc.y, 1.8)) - sobj.location).normalized()
    sobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    col.objects.link(sobj)

    # Translucent God-Ray Light Shaft Cone
    bm_ray = bmesh.new()
    bm_add_tapered_cyl(
        bm_ray,
        3.25,
        1.15,
        11.2,
        segments=24,
        center=(cc.x - 0.25, cc.y - 0.15, 6.25),
        cap_ends=False,
    )
    ray_obj = finalize_bmesh(bm_ray, "SecretCave_GodRay_Cone", col, mat=mats["Cave_GodRay"], smooth_angle_deg=85.0)
    # Disable shadow casting on volumetric god-ray cone
    ray_obj.visible_shadow = False

    # Floating Golden Dust Motes inside the sunbeam
    rng = random.Random(9941)
    bm_motes = bmesh.new()
    for i in range(28):
        z = rng.uniform(1.6, 8.6)
        max_r = tm.lerp(2.4, 0.9, (z - 1.6) / 7.0)
        a = rng.uniform(0, 6.28)
        r = rng.uniform(0.0, max_r)
        px = cc.x + math.cos(a) * r
        py = cc.y + math.sin(a) * r
        ret = bmesh.ops.create_icosphere(bm_motes, subdivisions=2, radius=rng.uniform(0.018, 0.036))
        for v in ret["verts"]:
            v.co += Vector((px, py, z))
    finalize_bmesh(bm_motes, "SecretCave_Sunbeam_DustMotes", col, mat=mats["Firefly"], smooth_angle_deg=60.0)
