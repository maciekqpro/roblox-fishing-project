"""
export_roblox_glb_chunks.py
Roblox-Ready Baked Texture & 8-Chunk GLB Exporter for `FishingMap_NextGen_AAA.blend`.

Run headless via:
  blender -b assets/models/FishingMap_NextGen_AAA.blend --python tools/fishing_map_builder/export_roblox_glb_chunks.py

Guarantees:
  - NEVER overwrites the master .blend file (operates in-memory on loaded scene).
  - Bakes Terrain BaseColor+AO & World-Space Roblox Stud Normal maps (2048x2048) via Cycles GPU
    and attaches glTF-native Principled BSDF image textures so studs & colors render in Roblox Studio!
  - Splits Terrain_Main_Ground cleanly into 4 quadrants (each < 20,000 tris — strict Roblox limit!).
  - Converts procedural materials into clean glTF-compatible Principled BSDF (exact BaseColor,
    Roughness, Metallic, Emission, Alpha — zero grey untextured materials!).
  - Applies All Transforms, enforces outward normals, removes garbage names, verifies <= 20,000 tris
    per mesh, and writes all 8 .glb chunks into `exports/roblox_glb/`.
"""

import os
import math
import bpy
import bmesh
from mathutils import Vector

ROOT_DIR = r"d:\moje pliki\Desktop\roblox studio project"
EXPORT_DIR = os.path.join(ROOT_DIR, "exports", "roblox_glb")
TEX_DIR = os.path.join(EXPORT_DIR, "textures")


def setup_cycles_gpu(scene):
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
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False


def ensure_planar_terrain_uv(obj: bpy.types.Object):
    """Assign clean 0..1 top-down planar UVs over [-74, +74] so baked studs stay 100% seamless across quadrants."""
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active
    mw = obj.matrix_world
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            v = mw @ mesh.vertices[mesh.loops[li].vertex_index].co
            u = min(0.999, max(0.001, (v.x + 74.0) / 148.0))
            vv = min(0.999, max(0.001, (v.y + 74.0) / 148.0))
            uv_layer.data[li].uv = (u, vv)


def bake_terrain_stud_maps(scene: bpy.types.Scene, terrain_obj: bpy.types.Object):
    """Bake 2048x2048 BaseColor (with AO + stud color contrast) & Tangent Normal (raised Roblox studs) for Terrain!"""
    os.makedirs(TEX_DIR, exist_ok=True)
    ensure_planar_terrain_uv(terrain_obj)

    # Hide all other objects from render during bake so AO doesn't turn black under buildings/trees!
    hidden_prev = []
    for o in scene.objects:
        if o != terrain_obj and not o.hide_render:
            o.hide_render = True
            hidden_prev.append(o)

    bpy.ops.object.select_all(action="DESELECT")
    terrain_obj.select_set(True)
    bpy.context.view_layer.objects.active = terrain_obj

    mat = terrain_obj.data.materials[0]
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    # 1. Bake BaseColor + AO + Stud tint cleanly via DIFFUSE (color only)
    img_col = bpy.data.images.new("Terrain_Studs_BaseColor", width=2048, height=2048, alpha=False)
    img_col.colorspace_settings.name = "sRGB"
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = img_col
    for n in nt.nodes:
        n.select = False
    tex_node.select = True
    nt.nodes.active = tex_node

    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 8
    bpy.ops.object.bake(type="DIFFUSE")
    col_path = os.path.join(TEX_DIR, "Terrain_Studs_BaseColor.png")
    img_col.filepath_raw = col_path
    img_col.file_format = "PNG"
    img_col.save()
    print("BAKED TERRAIN COLOR:", col_path)

    # 2. Bake Tangent-Space Normal Map (captures World-Space raised Roblox Stud bump!)
    img_nrm = bpy.data.images.new("Terrain_Studs_Normal", width=2048, height=2048, alpha=False)
    img_nrm.colorspace_settings.name = "Non-Color"
    tex_node.image = img_nrm
    bpy.ops.object.bake(type="NORMAL")
    nrm_path = os.path.join(TEX_DIR, "Terrain_Studs_Normal.png")
    img_nrm.filepath_raw = nrm_path
    img_nrm.file_format = "PNG"
    img_nrm.save()
    print("BAKED TERRAIN NORMAL:", nrm_path)

    # Restore render visibility
    for o in hidden_prev:
        o.hide_render = False

    # Replace terrain material with clean glTF-native Principled BSDF referencing our baked maps!
    baked_mat = bpy.data.materials.new("Roblox_Terrain_Studs_Baked")
    baked_mat.use_nodes = True
    bnt = baked_mat.node_tree
    bnt.nodes.clear()
    bout = bnt.nodes.new("ShaderNodeOutputMaterial")
    bbsdf = bnt.nodes.new("ShaderNodeBsdfPrincipled")
    bbsdf.inputs["Roughness"].default_value = 0.72
    t_col = bnt.nodes.new("ShaderNodeTexImage")
    t_col.image = bpy.data.images.load(col_path)
    t_col.image.pack()
    t_nrm = bnt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = bpy.data.images.load(nrm_path)
    t_nrm.image.colorspace_settings.name = "Non-Color"
    t_nrm.image.pack()
    nmap = bnt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.85

    bnt.links.new(t_col.outputs["Color"], bbsdf.inputs["Base Color"])
    bnt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
    bnt.links.new(nmap.outputs["Normal"], bbsdf.inputs["Normal"])
    bnt.links.new(bbsdf.outputs["BSDF"], bout.inputs["Surface"])

    terrain_obj.data.materials[0] = baked_mat


def simplify_procedural_materials_for_gltf():
    """Ensure every procedural material exports vibrant exact colors/emission/alpha cleanly to GLB (zero grey fallbacks!)."""
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.name.startswith("Roblox_Terrain_Studs_Baked"):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        # If Base Color is driven by a procedural chain (no Image Texture), resolve representative color directly onto Principled BSDF
        bc_in = bsdf.inputs["Base Color"]
        has_img = any(n.type == "TEX_IMAGE" for n in nt.nodes)
        if bc_in.is_linked and not has_img:
            # Prefer mat.diffuse_color (which stores exact linear sRGB target) or first RGBA Mix A/AO Color
            col = list(mat.diffuse_color)
            if col[0] == 0.8 and col[1] == 0.8 and col[2] == 0.8:
                for n in nt.nodes:
                    if n.type == "AMBIENT_OCCLUSION":
                        c = list(n.inputs["Color"].default_value)
                        if not (c[0] > 0.99 and c[1] > 0.99 and c[2] > 0.99):
                            col = c
                            break
                    elif n.type == "MIX" and n.data_type == "RGBA" and not n.inputs["A"].is_linked:
                        col = list(n.inputs["A"].default_value)
                        break
            for l in list(bc_in.links):
                nt.links.remove(l)
            bc_in.default_value = (col[0], col[1], col[2], 1.0)
        # Disconnect procedural Roughness/Normal chains (unless backed by Image Texture) so glTF doesn't error or wash out
        if not has_img:
            for sock_name in ("Roughness", "Normal"):
                s = bsdf.inputs.get(sock_name)
                if s and s.is_linked:
                    for l in list(s.links):
                        nt.links.remove(l)
        # Ensure Output Surface connects cleanly to BSDF (handle Transparent mix by setting Alpha!)
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out and out.inputs["Surface"].is_linked:
            src_node = out.inputs["Surface"].links[0].from_node
            if src_node.type == "MIX_SHADER":
                # Transparent VFX / Water -> set clean glTF Alpha on Principled BSDF!
                if "Water" in mat.name or "Pool" in mat.name or "Waterfall" in mat.name:
                    bsdf.inputs["Alpha"].default_value = 0.72
                    if "Crystal_Water" in mat.name:
                        bsdf.inputs["Base Color"].default_value = (0.04, 0.72, 0.98, 1.0)
                elif "Smoke" in mat.name or "Mist" in mat.name or "Sunbeam" in mat.name or "GodRay" in mat.name:
                    bsdf.inputs["Alpha"].default_value = 0.35
                elif "Halo" in mat.name:
                    bsdf.inputs["Alpha"].default_value = 0.18
                for l in list(out.inputs["Surface"].links):
                    nt.links.remove(l)
                nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def split_terrain_into_4_quadrants(terrain_obj: bpy.types.Object, col: bpy.types.Collection):
    """Split 73,728-tri Terrain_Main_Ground into 4 seamless quadrants (each ~18,432 tris < Roblox 20,000 limit!)."""
    quads = [
        ("Terrain_Quad_NW", lambda c: c.x < 0 and c.y >= 0),
        ("Terrain_Quad_NE", lambda c: c.x >= 0 and c.y >= 0),
        ("Terrain_Quad_SW", lambda c: c.x < 0 and c.y < 0),
        ("Terrain_Quad_SE", lambda c: c.x >= 0 and c.y < 0),
    ]
    created = []
    mw = terrain_obj.matrix_world
    for qname, pred in quads:
        bm_src = bmesh.new()
        bm_src.from_mesh(terrain_obj.data)
        bm_src.faces.ensure_lookup_table()
        to_del = [f for f in bm_src.faces if not pred(mw @ f.calc_center_median())]
        bmesh.ops.delete(bm_src, geom=to_del, context="FACES")
        # Remove loose verts
        loose = [v for v in bm_src.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm_src, geom=loose, context="VERTS")
        bmesh.ops.recalc_face_normals(bm_src, faces=bm_src.faces)
        mesh = bpy.data.meshes.new(qname + "_Mesh")
        bm_src.to_mesh(mesh)
        bm_src.free()
        for m in terrain_obj.data.materials:
            mesh.materials.append(m)
        qo = bpy.data.objects.new(qname, mesh)
        col.objects.link(qo)
        tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
        print(f"  Created {qname}: {tris} tris")
        assert tris <= 20000, f"{qname} exceeds 20,000 tris ({tris})!"
        created.append(qo)
    return created


def prepare_and_export_chunk(chunk_filename: str, objs: list, scene: bpy.types.Scene):
    """Duplicate objects cleanly, apply transforms, verify <20,000 tris per mesh, and export GLB."""
    temp_col = bpy.data.collections.new("_TempExport_" + chunk_filename)
    scene.collection.children.link(temp_col)

    exported_objs = []
    max_tris_in_chunk = 0
    total_tris = 0

    for idx, src in enumerate(objs):
        if src.type != "MESH" or src.data is None or len(src.data.polygons) == 0:
            continue
        dup = src.copy()
        dup.data = src.data.copy()
        # Clean garbage suffixes like .001 if present while keeping unique
        clean_name = src.name.replace(".", "_")
        dup.name = clean_name
        temp_col.objects.link(dup)

        # Apply All Transforms directly onto mesh vertices (fast, clean, never breaks modifiers!)
        bm = bmesh.new()
        bm.from_mesh(dup.data)
        bmesh.ops.transform(bm, matrix=dup.matrix_world, verts=bm.verts)
        ngons = [f for f in bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(dup.data)
        bm.free()
        dup.matrix_world.identity()

        tris = sum(len(p.vertices) - 2 for p in dup.data.polygons)
        if tris > 20000:
            # Safety decimate to stay strictly under Roblox 20,000 limit
            mod = dup.modifiers.new("SafetyDecimate", "DECIMATE")
            mod.ratio = 19200.0 / tris
            bpy.context.view_layer.objects.active = dup
            bpy.ops.object.modifier_apply(modifier=mod.name)
            tris = sum(len(p.vertices) - 2 for p in dup.data.polygons)
        max_tris_in_chunk = max(max_tris_in_chunk, tris)
        total_tris += tris
        exported_objs.append(dup)

    bpy.ops.object.select_all(action="DESELECT")
    for o in exported_objs:
        o.select_set(True)
    if exported_objs:
        bpy.context.view_layer.objects.active = exported_objs[0]

    out_path = os.path.join(EXPORT_DIR, chunk_filename)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
        export_attributes=True,
        export_yup=True,
    )
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"EXPORTED {chunk_filename:40s} | objs={len(exported_objs):3d} | total_tris={total_tris:7d} | max_mesh_tris={max_tris_in_chunk:5d} | {size_kb:7.1f} KB")

    # Clean temporary export objects
    for o in exported_objs:
        m = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if m and m.users == 0:
            bpy.data.meshes.remove(m)
    bpy.data.collections.remove(temp_col)


def run_export():
    os.makedirs(EXPORT_DIR, exist_ok=True)
    scene = bpy.data.scenes.get("Scene") or bpy.context.scene
    if bpy.context.window:
        bpy.context.window.scene = scene
    setup_cycles_gpu(scene)

    terrain_obj = bpy.data.objects["Terrain_Main_Ground"]
    bake_terrain_stud_maps(scene, terrain_obj)
    simplify_procedural_materials_for_gltf()

    # Create 4 terrain quadrants in a temp collection for Chunk 01
    quad_col = bpy.data.collections.new("_TempTerrainQuads")
    scene.collection.children.link(quad_col)
    quad_objs = split_terrain_into_4_quadrants(terrain_obj, quad_col)

    c00 = list(bpy.data.collections["00_TERRAIN_AND_WATER"].objects)
    c01 = list(bpy.data.collections["01_CLIFFS_AND_MOUNTAINS"].objects)
    c03 = list(bpy.data.collections["03_SECRET_WATERFALL_CAVE"].objects)
    c04 = list(bpy.data.collections["04_WORLD_VILLAGE"].objects)
    c05 = list(bpy.data.collections["05_WORLD_DOCKS_BRIDGES"].objects)
    c06 = list(bpy.data.collections["06_WORLD_FOLIAGE_TREES"].objects)
    c07 = list(bpy.data.collections["07_WORLD_PROPS_LIGHTS_CLOUDS"].objects)
    c08_vfx = list(bpy.data.collections["08_WORLD_ENVIRONMENTAL_VFX"].objects)

    ruins_objs = [o for o in c01 if "Ruins" in o.name]
    cliffs_only = [o for o in c01 if "Ruins" not in o.name]
    water_only = [o for o in c00 if o != terrain_obj]

    chunks = [
        ("01_Terrain_Studs.glb",                    quad_objs),
        ("02_Cliffs_Mountains_Stairs.glb",          cliffs_only),
        ("03_Water_Waterfall_Foam.glb",             water_only),
        ("04_Secret_Waterfall_Cave.glb",            c03),
        ("05_Village_FishShop_Cottages.glb",        c04),
        ("06_Docks_Bridge_Ruins_Fences.glb",        c05 + ruins_objs),
        ("07_Trees_Foliage_Flora.glb",              c06),
        ("08_Props_Lanterns_Clouds_VFXMeshes.glb",  c07 + c08_vfx),
    ]

    print("\n=== EXPORTING 8 ROBLOX-READY BAKED GLB CHUNKS ===")
    for fname, objs in chunks:
        prepare_and_export_chunk(fname, objs, scene)

    print("ALL 8 ROBLOX GLB CHUNKS EXPORTED SUCCESSFULLY!")


if __name__ == "__main__":
    run_export()
