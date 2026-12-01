"""Deterministic terrain heightfield, SDF queries, masks, and cave cutouts."""

import math
from mathutils import Vector

WATER_Z = 0.0

# Lake center and radii
LAKE_CX = -0.5
LAKE_CY = -0.5
LAKE_RX = 22.5
LAKE_RY = 17.5

# Secret Cave spatial constants (shared between terrain, cliffs, water, cave, cameras)
CAVE_MOUTH_ENTRY = Vector((18.2, 15.2))
CAVE_TUNNEL_END = Vector((25.2, 23.8))
CAVE_CENTER = Vector((31.5, 31.5))
CAVE_RX = 9.5
CAVE_RY = 8.5
CAVE_CEIL_Z = 9.2
SKYLIGHT_POS = Vector((31.5, 31.5))

# Polylines
INLET_STREAM_PTS = [
    Vector((-24.0, 38.0)),
    Vector((-20.5, 30.0)),
    Vector((-16.5, 23.0)),
    Vector((-13.2, 18.0)),
    Vector((-10.5, 13.5)),
]

OUTLET_STREAM_PTS = [
    Vector((15.5, -13.5)),
    Vector((19.5, -17.5)),
    Vector((24.5, -22.5)),
    Vector((30.5, -28.0)),
    Vector((39.5, -35.5)),
    Vector((52.0, -45.5)),
    Vector((66.0, -56.0)),
]

UPPER_STREAM_PTS = [
    Vector((34.0, 29.0)),
    Vector((28.0, 24.0)),
    Vector((23.0, 20.0)),
    Vector((19.4, 16.8)),
]

MAIN_PATH_LOOP = [
    Vector((-33.0, 11.5)),
    Vector((-26.0, 13.5)),
    Vector((-23.5, 9.0)),
    Vector((-25.5, 2.5)),
    Vector((-26.5, -5.0)),
    Vector((-24.5, -13.0)),
    Vector((-19.0, -21.0)),
    Vector((-11.0, -25.5)),
    Vector((-2.0, -27.2)),
    Vector((8.0, -26.8)),
    Vector((16.5, -24.5)),
    Vector((21.5, -22.5)),  # Bridge SW abutment
    Vector((27.5, -22.5)),  # Bridge NE abutment -> cross at (24.5, -22.5)
    Vector((31.5, -16.5)),
    Vector((35.5, -10.5)),
    Vector((37.8, -6.5)),
]

BRIDGE_PATH_PTS = [
    Vector((20.8, -25.5)),
    Vector((24.5, -22.5)),
    Vector((28.2, -19.5)),
]

PATH_SPURS = [
    # West dock spur
    [Vector((-25.5, 2.5)), Vector((-22.2, 3.8))],
    # SW dock spur
    [Vector((-19.0, -21.0)), Vector((-16.5, -16.5))],
    # East dock spur
    [Vector((31.5, -16.5)), Vector((26.5, -13.5)), Vector((21.8, -11.5))],
    # Fish shop front plaza
    [Vector((-26.0, 13.5)), Vector((-22.5, 16.5))],
    # Stairs bottom link
    [Vector((37.8, -6.5)), Vector((38.5, -4.0))],
]

RUINS_STEP_PATH = [
    Vector((38.5, -4.0)),
    Vector((38.8, 1.5)),
    Vector((38.2, 6.8)),
]

# Village building footprints (cx, cy, rx, ry)
BUILDING_PADS = [
    (-20.5, 19.5, 5.2, 4.4),  # Fish Shop
    (-30.8, 16.0, 4.2, 3.8),  # Cottage 1
    (-37.8, 10.0, 4.2, 3.8),  # Cottage 2
]


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 == edge0:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def dist_to_segment_2d(p: Vector, a: Vector, b: Vector) -> tuple[float, float]:
    """Return (perpendicular distance, t in [0,1]) from 2D point p to segment ab."""
    abx = b.x - a.x
    aby = b.y - a.y
    len2 = abx * abx + aby * aby
    if len2 < 1e-8:
        return math.hypot(p.x - a.x, p.y - a.y), 0.0
    t = ((p.x - a.x) * abx + (p.y - a.y) * aby) / len2
    t = max(0.0, min(1.0, t))
    cx = a.x + abx * t
    cy = a.y + aby * t
    return math.hypot(p.x - cx, p.y - cy), t


def dist_to_polyline_2d(x: float, y: float, pts: list[Vector]) -> float:
    p = Vector((x, y))
    best = 1e9
    for i in range(len(pts) - 1):
        d, _ = dist_to_segment_2d(p, pts[i], pts[i + 1])
        if d < best:
            best = d
    return best


def lake_norm_radius(x: float, y: float) -> float:
    """Normalized organic lake radius: <= 1.0 inside lake water, 1.0 is shoreline."""
    dx = x - LAKE_CX
    dy = y - LAKE_CY
    ang = math.atan2(dy, dx)
    # Organic harmonic lobes + coves matching Reference 1
    warp = (
        1.0
        + 0.09 * math.cos(2.0 * ang - 0.5)
        + 0.06 * math.sin(3.0 * ang + 0.8)
        + 0.04 * math.cos(5.0 * ang - 1.1)
    )
    # NW inlet cove flare around (-11, +13.5)
    d_nw = math.hypot(x + 11.2, y - 13.5)
    warp += 0.22 * math.exp(-(d_nw * d_nw) / 48.0)
    # NE waterfall cove around (+17.5, +14.5)
    d_ne = math.hypot(x - 17.5, y - 14.5)
    warp += 0.20 * math.exp(-(d_ne * d_ne) / 42.0)
    # SE outlet cove around (+16.5, -14.0)
    d_se = math.hypot(x - 16.0, y + 14.0)
    warp += 0.16 * math.exp(-(d_se * d_se) / 36.0)

    r = math.hypot(dx / (LAKE_RX * warp), dy / (LAKE_RY * warp))
    return r


def lake_signed_dist_approx(x: float, y: float) -> float:
    """Approximate signed distance in meters (negative inside lake, positive on land)."""
    r = lake_norm_radius(x, y)
    return (r - 1.0) * 19.5


def inlet_stream_dist(x: float, y: float) -> float:
    return dist_to_polyline_2d(x, y, INLET_STREAM_PTS)


def outlet_stream_dist(x: float, y: float) -> float:
    return dist_to_polyline_2d(x, y, OUTLET_STREAM_PTS)


def upper_stream_dist(x: float, y: float) -> float:
    return dist_to_polyline_2d(x, y, UPPER_STREAM_PTS)


def path_dist(x: float, y: float) -> float:
    # Main loop uses clean segments excluding the bridge jump across the water
    pts_w = MAIN_PATH_LOOP[:12]  # up to bridge SW abutment (21.5, -22.5)
    pts_e = MAIN_PATH_LOOP[12:]  # from (27.5, -22.5) to stairs
    best = min(
        dist_to_polyline_2d(x, y, pts_w),
        dist_to_polyline_2d(x, y, pts_e),
    )
    for sp in PATH_SPURS:
        d = dist_to_polyline_2d(x, y, sp)
        if d < best:
            best = d
    return best


def _rolling_meadow_noise(x: float, y: float) -> float:
    return (
        0.42 * math.sin(x * 0.085 + 0.4) * math.cos(y * 0.075 - 0.3)
        + 0.24 * math.sin((x + y) * 0.14 - 0.7)
        + 0.12 * math.cos(x * 0.27 - y * 0.21)
    )


def get_terrain_z(x: float, y: float) -> float:
    """Continuous deterministic stylized heightfield in meters (1 BU = 1m)."""
    r_lake = lake_norm_radius(x, y)
    sd_lake = (r_lake - 1.0) * 19.5

    # 1. Base meadow & shoreline height
    if sd_lake < 0.0:
        # Smooth lake basin down to -4.6m
        depth_t = smoothstep(0.0, 1.0, min(1.0, -sd_lake / 12.0))
        base_z = -4.6 * (depth_t ** 0.85)
        base_z += 0.14 * math.sin(x * 0.45) * math.cos(y * 0.42) * depth_t
    else:
        # Gentle golden sand slope (0..4m from water) -> rolling green meadows
        beach_t = smoothstep(0.0, 3.6, sd_lake)
        meadow_t = smoothstep(3.0, 16.0, sd_lake)
        roll = _rolling_meadow_noise(x, y)
        # Keep expanded bottom-left meadow gentle, lush, and walkable
        base_z = 0.55 * beach_t + 1.35 * meadow_t + roll * smoothstep(2.5, 10.0, sd_lake)

    # 2. Inlet stream channel (NW forest -> NW cove)
    d_inlet = inlet_stream_dist(x, y)
    if d_inlet < 5.0 and y > 10.0 and x < -7.0:
        stream_prof = 1.0 - smoothstep(1.3, 4.6, d_inlet)
        # Gentle stepped descent along Y from +38 to +13.5
        stream_bed = -0.75 + 1.35 * smoothstep(13.5, 36.0, y)
        base_z = lerp(base_z, stream_bed, stream_prof * 0.92)

    # 3. Outlet stream channel (SE cove -> under arched bridge -> SE exit)
    d_outlet = outlet_stream_dist(x, y)
    if d_outlet < 6.0 and x > 12.0 and y < -10.0:
        stream_prof = 1.0 - smoothstep(1.8, 5.5, d_outlet)
        stream_bed = -1.35 - 0.25 * smoothstep(15.0, 55.0, math.hypot(x - 15.5, y + 13.5))
        base_z = lerp(base_z, stream_bed, stream_prof * 0.96)

    # 4. Village terrace flattening (upper-left zone)
    d_village = math.hypot((x + 28.5) / 14.5, (y - 16.5) / 10.5)
    if d_village < 1.35 and d_inlet > 3.2:
        vw = 1.0 - smoothstep(0.75, 1.35, d_village)
        vw *= smoothstep(2.4, 4.4, d_inlet)
        base_z = lerp(base_z, 1.35, vw * 0.88)

    # 5. Perimeter forested enclosure hills with clean Roblox stepped/terraced contour tiers!
    r_map = math.hypot(x / 60.0, y / 58.0)
    ang = math.atan2(y, x)
    outlet_mask = 1.0 - 0.92 * (1.0 - smoothstep(4.0, 12.0, d_outlet))
    hill_t = smoothstep(0.64, 1.15, r_map)
    if hill_t > 0.0:
        raw_h = (7.2 * (hill_t ** 1.30) + 1.0 * math.sin(ang * 4.0 + 0.7) * hill_t) * outlet_mask
        # Clean stepped/terraced stylized Roblox risers (1.45m step height with beveled transitions)
        step_h = 1.45
        q = raw_h / step_h
        qi = math.floor(q)
        qf = q - qi
        terraced_h = step_h * (qi + smoothstep(0.58, 0.92, qf))
        base_z += lerp(raw_h, terraced_h, 0.72)

    # 6. Northern Cliff Plateau (above lake north bank, X in [-14, +16], Y > 21)
    n_cliff_x = 1.0 - smoothstep(10.0, 17.5, abs(x - 1.5))
    n_cliff_y = smoothstep(20.5, 25.5, y)
    n_cliff_w = n_cliff_x * n_cliff_y
    if n_cliff_w > 0.0:
        plateau_z = 11.8 + 0.55 * math.sin(x * 0.22) * math.cos(y * 0.18)
        # Keep inlet stream valley open on the left
        inlet_clear = smoothstep(-16.0, -9.5, x)
        base_z = max(base_z, lerp(base_z, plateau_z, n_cliff_w * inlet_clear))

    # 7. Upper-Right Ruins Terrace Plateau (X in [22.5, 44], Y in [3.5, 21.5])
    # Steep cliff edges on South (Y ~ 3.5..6.5) and West (X ~ 21.5..24.5)
    ruins_x = smoothstep(20.8, 25.0, x) * (1.0 - smoothstep(41.0, 49.0, x))
    ruins_y = smoothstep(2.2, 6.2, y) * (1.0 - smoothstep(19.5, 25.5, y))
    ruins_w = ruins_x * ruins_y
    if ruins_w > 0.0:
        ruins_z = 12.2 + 0.25 * math.sin(x * 0.25) * math.cos(y * 0.25)
        base_z = max(base_z, lerp(base_z, ruins_z, ruins_w))

    # 8. Sloped ramp for stone steps on East side (X in [35.5, 42.0], Y in [-5.5, +6.0])
    step_x = 1.0 - smoothstep(2.2, 5.0, abs(x - 38.6))
    step_y = smoothstep(-6.0, 5.5, y) * (1.0 - smoothstep(5.5, 9.0, y))
    if step_x > 0.0 and y > -6.0 and y < 9.0:
        ramp_t = smoothstep(-5.5, 5.5, y)
        ramp_z = lerp(2.2, 12.2, ramp_t)
        blend = step_x * (1.0 - smoothstep(5.5, 9.0, y))
        base_z = lerp(base_z, ramp_z, blend * 0.85)

    # 9. Northeast Mountain Mass burying the Secret Waterfall Cave (X > 18, Y > 17)
    # Needs Z >= 13.5m everywhere over the cavern (center 31.5, 31.5; Rx=9.5, Ry=8.5)
    cave_cover_x = smoothstep(18.2, 23.8, x)
    cave_cover_y = smoothstep(16.2, 22.8, y)
    cave_cover_w = cave_cover_x * cave_cover_y
    if cave_cover_w > 0.0:
        # Mountain ridges rising from 13.5m up to 24m in the far NE corner
        mtn_ridge = (
            13.8
            + 7.5 * smoothstep(24.0, 58.0, x)
            + 6.5 * smoothstep(24.0, 58.0, y)
            + 1.6 * math.sin(x * 0.18 + 0.5) * math.cos(y * 0.16)
        )
        # Carve upper mountain stream bed at Z ~ 12.4m leading to waterfall lip (19.4, 16.8)
        d_up = upper_stream_dist(x, y)
        if d_up < 4.5 and x < 35.0 and y < 30.0:
            up_w = 1.0 - smoothstep(1.4, 4.2, d_up)
            stream_z = 12.35 + 1.2 * smoothstep(17.5, 32.0, y)
            mtn_ridge = lerp(mtn_ridge, stream_z, up_w * 0.92)
        base_z = max(base_z, lerp(base_z, mtn_ridge, cave_cover_w))

    # 10. Gently keep path corridors smooth vertically (no jagged micro-bumps on path)
    d_p = path_dist(x, y)
    if d_p < 1.8 and sd_lake > 1.8:
        pw = 1.0 - smoothstep(0.9, 1.8, d_p)
        smooth_z = (
            base_z
            - 0.08 * math.cos(x * 0.27 - y * 0.21) * smoothstep(2.5, 10.0, sd_lake)
        )
        base_z = lerp(base_z, smooth_z, pw * 0.8)

    return base_z


def get_terrain_normal(x: float, y: float, eps: float = 0.35) -> Vector:
    zx0 = get_terrain_z(x - eps, y)
    zx1 = get_terrain_z(x + eps, y)
    zy0 = get_terrain_z(x, y - eps)
    zy1 = get_terrain_z(x, y + eps)
    v1 = Vector((2.0 * eps, 0.0, zx1 - zx0))
    v2 = Vector((0.0, 2.0 * eps, zy1 - zy0))
    return v1.cross(v2).normalized()


def is_in_cave_mouth_cutout(x: float, y: float, z: float) -> bool:
    """Cut terrain faces strictly along the walkable tunnel entrance behind the waterfall."""
    p = Vector((x, y))
    a = Vector((17.0, 14.0))
    b = Vector((24.6, 23.0))
    d_perp, t = dist_to_segment_2d(p, a, b)
    if 0.05 <= t <= 0.96 and d_perp < 2.30 and z < 8.0:
        return True
    # Keep terrain intact around perimeter; only trim deep interior cavern footprint if needed
    cav_d = math.hypot((x - CAVE_CENTER.x) / (CAVE_RX - 2.0), (y - CAVE_CENTER.y) / (CAVE_RY - 2.0))
    if cav_d < 0.85 and z < 10.5:
        return True
    return False


def is_in_skylight_cutout(x: float, y: float) -> bool:
    """Cut jagged oval skylight shaft directly over the Secret Cavern center."""
    dx = x - SKYLIGHT_POS.x
    dy = y - SKYLIGHT_POS.y
    ang = math.atan2(dy, dx)
    jag = 1.0 + 0.14 * math.sin(5.0 * ang + 0.6) + 0.08 * math.cos(3.0 * ang)
    return math.hypot(dx / (1.85 * jag), dy / (1.35 * jag)) < 1.0


def get_terrain_weights(x: float, y: float, z: float) -> tuple[float, float, float, float]:
    """Return RGBA weights: R=Sand, G=DirtPath, B=CliffRock, A=UnderwaterBed (rest=Grass)."""
    r_lake = lake_norm_radius(x, y)
    sd_lake = (r_lake - 1.0) * 19.5
    d_inlet = inlet_stream_dist(x, y)
    d_outlet = outlet_stream_dist(x, y)
    d_up = upper_stream_dist(x, y)
    d_p = path_dist(x, y)

    # Slope factor from normal
    n = get_terrain_normal(x, y, eps=0.5)
    slope = 1.0 - max(0.0, min(1.0, n.z))

    # Deep underwater lagoon bed (keep shallow shelf < 1.2m sandy so golden sand glows around shore!)
    underwater = 0.0
    if z < -0.55 or (d_inlet < 1.9 and y > 10.0) or (d_outlet < 2.4 and y < -10.0) or (d_up < 1.8 and x > 18.0):
        underwater = smoothstep(-0.35, -1.85, z)
        if d_inlet < 1.9 and y > 10.0:
            underwater = max(underwater, 1.0 - smoothstep(1.0, 2.0, d_inlet))
        if d_outlet < 2.4 and y < -10.0:
            underwater = max(underwater, 1.0 - smoothstep(1.3, 2.5, d_outlet))

    # Wide sunny golden-cream sand shoreline band (#FFE194)
    sand = 0.0
    if sd_lake > -4.2 and sd_lake < 5.6 and z < 1.45:
        sand = (1.0 - smoothstep(2.8, 5.4, sd_lake)) * smoothstep(-4.2, -0.8, sd_lake)
    if d_inlet < 3.6 and y > 10.0 and z < 2.0:
        sand = max(sand, (1.0 - smoothstep(1.8, 3.6, d_inlet)) * 0.78)
    if d_outlet < 4.4 and y < -10.0 and z < 1.6:
        sand = max(sand, (1.0 - smoothstep(2.2, 4.2, d_outlet)) * 0.85)

    # Dirt path
    dirt = 0.0
    if d_p < 2.3 and z > 0.1:
        dirt = 1.0 - smoothstep(0.95, 2.25, d_p)
    # Village plaza warm dirt
    d_plaza = math.hypot((x + 24.5) / 6.5, (y - 14.5) / 5.5)
    if d_plaza < 1.2 and d_inlet > 2.3:
        dirt = max(dirt, (1.0 - smoothstep(0.6, 1.2, d_plaza)) * 0.85)

    # Cliff rock on steep slopes and high mountains
    rock = smoothstep(0.24, 0.48, slope)
    if z > 15.2:
        rock = max(rock, smoothstep(15.0, 18.5, z))

    # Normalize priorities cleanly so weights never sum > 1
    sand = max(0.0, sand * (1.0 - rock) * (1.0 - underwater * 0.5))
    dirt = max(0.0, dirt * (1.0 - rock) * (1.0 - underwater))
    total = sand + dirt + rock + underwater
    if total > 1.0:
        inv = 1.0 / total
        sand *= inv
        dirt *= inv
        rock *= inv
        underwater *= inv
    return (sand, dirt, rock, underwater)


def get_grass_density(x: float, y: float) -> float:
    """Return 0.0..1.0 mask for Geometry Nodes 3D grass tuft distribution."""
    # Never outside playable skirt margin
    if abs(x) > 65.0 or abs(y) > 65.0:
        return 0.0
    z = get_terrain_z(x, y)
    if z < 0.58:
        return 0.0
    # Avoid high snow-rocky peaks
    if z > 15.2:
        return 0.0

    r_lake = lake_norm_radius(x, y)
    sd_lake = (r_lake - 1.0) * 19.5
    if sd_lake < 3.4:
        return 0.0

    if inlet_stream_dist(x, y) < 3.0 and y > 10.0:
        return 0.0
    if outlet_stream_dist(x, y) < 3.6 and y < -10.0:
        return 0.0
    if upper_stream_dist(x, y) < 2.8 and x > 18.0 and y > 14.0:
        return 0.0

    # Keep dirt/cobblestone paths clear
    d_p = path_dist(x, y)
    if d_p < 1.55:
        return 0.0
    # Keep stone step corridor clear
    if dist_to_polyline_2d(x, y, RUINS_STEP_PATH) < 2.2:
        return 0.0
    # Keep village plaza clear
    if math.hypot((x + 24.5) / 5.4, (y - 14.5) / 4.4) < 1.0:
        return 0.0
    # Keep building pads clear
    for cx, cy, rx, ry in BUILDING_PADS:
        if math.hypot((x - cx) / rx, (y - cy) / ry) < 1.0:
            return 0.0

    # Keep steep cliff rock faces grass-free
    n = get_terrain_normal(x, y, eps=0.45)
    if n.z < 0.78:
        return 0.0

    # Keep skylight opening clear
    if is_in_skylight_cutout(x, y):
        return 0.0

    # Soft edge fade from paths & beach
    fade_beach = smoothstep(3.4, 5.2, sd_lake)
    fade_path = smoothstep(1.45, 2.35, d_p)
    fade_slope = smoothstep(0.78, 0.90, n.z)
    return max(0.0, min(1.0, fade_beach * fade_path * fade_slope))
