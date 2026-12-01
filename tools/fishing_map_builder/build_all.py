"""Master orchestrator to build, audit, and save FishingMap_NextGen_AAA.blend."""

import os
import sys
import time
import importlib
import bpy

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

import core
import terrain_math
import materials
import terrain
import water
import cliffs_ruins
import secret_cave
import village
import docks_bridge_paths
import foliage
import props_lighting_fx
import cameras_render

for mod in (
    core,
    terrain_math,
    materials,
    terrain,
    water,
    cliffs_ruins,
    secret_cave,
    village,
    docks_bridge_paths,
    foliage,
    props_lighting_fx,
    cameras_render,
):
    importlib.reload(mod)


DEFAULT_BLEND_PATH = r"d:\moje pliki\Desktop\roblox studio project\assets\models\FishingMap_NextGen_AAA.blend"
DEFAULT_RENDER_DIR = r"d:\moje pliki\Desktop\roblox studio project\renders\fishing_map_check"


def audit_scene():
    """Verify collection hierarchy, topology health, and strict exclusions (no boats/tents/campfires)."""
    scene = bpy.context.scene
    print("=== SCENE AUDIT ===")
    ngon_objs = []
    forbidden_hits = []
    total_verts = 0
    total_polys = 0

    for col_name in core.COLLECTION_NAMES:
        col = bpy.data.collections.get(col_name)
        assert col is not None, f"Missing required collection: {col_name}"
        objs = list(col.objects)
        meshes = [o for o in objs if o.type == "MESH"]
        print(f"  {col_name}: {len(objs)} objs ({len(meshes)} meshes)")

    for obj in bpy.data.objects:
        low = obj.name.lower()
        if any(bad in low for bad in ("boat", "campfire", "tent", "lighthouse")):
            forbidden_hits.append(obj.name)
        if obj.type == "MESH":
            m = obj.data
            total_verts += len(m.vertices)
            total_polys += len(m.polygons)
            ngons = sum(1 for p in m.polygons if len(p.vertices) > 4)
            if ngons > 0:
                ngon_objs.append((obj.name, ngons))

    print(f"  Total base mesh verts={total_verts:,}, polys={total_polys:,}")
    print(f"  N-gon objects: {ngon_objs if ngon_objs else '0 (CLEAN)'}")
    print(f"  Forbidden objects check: {forbidden_hits if forbidden_hits else '0 (CLEAN)'}")

    # Verify ZERO Geometry Nodes 3D grass scatter remains on Terrain_Main_Ground!
    depsgraph = bpy.context.evaluated_depsgraph_get()
    terrain_eval = bpy.data.objects["Terrain_Main_Ground"].evaluated_get(depsgraph)
    inst_count = sum(1 for inst in depsgraph.object_instances if inst.is_instance and inst.parent == terrain_eval)
    print(f"  3D Grass instances on Terrain_Main_Ground: {inst_count} (EXPECTED 0 — Stud Terrain Active!)")


def build_fishing_map(save_path: str = DEFAULT_BLEND_PATH):
    """Execute the full Next-Gen Stylized Roblox Fishing Map build."""
    t0 = time.time()
    core.clear_scene_and_create_collections()
    mats = materials.create_all_materials()

    terrain_obj = terrain.build_terrain(mats)
    water.build_water_system(mats)
    cliffs_ruins.build_cliffs_mountains_ruins(mats)
    secret_cave.build_secret_waterfall_cave(mats)
    village.build_village_fishshop(mats)
    docks_bridge_paths.build_docks_bridges_paths(mats)
    foliage.build_foliage(mats, terrain_obj)
    props_lighting_fx.build_props_lighting_fx(mats)
    cameras_render.build_cameras()
    cameras_render.setup_render_settings(res_x=1920, res_y=1080, samples=48)

    audit_scene()

    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=save_path)
    print(f"Build completed & saved in {time.time() - t0:.2f}s -> {save_path}")


if __name__ == "__main__":
    build_fishing_map()
