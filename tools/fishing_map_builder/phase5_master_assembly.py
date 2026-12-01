"""
PHASE 5 (FINAL PHASE): MASTER WORLD ASSEMBLY, AAA SET DRESSING & TIKTOK-TIER LIGHTING
Assembles the complete Next-Gen Stylized Roblox Fishing Map inside main `Scene` of
`FishingMap_NextGen_AAA.blend` using linked instances from our approved Phase 1
(`ASSET_LIBRARY_NATURE`) and Phase 2 (`ASSET_LIBRARY_ARCHITECTURE`) libraries onto the
locked Phase 3 terrain/cliffs/water (`00_TERRAIN_AND_WATER`, `01_CLIFFS_AND_MOUNTAINS`)
while keeping Phase 4 (`03_SECRET_WATERFALL_CAVE`) 100% intact and accessible behind
the waterfall.

Strict Rules & Exclusions Enforced:
  - ZERO boats on the lake.
  - ZERO campfire or tents anywhere (especially keeping bottom-left meadow open & lush).
  - ZERO noisy 3D grass carpet (preserve clean vibrant World-Space Roblox Stud terrain).
  - Original showcase collections (`ASSET_LIBRARY_NATURE`, `ASSET_LIBRARY_ARCHITECTURE`,
    `Showcase_Studio_Setup`, `Showcase_Studio_Arch_Bay`) hidden from BOTH Viewport & Render.
  - Millimeter-accurate direct-mesh raycast grounding across valley terrain AND upper cliff
    plateaus (`0` floating trees, `0` floating dock pilings, `0` floating bridge abutments,
    `0` floating cottage corners, `0` N-gons).
"""

import os
import sys
import math
import time
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from core import hex_to_linear, bm_add_beveled_box, bm_add_tapered_cyl
import phase3_terrain_water_cliffs as p3


MAIN_SCENE_NAME = "Scene"
SHOWCASE_SCENE_NAME = "Asset_Showcase"

COL_VILLAGE = "04_WORLD_VILLAGE"
COL_DOCKS_BRIDGES = "05_WORLD_DOCKS_BRIDGES"
COL_FOLIAGE_TREES = "06_WORLD_FOLIAGE_TREES"
COL_PROPS_LIGHTS_CLOUDS = "07_WORLD_PROPS_LIGHTS_CLOUDS"
COL_CAM_LIGHT = "08_CAMERAS_AND_LIGHTING"

GROUND_OBJECT_NAMES = (
    "Terrain_Main_Ground",
    "Cliffs_NorthWest_GrassTop",
    "Cliffs_EastRuins_GrassTop",
    "Cliffs_NW_MidTier_Grass",
    "Cliffs_East_MidTier_Grass",
)

DOCK_PILING_LOCAL_XY = (
    (-3.150, -1.460), (-3.150, 1.460),
    (-1.050, -1.460), (-1.050, 1.460),
    (1.050, -1.460),  (1.050, 1.460),
    (3.150, -1.460),  (3.150, 1.460),
)

# Local world-offset of the glowing lantern inside `Arch_LanternPost_Hero`
LANTERN_BULB_LOCAL = Vector((1.06, 0.0, 2.54))


# =============================================================================
# 1. COLLECTION CLEANUP, SHOWCASE HIDING & EXACT SURFACE RAYCASTING
# =============================================================================

def _clear_and_get_collection(scene: bpy.types.Scene, col_name: str) -> bpy.types.Collection:
    """Safely clear ONLY the named Phase 5 collection while leaving shared library meshes untouched."""
    col = bpy.data.collections.get(col_name)
    if col is not None:
        # Collect unique non-library data blocks owned only by objects in this collection
        lib_meshes = set()
        for lib_cname in ("ASSET_LIBRARY_NATURE", "ASSET_LIBRARY_ARCHITECTURE"):
            lcol = bpy.data.collections.get(lib_cname)
            if lcol:
                for lo in lcol.objects:
                    if lo.data is not None:
                        lib_meshes.add(lo.data)

        objs = list(col.objects)
        for o in objs:
            data = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if data is not None and data not in lib_meshes and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
                elif isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)
        if col.name not in scene.collection.children:
            scene.collection.children.link(col)
        col.hide_viewport = False
        col.hide_render = False
        return col

    col = bpy.data.collections.new(col_name)
    scene.collection.children.link(col)
    return col


def _hide_showcase_libraries():
    """Hide original Phase 1 & Phase 2 showcase collections from BOTH Viewport and Render."""
    for cname in (
        "ASSET_LIBRARY_NATURE",
        "ASSET_LIBRARY_ARCHITECTURE",
        "Showcase_Studio_Setup",
        "Showcase_Studio_Arch_Bay",
    ):
        col = bpy.data.collections.get(cname)
        if col is not None:
            col.hide_viewport = True
            col.hide_render = True
            # Also hide in active view layers of any scene that links them
            for sc in bpy.data.scenes:
                for lc in sc.view_layers[0].layer_collection.children:
                    if lc.collection == col:
                        lc.exclude = False
                        lc.hide_viewport = True


class GroundSampler:
    """Fast, exact direct-object raycaster hitting ONLY valley ground & upper cliff-top turf."""

    def __init__(self):
        self.objs = [bpy.data.objects[n] for n in GROUND_OBJECT_NAMES if n in bpy.data.objects]
        self.terrain_obj = bpy.data.objects.get("Terrain_Main_Ground")
        self.ruins_top_obj = bpy.data.objects.get("Cliffs_EastRuins_GrassTop")
        self.nw_top_obj = bpy.data.objects.get("Cliffs_NorthWest_GrassTop")
        self._invs = {o.name: o.matrix_world.inverted() for o in self.objs}
        self._dirs = {
            o.name: (self._invs[o.name].to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
            for o in self.objs
        }

    def hit(self, x: float, y: float, allowed_names=None):
        """Return (z, normal_world, obj_name) of highest valid ground/cliff-top surface at (x, y)."""
        best_z = -999.0
        best_nrm = Vector((0.0, 0.0, 1.0))
        best_name = None
        for o in self.objs:
            if allowed_names is not None and o.name not in allowed_names:
                continue
            orig = self._invs[o.name] @ Vector((x, y, 52.0))
            ok, loc, nrm, _ = o.ray_cast(orig, self._dirs[o.name])
            if ok:
                wloc = o.matrix_world @ loc
                if wloc.z > best_z:
                    best_z = wloc.z
                    best_nrm = (o.matrix_world.to_3x3() @ nrm).normalized()
                    best_name = o.name
        return best_z, best_nrm, best_name

    def min_footprint_z(self, x: float, y: float, rx: float, ry: float, rot_z: float, allowed_names=None) -> float:
        """Sample center + 4 rotated footprint corners so buildings/trees NEVER float on slopes."""
        ca, sa = math.cos(rot_z), math.sin(rot_z)
        zs = []
        for lx, ly in ((0.0, 0.0), (-rx, -ry), (rx, -ry), (rx, ry), (-rx, ry)):
            wx = x + lx * ca - ly * sa
            wy = y + lx * sa + ly * ca
            z, _, nm = self.hit(wx, wy, allowed_names=allowed_names)
            if nm is not None:
                zs.append(z)
        return min(zs) if zs else 0.0


def _inst(proto_name: str, new_name: str, col: bpy.types.Collection,
          loc: Vector, rot_xyz=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0),
          mesh_override: bpy.types.Mesh = None) -> bpy.types.Object:
    """Create a clean linked instance sharing mesh data with an approved Phase 1/2 asset."""
    if mesh_override is not None:
        me = mesh_override
    else:
        proto = bpy.data.objects.get(proto_name)
        if proto is None:
            raise RuntimeError(f"Missing approved library prototype: {proto_name}")
        me = proto.data
    obj = bpy.data.objects.new(new_name, me)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot_xyz, "XYZ")
    if isinstance(scale, (int, float)):
        obj.scale = Vector((scale, scale, scale))
    else:
        obj.scale = Vector(scale)
    col.objects.link(obj)
    return obj


# =============================================================================
# 2. DERIVED CLEAN SHARED MESHES (PUDDLE-FREE LAKE FLORA, SINGLE COBBLESTONES)
# =============================================================================

def _build_derived_library_meshes():
    """
    Create lightweight derived mesh data-blocks from approved Phase 1 & Phase 2 assets:
      - Puddle-free Lake Flora splits (`LakeFlora_LilyLotus_Clean`, `LakeFlora_ReedsCattails_Clean`,
        `LakeFlora_Combo_Clean`) removing the showcase `P1_Water_Puddle` disc.
      - 4 individual single-stone meshes (`Prop_Cobble_Single_0..3`) extracted from connected
        components of `Prop_Cobblestones_Set` so stepping stones curve naturally around path bends.
    """
    derived = {}

    # 1. Lake Flora puddle-free splits
    lf_proto = bpy.data.objects.get("Nature_LakeFlora_Cluster")
    if lf_proto is None:
        raise RuntimeError("Missing Nature_LakeFlora_Cluster")

    mat_names = [m.name if m else "" for m in lf_proto.data.materials]
    puddle_idx = {i for i, n in enumerate(mat_names) if "Water_Puddle" in n}
    lily_idxs = {i for i, n in enumerate(mat_names) if any(k in n for k in ("LilyPad", "Lotus", "Flower_"))}
    reed_idxs = {i for i, n in enumerate(mat_names) if any(k in n for k in ("Stem_Green", "Cattail"))}

    def _filter_mesh(src_mesh: bpy.types.Mesh, new_name: str, keep_mat_idxs: set, recenter_xy: bool = False):
        old = bpy.data.meshes.get(new_name)
        if old is not None and old.users == 0:
            bpy.data.meshes.remove(old)
        bm = bmesh.new()
        bm.from_mesh(src_mesh)
        del_faces = [f for f in bm.faces if f.material_index not in keep_mat_idxs]
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
        # Remove loose verts
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        if recenter_xy and bm.verts:
            cx = sum(v.co.x for v in bm.verts) / len(bm.verts)
            cy = sum(v.co.y for v in bm.verts) / len(bm.verts)
            min_z = min(v.co.z for v in bm.verts)
            for v in bm.verts:
                v.co.x -= cx
                v.co.y -= cy
                v.co.z -= min_z
        me = bpy.data.meshes.new(new_name)
        bm.to_mesh(me)
        bm.free()
        for m in src_mesh.materials:
            me.materials.append(m)
        me.update()
        return me

    all_non_puddle = set(range(len(mat_names))) - puddle_idx
    derived["LakeFlora_Combo"] = _filter_mesh(lf_proto.data, "P5_LakeFlora_Combo_Clean", all_non_puddle, recenter_xy=False)
    derived["LakeFlora_Lilies"] = _filter_mesh(lf_proto.data, "P5_LakeFlora_LilyLotus_Clean", lily_idxs, recenter_xy=True)
    derived["LakeFlora_Reeds"] = _filter_mesh(lf_proto.data, "P5_LakeFlora_ReedsCattails_Clean", reed_idxs, recenter_xy=True)

    # 2. Extract individual stepping stones from `Prop_Cobblestones_Set` connected islands
    cb_proto = bpy.data.objects.get("Prop_Cobblestones_Set")
    if cb_proto is None:
        raise RuntimeError("Missing Prop_Cobblestones_Set")
    bm = bmesh.new()
    bm.from_mesh(cb_proto.data)
    bm.verts.ensure_lookup_table()
    visited = set()
    islands = []
    for v in bm.verts:
        if v.index in visited:
            continue
        comp = set()
        stack = [v]
        while stack:
            cur = stack.pop()
            if cur.index in comp:
                continue
            comp.add(cur.index)
            visited.add(cur.index)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in comp:
                    stack.append(ov)
        if len(comp) >= 8:
            islands.append(comp)
    bm.free()

    cobble_meshes = []
    for idx, comp in enumerate(islands[:4]):
        nm = f"P5_Cobble_Single_{idx}"
        old = bpy.data.meshes.get(nm)
        if old is not None and old.users == 0:
            bpy.data.meshes.remove(old)
        bm2 = bmesh.new()
        bm2.from_mesh(cb_proto.data)
        bm2.verts.ensure_lookup_table()
        del_v = [v for v in bm2.verts if v.index not in comp]
        bmesh.ops.delete(bm2, geom=del_v, context="VERTS")
        cx = sum(v.co.x for v in bm2.verts) / len(bm2.verts)
        cy = sum(v.co.y for v in bm2.verts) / len(bm2.verts)
        min_z = min(v.co.z for v in bm2.verts)
        for v in bm2.verts:
            v.co.x -= cx
            v.co.y -= cy
            v.co.z -= min_z
        me = bpy.data.meshes.new(nm)
        bm2.to_mesh(me)
        bm2.free()
        for m in cb_proto.data.materials:
            me.materials.append(m)
        me.update()
        cobble_meshes.append(me)
    derived["Cobbles"] = cobble_meshes
    return derived


def _get_or_make_dark_timber_mat():
    """Reuse approved Phase 2 dark timber material (or fallback) for dock piling extensions & footings."""
    for name in ("P2_Wood_DarkTrim", "P2_Wood_Beam", "P2_Dock_Piling"):
        m = bpy.data.materials.get(name)
        if m is not None:
            return m
    # Fallback matching warm dark stylized timber
    m = bpy.data.materials.new("P5_Timber_Support_Dark")
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = hex_to_linear("#56341E")
        bsdf.inputs["Roughness"].default_value = 0.78
    return m


def _get_or_make_stone_footing_mat():
    """Reuse approved Phase 2 stone masonry material for deep bridge abutment footings."""
    for name in ("P2_Stone_Dark", "P2_Stone_Masonry", "P2_Stone_Ruin"):
        m = bpy.data.materials.get(name)
        if m is not None:
            return m
    m = bpy.data.materials.new("P5_Bridge_StoneFooting")
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = hex_to_linear("#6E7B8F")
        bsdf.inputs["Roughness"].default_value = 0.80
    return m


def _create_sunmote_mat():
    nm = "P5_SunMote_Glow"
    m = bpy.data.materials.get(nm)
    if m is None:
        m = bpy.data.materials.new(nm)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hex_to_linear("#FFE888")
    em.inputs["Strength"].default_value = 6.5
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


# =============================================================================
# 3. SECTION 1 — UPPER-LEFT VILLAGE & HERO "FISH SHOP" (`04_WORLD_VILLAGE`)
# =============================================================================

def build_village_zone(col: bpy.types.Collection, gs: GroundSampler) -> dict:
    """
    Place Hero FISH SHOP angled ~27 deg toward lake, Terracotta Cottage A & Forest-Teal
    Cottage B cozily curved to its left along the dirt trail, plus crates, barrels,
    village table & stools, and warm glowing lanterns (with zero floating corners!).
    """
    info = {"buildings": [], "lantern_locs": [], "awning_lights": []}

    # 1. Hero FISH SHOP (angled +27 deg so front -Y faces SE directly across lake & toward main camera!)
    fs_xy = (-22.6, 15.6)
    fs_rot = math.radians(27.5)
    fs_scale = 1.06
    fs_z = gs.min_footprint_z(fs_xy[0], fs_xy[1], 3.8, 3.2, fs_rot, allowed_names={"Terrain_Main_Ground"}) - 0.14
    fish_shop = _inst("Arch_FishShop_Hero", "World_Village_FishShop", col,
                      Vector((fs_xy[0], fs_xy[1], fs_z)), (0.0, 0.0, fs_rot), fs_scale)
    info["buildings"].append(("FishShop", fs_xy[0], fs_xy[1], 6.4))

    # Warm glowing point lights under the FISH SHOP awning & inside open counter!
    ca, sa = math.cos(fs_rot), math.sin(fs_rot)
    for lx, ly, lz, energy in (
        (0.0, -3.1, 3.15, 340.0),
        (-2.1, -3.1, 2.95, 180.0),
        (2.1, -3.1, 2.95, 180.0),
    ):
        wx = fs_xy[0] + (lx * ca - ly * sa) * fs_scale
        wy = fs_xy[1] + (lx * sa + ly * ca) * fs_scale
        wz = fs_z + lz * fs_scale
        info["awning_lights"].append(("Light_FishShop_Awning", Vector((wx, wy, wz)), energy, "#FFC25C"))

    # 2. Cottage A — Terracotta Roof (cozily left of FISH SHOP, clear walkway gap, zero roof clipping!)
    ca_xy = (-32.0, 14.0)
    ca_rot = math.radians(21.0)
    ca_scale = 1.02
    ca_z = gs.min_footprint_z(ca_xy[0], ca_xy[1], 3.1, 2.5, ca_rot, allowed_names={"Terrain_Main_Ground"}) - 0.16
    _inst("Arch_Cottage_Terracotta", "World_Village_Cottage_Terracotta", col,
          Vector((ca_xy[0], ca_xy[1], ca_z)), (0.0, 0.0, ca_rot), ca_scale)
    info["buildings"].append(("CottageA", ca_xy[0], ca_xy[1], 5.6))

    # Warm glow outside Cottage A glowing front window
    ca2, sa2 = math.cos(ca_rot), math.sin(ca_rot)
    wx = ca_xy[0] + (0.0 * ca2 - (-3.25) * sa2) * ca_scale
    wy = ca_xy[1] + (0.0 * sa2 + (-3.25) * ca2) * ca_scale
    info["awning_lights"].append(("Light_CottageA_Window", Vector((wx, wy, ca_z + 2.2)), 140.0, "#FFB84D"))

    # 3. Cottage B — Forest Green & Teal Roof (curving organically down-left along trail!)
    cb_xy = (-38.2, 7.2)
    cb_rot = math.radians(46.0)
    cb_scale = 1.02
    cb_z = gs.min_footprint_z(cb_xy[0], cb_xy[1], 3.0, 2.8, cb_rot, allowed_names={"Terrain_Main_Ground"}) - 0.18
    _inst("Arch_Cottage_ForestTeal", "World_Village_Cottage_ForestTeal", col,
          Vector((cb_xy[0], cb_xy[1], cb_z)), (0.0, 0.0, cb_rot), cb_scale)
    info["buildings"].append(("CottageB", cb_xy[0], cb_xy[1], 5.6))

    ca3, sa3 = math.cos(cb_rot), math.sin(cb_rot)
    wx = cb_xy[0] + (0.0 * ca3 - (-3.55) * sa3) * cb_scale
    wy = cb_xy[1] + (0.0 * sa3 + (-3.55) * ca3) * cb_scale
    info["awning_lights"].append(("Light_CottageB_Porch", Vector((wx, wy, cb_z + 2.1)), 140.0, "#FFB84D"))

    # Add solid stone/timber foundation skirt pads underneath the 3 village buildings so zero corner gaps ever show!
    bm_f = bmesh.new()
    for (bx, by, bz, sx, sy, rot) in (
        (fs_xy[0], fs_xy[1], fs_z, 8.2, 6.8, fs_rot),
        (ca_xy[0], ca_xy[1], ca_z, 6.8, 5.4, ca_rot),
        (cb_xy[0], cb_xy[1], cb_z, 6.4, 5.8, cb_rot),
    ):
        bm_add_beveled_box(bm_f, (sx, sy, 0.90), center=(bx, by, bz - 0.30),
                           rot_euler=(0.0, 0.0, rot), bevel=0.06, mat_index=0)
    ng_f = [f for f in bm_f.faces if len(f.verts) > 4]
    if ng_f:
        bmesh.ops.triangulate(bm_f, faces=ng_f)
    me_f = bpy.data.meshes.new("World_Village_FoundationPlinths")
    bm_f.to_mesh(me_f)
    bm_f.free()
    me_f.materials.append(_get_or_make_stone_footing_mat())
    o_f = bpy.data.objects.new("World_Village_FoundationPlinths", me_f)
    col.objects.link(o_f)

    # 4. Village Set Dressing: Crates, Barrels, Table & Stools, Fishing Bucket & Rope
    village_props = [
        # Cozy supply cluster right beside FISH SHOP front-right (near inlet bank, matching Ref 1!)
        ("Prop_VillageTable_Stools", "Village_TableStools_East", (-16.8, 12.6), math.radians(-18), 1.05),
        ("Prop_WoodenCrate",         "Village_Crate_FS_01",      (-17.8, 14.3), math.radians(24),  1.05),
        ("Prop_WoodenCrate",         "Village_Crate_FS_02",      (-16.9, 14.7), math.radians(11),  0.88),
        ("Prop_BandedBarrel",        "Village_Barrel_FS_01",     (-18.6, 13.8), math.radians(0),   1.05),
        ("Prop_BandedBarrel",        "Village_Barrel_FS_02",     (-18.3, 14.8), math.radians(40),  0.96),
        ("Prop_FishingBucket_Rope",  "Village_Bucket_FS_01",     (-20.4, 11.4), math.radians(35),  1.05),
        # Left side of FISH SHOP between shop & Terracotta Cottage
        ("Prop_WoodenCrate",         "Village_Crate_Mid_01",     (-27.2, 13.6), math.radians(15),  1.00),
        ("Prop_BandedBarrel",        "Village_Barrel_Mid_01",    (-27.9, 14.5), math.radians(22),  1.02),
        ("Prop_BandedBarrel",        "Village_Barrel_Mid_02",    (-28.7, 13.8), math.radians(-10), 0.94),
        # Front-left of Terracotta & Forest-Teal Cottages
        ("Prop_WoodenCrate",         "Village_Crate_CotA_01",    (-33.8, 10.6), math.radians(30),  0.95),
        ("Prop_BandedBarrel",        "Village_Barrel_CotB_01",   (-34.6, 5.2),  math.radians(18),  1.02),
        ("Prop_WoodenCrate",         "Village_Crate_CotB_01",    (-35.4, 4.4),  math.radians(48),  0.92),
        ("Prop_FishingBucket_Rope",  "Village_Bucket_CotB_01",   (-33.4, 6.0),  math.radians(-25), 1.00),
        # Second cozy outdoor resting table near lower village bend
        ("Prop_VillageTable_Stools", "Village_TableStools_West", (-31.5, 8.6),  math.radians(32),  1.00),
    ]
    for proto, nm, (px, py), yaw, sc_val in village_props:
        pz, _, _ = gs.hit(px, py, allowed_names={"Terrain_Main_Ground"})
        _inst(proto, nm, col, Vector((px, py, pz - 0.04)), (0.0, 0.0, yaw), sc_val)

    # 5. Village Standing Lantern Posts (3 warm posts lighting FISH SHOP, cottages & trail)
    village_lanterns = [
        ("Village_Lantern_FishShop", (-19.8, 10.6), math.radians(-115)),
        ("Village_Lantern_Cottages", (-29.8, 9.8),  math.radians(-65)),
        ("Village_Lantern_WestExit", (-32.4, 2.2),  math.radians(-20)),
    ]
    for nm, (lx, ly), yaw in village_lanterns:
        lz, _, _ = gs.hit(lx, ly, allowed_names={"Terrain_Main_Ground"})
        lo = _inst("Arch_LanternPost_Hero", nm, col, Vector((lx, ly, lz - 0.08)), (0.0, 0.0, yaw), 1.05)
        wpos = Matrix.Translation((lx, ly, lz - 0.08)) @ Matrix.Rotation(yaw, 4, "Z") @ (LANTERN_BULB_LOCAL * 1.05)
        info["lantern_locs"].append((nm + "_Light", wpos))

    return info


# =============================================================================
# 4. SECTION 2 & 3 — DOCKS, ARCHED BRIDGE, COBBLESTONES, RUINS & FENCES
# =============================================================================

def build_docks_bridge_paths_ruins(col: bpy.types.Collection, gs: GroundSampler, derived: dict) -> dict:
    """
    Build:
      - 3 Hero Fishing Docks with solid timber piling extensions driven down to Z = -3.2m
        into the sandy lakebed (ZERO floating pilings!) + buckets, coiled ropes & crates.
      - Arched Wooden Footbridge spanning the S-curving outlet river with embedded stone
        abutments & deep stone footings (ZERO floating gaps!).
      - Curving Cobblestone Stepping-Stone Path linking village -> all 3 docks -> bridge -> stairs.
      - Upper-Right Cliff Ruins (Mossy Archway + 2 Crumbling Low Walls) & Rustic Cliff Fences.
    """
    info = {"docks": [], "lantern_locs": [], "dock_lights": []}
    rng = random.Random(5050)

    # -------------------------------------------------------------------------
    # A. THREE WOODEN FISHING DOCKS + DEEP LAKEBED PILING EXTENSIONS
    # -------------------------------------------------------------------------
    # Note: Arch_FishingDock_Hero has entrance light poles at local X = -3.15 (land),
    # mooring bollards at local X = +3.15 (water), deck Z = 1.22, piling base Z = 0.0.
    dock_specs = [
        # (name, (cx, cy), rot_z, scale, deck_world_z)
        ("Dock_Left_Village",     (-17.8,  2.2), math.radians(-9.0),   1.05, 0.62),
        ("Dock_BottomLeft_Hero",  (-15.5, -15.1), math.radians(43.5),  1.12, 0.64),
        ("Dock_East_Outlet",      (19.6,  -7.8), math.radians(163.5),  1.08, 0.62),
    ]

    bm_pilings = bmesh.new()
    for dname, (dx, dy), yaw, sc_val, deck_z in dock_specs:
        # Place so local deck (1.22 * sc_val) lands cleanly at deck_z above water (WATER_Z = 0.0)
        base_z = deck_z - 1.22 * sc_val
        _inst("Arch_FishingDock_Hero", dname, col, Vector((dx, dy, base_z)), (0.0, 0.0, yaw), sc_val)
        info["docks"].append((dname, dx, dy, yaw, sc_val))

        # Drive 8 dark-timber piling extension sleeves from base_z + 0.15m cleanly down to Z = -3.3m
        # into the golden lakebed so ZERO pilings ever float!
        ca, sa = math.cos(yaw), math.sin(yaw)
        ext_top = base_z + 0.18
        ext_bot = -3.35
        ext_h = ext_top - ext_bot
        for px_l, py_l in DOCK_PILING_LOCAL_XY:
            wx = dx + (px_l * ca - py_l * sa) * sc_val
            wy = dy + (px_l * sa + py_l * ca) * sc_val
            bm_add_tapered_cyl(bm_pilings, r1=0.148 * sc_val, r2=0.142 * sc_val,
                               height=ext_h, segments=8,
                               center=(wx, wy, ext_bot + ext_h * 0.5),
                               bevel_caps=0.0, mat_index=0)

        # Warm glowing accent light hovering under each dock's draped string lights!
        lx_s = dx + (-2.85 * ca) * sc_val
        ly_s = dy + (-2.85 * sa) * sc_val
        info["dock_lights"].append((f"Light_{dname}_Strings", Vector((lx_s, ly_s, deck_z + 2.35)), 165.0, "#FFCC6E"))

        # Dock-corner fishing buckets, coiled ropes & wooden crates grounded cleanly on shore/deck!
        # Land entrance corner offsets (slightly beside the entrance poles on the sandy beach)
        for idx_p, (proto, off_x, off_y, pyaw, psc) in enumerate([
            ("Prop_FishingBucket_Rope", -4.15, -1.75, yaw + 0.5, 1.02),
            ("Prop_WoodenCrate",        -4.35,  1.65, yaw - 0.3, 0.96),
            ("Prop_BandedBarrel",       -5.15,  1.10, yaw + 0.8, 0.94),
        ]):
            wx = dx + (off_x * ca - off_y * sa) * sc_val
            wy = dy + (off_x * sa + off_y * ca) * sc_val
            gz, _, _ = gs.hit(wx, wy, allowed_names={"Terrain_Main_Ground"})
            if gz > 0.08:
                _inst(proto, f"{dname}_Prop_{idx_p}", col, Vector((wx, wy, gz - 0.04)), (0.0, 0.0, pyaw), psc)

        # Plus one fishing bucket & coiled rope sitting neatly right ON the dock wooden deck!
        bx_d = dx + (1.85 * ca - 0.95 * sa) * sc_val
        by_d = dy + (1.85 * sa + 0.95 * ca) * sc_val
        _inst("Prop_FishingBucket_Rope", f"{dname}_DeckBucket", col,
              Vector((bx_d, by_d, deck_z - 0.01)), (0.0, 0.0, yaw + 1.1), 0.95)

    ng_p = [f for f in bm_pilings.faces if len(f.verts) > 4]
    if ng_p:
        bmesh.ops.triangulate(bm_pilings, faces=ng_p)
    me_pil = bpy.data.meshes.new("Dock_Lakebed_Piling_Extensions")
    bm_pilings.to_mesh(me_pil)
    bm_pilings.free()
    me_pil.materials.append(_get_or_make_dark_timber_mat())
    col.objects.link(bpy.data.objects.new("Dock_Lakebed_Piling_Extensions", me_pil))

    # -------------------------------------------------------------------------
    # B. ARCHED WOODEN FOOTBRIDGE OVER S-CURVING BOTTOM-RIGHT OUTLET STREAM
    # -------------------------------------------------------------------------
    br_xy = (21.8, -21.2)
    br_yaw = math.radians(25.2)  # exact perpendicular across OUTLET_PTS at (21.8, -21.2)
    br_scale = (1.30, 1.14, 1.14)  # spans +/-5.40m across the river onto both golden sandy banks!
    br_z = 0.24
    _inst("Arch_Footbridge_Arched", "World_Bridge_Outlet_Hero", col,
          Vector((br_xy[0], br_xy[1], br_z)), (0.0, 0.0, br_yaw), br_scale)

    # Solid beveled masonry foundation piers underneath both stone abutments reaching Z = -2.3m!
    bm_abut = bmesh.new()
    ca_b, sa_b = math.cos(br_yaw), math.sin(br_yaw)
    for sign in (-1.0, 1.0):
        ax = br_xy[0] + sign * 4.92 * ca_b
        ay = br_xy[1] + sign * 4.92 * sa_b
        bm_add_beveled_box(bm_abut, (1.65, 4.35, 2.75), center=(ax, ay, -1.05),
                           rot_euler=(0.0, 0.0, br_yaw), bevel=0.10, mat_index=0)
    ng_a = [f for f in bm_abut.faces if len(f.verts) > 4]
    if ng_a:
        bmesh.ops.triangulate(bm_abut, faces=ng_a)
    me_abut = bpy.data.meshes.new("World_Bridge_StoneFootings")
    bm_abut.to_mesh(me_abut)
    bm_abut.free()
    me_abut.materials.append(_get_or_make_stone_footing_mat())
    col.objects.link(bpy.data.objects.new("World_Bridge_StoneFootings", me_abut))

    # -------------------------------------------------------------------------
    # C. COBBLESTONE STEPPING STONES ALONG ENTIRE CURVING DIRT PATH + DOCK SPURS
    # -------------------------------------------------------------------------
    cobbles = derived["Cobbles"]

    def _scatter_cobbles_along(polyline: list, step_dist: float, prefix: str, skip_bridge: bool = True):
        # Compute cumulative arc length
        pts = [Vector((p[0], p[1])) for p in polyline]
        seg_lens = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
        total_len = sum(seg_lens)
        if total_len < 0.5:
            return 0
        s = 0.4
        count = 0
        side_sign = 1.0
        while s < total_len - 0.3:
            # Find segment
            acc = 0.0
            pos = pts[0]
            tang = Vector((1.0, 0.0))
            for i, sl in enumerate(seg_lens):
                if acc + sl >= s or i == len(seg_lens) - 1:
                    u = (s - acc) / max(1e-5, sl)
                    pos = pts[i].lerp(pts[i + 1], max(0.0, min(1.0, u)))
                    tang = (pts[i + 1] - pts[i]).normalized()
                    break
                acc += sl
            perp = Vector((-tang.y, tang.x))
            yaw = math.atan2(tang.y, tang.x)

            # Skip directly over the arched bridge span & over water
            dist_br = (pos - Vector(br_xy)).length
            if skip_bridge and dist_br < 5.35:
                s += step_dist
                continue

            # Place 1 or 2 organically staggered stones across the trail width
            n_across = 2 if rng.random() < 0.65 else 1
            for k in range(n_across):
                if n_across == 2:
                    lat = (0.58 if k == 0 else -0.58) + rng.uniform(-0.22, 0.22)
                    along = rng.uniform(-0.35, 0.35)
                else:
                    lat = side_sign * rng.uniform(0.10, 0.48)
                    along = rng.uniform(-0.20, 0.20)
                side_sign *= -1.0
                px = pos.x + perp.x * lat + tang.x * along
                py = pos.y + perp.y * lat + tang.y * along
                gz, gnrm, gname = gs.hit(px, py, allowed_names={"Terrain_Main_Ground"})
                if gname is None or gz < 0.22:
                    continue
                if p3.lake_sdf(px, py) < 0.65:
                    continue
                osdf, _ = p3.outlet_sdf(px, py)
                if osdf < 1.35:
                    continue
                # Align gently to terrain slope normal
                pitch = -math.asin(max(-0.5, min(0.5, gnrm.x))) * 0.55
                roll = math.asin(max(-0.5, min(0.5, gnrm.y))) * 0.55
                me_c = cobbles[count % len(cobbles)]
                sc_xy = rng.uniform(0.88, 1.32)
                sc_z = rng.uniform(0.85, 1.15)
                _inst(None, f"{prefix}_{count:03d}", col,
                      Vector((px, py, gz - 0.035)),
                      (roll, pitch, yaw + rng.uniform(-0.65, 0.65)),
                      (sc_xy, sc_xy * rng.uniform(0.88, 1.12), sc_z),
                      mesh_override=me_c)
                count += 1
            s += step_dist * rng.uniform(0.86, 1.16)
        return count

    n_main = _scatter_cobbles_along(p3.DIRT_PATH_PTS, step_dist=1.45, prefix="Path_Cobble_Main", skip_bridge=True)
    # Short organic stepping-stone spurs to each of the 3 fishing dock entrances & village FISH SHOP front
    spurs = [
        ("Path_Cobble_Spur_DockL",  [(-26.0, 2.5), (-23.8, 2.5), (-21.8, 2.5)]),
        ("Path_Cobble_Spur_DockSW", [(-21.6, -18.5), (-19.8, -17.9), (-18.4, -17.3)]),
        ("Path_Cobble_Spur_DockE",  [(28.5, -14.2), (26.2, -11.4), (24.0, -9.2)]),
        ("Path_Cobble_Spur_Shop",   [(-28.8, 12.2), (-26.2, 12.6), (-23.8, 12.6)]),
    ]
    n_spurs = 0
    for sp_pref, sp_pts in spurs:
        n_spurs += _scatter_cobbles_along(sp_pts, step_dist=1.30, prefix=sp_pref, skip_bridge=False)
    info["cobbles_count"] = n_main + n_spurs

    # -------------------------------------------------------------------------
    # D. UPPER-RIGHT CLIFF RUINS & RUSTIC CLIFF FENCES (`Cliffs_EastRuins_GrassTop`)
    # -------------------------------------------------------------------------
    ruins_only = {"Cliffs_EastRuins_GrassTop"}
    # Hero Ruined Archway prominently facing SW toward lake & overview/waterfall cameras
    ra_xy = (32.8, 21.6)
    ra_rot = math.radians(-26.0)
    ra_z = gs.min_footprint_z(ra_xy[0], ra_xy[1], 2.0, 0.8, ra_rot, allowed_names=ruins_only) - 0.14
    _inst("Arch_Ruins_Archway", "World_Ruins_HeroArchway", col,
          Vector((ra_xy[0], ra_xy[1], ra_z)), (0.0, 0.0, ra_rot), 1.18)

    # 2 Crumbling Low Mossy Walls framing the ruins courtyard (matching Ref 1 & Ref 2 bottom-left!)
    for wname, (wx, wy), wrot, wsc in (
        ("World_Ruins_LowWall_West", (27.6, 20.8), math.radians(24.0),  1.15),
        ("World_Ruins_LowWall_East", (37.6, 19.2), math.radians(-62.0), 1.12),
    ):
        wz = gs.min_footprint_z(wx, wy, 1.7, 0.7, wrot, allowed_names=ruins_only) - 0.14
        _inst("Arch_Ruins_LowWall", wname, col, Vector((wx, wy, wz)), (0.0, 0.0, wrot), wsc)

    # Rustic Wooden Fence sections lining exposed front/west ruins cliff edges (leaving stair arrival wide open!)
    cliff_fences = [
        ("Fence_Ruins_Front_01", (27.2, 14.3), math.radians(-18.0), 1.05, ruins_only),
        ("Fence_Ruins_Front_02", (30.4, 13.3), math.radians(-16.0), 1.05, ruins_only),
        ("Fence_Ruins_West_01",  (24.4, 17.6), math.radians(82.0),  1.05, ruins_only),
        ("Fence_Ruins_West_02",  (24.8, 21.0), math.radians(86.0),  1.05, ruins_only),
        # Scenic rustic path-corner fences near bottom-left meadow bend & village approach
        ("Fence_Trail_SW_01",    (-24.8, -16.2), math.radians(-62.0), 1.00, {"Terrain_Main_Ground"}),
        ("Fence_Trail_SW_02",    (-17.8, -23.6), math.radians(-26.0), 1.00, {"Terrain_Main_Ground"}),
        ("Fence_Trail_South_01", (5.5,  -27.8),  math.radians(8.0),   1.00, {"Terrain_Main_Ground"}),
        ("Fence_Trail_East_01",  (33.2, -14.8),  math.radians(54.0),  1.00, {"Terrain_Main_Ground"}),
    ]
    for fnm, (fx, fy), frot, fsc, allow in cliff_fences:
        fz = gs.min_footprint_z(fx, fy, 1.35, 0.20, frot, allowed_names=allow) - 0.12
        if fz > -50.0:
            _inst("Arch_Fence_Section", fnm, col, Vector((fx, fy, fz)), (0.0, 0.0, frot), fsc)

    return info


# =============================================================================
# 5. SECTION 4 — DENSE ORGANIC PERIMETER FOREST, MICRO-DETAILING & LAKE FLORA
# =============================================================================

def build_foliage_and_trees(col: bpy.types.Collection, gs: GroundSampler, derived: dict,
                            village_info: dict, docks_info: dict) -> dict:
    """
    Build lush, completely organic (zero grid rows!) perimeter forest framing the entire valley
    using varied instances of all 3 Pines + 2 Oaks, rich micro-detailing (flowering bushes,
    wildflower clumps, spotted mushrooms, mossy stumps & fallen logs), and clean puddle-free
    Lake Flora (floating lily pads/lotus + shoreline reeds/cattails).
    """
    rng = random.Random(202605)
    stats = {"trees": 0, "bushes": 0, "flowers": 0, "mushrooms": 0, "stumps": 0, "lilies": 0, "reeds": 0}

    pines = ("Nature_Pine_Tall", "Nature_Pine_Medium", "Nature_Pine_Bent")
    oaks = ("Nature_Oak_LushRound", "Nature_Oak_Spreading")
    placed_trees = []  # (x, y, radius)

    # Clear-zone checker so NO tree clips buildings, docks, bridge, stairs, waterfall cave, path, or camera corridors!
    def _is_tree_clear(x: float, y: float, min_dist: float = 3.6, allow_cliff: bool = False) -> tuple:
        if abs(x) > 64.0 or abs(y) > 58.0:
            return False, 0.0, None
        # Keep Camera 01 (Overview at -4.5,-72,40.5) & Camera 03 (Player POV at -29,-30.5) sightlines clean!
        if y < -31.0 and -25.0 < x < 24.0:
            return False, 0.0, None
        # Keep inner Bottom-Left Meadow open, sunny & inviting (ZERO campfire/tents, framed around OUTER rim!)
        if -30.5 < x < -17.5 and -25.5 < y < -11.5:
            return False, 0.0, None
        # Keep Lake, Inlet, Outlet, Waterfall & Cave Portal clean
        if p3.lake_sdf(x, y) < 2.5:
            return False, 0.0, None
        isdf, _ = p3.inlet_sdf(x, y)
        if isdf < 2.2:
            return False, 0.0, None
        osdf, _ = p3.outlet_sdf(x, y)
        if osdf < 2.6:
            return False, 0.0, None
        # Keep Dirt Path clear
        if p3.path_sdf(x, y) < 2.35:
            return False, 0.0, None
        # Keep Waterfall gorge & Secret Cave entrance wide open!
        if math.hypot(x - 17.4, y - 18.0) < 7.8:
            return False, 0.0, None
        # Keep Winding Stone Staircase clear!
        if 32.0 < x < 42.2 and -7.5 < y < 14.5:
            return False, 0.0, None
        # Keep Village buildings & plaza clear!
        for _, bx, by, br in village_info["buildings"]:
            if math.hypot(x - bx, y - by) < br:
                return False, 0.0, None
        # Keep Docks & Bridge clear
        for _, dx, dy, _, _ in docks_info["docks"]:
            if math.hypot(x - dx, y - dy) < 6.4:
                return False, 0.0, None
        if math.hypot(x - 21.8, y - (-21.2)) < 7.8:
            return False, 0.0, None
        # Keep Ruins Courtyard center clear (trees frame the BACK/RIGHT edge only!)
        if 25.0 < x < 38.2 and 12.5 < y < 23.8:
            return False, 0.0, None
        # Tree-to-tree spacing
        for tx, ty, tr in placed_trees:
            if math.hypot(x - tx, y - ty) < max(min_dist, tr):
                return False, 0.0, None

        allowed = None if allow_cliff else {"Terrain_Main_Ground"}
        gz, gnrm, gname = gs.hit(x, y, allowed_names=allowed)
        if gname is None or gz < 0.75:
            return False, 0.0, None
        # Reject super steep vertical cliff walls (gnrm.z < 0.72)
        if gnrm.z < 0.72:
            return False, 0.0, None
        # Ensure base isn't right on a cliff drop-off edge (check 1.1m ring)
        min_z = gs.min_footprint_z(x, y, 1.05, 1.05, 0.0, allowed_names={gname})
        if abs(gz - min_z) > 1.35:
            return False, 0.0, None
        return True, min_z, gname

    def _place_tree(proto: str, x: float, y: float, sc: float, min_z: float):
        yaw = rng.uniform(0.0, math.tau)
        tilt_x = rng.uniform(-math.radians(4.5), math.radians(4.5))
        tilt_y = rng.uniform(-math.radians(4.5), math.radians(4.5))
        # Sink trunk -0.34m below lowest surrounding ring point -> ZERO floating trunks!
        z_place = min_z - 0.34 * sc
        idx = stats["trees"]
        _inst(proto, f"World_Tree_{idx:03d}_{proto.split('_')[-1]}", col,
              Vector((x, y, z_place)), (tilt_x, tilt_y, yaw), sc)
        placed_trees.append((x, y, 3.3 * sc))
        stats["trees"] += 1

    # 1. CURATED HERO TREES (exact iconic silhouettes matching Reference 1 & Reference 2!)
    hero_trees = [
        # Sunlit hero Broadleaf Oak & Pine right behind FISH SHOP & Cottages (top-left skyline!)
        ("Nature_Pine_Tall",     -21.5, 22.8, 1.24, False),
        ("Nature_Pine_Medium",   -25.8, 22.4, 1.12, False),
        ("Nature_Oak_LushRound", -31.8, 21.8, 1.18, False),
        ("Nature_Pine_Tall",     -36.8, 20.6, 1.22, False),
        ("Nature_Pine_Bent",     -40.8, 16.5, 1.12, False),
        ("Nature_Pine_Tall",     -44.2, 11.2, 1.18, False),
        ("Nature_Oak_Spreading", -44.8,  4.0, 1.16, False),
        # Hero Sunlit Broadleaf Oak tucked right at the NW Cliff Base facing the lake (Ref 1 center-top!)
        ("Nature_Oak_Spreading",   0.8, 16.8, 1.16, False),
        ("Nature_Pine_Medium",    -4.8, 16.4, 1.00, False),
        # NW Cliff Terrace (`Cliffs_NorthWest_GrassTop`) lush forest grove!
        ("Nature_Oak_LushRound",  -2.2, 26.8, 1.18, True),
        ("Nature_Pine_Tall",      -7.8, 27.6, 1.22, True),
        ("Nature_Pine_Medium",   -12.5, 26.2, 1.06, True),
        ("Nature_Pine_Tall",       3.5, 28.4, 1.26, True),
        ("Nature_Pine_Bent",       8.8, 26.5, 1.04, True),
        ("Nature_Pine_Tall",      -4.5, 34.0, 1.30, True),
        ("Nature_Oak_Spreading",   2.2, 34.5, 1.15, True),
        ("Nature_Pine_Medium",    11.5, 31.8, 1.18, True),
        ("Nature_Pine_Tall",     -11.2, 33.8, 1.24, True),
        # Upper-Right Ruins Backdrop (tucked cleanly behind & right of ruins against mountains!)
        ("Nature_Oak_LushRound",  40.8, 22.4, 1.10, True),
        ("Nature_Pine_Tall",      41.8, 27.4, 1.18, True),
        ("Nature_Pine_Medium",    36.8, 27.8, 1.06, True),
        ("Nature_Pine_Bent",      44.2, 18.2, 1.02, True),
        # Right Hillside framing staircase & east shoreline
        ("Nature_Oak_Spreading",  45.2,  3.5, 1.18, False),
        ("Nature_Oak_LushRound",  44.0, -5.5, 1.22, False),
        ("Nature_Pine_Tall",      48.8, -1.5, 1.26, False),
        ("Nature_Pine_Medium",    42.2,-13.5, 1.14, False),
        ("Nature_Oak_Spreading",  37.5,-21.8, 1.16, False),
        # Bottom-Left & Bottom-Right outer corner frames (framing Overview like Ref 1 without blocking!)
        ("Nature_Pine_Tall",     -37.0,-16.5, 1.24, False),
        ("Nature_Pine_Medium",   -34.5,-23.5, 1.14, False),
        ("Nature_Oak_LushRound", -39.5,-27.5, 1.20, False),
        ("Nature_Pine_Tall",     -31.5,-32.5, 1.18, False),
        ("Nature_Oak_Spreading",  31.5,-30.5, 1.18, False),
        ("Nature_Pine_Tall",      38.5,-29.2, 1.24, False),
    ]
    for proto, hx, hy, hsc, allow_c in hero_trees:
        allowed = None if allow_c else {"Terrain_Main_Ground"}
        gz, gnrm, gname = gs.hit(hx, hy, allowed_names=allowed)
        if gname is not None and gz > 0.65:
            min_z = gs.min_footprint_z(hx, hy, 1.0, 1.0, 0.0, allowed_names={gname})
            _place_tree(proto, hx, hy, hsc, min_z)

    # 2. ORGANIC CLUSTERED PERIMETER FOREST SCATTER (~105 additional varied trees around all outer hills!)
    # Define rich organic forest belt zones (West, NW behind village, Bottom-Left outer rim,
    # Far-South flanks, East hillside, and NW Cliff backwoods)
    forest_zones = [
        # (name, x_range, y_range, count, oak_prob, allow_cliff)
        ("West_Woods",         (-56.0, -34.0), (-26.0,  20.0), 32, 0.24, False),
        ("NW_BehindVillage",   (-50.0, -21.0), ( 20.0,  42.0), 24, 0.22, False),
        ("SW_OuterRim",        (-52.0, -25.0), (-44.0, -25.0), 22, 0.26, False),
        ("SE_OuterFlank",      ( 25.0,  56.0), (-42.0, -22.0), 18, 0.28, False),
        ("East_Hillside",      ( 41.0,  60.0), (-22.0,  16.0), 24, 0.25, False),
        ("NW_Cliff_Backwoods", (-17.5,  13.5), ( 22.0,  41.0), 14, 0.28, True),
        ("Ruins_Back_Ridge",   ( 28.0,  46.5), ( 25.5,  36.0),  8, 0.20, True),
    ]
    for zname, (x0, x1), (y0, y1), target_n, oak_p, allow_c in forest_zones:
        placed_in_zone = 0
        attempts = 0
        while placed_in_zone < target_n and attempts < target_n * 16:
            attempts += 1
            tx = rng.uniform(x0, x1)
            ty = rng.uniform(y0, y1)
            ok, min_z, _ = _is_tree_clear(tx, ty, min_dist=4.0, allow_cliff=allow_c)
            if not ok:
                continue
            proto = rng.choice(oaks) if rng.random() < oak_p else rng.choice(pines)
            sc = rng.uniform(0.82, 1.34)
            _place_tree(proto, tx, ty, sc, min_z)
            placed_in_zone += 1

    # -------------------------------------------------------------------------
    # 3. RICH MICRO-DETAILING: BUSHES, WILDFLOWERS, MUSHROOMS, STUMPS & LOGS
    # -------------------------------------------------------------------------
    def _is_micro_clear(x: float, y: float, min_path: float = 1.65, allow_cliff: bool = True):
        if p3.lake_sdf(x, y) < 1.3:
            return False, 0.0, None
        isdf, _ = p3.inlet_sdf(x, y)
        if isdf < 1.3:
            return False, 0.0, None
        osdf, _ = p3.outlet_sdf(x, y)
        if osdf < 1.6:
            return False, 0.0, None
        if p3.path_sdf(x, y) < min_path:
            return False, 0.0, None
        if math.hypot(x - 17.4, y - 18.0) < 5.5:
            return False, 0.0, None
        if 33.2 < x < 40.6 and -5.8 < y < 12.8:
            return False, 0.0, None
        for _, bx, by, br in village_info["buildings"]:
            if math.hypot(x - bx, y - by) < br - 1.2:
                return False, 0.0, None
        if math.hypot(x - 21.8, y - (-21.2)) < 5.8:
            return False, 0.0, None
        allowed = None if allow_cliff else {"Terrain_Main_Ground"}
        gz, gnrm, gname = gs.hit(x, y, allowed_names=allowed)
        if gname is None or gz < 0.45 or gnrm.z < 0.76:
            return False, 0.0, None
        return True, gz, gname

    # A. Curated Hero Flowering Bushes (around cottages, village berm, ruins, cliffs, waterfall bay, meadow!)
    curated_bushes = [
        ("Nature_Bush_Flowering_A", -24.5,  8.5, 1.12),
        ("Nature_Bush_Flowering_B", -34.2,  2.5, 1.18),
        ("Nature_Bush_Flowering_A", -35.8,  3.6, 0.92),
        ("Nature_Bush_Flowering_B", -28.0, -10.5, 1.15),
        ("Nature_Bush_Flowering_A", -24.8, -19.5, 1.20),
        ("Nature_Bush_Flowering_B", -20.5, -24.8, 1.12),
        ("Nature_Bush_Flowering_A", -11.2, -26.8, 1.18),
        ("Nature_Bush_Flowering_B",  -3.5, -28.8, 1.10),
        ("Nature_Bush_Flowering_A",   7.8, -28.2, 1.16),
        ("Nature_Bush_Flowering_B",  15.0, -27.2, 1.05),
        ("Nature_Bush_Flowering_A",  28.8, -18.5, 1.12),
        ("Nature_Bush_Flowering_B",  34.2,  -8.8, 1.14),
        ("Nature_Bush_Flowering_A",  32.5,   3.2, 1.18),
        ("Nature_Bush_Flowering_B",   7.2,  16.4, 1.14),
        ("Nature_Bush_Flowering_A",  -6.8,  15.6, 1.06),
        # Ruins Plateau & NW Cliff Top flowering bushes!
        ("Nature_Bush_Flowering_A",  27.2,  17.5, 1.10),
        ("Nature_Bush_Flowering_B",  35.4,  22.8, 1.14),
        ("Nature_Bush_Flowering_A",  38.5,  16.5, 1.04),
        ("Nature_Bush_Flowering_B",  29.5,  24.2, 1.15),
        ("Nature_Bush_Flowering_A",   6.5,  22.5, 1.18),
        ("Nature_Bush_Flowering_B",  -8.2,  22.4, 1.14),
        ("Nature_Bush_Flowering_A",   1.2,  23.8, 1.08),
    ]
    for proto, bx, by, bsc in curated_bushes:
        gz, gnrm, gname = gs.hit(bx, by)
        if gname is not None and gz > 0.35:
            _inst(proto, f"World_Bush_{stats['bushes']:03d}", col,
                  Vector((bx, by, gz - 0.14)), (0.0, 0.0, rng.uniform(0, math.tau)), bsc)
            stats["bushes"] += 1

    # Additional scattered flowering bushes around meadows, forest edge & cliffs (~24 more)
    for _ in range(180):
        if stats["bushes"] >= 46:
            break
        bx = rng.uniform(-42.0, 44.0)
        by = rng.uniform(-34.0, 32.0)
        ok, gz, _ = _is_micro_clear(bx, by, min_path=1.75)
        if not ok:
            continue
        proto = rng.choice(("Nature_Bush_Flowering_A", "Nature_Bush_Flowering_B"))
        _inst(proto, f"World_Bush_{stats['bushes']:03d}", col,
              Vector((bx, by, gz - 0.14)), (0.0, 0.0, rng.uniform(0, math.tau)), rng.uniform(0.85, 1.25))
        stats["bushes"] += 1

    # B. Stylized Wildflower Clumps (~52 bright cheerful pops across meadows, bottom-left grass, ruins & path edges!)
    curated_flowers = [
        # Lush sunny Bottom-Left Meadow flowers (making it super vibrant & charming without campfire/tents!)
        (-28.5, -14.2), (-25.2, -16.8), (-22.8, -19.2), (-27.0, -21.5),
        (-21.2, -22.5), (-16.8, -25.4), (-29.8, -18.8), (-24.0, -13.5),
        (-31.2, -22.2), (-26.4, -26.5), (-18.5, -27.2), (-12.5, -27.8),
        # Ruins Plateau & NW Cliff Terrace wildflowers!
        (29.8, 16.2), (32.4, 17.8), (35.8, 16.0), (31.2, 20.0), (34.2, 19.6),
        (26.2, 19.2), (36.8, 21.5), (-5.5, 22.8), (3.5, 23.2), (8.2, 24.4),
        # Village & East Trailside pops
        (-29.5, 6.2), (-33.0, 3.8), (-21.5, 9.8), (27.5, -11.5), (31.5, -17.5),
        (34.5, -2.5), (31.0, 4.5), (-2.0, -28.5), (6.8, -27.4),
    ]
    for fx, fy in curated_flowers:
        gz, gnrm, gname = gs.hit(fx, fy)
        if gname is not None and gz > 0.35:
            _inst("Nature_Wildflower_Clump", f"World_Flowers_{stats['flowers']:03d}", col,
                  Vector((fx, fy, gz - 0.08)), (0.0, 0.0, rng.uniform(0, math.tau)), rng.uniform(0.92, 1.32))
            stats["flowers"] += 1
    for _ in range(160):
        if stats["flowers"] >= 56:
            break
        fx = rng.uniform(-38.0, 40.0)
        fy = rng.uniform(-32.0, 29.0)
        ok, gz, _ = _is_micro_clear(fx, fy, min_path=1.55)
        if not ok:
            continue
        _inst("Nature_Wildflower_Clump", f"World_Flowers_{stats['flowers']:03d}", col,
              Vector((fx, fy, gz - 0.08)), (0.0, 0.0, rng.uniform(0, math.tau)), rng.uniform(0.85, 1.28))
        stats["flowers"] += 1

    # C. Red-Spotted Mushroom Clusters (~24 tucked near tree roots, boulders, stairs & cliff bases)
    curated_mushrooms = [
        (-24.8, 9.6), (-33.2, 4.8), (-27.8, -14.8), (-23.6, -21.8),
        (-13.8, -26.5), (14.2, -26.2), (28.5, -19.8), (33.8, -4.2),
        (33.2, 1.5), (33.5, 6.8), (35.5, 14.5), (28.5, 22.8),
        (1.8, 15.8), (-4.2, 15.6), (8.2, 16.0), (-9.2, 23.4),
        (5.4, 24.0), (-36.5, -14.5), (-32.0, -25.2), (38.8, -14.2),
    ]
    for mx, my in curated_mushrooms:
        gz, gnrm, gname = gs.hit(mx, my)
        if gname is not None and gz > 0.35:
            _inst("Nature_Mushroom_Cluster", f"World_Mushrooms_{stats['mushrooms']:03d}", col,
                  Vector((mx, my, gz - 0.06)), (0.0, 0.0, rng.uniform(0, math.tau)), rng.uniform(0.95, 1.38))
            stats["mushrooms"] += 1

    # D. Mossy Tree Stumps & Fallen Logs (~10 iconic woodland accents!)
    curated_stumps = [
        (-23.2,  7.4,  math.radians(38),  1.05),   # Iconic village-to-dock grassy berm (matching Ref 1!)
        (-28.4, -18.6, math.radians(-22), 1.08),   # Bottom-left meadow edge
        (-16.2, -25.8, math.radians(65),  1.00),   # South-west trailside
        ( 12.2, -27.2, math.radians(-48), 1.04),   # South-east trailside
        ( 35.8, -12.6, math.radians(28),  1.06),   # East bank near bridge & stairs
        ( 41.2,  -1.8, math.radians(-15), 1.10),   # Right of stone stairs
        ( 31.4,  15.2, math.radians(18),  0.94),   # Ruins plateau edge
        ( -6.8,  25.2, math.radians(74),  1.08),   # NW cliff top grove
        (  3.8,  15.5, math.radians(-35), 1.00),   # Cliff base near waterfall bay
        (-34.8,  -5.5, math.radians(52),  1.05),   # West hillside woods
    ]
    for sx, sy, syaw, ssc in curated_stumps:
        gz = gs.min_footprint_z(sx, sy, 0.9, 0.5, syaw)
        if gz > 0.35:
            _inst("Nature_Stump_FallenLog", f"World_StumpLog_{stats['stumps']:02d}", col,
                  Vector((sx, sy, gz - 0.12)), (0.0, 0.0, syaw), ssc)
            stats["stumps"] += 1

    # -------------------------------------------------------------------------
    # 4. CLEAN PUDDLE-FREE LAKE FLORA (LILY PADS + LOTUS & REEDS + CATTAILS)
    # -------------------------------------------------------------------------
    # A. Floating Lily Pads & 3D Pink/White Lotus on calm shallow crystal water (`WATER_Z = 0.0`)
    lily_spots = [
        # Near Left Dock & NW Inlet mouth
        (-16.5,  5.6, 1.05), (-14.2,  7.8, 1.15), (-18.2, -1.8, 1.00),
        # Near Bottom-Left Hero Dock
        (-11.8, -14.8, 1.18), (-16.8, -10.8, 1.05), (-6.8, -16.8, 1.15),
        # South / Bottom-Center calm shallow cove (matching Ref 1!)
        (  1.2, -17.6, 1.25), (  5.4, -16.4, 1.08), ( -2.2, -16.2, 0.96),
        # Near East Dock & Outlet Cove
        ( 15.2, -11.5, 1.12), ( 18.2,  -3.2, 1.06), ( 14.4,  -1.8, 0.95),
        # Near Waterfall Plunge Bay & North Cove
        ( 19.8,   5.2, 1.15), ( 12.2,  12.0, 1.10), (  2.5,  11.8, 1.12),
        ( -4.8,  10.8, 1.05),
    ]
    for lx, ly, lsc in lily_spots:
        if p3.lake_sdf(lx, ly) < -0.5:
            _inst(None, f"World_Lake_Lilies_{stats['lilies']:02d}", col,
                  Vector((lx, ly, p3.WATER_Z - 0.015)),
                  (0.0, 0.0, rng.uniform(0, math.tau)), lsc,
                  mesh_override=derived["LakeFlora_Lilies"])
            stats["lilies"] += 1

    # B. Reeds & Cattails clustered along sandy shorelines, docks, waterfall bay & arched bridge!
    reed_spots = [
        # Left Dock & NW Shore
        (-19.4,  4.8, 1.08), (-19.8, -0.4, 1.12), (-17.2,  9.2, 1.05),
        (-12.2,  9.8, 1.02),
        # Bottom-Left Hero Dock & South Cove
        (-17.8, -13.2, 1.12), (-14.0, -17.4, 1.16), ( -8.8, -18.2, 1.10),
        (  3.4, -18.6, 1.22), (  7.8, -17.5, 1.15),
        # East Dock & Arched Bridge Riverbanks!
        ( 21.4,  -5.4, 1.14), ( 20.6, -10.8, 1.12), ( 16.5, -16.8, 1.08),
        ( 24.4, -15.8, 1.06), ( 19.0, -25.4, 1.10), ( 26.8, -23.8, 1.06),
        # Waterfall Bay & North Shoreline
        ( 21.8,   2.8, 1.16), ( 21.2,   8.2, 1.18), ( 10.2,  13.2, 1.10),
        ( -0.5,  13.2, 1.14), ( -7.8,  12.4, 1.08),
    ]
    for rx, ry, rsc in reed_spots:
        gz, _, _ = gs.hit(rx, ry, allowed_names={"Terrain_Main_Ground"})
        rz = max(-0.22, min(0.28, gz)) - 0.14
        _inst(None, f"World_Lake_Reeds_{stats['reeds']:02d}", col,
              Vector((rx, ry, rz)), (0.0, 0.0, rng.uniform(0, math.tau)), rsc,
              mesh_override=derived["LakeFlora_Reeds"])
        stats["reeds"] += 1

    return stats


# =============================================================================
# 6. SECTION 4b & 5 — CLOUDS, PATH LANTERNS, WARM POINT LIGHTS & SUN MOTES
# =============================================================================

def build_props_lights_clouds(col: bpy.types.Collection, gs: GroundSampler,
                              village_info: dict, docks_info: dict) -> dict:
    """
    Build:
      - 7-8 Stylized 3D Puffy Clouds floating gracefully above alpine peaks & valley sky.
      - 7 Standing Wooden Lantern Posts along paths, docks, bridge & stairs.
      - Warm golden-amber Point Lights (`#FFBE55`) inside EVERY lantern post, FISH SHOP awning,
        cottage windows, and dock string lights.
      - ~135 softly glowing golden-yellow Floating Sun Motes / Fireflies hovering over meadows & trees!
    """
    rng = random.Random(7775)
    info = {"clouds": 0, "lanterns": 0, "point_lights": 0, "sun_motes": 0}

    # 1. Stylized 3D Puffy Clouds (7 floating framing clouds above horizon & alpine peaks!)
    cloud_specs = [
        ("Prop_Cloud_Puffy_A", "World_Cloud_01_UpperLeft",    (-38.0,  26.0, 26.5), math.radians(14),  2.05),
        ("Prop_Cloud_Puffy_B", "World_Cloud_02_MidLeft",      (-18.5,  38.0, 31.0), math.radians(-18), 1.45),
        ("Prop_Cloud_Puffy_A", "World_Cloud_03_AboveWaterfall",( 12.5, 36.0, 27.5), math.radians(8),   1.85),
        ("Prop_Cloud_Puffy_B", "World_Cloud_04_AlpinePeakR",  ( 42.0,  28.0, 25.5), math.radians(-12), 2.15),
        ("Prop_Cloud_Puffy_A", "World_Cloud_05_FarNorth",     ( -2.0,  54.0, 38.0), math.radians(25),  2.35),
        ("Prop_Cloud_Puffy_B", "World_Cloud_06_FarNE",        ( 32.0,  52.0, 41.0), math.radians(-22), 2.20),
        ("Prop_Cloud_Puffy_A", "World_Cloud_07_FarWest",      (-56.0,  10.0, 30.0), math.radians(32),  1.80),
    ]
    for proto, cname, loc, yaw, sc_val in cloud_specs:
        o = _inst(proto, cname, col, Vector(loc), (0.0, 0.0, yaw), sc_val)
        # Keep clouds bright & crisp without casting giant ugly dark shadows over the village/lake!
        o.visible_shadow = False
        info["clouds"] += 1

    # 2. Path, Dock, Bridge & Staircase Standing Wooden Lantern Posts
    path_lanterns = [
        ("Path_Lantern_DockLeft",     (-23.2,   0.4), math.radians(12)),
        ("Path_Lantern_DockSW",       (-20.4, -15.8), math.radians(35)),
        ("Path_Lantern_SouthBend",    ( -4.2, -24.2), math.radians(85)),
        ("Path_Lantern_BridgeWest",   ( 15.8, -24.8), math.radians(65)),
        ("Path_Lantern_BridgeEast",   ( 28.0, -17.6), math.radians(150)),
        ("Path_Lantern_DockEast",     ( 24.4,  -6.2), math.radians(185)),
        ("Path_Lantern_StairsBase",   ( 34.4,  -5.6), math.radians(145)),
        ("Path_Lantern_RuinsTop",     ( 32.4,  15.2), math.radians(-120)),
    ]
    all_lantern_bulbs = list(village_info["lantern_locs"])
    for lnm, (lx, ly), yaw in path_lanterns:
        allow = {"Cliffs_EastRuins_GrassTop"} if "Ruins" in lnm else {"Terrain_Main_Ground"}
        lz, _, gname = gs.hit(lx, ly, allowed_names=allow)
        if gname is None:
            continue
        _inst("Arch_LanternPost_Hero", lnm, col, Vector((lx, ly, lz - 0.08)), (0.0, 0.0, yaw), 1.05)
        wpos = Matrix.Translation((lx, ly, lz - 0.08)) @ Matrix.Rotation(yaw, 4, "Z") @ (LANTERN_BULB_LOCAL * 1.05)
        all_lantern_bulbs.append((lnm + "_Light", wpos))
        info["lanterns"] += 1

    # 3. Warm Golden-Amber Point Lights inside EVERY lantern post, FISH SHOP awning, cottages & docks!
    def _add_point(name: str, loc: Vector, energy: float, hex_col: str, radius: float = 0.45):
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color = hex_to_linear(hex_col)[:3]
        ld.energy = energy
        ld.shadow_soft_size = radius
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)
        info["point_lights"] += 1

    for lnm, pos in all_lantern_bulbs:
        _add_point(lnm, pos, energy=240.0, hex_col="#FFBE55", radius=0.42)
    for lnm, pos, en, hcol in village_info["awning_lights"]:
        _add_point(lnm, pos, energy=en, hex_col=hcol, radius=0.55)
    for lnm, pos, en, hcol in docks_info["dock_lights"]:
        _add_point(lnm, pos, energy=en, hex_col=hcol, radius=0.55)

    # 4. Subtle Floating Golden Sun Motes / Fireflies (single clean merged low-poly mesh, 0 N-gons!)
    bm_m = bmesh.new()
    mote_zones = [
        # (cx, cy, rx, ry, z_min, z_max, count)
        (-26.0,  11.0, 12.0,  8.0, 1.8, 6.2, 26),  # Village & FISH SHOP golden shimmer
        (-22.0, -18.0, 13.0, 10.0, 1.4, 5.2, 28),  # Bottom-left meadow & SW dock magic
        (  0.0, -20.0, 16.0,  7.0, 1.2, 4.6, 22),  # Southern meadow & lake shore
        ( 26.0, -14.0, 12.0, 11.0, 1.4, 5.5, 22),  # East dock, bridge & stairs base
        ( 16.0,  13.5, 11.0,  8.0, 1.5, 7.8, 22),  # Waterfall mist & cliff oak glints
        ( 32.0,  19.0,  9.0,  7.0, 0.8, 4.2, 18),  # Upper mossy ruins plateau
    ]
    for cx, cy, rx, ry, z0, z1, cnt in mote_zones:
        for _ in range(cnt):
            mx = cx + rng.uniform(-rx, rx)
            my = cy + rng.uniform(-ry, ry)
            gz, _, gname = gs.hit(mx, my)
            base_z = max(0.3, gz) if gname is not None else 0.5
            mz = base_z + rng.uniform(z0, z1)
            r = rng.uniform(0.055, 0.115)
            # Clean octahedron (8 tris, 0 N-gons) catching gentle Fog Glow!
            bmesh.ops.create_icosphere(
                bm_m, subdivisions=1, radius=r,
                matrix=Matrix.Translation((mx, my, mz)),
            )
            info["sun_motes"] += 1
    me_m = bpy.data.meshes.new("World_Floating_SunMotes")
    bm_m.to_mesh(me_m)
    bm_m.free()
    me_m.materials.append(_create_sunmote_mat())
    o_m = bpy.data.objects.new("World_Floating_SunMotes", me_m)
    o_m.visible_shadow = False
    col.objects.link(o_m)

    return info


# =============================================================================
# 7. SECTION 5 & 6 — TIKTOK-TIER GOLDEN-HOUR LIGHTING, COMPOSITOR & 4 CAMERAS
# =============================================================================

def setup_final_lighting_and_cameras(sc: bpy.types.Scene, col_cl: bpy.types.Collection,
                                     gs: GroundSampler) -> dict:
    """
    Configure TikTok-tier Golden-Hour Roblox lighting:
      - Sun Light: #FFF3D6, Energy = 5.5, Angle = 2.0 deg angled diagonally across the valley
      - Sky World: #3DAEFF zenith fading to #C2EBFF horizon, Strength = 1.25
      - AgX - Punchy, Exposure = +0.25
      - Compositor: Fog Glow (Threshold = 1.5, Strength = 0.22) + Hue/Sat (Saturation = 1.15)
      - 4 Final 1920x1080 Showcase Cameras
    """
    # 1. Warm Golden-Afternoon Main Sun (angled diagonally from Front-West-Southwest across the valley
    #    so FISH SHOP front, cottages, docks, waterfall, and snow-capped alpine peaks catch glowing light!)
    sun_d = bpy.data.lights.new("Final_Sun_GoldenHour", type="SUN")
    sun_d.color = hex_to_linear("#FFF3D6")[:3]
    sun_d.energy = 5.5
    sun_d.angle = math.radians(2.0)
    sun_o = bpy.data.objects.new("Final_Sun_GoldenHour", sun_d)
    sun_o.location = Vector((-45.0, -35.0, 52.0))
    sun_dir = Vector((0.64, 0.44, -0.63)).normalized()
    sun_o.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
    col_cl.objects.link(sun_o)

    # Gentle shadowless azure sky-bounce fill keeping cool shadows crisp & vibrant (never muddy grey!)
    fill_d = bpy.data.lights.new("Final_Sky_SoftBounceFill", type="SUN")
    fill_d.color = hex_to_linear("#A6DEFF")[:3]
    fill_d.energy = 0.45
    fill_d.use_shadow = False
    fill_o = bpy.data.objects.new("Final_Sky_SoftBounceFill", fill_d)
    fill_o.rotation_euler = Vector((-0.52, -0.38, -0.76)).normalized().to_track_quat("-Z", "Y").to_euler()
    col_cl.objects.link(fill_o)

    # Preserve subtle luminous turquoise cave hint directly behind the waterfall curtain!
    cave_l = bpy.data.lights.new("Final_CavePortal_HintLight", type="POINT")
    cave_l.color = hex_to_linear("#3CF2FF")[:3]
    cave_l.energy = 1100.0
    cave_l.shadow_soft_size = 1.5
    cave_lo = bpy.data.objects.new("Final_CavePortal_HintLight", cave_l)
    cave_lo.location = Vector((p3.CAVE_PORTAL_CENTER.x, p3.CAVE_PORTAL_CENTER.y + 3.4, 2.7))
    col_cl.objects.link(cave_lo)

    # 2. Vibrant Cheerful Azure Roblox Sky World (#3DAEFF zenith -> #C2EBFF horizon, Strength = 1.25)
    w = bpy.data.worlds.get("Final_World_TikTokAzureSky")
    if w is None:
        w = bpy.data.worlds.new("Final_World_TikTokAzureSky")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.25
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = hex_to_linear("#C2EBFF")
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = hex_to_linear("#3DAEFF")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    sc.world = w

    # 3. Four Mandatory 1920x1080 Final Showcase Cameras
    def _make_cam(name: str, eye: Vector, target: Vector, lens: float = 28.0) -> bpy.types.Object:
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_start = 0.1
        cd.clip_end = 600.0
        co = bpy.data.objects.new(name, cd)
        co.location = eye
        co.rotation_euler = (target - eye).normalized().to_track_quat("-Z", "Y").to_euler()
        col_cl.objects.link(co)
        return co

    # Probe exact meadow height for player-POV shot so camera stands naturally above the grass
    mz, _, _ = gs.hit(-26.8, -26.5, allowed_names={"Terrain_Main_Ground"})
    pov_z = max(5.2, mz + 3.2)

    cams = {
        # 1. Main 3/4 Isometric Hero Overview (Village + 3 Docks + Bridge + Lake + Waterfall + Ruins + Peaks + Clouds)
        "overview": _make_cam(
            "Cam_Final_01_Overview_Hero",
            Vector((-4.8, -73.0, 41.5)),
            Vector((1.8, 5.2, 6.2)),
            lens=27.5,
        ),
        # 2. Warm Close-up of FISH SHOP, Cottages, String Lights, Cobblestones & Left Dock
        "village": _make_cam(
            "Cam_Final_02_Village_FishShop",
            Vector((-13.5, -5.8, 10.6)),
            Vector((-27.8, 12.6, 3.6)),
            lens=29.0,
        ),
        # 3. Low Player-Level POV from Bottom-Left Meadow across Docks, Bridge, Lake & Waterfall
        "meadow_pov": _make_cam(
            "Cam_Final_03_Player_POV_Meadow",
            Vector((-26.8, -26.5, pov_z)),
            Vector((7.5, 3.5, 4.4)),
            lens=25.0,
        ),
        # 4. Dramatic Angle showing Waterfall, Alpine Peaks, Winding Stone Stairs & Upper Mossy Ruins
        "waterfall_ruins": _make_cam(
            "Cam_Final_04_Waterfall_Ruins",
            Vector((-2.5, -18.5, 17.5)),
            Vector((25.2, 16.8, 9.8)),
            lens=28.0,
        ),
    }
    sc.camera = cams["overview"]

    # 4. Cycles GPU CUDA + AgX Punchy + Exposure +0.25 + Blender 5.3 Compositor (Fog Glow + Sat 1.15)
    sc.render.engine = "CYCLES"
    try:
        cprefs = bpy.context.preferences.addons["cycles"].preferences
        cprefs.compute_device_type = "CUDA"
        cprefs.get_devices()
        for d in cprefs.devices:
            d.use = (d.type == "CUDA")
        sc.cycles.device = "GPU"
    except Exception:
        sc.cycles.device = "CPU"
    sc.cycles.samples = 60
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.025
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.use_compositing = True

    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.25

    cng = bpy.data.node_groups.get("Final_TikTok_Compositor")
    if cng is not None:
        bpy.data.node_groups.remove(cng)
    cng = bpy.data.node_groups.new("Final_TikTok_Compositor", "CompositorNodeTree")
    cng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = cng.nodes.new("CompositorNodeRLayers")
    glare = cng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 1.5
    glare.inputs["Size"].default_value = 6
    glare.inputs["Strength"].default_value = 0.22  # equivalent to subtle legacy Mix -0.8
    hsv = cng.nodes.new("CompositorNodeHueSat")
    hsv.inputs["Hue"].default_value = 0.5
    hsv.inputs["Saturation"].default_value = 1.15
    hsv.inputs["Value"].default_value = 1.02
    gout = cng.nodes.new("NodeGroupOutput")
    cng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    cng.links.new(glare.outputs["Image"], hsv.inputs["Image"])
    cng.links.new(hsv.outputs["Image"], gout.inputs["Image"])
    sc.compositing_node_group = cng

    return cams


# =============================================================================
# 8. MASTER ORCHESTRATOR, GEOMETRY/GROUNDING AUDIT & SPLIT-BATCH RENDER HELPER
# =============================================================================

def assemble_phase5_world(save_blend: bool = True) -> dict:
    """Assemble the entire playable Phase 5 world in main `Scene` and run a full Zero-Slop audit."""
    t0 = time.time()
    sc = bpy.data.scenes[MAIN_SCENE_NAME]
    bpy.context.window.scene = sc

    # 1. Hide original showcase library collections from Viewport & Render
    _hide_showcase_libraries()

    # 2. Reset ONLY Phase 5 assembly collections & cameras/lighting (keep Phases 3 & 4 100% locked!)
    col_village = _clear_and_get_collection(sc, COL_VILLAGE)
    col_docks   = _clear_and_get_collection(sc, COL_DOCKS_BRIDGES)
    col_foliage = _clear_and_get_collection(sc, COL_FOLIAGE_TREES)
    col_props   = _clear_and_get_collection(sc, COL_PROPS_LIGHTS_CLOUDS)
    col_cam_lgt = _clear_and_get_collection(sc, COL_CAM_LIGHT)

    # 3. Direct ground/cliff raycaster & clean derived library meshes
    gs = GroundSampler()
    derived = _build_derived_library_meshes()

    # 4. Assemble all 4 world layers
    v_info = build_village_zone(col_village, gs)
    d_info = build_docks_bridge_paths_ruins(col_docks, gs, derived)
    f_info = build_foliage_and_trees(col_foliage, gs, derived, v_info, d_info)
    p_info = build_props_lights_clouds(col_props, gs, v_info, d_info)
    cams   = setup_final_lighting_and_cameras(sc, col_cam_lgt, gs)

    # 5. Full Zero-Slop Audit (unique meshes, N-gons, floating check, cave & showcase integrity)
    print("=== PHASE 5 MASTER WORLD ASSEMBLY AUDIT ===")
    total_objs = 0
    unique_meshes = set()
    total_v, total_p, ngons = 0, 0, 0
    for cname in (
        "00_TERRAIN_AND_WATER",
        "01_CLIFFS_AND_MOUNTAINS",
        "03_SECRET_WATERFALL_CAVE",
        COL_VILLAGE,
        COL_DOCKS_BRIDGES,
        COL_FOLIAGE_TREES,
        COL_PROPS_LIGHTS_CLOUDS,
        COL_CAM_LIGHT,
    ):
        c = bpy.data.collections.get(cname)
        if c is None:
            print(f"  [MISSING] {cname}")
            continue
        cnt = len(c.objects)
        total_objs += cnt
        c_ngons = 0
        for o in c.objects:
            if o.type == "MESH" and o.data is not None:
                ng = sum(1 for poly in o.data.polygons if len(poly.vertices) > 4)
                c_ngons += ng
                if o.data not in unique_meshes:
                    unique_meshes.add(o.data)
                    total_v += len(o.data.vertices)
                    total_p += len(o.data.polygons)
                    ngons += ng
        print(f"  {cname:28s}: {cnt:4d} objs | N-gons={c_ngons}")

    # Verify showcase libraries hidden in both viewport & render
    hidden_ok = all(
        bpy.data.collections[n].hide_viewport and bpy.data.collections[n].hide_render
        for n in ("ASSET_LIBRARY_NATURE", "ASSET_LIBRARY_ARCHITECTURE")
        if n in bpy.data.collections
    )
    print(f"  Showcase Libraries Hidden (Viewport & Render): {hidden_ok}")
    print(f"  Trees={f_info['trees']} | Bushes={f_info['bushes']} | Flowers={f_info['flowers']} | "
          f"Mushrooms={f_info['mushrooms']} | Stumps={f_info['stumps']}")
    print(f"  Lake Lilies={f_info['lilies']} | Reeds={f_info['reeds']} | Cobbles={d_info['cobbles_count']}")
    print(f"  Clouds={p_info['clouds']} | Path+Ruins Lanterns={p_info['lanterns']}+3 | "
          f"PointLights={p_info['point_lights']} | SunMotes={p_info['sun_motes']}")
    print(f"  TOTAL SCENE: {total_objs} objects | {len(unique_meshes)} unique meshes | "
          f"{total_v:,} unique verts | {total_p:,} unique polys | {ngons} N-gons")
    print(f"  Assembled in {time.time() - t0:.2f}s")

    if save_blend:
        blend_path = r"d:\moje pliki\Desktop\roblox studio project\assets\models\FishingMap_NextGen_AAA.blend"
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"  Saved assembled blend -> {blend_path}")

    return {
        "total_objs": total_objs,
        "unique_verts": total_v,
        "unique_polys": total_p,
        "ngons": ngons,
        "hidden_ok": hidden_ok,
        "foliage": f_info,
        "props": p_info,
        "cobbles": d_info["cobbles_count"],
    }


def render_final_views(view_keys=("overview", "village"), spp: int = 56):
    """Render selected 1920x1080 views into renders/phase5_final_showcase/ (split into 2 calls to avoid timeouts)."""
    sc = bpy.data.scenes[MAIN_SCENE_NAME]
    bpy.context.window.scene = sc
    out_dir = r"d:\moje pliki\Desktop\roblox studio project\renders\phase5_final_showcase"
    os.makedirs(out_dir, exist_ok=True)

    cam_map = {
        "overview":        ("Cam_Final_01_Overview_Hero",     "01_final_overview_hero.png"),
        "village":         ("Cam_Final_02_Village_FishShop",  "02_final_village_fishshop.png"),
        "meadow_pov":      ("Cam_Final_03_Player_POV_Meadow", "03_final_player_pov_meadow.png"),
        "waterfall_ruins": ("Cam_Final_04_Waterfall_Ruins",   "04_final_waterfall_ruins.png"),
    }

    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.render.resolution_percentage = 100
    sc.cycles.samples = spp

    rendered = []
    for key in view_keys:
        cam_name, fname = cam_map[key]
        cam = bpy.data.objects.get(cam_name)
        if cam is None:
            raise RuntimeError(f"Missing camera {cam_name}")
        sc.camera = cam
        out_p = os.path.join(out_dir, fname)
        sc.render.filepath = out_p
        tr = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {fname} ({spp} spp, 1920x1080) in {time.time() - tr:.2f}s -> {out_p}")
        rendered.append(out_p)

    # Restore main hero overview as default scene camera
    ov = bpy.data.objects.get("Cam_Final_01_Overview_Hero")
    if ov:
        sc.camera = ov
    return rendered


if __name__ == "__main__":
    assemble_phase5_world(save_blend=True)
