"""
phase7_aaa_master_overhaul.py
Autonomous AAA Roblox Fishing Map Overhaul & Living Environmental VFX Pipeline
for `assets/models/FishingMap_NextGen_AAA.blend` (Blender 5.3+).

Strictly upgrades the existing map (NEVER rebuilds layout from scratch) obeying:
  - ObsidianVault/05_3D_QUALITY_AND_ANIMATION_STANDARDS.md (Zero-Slop, 0 N-gons, AgX - Punchy)
  - ObsidianVault/07_FISHING_MAP_NEXTGEN_AAA.md (Zero boats, zero campfires/tents, zero 3D grass carpet, empty cave pedestal)
  - roblox-blender-modeling, lihfolk-worldbuilding, lihfolk-vfx & LihFolk Vault V2 lighting/VFX rules.
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


ROOT_DIR = r"d:\moje pliki\Desktop\roblox studio project"
BLEND_PATH = os.path.join(ROOT_DIR, "assets", "models", "FishingMap_NextGen_AAA.blend")
RENDER_DIR = os.path.join(ROOT_DIR, "renders", "phase_aaa_overhaul")


def srgb_to_linear(hex_str: str):
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    def conv(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (conv(r), conv(g), conv(b), 1.0)


def ensure_collection(name: str, scene: bpy.types.Scene) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        scene.collection.children.link(col)
    elif col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def link_exclusively(obj: bpy.types.Object, col: bpy.types.Collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def remove_object_if_exists(name: str):
    o = bpy.data.objects.get(name)
    if o is not None:
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if data and data.users == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Light):
                bpy.data.lights.remove(data)
            elif isinstance(data, bpy.types.Camera):
                bpy.data.cameras.remove(data)


def finalize_bmesh(bm: bmesh.types.BMesh, name: str, col: bpy.types.Collection, mats: list, smooth: bool = False):
    remove_object_if_exists(name)
    # Zero N-gons guarantee!
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = smooth
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def raycast_ground_z(x: float, y: float, terrain_obj: bpy.types.Object, fallback: float = 0.0) -> float:
    origin = Vector((x, y, 40.0))
    direction = Vector((0.0, 0.0, -1.0))
    inv = terrain_obj.matrix_world.inverted()
    hit, loc, _norm, _idx = terrain_obj.ray_cast(inv @ origin, (inv.to_3x3() @ direction).normalized())
    if hit:
        return (terrain_obj.matrix_world @ loc).z
    return fallback


def make_styled_mat(
    name: str,
    hex_col: str,
    roughness: float = 0.55,
    ao_strength: float = 0.35,
    ao_dist: float = 0.7,
    emission_hex: str = None,
    emission_strength: float = 0.0,
    alpha: float = 1.0,
    fresnel_soft: bool = False,
    metallic: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    lin = srgb_to_linear(hex_col)
    mat.diffuse_color = lin
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    if emission_hex and emission_strength > 0.0:
        e_lin = srgb_to_linear(emission_hex)
        bsdf.inputs["Base Color"].default_value = lin
        bsdf.inputs["Emission Color"].default_value = e_lin
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    else:
        # Subtle AO + macro noise tonal variation
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        ao.inputs["Color"].default_value = lin
        ao.location = (-260, 140)

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = ao_strength
        mix_ao.location = (-20, 120)
        mix_ao.inputs["A"].default_value = lin
        nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    if fresnel_soft and alpha < 0.99:
        # Soft Fresnel-faded translucent shell (ideal for mist, smoke, sunbeams, lantern halos!)
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transp.location = (220, -240)
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.42
        lw.location = (-120, -200)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 1.0
        mr.inputs["To Min"].default_value = alpha
        mr.inputs["To Max"].default_value = 0.0
        mr.clamp = True
        mr.location = (60, -200)
        nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])

        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        mix_sh.location = (430, -80)
        nt.links.new(mr.outputs["Result"], mix_sh.inputs["Fac"])
        nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])

        # Bypass shadow rays so soft VFX/mist/halos never cast harsh dark shadows!
        lp = nt.nodes.new("ShaderNodeLightPath")
        lp.location = (220, -400)
        mix_sh2 = nt.nodes.new("ShaderNodeMixShader")
        mix_sh2.location = (560, -80)
        out.location = (740, -80)
        nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh2.inputs["Fac"])
        nt.links.new(mix_sh.outputs["Shader"], mix_sh2.inputs[1])
        nt.links.new(transp.outputs["BSDF"], mix_sh2.inputs[2])
        nt.links.new(mix_sh2.outputs["Shader"], out.inputs["Surface"])
    elif alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    return mat


# =============================================================================
# SECTION 2: TERRAIN, WORLD-SPACE ROBLOX STUDS, CLIFFS & HORIZON FRAMING
# =============================================================================
def upgrade_terrain_studs_and_cliffs(scene: bpy.types.Scene):
    # 1. Sharpen NG_WorldSpace_Roblox_Studs (crisp raised studs, zero vertical cliff stretch!)
    ng = bpy.data.node_groups.get("NG_WorldSpace_Roblox_Studs")
    if ng:
        for n in ng.nodes:
            if n.type == "MAP_RANGE" and abs(n.inputs["From Min"].default_value - 0.58) < 0.06:
                n.inputs["From Min"].default_value = 0.55
                n.inputs["From Max"].default_value = 0.85
            elif n.type == "BUMP":
                n.inputs["Distance"].default_value = 0.055
            elif n.type == "MATH" and n.name == "Math.009":
                # Stronger stud-top specular contrast (0.50 glossy stud tops vs 0.78 base!)
                n.inputs[1].default_value = 0.24

    # 2. Boost P3_Terrain_MasterStud crispness, stud bump & sunlit green macro vibrancy!
    tmat = bpy.data.materials.get("P3_Terrain_MasterStud")
    if tmat and tmat.use_nodes:
        nt = tmat.node_tree
        for n in nt.nodes:
            if n.type == "GROUP" and n.node_tree and n.node_tree.name == "NG_WorldSpace_Roblox_Studs":
                n.inputs["Stud Scale"].default_value = 1.40
                n.inputs["Bump Strength"].default_value = 0.72
                n.inputs["Color Contrast"].default_value = 0.135
                n.inputs["Base Roughness"].default_value = 0.78
            elif n.type == "AMBIENT_OCCLUSION":
                n.inputs["Distance"].default_value = 1.15
            elif n.type == "MIX" and n.name == "Mix.005":
                n.inputs["Factor"].default_value = 0.38
            elif n.type == "MIX" and n.name == "Mix":
                # Sunlit crests (#4EE639) -> lush valleys (#2EC93B)
                n.inputs["A"].default_value = srgb_to_linear("#2EC93B")
                n.inputs["B"].default_value = srgb_to_linear("#4EE639")
            elif n.type == "MIX" and n.name == "Mix.001":
                # Warm edge highlights (#63F24B)
                n.inputs["B"].default_value = srgb_to_linear("#63F24B")
            elif n.type == "MIX" and n.name == "Mix.002":
                # Golden-cream sand banks (#FFE296)
                n.inputs["B"].default_value = srgb_to_linear("#FFE296")

    # 3. Deepen crevice Ambient Occlusion on cliff rocks & mountains (Distance 0.7, Multiply 0.40)
    for mname in ("P3_Cliff_Stone", "P1_Cliff_Stone", "P1_Mountain_Rock", "P3_Alpine_Rock", "P3_Cliff_GrassStud"):
        m = bpy.data.materials.get(mname)
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "AMBIENT_OCCLUSION":
                    n.inputs["Distance"].default_value = 0.70
                elif n.type == "GROUP" and n.node_tree and "Stud" in n.node_tree.name:
                    if "Bump Strength" in n.inputs:
                        n.inputs["Bump Strength"].default_value = 0.68
                    if "Color Contrast" in n.inputs:
                        n.inputs["Color Contrast"].default_value = 0.13

    # 4. Eliminate flat upper-left horizon cutoff (X=-58..-18, Y=34..52) with a natural jagged alpine spur + framing pines!
    col_cliffs = ensure_collection("01_CLIFFS_AND_MOUNTAINS", scene)
    col_foliage = ensure_collection("06_WORLD_FOLIAGE_TREES", scene)
    terrain_obj = bpy.data.objects.get("Terrain_Main_Ground")

    mat_rock = bpy.data.materials.get("P3_Cliff_Stone") or make_styled_mat("AAA_AlpineSpur_Rock", "#66748A", 0.75, 0.42, 0.7)
    mat_snow = bpy.data.materials.get("P1_Mountain_Snow") or make_styled_mat("AAA_AlpineSpur_Snow", "#F5FAFF", 0.42, 0.25, 0.7)

    rng = random.Random(7021)
    bm = bmesh.new()
    # Sculpted jagged NW background alpine ridge blocking flat green map rim cleanly!
    spurs = [
        ((-50.0, 46.0, 4.5), 14.5, 11.5, 22.0, True),
        ((-36.5, 49.0, 5.0), 13.0, 10.5, 25.5, True),
        ((-23.0, 45.5, 4.0), 11.5, 9.0, 18.5, False),
        ((-60.5, 36.0, 4.5), 12.0, 11.0, 17.0, False),
    ]
    for (cx, cy, cz), rx, ry, h, has_snow in spurs:
        # Faceted asymmetrical low-poly alpine peak built cleanly with 7 sides & layered ridge steps
        segs = 7
        rings = [
            (0.0, 1.0, 0.0),
            (0.32, 0.76, 0.18),
            (0.62, 0.48, -0.15),
            (0.84, 0.22, 0.12),
        ]
        ring_verts = []
        for zf, rf, twist in rings:
            rv = []
            for s in range(segs):
                a = (s / segs) * math.tau + twist + rng.uniform(-0.14, 0.14)
                rad_jit = rf * rng.uniform(0.86, 1.15)
                vx = cx + math.cos(a) * rx * rad_jit
                vy = cy + math.sin(a) * ry * rad_jit
                vz = cz + zf * h + rng.uniform(-0.5, 0.6) * (0.3 + zf)
                rv.append(bm.verts.new((vx, vy, vz)))
            ring_verts.append(rv)
        apex = bm.verts.new((cx + rng.uniform(-1.2, 1.2), cy + rng.uniform(-1.0, 1.0), cz + h))
        for ri in range(len(ring_verts) - 1):
            r0, r1 = ring_verts[ri], ring_verts[ri + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.material_index = 1 if (has_snow and ri >= 2 and (s % 2 == 0 or ri == 2)) else 0
        top_r = ring_verts[-1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((top_r[s], top_r[sn], apex))
            f.material_index = 1 if has_snow else 0
    finalize_bmesh(bm, "AAA_Alpine_NW_HorizonRidge", col_cliffs, [mat_rock, mat_snow], smooth=False)

    # Frame the far-NW hillside with organic linked pine instances (from Phase 1 hero pines!)
    pine_templates = [bpy.data.objects.get(n) for n in ("Nature_Pine_Tall", "Nature_Pine_Medium", "Nature_Pine_Bent")]
    pine_templates = [t for t in pine_templates if t is not None]
    for old_o in list(col_foliage.objects):
        if old_o.name.startswith("AAA_NW_HorizonPine_"):
            bpy.data.objects.remove(old_o, do_unlink=True)
    if pine_templates and terrain_obj:
        nw_spots = [
            (-52.5, 30.0, 1.25), (-46.0, 34.5, 1.32), (-39.5, 36.0, 1.28),
            (-32.0, 35.5, 1.22), (-25.5, 34.0, 1.18), (-56.0, 22.0, 1.24),
            (-54.5, 14.0, 1.20), (-49.0, 38.5, 1.36), (-42.0, 40.0, 1.34),
            (-28.5, 38.5, 1.26),
        ]
        for idx, (px, py, sc) in enumerate(nw_spots):
            tpl = pine_templates[idx % len(pine_templates)]
            gz = raycast_ground_z(px, py, terrain_obj, 6.0)
            inst = bpy.data.objects.new(f"AAA_NW_HorizonPine_{idx+1:02d}", tpl.data)
            inst.location = (px, py, gz - 0.35)
            inst.rotation_euler = (rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), rng.uniform(0, math.tau))
            inst.scale = (sc, sc, sc * rng.uniform(0.95, 1.12))
            col_foliage.objects.link(inst)

    # 5. Add creeping hanging 3D cliffside vines + staircase flanking timber posts!
    mat_vine = make_styled_mat("AAA_CliffVine_Lush", "#28B838", 0.58, 0.35, 0.5)
    mat_post = make_styled_mat("AAA_StairPost_Wood", "#8C5228", 0.65, 0.40, 0.6)
    bm_vines = bmesh.new()
    vine_anchors = [
        (-10.2, 16.4, 11.3, 4.6), (-5.8, 16.0, 11.4, 3.8), (1.2, 15.8, 11.5, 5.1),
        (7.4, 15.6, 11.4, 4.2), (12.6, 16.2, 11.3, 3.5), (22.8, 15.6, 11.5, 4.4),
        (26.5, 13.8, 11.4, 3.9), (30.8, 11.4, 11.3, 3.4),
    ]
    for (vx, vy, vz, vlen) in vine_anchors:
        segs = 7
        for si in range(segs):
            t0 = si / segs
            t1 = (si + 1) / segs
            z0 = vz - t0 * vlen
            z1 = vz - t1 * vlen
            sway0 = math.sin(si * 0.9 + vx) * 0.16
            sway1 = math.sin((si + 1) * 0.9 + vx) * 0.16
            bmesh.ops.create_cube(
                bm_vines, size=1.0,
                matrix=Matrix.Translation((vx + (sway0 + sway1) * 0.5, vy - 0.25, (z0 + z1) * 0.5))
                @ Matrix.Diagonal((0.14, 0.12, (z0 - z1) + 0.08, 1.0)),
            )
            # Chunky faceted leaf diamond off every other segment!
            side = 1 if si % 2 == 0 else -1
            bmesh.ops.create_icosphere(
                bm_vines, subdivisions=1, radius=0.22,
                matrix=Matrix.Translation((vx + sway1 + side * 0.22, vy - 0.32, z1 + 0.12))
                @ Matrix.Diagonal((1.2, 0.55, 0.85, 1.0)),
            )
    finalize_bmesh(bm_vines, "AAA_Cliffs_HangingVines", col_cliffs, [mat_vine], smooth=False)

    # Rustic timber guide posts along the right-side stone staircase!
    bm_posts = bmesh.new()
    stair_posts = [
        (35.8, -1.8), (37.8, 1.2), (38.8, 4.4), (37.6, 7.6), (35.8, 10.2),
        (33.2, 0.2), (34.4, 3.6), (34.0, 6.8),
    ]
    if terrain_obj:
        for px, py in stair_posts:
            gz = raycast_ground_z(px, py, terrain_obj, 4.0)
            bmesh.ops.create_cone(
                bm_posts, cap_ends=True, cap_tris=True, segments=6,
                radius1=0.17, radius2=0.13, depth=1.35,
                matrix=Matrix.Translation((px, py, gz + 0.55)) @ Euler((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0)).to_matrix().to_4x4(),
            )
    finalize_bmesh(bm_posts, "AAA_Staircase_RusticPosts", col_cliffs, [mat_post], smooth=False)


# =============================================================================
# SECTION 3: NEXT-GEN CRYSTAL WATER, SHORELINE FOAM, KELP & HERO WATERFALL
# =============================================================================
def upgrade_water_and_waterfall(scene: bpy.types.Scene):
    col_water = ensure_collection("00_TERRAIN_AND_WATER", scene)
    terrain_obj = bpy.data.objects.get("Terrain_Main_Ground")

    # 1. Upgrade P3_Crystal_Water to vibrant tropical turquoise (#24E6FF) -> radiant azure (#0A86FF)!
    wmat = bpy.data.materials.get("P3_Crystal_Water")
    if wmat and wmat.use_nodes:
        nt = wmat.node_tree
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Roughness"].default_value = 0.045
                n.inputs["IOR"].default_value = 1.333
                if "Coat Weight" in n.inputs:
                    n.inputs["Coat Weight"].default_value = 0.35
                if "Coat Roughness" in n.inputs:
                    n.inputs["Coat Roughness"].default_value = 0.03
            elif n.type == "BSDF_TRANSPARENT":
                n.inputs["Color"].default_value = srgb_to_linear("#4DF0FF")
            elif n.type == "MIX" and n.name == "Mix":
                # Shallow electric crystal aqua -> vibrant tropical cerulean!
                n.inputs["A"].default_value = srgb_to_linear("#1CEEFF")
                n.inputs["B"].default_value = srgb_to_linear("#0098FF")
            elif n.type == "MAP_RANGE" and n.name == "Map Range":
                # Delicate soft stylized caustics (Opacity <= 0.16!)
                n.inputs["To Max"].default_value = 0.16
            elif n.type == "MAP_RANGE" and n.name == "Map Range.001":
                # Crystal-clear depth visibility so underwater fish & kelp shine cleanly!
                n.inputs["To Min"].default_value = 0.18
                n.inputs["To Max"].default_value = 0.58
            elif n.type == "MAP_RANGE" and n.name == "Map Range.002":
                # Keep Fresnel reflection luminous but never washing out the turquoise tint
                n.inputs["To Min"].default_value = 0.12
                n.inputs["To Max"].default_value = 0.65

    # 2. Chunky Stylized Pure-White Shoreline Foam Ribbon hugging lake rim, dock pilings & bridge!
    mat_foam = make_styled_mat("AAA_Water_ChunkyFoam", "#FFFFFF", roughness=0.35, ao_strength=0.12, emission_hex="#E8FAFF", emission_strength=0.45)
    bm_foam = bmesh.new()
    rng = random.Random(3033)
    # Sample shoreline contour around lake (Z ~ 0.0 on Terrain_Main_Ground) cleanly via polar raymarch!
    if terrain_obj:
        for i in range(92):
            ang = (i / 92.0) * math.tau
            # March outward from lake center (1.5, -2.0) until terrain crosses water level Z = -0.05
            cx0, cy0 = 1.5, -2.0
            found = None
            for step in range(40):
                r = 8.0 + step * 0.65
                sx = cx0 + math.cos(ang) * r
                sy = cy0 + math.sin(ang) * r
                gz = raycast_ground_z(sx, sy, terrain_obj, -3.0)
                if gz > -0.06:
                    found = (sx - math.cos(ang) * 0.35, sy - math.sin(ang) * 0.35)
                    break
            if found:
                fx, fy = found
                # Skip right across waterfall base (handled by splash crown)
                if 13.5 < fx < 21.5 and 11.5 < fy < 19.0:
                    continue
                rad = rng.uniform(0.42, 0.76)
                bmesh.ops.create_icosphere(
                    bm_foam, subdivisions=1, radius=rad,
                    matrix=Matrix.Translation((fx, fy, 0.015))
                    @ Euler((0, 0, ang)).to_matrix().to_4x4()
                    @ Matrix.Diagonal((0.72, 1.55, 0.14, 1.0)),
                )
        # Foam collars tightly wrapping the 3 docks & bridge abutments!
        collar_pts = [
            (-16.2, 2.5, 0.9), (-14.5, 2.0, 0.8), (-18.5, 0.5, 0.75),
            (-13.8, -13.2, 0.95), (-12.5, -14.8, 0.85), (-16.8, -16.8, 0.85),
            (17.0, -7.2, 0.9), (18.2, -9.0, 0.8), (21.5, -6.5, 0.8),
            (18.0, -21.5, 1.0), (25.5, -20.5, 1.0),
        ]
        for px, py, r in collar_pts:
            bmesh.ops.create_icosphere(
                bm_foam, subdivisions=1, radius=r,
                matrix=Matrix.Translation((px, py, 0.02)) @ Matrix.Diagonal((1.15, 0.95, 0.12, 1.0)),
            )
    finalize_bmesh(bm_foam, "AAA_Lake_ChunkyShorelineFoam", col_water, [mat_foam], smooth=False)

    # 3. Stylized Swaying Underwater Kelp / Seaweed Tufts on the sandy lakebed!
    mat_kelp = make_styled_mat("AAA_Lakebed_Kelp", "#1EC97C", roughness=0.48, ao_strength=0.35)
    mat_kelp_tip = make_styled_mat("AAA_Lakebed_KelpTip", "#4DF5A0", roughness=0.40, ao_strength=0.25)
    bm_kelp = bmesh.new()
    if terrain_obj:
        kelp_spots = [
            (-11.5, 4.5), (-9.0, -3.5), (-7.2, -10.5), (-1.5, -12.5),
            (5.5, -11.8), (11.5, -8.5), (14.2, -2.0), (13.0, 5.8),
            (6.8, 9.2), (-2.5, 9.5), (-8.5, 8.2), (1.8, -5.2),
            (-4.2, 1.8), (8.2, 1.5), (10.5, -14.2), (-13.0, -7.8),
        ]
        for kx, ky in kelp_spots:
            kz = raycast_ground_z(kx, ky, terrain_obj, -2.4)
            if kz > -0.55:
                continue
            blades = rng.randint(3, 5)
            for b in range(blades):
                bx = kx + rng.uniform(-0.55, 0.55)
                by = ky + rng.uniform(-0.55, 0.55)
                bh = min(abs(kz) - 0.35, rng.uniform(0.95, 1.85))
                if bh < 0.4:
                    continue
                yaw = rng.uniform(0, math.tau)
                segs = 4
                for s in range(segs):
                    t0, t1 = s / segs, (s + 1) / segs
                    sway = math.sin(t1 * math.pi * 1.15 + b) * 0.22
                    w = (1.0 - t0 * 0.65) * 0.22
                    res = bmesh.ops.create_cube(
                        bm_kelp, size=1.0,
                        matrix=Matrix.Translation((bx + math.cos(yaw) * sway, by + math.sin(yaw) * sway, kz + (t0 + t1) * 0.5 * bh))
                        @ Euler((0, 0, yaw)).to_matrix().to_4x4()
                        @ Matrix.Diagonal((w, 0.06, bh / segs + 0.05, 1.0)),
                    )
                    mat_i = 1 if s >= 2 else 0
                    for v in res["verts"]:
                        for f in v.link_faces:
                            f.material_index = mat_i
    finalize_bmesh(bm_kelp, "AAA_Lakebed_StylizedKelp", col_water, [mat_kelp, mat_kelp_tip], smooth=False)

    # 4. Enhance Waterfall Plunge Pool with rich billowing white splash crown + concentric expanding foam rings!
    bm_wf = bmesh.new()
    wf_x, wf_y = 17.4, 13.8
    # Billowing splash puffs around waterfall base
    for i in range(18):
        ang = (i / 18.0) * math.tau
        rad = rng.uniform(1.6, 3.4)
        px = wf_x + math.cos(ang) * rad * 1.15
        py = wf_y + math.sin(ang) * rad * 0.85
        sz = rng.uniform(0.65, 1.35)
        bmesh.ops.create_icosphere(
            bm_wf, subdivisions=1, radius=sz,
            matrix=Matrix.Translation((px, py, rng.uniform(0.25, 1.25))) @ Matrix.Diagonal((1.15, 1.0, 0.85, 1.0)),
        )
    # 3 expanding concentric white foam rings rippling into the lake
    for ring_r, thick in ((4.4, 0.28), (6.2, 0.20), (8.2, 0.14)):
        segs = 28
        for s in range(segs):
            a0 = math.pi * 1.05 + (s / segs) * math.pi * 0.92
            a1 = math.pi * 1.05 + ((s + 1) / segs) * math.pi * 0.92
            am = 0.5 * (a0 + a1)
            mx = wf_x + math.cos(am) * ring_r
            my = wf_y + math.sin(am) * ring_r * 0.82
            seg_len = ring_r * (a1 - a0) * 1.06
            bmesh.ops.create_cube(
                bm_wf, size=1.0,
                matrix=Matrix.Translation((mx, my, 0.03))
                @ Euler((0, 0, am + math.pi * 0.5)).to_matrix().to_4x4()
                @ Matrix.Diagonal((seg_len, thick, 0.06, 1.0)),
            )
    finalize_bmesh(bm_wf, "AAA_Waterfall_SplashCrownAndRings", col_water, [mat_foam], smooth=False)


# =============================================================================
# SECTION 4: HERO ARCHITECTURE & STORYTELLING POLISH (FISH SHOP, COTTAGES, RUINS)
# =============================================================================
def upgrade_architecture_and_ruins(scene: bpy.types.Scene):
    col_village = ensure_collection("04_WORLD_VILLAGE", scene)
    col_cliffs = ensure_collection("01_CLIFFS_AND_MOUNTAINS", scene)

    # 1. Nudge Village_Lantern_FishShop slightly aside so Fish Shop front steps are 100% unobstructed!
    fs_lantern = bpy.data.objects.get("Village_Lantern_FishShop")
    fs_light = bpy.data.objects.get("Village_Lantern_FishShop_Light")
    if fs_lantern and fs_lantern.location.x < -19.2:
        fs_lantern.location.x += 1.35
        fs_lantern.location.y -= 0.45
        if fs_light:
            fs_light.location.x += 1.35
            fs_light.location.y -= 0.45

    # 2. Enrich FISH SHOP interior & counter with colorful glowing glass bait jars, rod rack & tackle props!
    fs = bpy.data.objects.get("World_Village_FishShop")
    if fs:
        mat_jar_cyan = make_styled_mat("AAA_BaitJar_Cyan", "#28F0FF", 0.15, 0.15, emission_hex="#28F0FF", emission_strength=2.2)
        mat_jar_gold = make_styled_mat("AAA_BaitJar_Gold", "#FFD43B", 0.15, 0.15, emission_hex="#FFD43B", emission_strength=2.2)
        mat_jar_pink = make_styled_mat("AAA_BaitJar_Pink", "#FF4D8D", 0.15, 0.15, emission_hex="#FF4D8D", emission_strength=2.2)
        mat_cork = make_styled_mat("AAA_Jar_Cork", "#9C6434", 0.72, 0.35)
        mat_wood_rack = make_styled_mat("AAA_FishShop_WoodRack", "#7C4520", 0.62, 0.38)
        mat_rod_blue = make_styled_mat("AAA_DisplayRod_Blue", "#1C9BFF", 0.35, 0.25)
        mat_rod_gold = make_styled_mat("AAA_DisplayRod_Gold", "#FFBE26", 0.28, 0.25, metallic=0.35)

        bm = bmesh.new()
        mw = fs.matrix_world
        # Array of colorful glowing bait jars on Fish Shop front counter (local Y ~ -1.8, Z ~ 1.88) & back shelf!
        jar_locals = [
            (-2.1, -1.75, 1.92, 0), (-1.45, -1.78, 1.92, 1), (-0.85, -1.72, 1.92, 2),
            (0.95, -1.76, 1.92, 0), (1.60, -1.74, 1.92, 1), (2.15, -1.78, 1.92, 2),
            (-1.8, 0.85, 2.55, 1), (-1.1, 0.85, 2.55, 0), (1.1, 0.85, 2.55, 2), (1.8, 0.85, 2.55, 0),
        ]
        for lx, ly, lz, mi in jar_locals:
            wpos = mw @ Vector((lx, ly, lz))
            res = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=True, segments=8,
                radius1=0.16, radius2=0.14, depth=0.34,
                matrix=Matrix.Translation(wpos + Vector((0, 0, 0.17))),
            )
            for v in res["verts"]:
                for f in v.link_faces:
                    f.material_index = mi
            res_c = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=True, segments=8,
                radius1=0.11, radius2=0.10, depth=0.10,
                matrix=Matrix.Translation(wpos + Vector((0, 0, 0.38))),
            )
            for v in res_c["verts"]:
                for f in v.link_faces:
                    f.material_index = 3

        # Leaning stylized fishing rod rack on right porch edge of Fish Shop!
        rack_base = mw @ Vector((3.55, -1.25, 0.85))
        rot_z = fs.rotation_euler.z
        res_r = bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=Matrix.Translation(rack_base + Vector((0, 0, 0.55))) @ Euler((0, 0, rot_z)).to_matrix().to_4x4() @ Matrix.Diagonal((0.35, 1.15, 1.10, 1.0)),
        )
        for v in res_r["verts"]:
            for f in v.link_faces:
                f.material_index = 4
        for ri, ry_off in enumerate((-0.36, 0.0, 0.36)):
            rod_p = mw @ Vector((3.58, -1.25 + ry_off, 1.85))
            res_rod = bmesh.ops.create_cone(
                bm, cap_ends=True, cap_tris=True, segments=6,
                radius1=0.055, radius2=0.018, depth=2.65,
                matrix=Matrix.Translation(rod_p) @ Euler((0.12, -0.18, rot_z)).to_matrix().to_4x4(),
            )
            rmi = 5 if ri % 2 == 0 else 6
            for v in res_rod["verts"]:
                for f in v.link_faces:
                    f.material_index = rmi

        finalize_bmesh(
            bm, "AAA_FishShop_BaitJarsAndRodRack", col_village,
            [mat_jar_cyan, mat_jar_gold, mat_jar_pink, mat_cork, mat_wood_rack, mat_rod_blue, mat_rod_gold],
            smooth=False,
        )

    # 3. Deepen cottage warm interior window glow!
    for m in bpy.data.materials:
        if "Window" in m.name and "Glow" in m.name and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Emission Color"].default_value = srgb_to_linear("#FFD166")
                    n.inputs["Emission Strength"].default_value = 5.8

    # 4. Elevate & Hero-Scale Upper-Right Ancient Mossy Ruins + Add Glowing Cyan Runes (Secret Cave visual clue!)
    ruins = bpy.data.objects.get("World_Ruins_HeroArchway")
    if ruins:
        if ruins.scale.x < 1.15:
            ruins.scale = (1.22, 1.22, 1.24)
        # Clear any flower bush directly in front of the archway sightline (X=30..35, Y=16..20, Z>10)
        col_fol = bpy.data.collections.get("06_WORLD_FOLIAGE_TREES")
        if col_fol:
            for o in list(col_fol.objects):
                if ("Bush" in o.name or "Flower" in o.name) and 29.8 < o.location.x < 35.6 and 16.5 < o.location.y < 20.8 and o.location.z > 10.5:
                    o.scale = (o.scale.x * 0.62, o.scale.y * 0.62, o.scale.z * 0.62)

        # Glowing cyan rune keystone & pillar glyphs on the cliff-top ruins linking visually to Secret Cave below!
        mat_rune = make_styled_mat("AAA_Ruins_GlowingCyanRune", "#38F2FF", 0.2, 0.1, emission_hex="#38F2FF", emission_strength=4.8)
        mat_slab = make_styled_mat("AAA_Ruins_FallenStone", "#707E94", 0.72, 0.42, 0.7)
        bm_r = bmesh.new()
        rw = ruins.matrix_world
        # Glowing diamond rune on front & back of archway keystone + vertical pillar runes
        for side_y in (-0.52, 0.52):
            kp = rw @ Vector((0.0, side_y, 3.85))
            res = bmesh.ops.create_icosphere(
                bm_r, subdivisions=1, radius=0.34,
                matrix=Matrix.Translation(kp) @ Euler((0, 0, ruins.rotation_euler.z)).to_matrix().to_4x4() @ Matrix.Diagonal((0.9, 0.35, 1.35, 1.0)),
            )
            for v in res["verts"]:
                for f in v.link_faces:
                    f.material_index = 0
        for px in (-1.55, 1.55):
            for pz in (1.45, 2.25):
                pp = rw @ Vector((px, -0.58, pz))
                res = bmesh.ops.create_cube(
                    bm_r, size=1.0,
                    matrix=Matrix.Translation(pp) @ Euler((0, 0, ruins.rotation_euler.z)).to_matrix().to_4x4() @ Matrix.Diagonal((0.14, 0.12, 0.52, 1.0)),
                )
                for v in res["verts"]:
                    for f in v.link_faces:
                        f.material_index = 0
        # Scattered fallen carved stone slabs around ruins base
        slab_offsets = [(-2.6, -1.8, 0.12, 0.3), (2.9, -1.2, 0.10, -0.6), (0.4, -2.5, 0.08, 0.8)]
        for sx, sy, sz, sa in slab_offsets:
            sp = rw @ Vector((sx, sy, sz))
            res = bmesh.ops.create_cube(
                bm_r, size=1.0,
                matrix=Matrix.Translation(sp) @ Euler((0.06, -0.04, sa)).to_matrix().to_4x4() @ Matrix.Diagonal((1.15, 0.72, 0.28, 1.0)),
            )
            for v in res["verts"]:
                for f in v.link_faces:
                    f.material_index = 1
        finalize_bmesh(bm_r, "AAA_Ruins_CyanRunesAndSlabs", col_cliffs, [mat_rune, mat_slab], smooth=False)


# =============================================================================
# SECTION 5: SECRET WATERFALL CHAMBER MAGICAL AAA UPGRADE
# =============================================================================
def upgrade_secret_cave(scene: bpy.types.Scene):
    col_cave = ensure_collection("03_SECRET_WATERFALL_CAVE", scene)

    # 1. Deepen glowing subterranean pool bioluminescence (#14E8FF) + pedestal cyan runes (#38F2FF, 4.8)
    pool_mat = bpy.data.materials.get("P4_Subterranean_Pool")
    if pool_mat and pool_mat.use_nodes:
        for n in pool_mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Base Color"].default_value = srgb_to_linear("#14E8FF")
                n.inputs["Roughness"].default_value = 0.05
                n.inputs["Emission Color"].default_value = srgb_to_linear("#00D8FF")
                n.inputs["Emission Strength"].default_value = 0.85

    for m in bpy.data.materials:
        if "Rune" in m.name and "P4_" in m.name and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Emission Color"].default_value = srgb_to_linear("#38F2FF")
                    n.inputs["Emission Strength"].default_value = 4.8

    # 2. Enhance warm-vs-cool cave lighting contrast (4 amber lanterns vs cyan crystals & golden skylight!)
    for l_name in ("Cave_Lantern_BridgeL_PointLight", "Cave_Lantern_BridgeR_PointLight", "Cave_Lantern_AltarL_PointLight", "Cave_Lantern_AltarR_PointLight"):
        lo = bpy.data.objects.get(l_name)
        if lo and lo.type == "LIGHT":
            lo.data.color = srgb_to_linear("#FFB347")[:3]
            lo.data.energy = 320.0

    spot = bpy.data.objects.get("Cave_Skylight_Sunbeam_Spot")
    if spot and spot.type == "LIGHT":
        spot.data.color = srgb_to_linear("#FFF1BD")[:3]
        spot.data.energy = 18500.0

    # 3. Magical Rising Bioluminescent Cyan Spores & Delicate Shimmering Dust Motes inside the Chamber!
    # Strictly avoid placing anything on top of the flat empty central pedestal (X=18.5, Y=35.1, Z=2.50)!
    mat_spore = make_styled_mat("AAA_Cave_CyanSpore", "#24F2FF", 0.2, 0.0, emission_hex="#24F2FF", emission_strength=5.8)
    mat_gold_mote = make_styled_mat("AAA_Cave_GoldDustMote", "#FFF1BD", 0.2, 0.0, emission_hex="#FFF1BD", emission_strength=5.2)

    bm_sp = bmesh.new()
    rng = random.Random(5504)
    # 85 delicate rising cyan spores hovering gracefully over subterranean water ring (clear of camera!)
    for i in range(85):
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(4.4, 8.6)
        sx = 18.5 + math.cos(ang) * rad
        sy = 34.4 + math.sin(ang) * rad
        sz = rng.uniform(0.45, 6.8)
        # Keep clear of camera lens at (13.8, 28.0, 4.2) so no giant close-up hexagons!
        if math.hypot(sx - 13.8, sy - 28.0) < 3.6:
            continue
        r = rng.uniform(0.024, 0.052)
        res = bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=r, matrix=Matrix.Translation((sx, sy, sz)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 0

    # 44 delicate golden dust motes drifting inside the diagonal skylight sunbeam column!
    for i in range(44):
        t = rng.uniform(0.10, 0.90)
        cx = 16.0 + t * 2.5 + rng.uniform(-1.25, 1.25)
        cy = 32.2 + t * 2.8 + rng.uniform(-1.25, 1.25)
        cz = 8.4 - t * 5.2
        if cz < 3.1 and math.hypot(cx - 18.5, cy - 35.1) < 1.35:
            cz += 1.2
        r = rng.uniform(0.022, 0.048)
        res = bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=r, matrix=Matrix.Translation((cx, cy, cz)))
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 1

    finalize_bmesh(bm_sp, "AAA_Cave_BioluminescentSporesAndMotes", col_cave, [mat_spore, mat_gold_mote], smooth=False)


# =============================================================================
# SECTION 6: DEDICATED LIVING WORLD VFX COLLECTION (08_WORLD_ENVIRONMENTAL_VFX)
# =============================================================================
def build_living_world_vfx(scene: bpy.types.Scene):
    col_vfx = ensure_collection("08_WORLD_ENVIRONMENTAL_VFX", scene)
    terrain_obj = bpy.data.objects.get("Terrain_Main_Ground")

    # Migrate non-duplicate polish VFX cleanly into 08_WORLD_ENVIRONMENTAL_VFX and remove old noisy lake-center fireflies
    old_col = bpy.data.collections.get("09_POLISH_VFX_AND_DETAILS")
    if old_col:
        for obj in list(old_col.objects):
            if obj.name in ("VFX_Golden_Fireflies_Enhanced", "Detail_Lake_SwimmingFish", "VFX_Cottage_ChimneySmoke", "Detail_Meadow_Butterflies", "Detail_Sky_StylizedBirds"):
                # Replace with dramatically upgraded versions below!
                remove_object_if_exists(obj.name)
            elif obj.type == "CAMERA":
                cam_col = ensure_collection("08_CAMERAS_AND_LIGHTING", scene)
                link_exclusively(obj, cam_col)
            else:
                link_exclusively(obj, col_vfx)
    # Remove old random floating sun motes that peppered the lake center
    remove_object_if_exists("World_Floating_SunMotes")

    rng = random.Random(8808)

    # 1. Organic Wispy S-Curling Stylized White Chimney Smoke (aligned exactly to Terracotta brick chimney + new stone chimney on ForestTeal!)
    col_village = ensure_collection("04_WORLD_VILLAGE", scene)
    cot_teal = bpy.data.objects.get("World_Village_Cottage_ForestTeal")
    cot_terra = bpy.data.objects.get("World_Village_Cottage_Terracotta")
    chimney_tops = []
    if cot_terra:
        # Exact world mouth of Terracotta cottage brick chimney
        c_pos = cot_terra.matrix_world @ Vector((1.22, -0.55, 5.75))
        chimney_tops.append((c_pos.x, c_pos.y, c_pos.z, 1.0))
    if cot_teal:
        # Build a matching beveled stone chimney cleanly integrated into ForestTeal cottage roof!
        mat_ch_stone = make_styled_mat("AAA_CottageTeal_ChimneyStone", "#707E94", 0.72, 0.40, 0.6)
        bm_ch = bmesh.new()
        ch_base = cot_teal.matrix_world @ Vector((0.85, -0.60, 4.20))
        ch_rot = Euler((0, 0, cot_teal.rotation_euler.z)).to_matrix().to_4x4()
        bmesh.ops.create_cube(bm_ch, size=1.0, matrix=Matrix.Translation(ch_base + Vector((0, 0, 0.85))) @ ch_rot @ Matrix.Diagonal((0.78, 0.78, 1.85, 1.0)))
        bmesh.ops.create_cube(bm_ch, size=1.0, matrix=Matrix.Translation(ch_base + Vector((0, 0, 1.80))) @ ch_rot @ Matrix.Diagonal((0.96, 0.96, 0.22, 1.0)))
        finalize_bmesh(bm_ch, "AAA_CottageTeal_StoneChimney", col_village, [mat_ch_stone], smooth=False)
        chimney_tops.append((ch_base.x, ch_base.y, ch_base.z + 1.98, 0.82))

    mat_smoke = make_styled_mat("AAA_VFX_ChimneySmoke", "#F7FAFF", roughness=0.78, alpha=0.28, fresnel_soft=True, emission_hex="#FFFFFF", emission_strength=0.16)
    bm_smoke = bmesh.new()
    for cx, cy, cz, sc in chimney_tops:
        for i in range(6):
            t = i / 5.0
            px = cx + math.sin(t * 3.0) * 0.45 + t * 1.65
            py = cy + math.cos(t * 2.1) * 0.30 + t * 1.15
            pz = cz + 0.25 + t * 4.6 * sc
            rad = (0.24 + t * 0.42) * sc
            # Multi-lobe organic cloud tuft per puff (not a single bead!)
            for ox, oy, oz, rm in ((0, 0, 0, 1.0), (0.42 * rad, 0.25 * rad, 0.15 * rad, 0.72), (-0.38 * rad, -0.20 * rad, -0.10 * rad, 0.68)):
                bmesh.ops.create_icosphere(
                    bm_smoke, subdivisions=2, radius=rad * rm,
                    matrix=Matrix.Translation((px + ox, py + oy, pz + oz)) @ Matrix.Diagonal((1.08, 0.96, 0.84, 1.0)),
                )
    finalize_bmesh(bm_smoke, "VFX_Cottages_StylizedChimneySmoke", col_vfx, [mat_smoke], smooth=True)

    # 2. Living Lake Details: 18 Sculpted Colorful Swimming Fish Silhouettes + 28 Sparkling 4-Point Sun Glint Stars!
    mat_f_gold = make_styled_mat("AAA_LakeFish_Gold", "#FFB82E", 0.32, 0.20, emission_hex="#FFB82E", emission_strength=0.45)
    mat_f_coral = make_styled_mat("AAA_LakeFish_Coral", "#FF5A36", 0.32, 0.20, emission_hex="#FF5A36", emission_strength=0.40)
    mat_f_cyan = make_styled_mat("AAA_LakeFish_Cyan", "#1EE6FF", 0.30, 0.20, emission_hex="#1EE6FF", emission_strength=0.45)
    bm_fish = bmesh.new()
    fish_schools = [
        # School near Left/SW docks
        (-11.5, -1.5, 0.4, 0.95, 0), (-10.2, -2.4, 0.55, 0.82, 1), (-12.4, -3.2, 0.3, 0.78, 0),
        (-9.5, -10.8, 0.9, 1.05, 1), (-8.1, -11.5, 1.0, 0.88, 0), (-10.6, -12.0, 0.8, 0.75, 2),
        # Center lake colorful koi school
        (-1.8, -1.2, 2.3, 1.25, 0), (-0.4, -2.5, 2.45, 1.08, 1), (1.4, -0.8, 2.15, 1.15, 2),
        (3.2, -3.4, -0.8, 1.10, 0), (4.5, -4.6, -0.65, 0.92, 1), (2.2, 3.8, -1.9, 1.05, 2),
        # Near East dock & waterfall basin
        (11.8, -4.2, 2.8, 1.00, 1), (13.0, -5.4, 2.95, 0.88, 0), (10.5, 3.5, 1.7, 1.12, 2),
        (12.2, 5.2, 1.85, 0.95, 0), (6.5, 7.6, -2.6, 0.90, 1), (-5.8, 6.2, -0.4, 0.98, 2),
    ]
    for fx, fy, yaw, fsc, mi in fish_schools:
        fz = -0.32
        rot_m = Matrix.Translation((fx, fy, fz)) @ Euler((0, 0, yaw)).to_matrix().to_4x4()
        # Sleek curved stylized fusiform body + flared dorsal & forked tail!
        r_body = bmesh.ops.create_icosphere(
            bm_fish, subdivisions=1, radius=0.45 * fsc,
            matrix=rot_m @ Matrix.Diagonal((0.46, 1.75, 0.52, 1.0)),
        )
        r_tail = bmesh.ops.create_cone(
            bm_fish, cap_ends=True, cap_tris=True, segments=4,
            radius1=0.38 * fsc, radius2=0.06 * fsc, depth=0.68 * fsc,
            matrix=rot_m @ Matrix.Translation((0.06 * fsc, -0.88 * fsc, 0)) @ Euler((math.pi * 0.5, 0, 0.16)).to_matrix().to_4x4() @ Matrix.Diagonal((0.35, 1.0, 1.0, 1.0)),
        )
        for v in r_body["verts"] + r_tail["verts"]:
            for f in v.link_faces:
                f.material_index = mi
    finalize_bmesh(bm_fish, "VFX_Lake_18_SwimmingFish", col_vfx, [mat_f_gold, mat_f_coral, mat_f_cyan], smooth=False)

    # Crisp delicate 4-point stylized sun glint stars sparkling subtly along the sunlit lake path!
    mat_glint = make_styled_mat("AAA_VFX_WaterSunGlint", "#FFFDE8", 0.1, 0.0, emission_hex="#FFF8C4", emission_strength=5.5)
    bm_glint = bmesh.new()
    glint_spots = [
        (-7.2, 2.8), (-4.5, 5.2), (-1.2, 1.5), (1.8, -0.5), (4.6, 4.0),
        (8.5, 6.8), (11.2, 1.8), (6.2, -5.8), (-2.8, -6.5), (-8.5, -8.2),
        (13.5, 8.2), (0.5, 7.5), (9.8, -10.2), (-12.0, -3.5),
    ]
    for gx, gy in glint_spots:
        gs = rng.uniform(0.11, 0.18)
        rot_z = rng.uniform(0, math.pi)
        for a_off in (0.0, math.pi * 0.5):
            bmesh.ops.create_cube(
                bm_glint, size=1.0,
                matrix=Matrix.Translation((gx, gy, 0.03))
                @ Euler((0, 0, rot_z + a_off)).to_matrix().to_4x4()
                @ Matrix.Diagonal((gs * 2.4, gs * 0.16, 0.02, 1.0)),
            )
    finalize_bmesh(bm_glint, "VFX_Lake_WaterSurfaceSunGlints", col_vfx, [mat_glint], smooth=False)

    # 3. Floating Golden Sun Motes, Fireflies & Meadow Pollen (strictly over meadows, village, paths & forest edges — NOT middle of lake!)
    mat_mote_gold = make_styled_mat("AAA_VFX_SunMoteGold", "#FFE27A", 0.2, 0.0, emission_hex="#FFD85C", emission_strength=4.5)
    mat_mote_pastel = make_styled_mat("AAA_VFX_PollenPastel", "#FFF8D8", 0.2, 0.0, emission_hex="#FFF4C8", emission_strength=3.8)
    bm_motes = bmesh.new()
    mote_zones = [
        (-28.0, -24.0, 10.5, 22),  # Bottom-left sunny meadow
        (-26.0, 10.0, 9.5, 24),    # Village & cottages
        (26.0, -14.0, 9.5, 18),    # Bridge & east bank
        (33.0, 19.0, 6.5, 16),     # Upper mossy ruins
        (-4.0, 24.0, 11.0, 18),    # Upper cliff pine forest
        (-6.0, -26.0, 9.0, 16),    # South cobblestone path
    ]
    for zx, zy, zrad, count in mote_zones:
        for i in range(count):
            ang = rng.uniform(0, math.tau)
            rr = rng.uniform(0.5, zrad)
            mx = zx + math.cos(ang) * rr
            my = zy + math.sin(ang) * rr
            gz = raycast_ground_z(mx, my, terrain_obj, 1.5) if terrain_obj else 1.5
            if gz < 0.05:
                continue
            mz = gz + rng.uniform(0.85, 3.8)
            r = rng.uniform(0.055, 0.115)
            res = bmesh.ops.create_icosphere(bm_motes, subdivisions=1, radius=r, matrix=Matrix.Translation((mx, my, mz)))
            mi = 0 if i % 3 != 0 else 1
            for v in res["verts"]:
                for f in v.link_faces:
                    f.material_index = mi
    finalize_bmesh(bm_motes, "VFX_Meadow_SunMotesAndFireflies", col_vfx, [mat_mote_gold, mat_mote_pastel], smooth=False)

    # 4. 24 Vibrant 3D Butterflies (yellow, cyan, pink) + 28 Drifting Golden-Green Oak Leaves!
    mat_bf_y = make_styled_mat("AAA_Butterfly_Yellow", "#FFE033", 0.35, 0.15, emission_hex="#FFE033", emission_strength=0.6)
    mat_bf_c = make_styled_mat("AAA_Butterfly_Cyan", "#28E8FF", 0.35, 0.15, emission_hex="#28E8FF", emission_strength=0.6)
    mat_bf_p = make_styled_mat("AAA_Butterfly_Pink", "#FF5CA8", 0.35, 0.15, emission_hex="#FF5CA8", emission_strength=0.6)
    mat_leaf = make_styled_mat("AAA_DriftingOakLeaf", "#7CF248", 0.48, 0.25)

    bm_bf = bmesh.new()
    bf_zones = [
        (-28.0, -23.0, 8.5, 10),  # Bottom-left grassy meadow flowers
        (-29.5, 6.5, 6.5, 6),     # Village garden
        (25.5, -18.5, 6.0, 4),    # Bridge flowers
        (32.5, 18.5, 4.5, 4),     # Ruins flowers
    ]
    bf_idx = 0
    for zx, zy, zrad, count in bf_zones:
        for _ in range(count):
            ang = rng.uniform(0, math.tau)
            rr = rng.uniform(0.4, zrad)
            bx, by = zx + math.cos(ang) * rr, zy + math.sin(ang) * rr
            gz = raycast_ground_z(bx, by, terrain_obj, 1.5) if terrain_obj else 1.5
            if gz < 0.15:
                continue
            bz = gz + rng.uniform(0.75, 2.35)
            yaw = rng.uniform(0, math.tau)
            mi = bf_idx % 3
            bf_idx += 1
            for side in (-1, 1):
                res = bmesh.ops.create_cube(
                    bm_bf, size=1.0,
                    matrix=Matrix.Translation((bx, by, bz))
                    @ Euler((0, 0, yaw)).to_matrix().to_4x4()
                    @ Matrix.Translation((side * 0.15, 0, 0.04))
                    @ Euler((0, side * -0.45, 0)).to_matrix().to_4x4()
                    @ Matrix.Diagonal((0.26, 0.34, 0.025, 1.0)),
                )
                for v in res["verts"]:
                    for f in v.link_faces:
                        f.material_index = mi

    # 28 drifting leaves fluttering near broadleaf oak trees
    for _ in range(28):
        lx = rng.choice([-35.0, -18.0, 28.0, 38.0, -28.0]) + rng.uniform(-6.5, 6.5)
        ly = rng.choice([-18.0, 20.0, 14.0, -8.0, 12.0]) + rng.uniform(-6.5, 6.5)
        gz = raycast_ground_z(lx, ly, terrain_obj, 2.0) if terrain_obj else 2.0
        if gz < 0.2:
            continue
        lz = gz + rng.uniform(1.8, 5.6)
        res = bmesh.ops.create_icosphere(
            bm_bf, subdivisions=1, radius=0.16,
            matrix=Matrix.Translation((lx, ly, lz))
            @ Euler((rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 6))).to_matrix().to_4x4()
            @ Matrix.Diagonal((1.4, 0.75, 0.12, 1.0)),
        )
        for v in res["verts"]:
            for f in v.link_faces:
                f.material_index = 3
    finalize_bmesh(bm_bf, "VFX_Meadow_ButterfliesAndLeaves", col_vfx, [mat_bf_y, mat_bf_c, mat_bf_p, mat_leaf], smooth=False)

    # 5. Gliding Minimalist Stylized Low-Poly Seabirds / Swallows near Alpine Peaks!
    mat_bird = make_styled_mat("AAA_SkyBird_White", "#FFFFFF", 0.35, 0.15, emission_hex="#F5FAFF", emission_strength=0.25)
    bm_birds = bmesh.new()
    bird_spots = [
        (12.0, 30.0, 24.5, 0.3), (15.5, 32.5, 25.8, 0.25), (9.0, 28.0, 23.8, 0.35),
        (-14.0, 32.0, 25.2, -0.4), (-10.5, 34.0, 26.4, -0.35), (-17.2, 30.2, 24.4, -0.45),
        (28.0, 26.0, 28.0, 0.6), (31.5, 24.0, 29.2, 0.55), (25.0, 28.5, 27.2, 0.65),
    ]
    for bx, by, bz, yaw in bird_spots:
        base_m = Matrix.Translation((bx, by, bz)) @ Euler((0, 0, yaw)).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm_birds, cap_ends=True, cap_tris=True, segments=4, radius1=0.14, radius2=0.04, depth=0.72, matrix=base_m @ Euler((math.pi * 0.5, 0, 0)).to_matrix().to_4x4())
        for side in (-1, 1):
            bmesh.ops.create_cube(
                bm_birds, size=1.0,
                matrix=base_m @ Matrix.Translation((side * 0.52, -0.05, 0.14))
                @ Euler((0.08, side * -0.32, side * -0.22)).to_matrix().to_4x4()
                @ Matrix.Diagonal((1.05, 0.28, 0.06, 1.0)),
            )
    finalize_bmesh(bm_birds, "VFX_Sky_GlidingSwallows", col_vfx, [mat_bird], smooth=False)

    # 6. Let real optical Compositor Fog Glow handle lantern & festival bulb halos cleanly (zero artificial bubbles!)
    remove_object_if_exists("VFX_Lantern_SoftGlowHalos")

    # 7. Ensure pure-white sculpted clouds have bright sunlit undersides (never grey!)
    cloud_mat = bpy.data.materials.get("P2_Cloud_White")
    if cloud_mat and cloud_mat.use_nodes:
        for n in cloud_mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Base Color"].default_value = srgb_to_linear("#FFFFFF")
                n.inputs["Roughness"].default_value = 0.62
                n.inputs["Emission Color"].default_value = srgb_to_linear("#F2F9FF")
                n.inputs["Emission Strength"].default_value = 0.28


# =============================================================================
# SECTION 8: GOLDEN-HOUR LIGHTING, VIBRANT SKY & COMPOSITOR POLISH
# =============================================================================
def polish_lighting_sky_and_compositor(scene: bpy.types.Scene):
    # 1. Calibrate golden-afternoon diagonal Sun (#FFF3D8, Energy = 5.5, Angle = 1.8 deg)
    sun = bpy.data.objects.get("Final_Sun_GoldenHour")
    if sun and sun.type == "LIGHT":
        sun.data.color = srgb_to_linear("#FFF3D8")[:3]
        sun.data.energy = 5.5
        sun.data.angle = math.radians(1.8)

    # 2. Vibrant Joyful Clear Roblox Blue Sky World (#78D4FF horizon -> #249EFF mid -> #0F76F5 zenith!)
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("AAA_Roblox_Sky")
        scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wout.location = (620, 0)
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.25
    bg.location = (380, 0)
    ramp = wnt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (80, 0)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = srgb_to_linear("#78D4FF")
    ramp.color_ramp.elements[1].position = 0.24
    ramp.color_ramp.elements[1].color = srgb_to_linear("#249EFF")
    e2 = ramp.color_ramp.elements.new(0.75)
    e2.color = srgb_to_linear("#0F76F5")
    tc = wnt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-460, 0)
    sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-260, 0)
    mr_sky = wnt.nodes.new("ShaderNodeMapRange")
    mr_sky.inputs["From Min"].default_value = -0.05
    mr_sky.inputs["From Max"].default_value = 0.65
    mr_sky.clamp = True
    mr_sky.location = (-80, 0)
    wnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wnt.links.new(sep.outputs["Z"], mr_sky.inputs["Value"])
    wnt.links.new(mr_sky.outputs["Result"], ramp.inputs["Fac"])
    wnt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    # 3. Color Management: AgX - Punchy, Exposure = +0.25
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.25
    scene.view_settings.gamma = 1.0

    # 4. Blender 5.3 Compositor: Fog Glow (Threshold 1.4, subtle bloom) + Saturation 1.12!
    ng = bpy.data.node_groups.get("AAA_Roblox_Compositor")
    if ng is None:
        ng = bpy.data.node_groups.new("AAA_Roblox_Compositor", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="INPUT", socket_type="NodeSocketColor")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    ng.nodes.clear()
    n_in = ng.nodes.new("NodeGroupInput")
    n_in.location = (-450, 0)
    n_rl = ng.nodes.new("CompositorNodeRLayers")
    n_rl.location = (-450, -180)
    n_glare = ng.nodes.new("CompositorNodeGlare")
    n_glare.location = (-120, 0)
    if "Type" in n_glare.inputs:
        n_glare.inputs["Type"].default_value = "Fog Glow"
    elif hasattr(n_glare, "glare_type"):
        n_glare.glare_type = "FOG_GLOW"
    if "Quality" in n_glare.inputs:
        n_glare.inputs["Quality"].default_value = "High"
    elif hasattr(n_glare, "quality"):
        n_glare.quality = "HIGH"
    if "Threshold" in n_glare.inputs:
        n_glare.inputs["Threshold"].default_value = 1.40
    elif hasattr(n_glare, "threshold"):
        n_glare.threshold = 1.40
    if "Strength" in n_glare.inputs:
        n_glare.inputs["Strength"].default_value = 0.22
    elif hasattr(n_glare, "mix"):
        n_glare.mix = -0.80

    n_hsv = ng.nodes.new("CompositorNodeHueSat")
    n_hsv.location = (160, 0)
    n_hsv.inputs["Saturation"].default_value = 1.12
    n_hsv.inputs["Value"].default_value = 1.02

    n_out = ng.nodes.new("NodeGroupOutput")
    n_out.location = (440, 0)
    ng.links.new(n_rl.outputs["Image"], n_glare.inputs["Image"])
    ng.links.new(n_glare.outputs["Image"], n_hsv.inputs["Image"])
    ng.links.new(n_hsv.outputs["Image"], n_out.inputs["Image"])
    scene.compositing_node_group = ng
    scene.render.use_compositing = True


# =============================================================================
# SECTION 9B: 6 HIGH-RES VERIFICATION CAMERAS & RENDERER (1920x1080 CYCLES GPU)
# =============================================================================
def setup_6_verification_cameras(scene: bpy.types.Scene):
    cam_col = ensure_collection("08_CAMERAS_AND_LIGHTING", scene)
    specs = [
        ("Cam_AAA_01_HeroOverview",   (-4.5, -70.0, 40.5), (1.0, 2.5, 4.0),   28.0),
        ("Cam_AAA_02_VillageFishShop",(-8.2, -10.8, 11.2), (-25.5, 11.2, 4.2), 27.5),
        ("Cam_AAA_03_PlayerPOVMeadow",(-14.5, -28.0, 5.2), (3.5, 5.5, 4.2),   25.0),
        ("Cam_AAA_04_WaterfallRuins", (-2.2, -16.8, 16.5), (21.5, 15.5, 7.5), 28.0),
        ("Cam_AAA_05_SecretCave",     (13.8, 28.0, 4.2),   (18.5, 35.2, 2.7), 18.0),
        ("Cam_AAA_06_TopDownCheck",   (0.5, -4.5, 92.0),   (0.5, -4.0, 0.0),  26.0),
    ]
    cams = {}
    for cname, pos, look_at, lens in specs:
        remove_object_if_exists(cname)
        cd = bpy.data.cameras.new(cname + "_Data")
        cd.lens = lens
        cd.clip_start = 0.1
        cd.clip_end = 500.0
        co = bpy.data.objects.new(cname, cd)
        co.location = pos
        direction = Vector(look_at) - Vector(pos)
        co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        cam_col.objects.link(co)
        cams[cname] = co
    return cams


def render_6_verification_views(scene: bpy.types.Scene, spp: int = 48):
    os.makedirs(RENDER_DIR, exist_ok=True)
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scene.cycles.device = "GPU"
    except Exception:
        scene.cycles.device = "CPU"
    scene.cycles.samples = spp
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    mapping = [
        ("Cam_AAA_01_HeroOverview",    "01_hero_overview_34.png"),
        ("Cam_AAA_02_VillageFishShop", "02_village_fishshop_vfx.png"),
        ("Cam_AAA_03_PlayerPOVMeadow", "03_player_pov_meadow_lake.png"),
        ("Cam_AAA_04_WaterfallRuins",  "04_waterfall_mist_ruins.png"),
        ("Cam_AAA_05_SecretCave",      "05_secret_cave_interior.png"),
        ("Cam_AAA_06_TopDownCheck",    "06_topdown_layout_check.png"),
    ]
    outputs = []
    for cname, fname in mapping:
        cam = bpy.data.objects.get(cname)
        if not cam:
            continue
        scene.camera = cam
        out_path = os.path.join(RENDER_DIR, fname)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        outputs.append(out_path)
        print(f"RENDERED: {out_path}")
    return outputs


def run_overhaul(do_render: bool = True, spp: int = 48):
    scene = bpy.data.scenes.get("Scene") or bpy.context.scene
    upgrade_terrain_studs_and_cliffs(scene)
    upgrade_water_and_waterfall(scene)
    upgrade_architecture_and_ruins(scene)
    upgrade_secret_cave(scene)
    build_living_world_vfx(scene)
    polish_lighting_sky_and_compositor(scene)
    setup_6_verification_cameras(scene)

    # Audit zero N-gons + zero excluded items!
    total_objs = len(scene.objects)
    ngons = sum(sum(1 for p in o.data.polygons if len(p.vertices) > 4) for o in scene.objects if o.type == "MESH")
    excluded = [o.name for o in scene.objects if any(k in o.name.lower() for k in ("boat", "campfire", "tent"))]
    print(f"OVERHAUL COMPLETE | objs={total_objs} | ngons={ngons} | excluded_hits={excluded}")

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("SAVED MASTER BLEND:", BLEND_PATH)

    if do_render:
        render_6_verification_views(scene, spp=spp)


if __name__ == "__main__":
    run_overhaul(do_render=True, spp=48)
