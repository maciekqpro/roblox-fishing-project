"""Core Blender 5.3.0 helpers, zero-slop geometry builders, and collection hygiene."""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


COLLECTION_NAMES = [
    "00_Terrain_Ground",
    "01_Water_System",
    "02_Cliffs_Mountains_Ruins",
    "03_Secret_Waterfall_Cave",
    "04_Village_FishShop",
    "05_Docks_Bridges_Paths",
    "06_Foliage_Trees_Grass",
    "07_Props_Lighting_FX",
    "08_Cameras_StudioLights",
]


def srgb_to_linear_channel(c: float) -> float:
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear(hex_str: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = hex_str.strip().lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (
        srgb_to_linear_channel(r),
        srgb_to_linear_channel(g),
        srgb_to_linear_channel(b),
        alpha,
    )


def hex_to_srgb(hex_str: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = hex_str.strip().lstrip("#")
    return (
        int(h[0:2], 16) / 255.0,
        int(h[2:4], 16) / 255.0,
        int(h[4:6], 16) / 255.0,
        alpha,
    )


def _unlink_collection_tree(col):
    for child in list(col.children):
        _unlink_collection_tree(child)
        bpy.data.collections.remove(child)


def clear_scene_and_create_collections() -> dict[str, bpy.types.Collection]:
    """Reset scene cleanly and create the 9 modular collections + hidden prototypes."""
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    # Remove all existing objects and sub-collections cleanly
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _unlink_collection_tree(scene.collection)

    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light)
    for curve in list(bpy.data.curves):
        bpy.data.curves.remove(curve)
    for ng in list(bpy.data.node_groups):
        bpy.data.node_groups.remove(ng)

    cols = {}
    for name in COLLECTION_NAMES:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
        cols[name] = col

    proto = bpy.data.collections.new("_Prototypes")
    cols["06_Foliage_Trees_Grass"].children.link(proto)
    proto.hide_viewport = True
    proto.hide_render = True
    cols["_Prototypes"] = proto
    return cols


def get_col(name: str) -> bpy.types.Collection:
    return bpy.data.collections[name]


def link_obj(obj: bpy.types.Object, col: bpy.types.Collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def finalize_bmesh(
    bm: bmesh.types.BMesh,
    name: str,
    col: bpy.types.Collection,
    mat: bpy.types.Material | None = None,
    smooth_angle_deg: float = 38.0,
    flat: bool = False,
    loc=(0.0, 0.0, 0.0),
    rot=(0.0, 0.0, 0.0),
    triangulate_ngons: bool = True,
) -> bpy.types.Object:
    """Clean normals, eliminate >4-gon faces, apply crisp angle shading, and link."""
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if triangulate_ngons:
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
    obj.rotation_euler = Euler(rot, "XYZ")
    if mat is not None:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj


def _hash3(x: float, y: float, z: float, seed: int = 0) -> float:
    n = math.sin(x * 12.9898 + y * 78.233 + z * 37.719 + seed * 19.31) * 43758.5453
    return n - math.floor(n)


def fbm3(v: Vector, seed: int = 0, octaves: int = 3) -> Vector:
    """Deterministic smooth-ish pseudo-3D vector noise without external deps."""
    acc = Vector((0.0, 0.0, 0.0))
    amp = 1.0
    freq = 1.0
    for o in range(octaves):
        px = v.x * freq + seed * 3.17 + o * 11.3
        py = v.y * freq - seed * 2.41 + o * 7.7
        pz = v.z * freq + seed * 5.03 - o * 5.1
        nx = math.sin(px * 1.7 + math.cos(py * 1.3 + pz * 0.9)) * math.cos(pz * 1.5 - py * 0.8)
        ny = math.sin(py * 1.9 + math.cos(pz * 1.4 - px * 1.1)) * math.cos(px * 1.2 + pz * 0.7)
        nz = math.sin(pz * 1.6 + math.cos(px * 1.2 + py * 1.5)) * math.cos(py * 1.4 - px * 0.9)
        acc += Vector((nx, ny, nz)) * amp
        amp *= 0.5
        freq *= 2.05
    return acc


def bm_add_beveled_box(
    bm: bmesh.types.BMesh,
    size: tuple[float, float, float],
    center=(0.0, 0.0, 0.0),
    rot_euler=(0.0, 0.0, 0.0),
    bevel: float = 0.025,
    segments: int = 1,
    mat_index: int = 0,
    taper_top: float = 1.0,
) -> list[bmesh.types.BMFace]:
    """Create a beveled, optionally tapered box in an existing BMesh."""
    sx, sy, sz = size
    m = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    prev_faces = set(bm.faces)
    prev_verts = set(bm.verts)
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    edges = list({e for v in verts for e in v.link_edges})

    for v in verts:
        top_mul = taper_top if v.co.z > 0.0 else 1.0
        v.co.x *= sx * top_mul
        v.co.y *= sy * top_mul
        v.co.z *= sz

    b = min(bevel, min(sx, sy, sz) * 0.28)
    if b > 0.0005:
        bmesh.ops.bevel(
            bm,
            geom=edges,
            offset=b,
            offset_type="OFFSET",
            segments=segments,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )

    faces = [f for f in bm.faces if f not in prev_faces and f.is_valid]
    verts = [v for v in bm.verts if v not in prev_verts and v.is_valid]
    bmesh.ops.transform(bm, matrix=m, verts=verts)
    for f in faces:
        f.material_index = mat_index
    return faces


def bm_add_faceted_rock(
    bm: bmesh.types.BMesh,
    radii: tuple[float, float, float],
    center=(0.0, 0.0, 0.0),
    rot_euler=(0.0, 0.0, 0.0),
    seed: int = 1,
    subdiv: int = 1,
    flatten_top: float = 0.0,
    flatten_bottom: float = 0.15,
    chisel: float = 0.45,
    mat_index: int = 0,
) -> list[bmesh.types.BMFace]:
    """Create a crisp chiseled, angular faceted stylized rock block (zero smooth blobs)."""
    rx, ry, rz = radii
    rng = random.Random(seed)
    # Build an irregular chiseled polygonal rock prism (2 stacked angular rings + chiseled caps)
    # for unmistakable Next-Gen stylized cliff/boulder facets!
    if subdiv <= 1:
        n_sides = rng.randint(6, 8)
        ang_offs = [rng.uniform(-0.18, 0.18) for _ in range(n_sides)]
        r_bot = [rng.uniform(0.80, 1.15) for _ in range(n_sides)]
        r_mid = [rng.uniform(0.78, 1.12) * (1.0 - 0.12 * chisel) for _ in range(n_sides)]
        r_top = [rng.uniform(0.55, 0.85) * (1.0 - 0.15 * flatten_top) for _ in range(n_sides)]

        ring_bot = []
        ring_mid = []
        ring_top = []
        for k in range(n_sides):
            a = (2.0 * math.pi * k / n_sides) + ang_offs[k]
            ca, sa = math.cos(a), math.sin(a)
            z_b = -1.0 + 0.25 * flatten_bottom + rng.uniform(-0.12, 0.12)
            z_m = rng.uniform(-0.15, 0.22)
            z_t = (0.72 if flatten_top > 0.25 else 0.96) + rng.uniform(-0.12, 0.12) * (1.0 - flatten_top)
            ring_bot.append(bm.verts.new((ca * r_bot[k] * rx, sa * r_bot[k] * ry, z_b * rz)))
            ring_mid.append(bm.verts.new((ca * r_mid[k] * rx, sa * r_mid[k] * ry, z_m * rz)))
            ring_top.append(bm.verts.new((ca * r_top[k] * rx, sa * r_top[k] * ry, z_t * rz)))

        bot_c = bm.verts.new((rng.uniform(-0.1, 0.1) * rx, rng.uniform(-0.1, 0.1) * ry, (-1.0 + 0.25 * flatten_bottom) * rz))
        top_c = bm.verts.new((rng.uniform(-0.12, 0.12) * rx, rng.uniform(-0.12, 0.12) * ry, (0.76 if flatten_top > 0.25 else 1.05) * rz))

        faces = []
        verts = list(ring_bot) + list(ring_mid) + list(ring_top) + [bot_c, top_c]
        for k in range(n_sides):
            k1 = (k + 1) % n_sides
            faces.append(bm.faces.new((ring_bot[k], ring_bot[k1], ring_mid[k1], ring_mid[k])))
            faces.append(bm.faces.new((ring_mid[k], ring_mid[k1], ring_top[k1], ring_top[k])))
            faces.append(bm.faces.new((ring_top[k], ring_top[k1], top_c)))
            faces.append(bm.faces.new((ring_bot[k1], ring_bot[k], bot_c)))
    else:
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        verts = ret["verts"]
        faces = list({f for v in verts for f in v.link_faces})
        planes = []
        for _ in range(9):
            n = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.85, 0.9))).normalized()
            d = rng.uniform(0.58, 0.84)
            planes.append((n, d))

        for v in verts:
            p = v.co.copy()
            disp = fbm3(p * 1.6, seed=seed, octaves=2)
            p += disp * (0.16 * chisel)
            for n, d in planes:
                proj = p.dot(n)
                if proj > d:
                    p -= n * ((proj - d) * (0.78 + 0.18 * chisel))
            if flatten_top > 0.0 and p.z > 0.30:
                p.z = 0.30 + (p.z - 0.30) * (1.0 - flatten_top)
            if flatten_bottom > 0.0 and p.z < -0.25:
                p.z = -0.25 + (p.z + 0.25) * (1.0 - flatten_bottom)
            v.co = Vector((p.x * rx, p.y * ry, p.z * rz))

    m = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=verts)
    for f in faces:
        if f.is_valid:
            f.material_index = mat_index
    return faces


def bm_add_tapered_cyl(
    bm: bmesh.types.BMesh,
    r1: float,
    r2: float,
    height: float,
    segments: int = 10,
    center=(0.0, 0.0, 0.0),
    rot_euler=(0.0, 0.0, 0.0),
    cap_ends: bool = True,
    bevel_caps: float = 0.0,
    mat_index: int = 0,
) -> list[bmesh.types.BMFace]:
    """Create a tapered cylinder centered vertically around local Z=0."""
    prev_faces = set(bm.faces)
    prev_verts = set(bm.verts)
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=segments,
        radius1=r1,
        radius2=r2,
        depth=height,
    )
    verts = ret["verts"]
    faces = list({f for v in verts for f in v.link_faces})
    if bevel_caps > 0.0005 and cap_ends:
        cap_edges = [
            e
            for e in {e for f in faces for e in f.edges}
            if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4
        ]
        if cap_edges:
            bmesh.ops.bevel(
                bm,
                geom=cap_edges,
                offset=min(bevel_caps, min(r1, r2, height) * 0.25),
                segments=1,
                affect="EDGES",
                clamp_overlap=True,
            )
    faces = [f for f in bm.faces if f not in prev_faces and f.is_valid]
    verts = [v for v in bm.verts if v not in prev_verts and v.is_valid]
    m = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=verts)
    for f in faces:
        f.material_index = mat_index
    return faces


def bm_add_tube_path(
    bm: bmesh.types.BMesh,
    points: list[Vector],
    radii: list[float] | float,
    segments: int = 8,
    closed: bool = False,
    cap_ends: bool = True,
    mat_index: int = 0,
) -> list[bmesh.types.BMFace]:
    """Sweep a circular cross-section along a 3D polyline using parallel transport."""
    n_pts = len(points)
    if n_pts < 2:
        return []
    if isinstance(radii, (int, float)):
        r_list = [float(radii)] * n_pts
    else:
        r_list = list(radii)

    rings = []
    tangents = []
    for i in range(n_pts):
        if closed:
            t = (points[(i + 1) % n_pts] - points[(i - 1) % n_pts]).normalized()
        elif i == 0:
            t = (points[1] - points[0]).normalized()
        elif i == n_pts - 1:
            t = (points[-1] - points[-2]).normalized()
        else:
            t = (points[i + 1] - points[i - 1]).normalized()
        if t.length < 1e-6:
            t = Vector((0, 0, 1))
        tangents.append(t)

    up = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
    n_vec = tangents[0].cross(up).normalized()
    b_vec = tangents[0].cross(n_vec).normalized()

    for i, p in enumerate(points):
        t = tangents[i]
        # Parallel transport frame
        n_vec = (n_vec - t * n_vec.dot(t))
        if n_vec.length < 1e-5:
            alt = Vector((1, 0, 0)) if abs(t.x) < 0.8 else Vector((0, 1, 0))
            n_vec = t.cross(alt).normalized()
        else:
            n_vec.normalize()
        b_vec = t.cross(n_vec).normalized()
        r = r_list[i]
        ring = []
        for k in range(segments):
            ang = 2.0 * math.pi * k / segments
            offset = (n_vec * math.cos(ang) + b_vec * math.sin(ang)) * r
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    faces = []
    ring_count = n_pts if closed else n_pts - 1
    for i in range(ring_count):
        r0 = rings[i]
        r1 = rings[(i + 1) % n_pts]
        for k in range(segments):
            k1 = (k + 1) % segments
            f = bm.faces.new((r0[k], r0[k1], r1[k1], r1[k]))
            f.material_index = mat_index
            faces.append(f)

    if cap_ends and not closed:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mat_index
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mat_index
        faces.extend([f0, f1])
    return faces


def bm_add_catenary_rope(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    sag: float = 0.45,
    radius: float = 0.03,
    steps: int = 12,
    segments: int = 6,
    mat_index: int = 0,
) -> list[Vector]:
    """Add a sagging catenary/parabolic cable and return its sampled 3D points."""
    pts = []
    for i in range(steps + 1):
        u = i / steps
        p = p0.lerp(p1, u)
        p.z -= 4.0 * sag * u * (1.0 - u)
        pts.append(p)
    bm_add_tube_path(bm, pts, radius, segments=segments, cap_ends=True, mat_index=mat_index)
    return pts
