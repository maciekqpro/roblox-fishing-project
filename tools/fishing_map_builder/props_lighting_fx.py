"""Exterior lantern posts, pure-white chunky Roblox clouds, golden daylight, and vibrant Compositor."""

import math
import random
import bpy
import bmesh
from mathutils import Vector

from core import (
    finalize_bmesh,
    bm_add_beveled_box,
    bm_add_tapered_cyl,
    get_col,
    hex_to_linear,
)
import terrain_math as tm


def build_props_lighting_fx(mats: dict[str, bpy.types.Material]):
    """Build 12 lantern posts, pure-white chunky Roblox clouds, sparkles, daylight rig & vibrant Compositor."""
    col_fx = get_col("07_Props_Lighting_FX")
    col_cam = get_col("08_Cameras_StudioLights")

    # =========================================================================
    # 1. 12 EXTERIOR STANDING WOODEN LANTERN POSTS + WARM POINT LIGHTS
    # =========================================================================
    bm_post = bmesh.new()
    bm_iron = bmesh.new()
    bm_glow = bmesh.new()

    lantern_spots = [
        (-25.8, 12.2, -35.0),
        (-16.2, 14.5, -120.0),
        (-24.2, 2.2, 10.0),
        (-19.5, -17.5, 40.0),
        (-12.2, -23.5, 85.0),
        (2.5, -25.2, 90.0),
        (20.2, -25.0, 50.0),
        (28.0, -19.2, 135.0),
        (22.8, -9.8, 165.0),
        (36.2, -7.2, 145.0),
        (35.8, 5.8, -110.0),
        (-1.5, 19.5, -90.0),
    ]

    for idx, (lx, ly, yaw_deg) in enumerate(lantern_spots):
        tz = tm.get_terrain_z(lx, ly)
        yaw = math.radians(yaw_deg)
        pos = Vector((lx, ly, tz))
        arm_dir = Vector((math.cos(yaw), math.sin(yaw), 0.0))

        bm_add_beveled_box(bm_post, (0.32, 0.32, 0.24), center=pos + Vector((0, 0, 0.08)), rot_euler=(0, 0, yaw), bevel=0.035)
        bm_add_beveled_box(bm_post, (0.18, 0.18, 2.45), center=pos + Vector((0, 0, 1.25)), rot_euler=(0, 0, yaw), bevel=0.025)
        bm_add_beveled_box(bm_post, (0.72, 0.14, 0.14), center=pos + arm_dir * 0.26 + Vector((0, 0, 2.38)), rot_euler=(0, 0, yaw), bevel=0.025)
        bm_add_beveled_box(bm_post, (0.44, 0.10, 0.10), center=pos + arm_dir * 0.16 + Vector((0, 0, 2.16)), rot_euler=(0, -0.78, yaw), bevel=0.02)

        lan_c = pos + arm_dir * 0.52 + Vector((0, 0, 2.02))
        bm_add_tapered_cyl(bm_iron, 0.02, 0.02, 0.24, segments=6, center=lan_c + Vector((0, 0, 0.24)))
        bm_add_beveled_box(bm_iron, (0.34, 0.34, 0.10), center=lan_c + Vector((0, 0, 0.13)), rot_euler=(0, 0, yaw), bevel=0.02)
        bm_add_beveled_box(bm_iron, (0.30, 0.30, 0.08), center=lan_c + Vector((0, 0, -0.13)), rot_euler=(0, 0, yaw), bevel=0.02)
        bm_add_beveled_box(bm_glow, (0.20, 0.20, 0.22), center=lan_c, rot_euler=(0, 0, yaw), bevel=0.03)

        ld = bpy.data.lights.new(name=f"Ext_Lantern_Light_{idx:02d}", type="POINT")
        ld.color = hex_to_linear("#FFB833")[:3]
        ld.energy = 190.0
        ld.shadow_soft_size = 0.30
        lo = bpy.data.objects.new(f"Ext_Lantern_Light_{idx:02d}", ld)
        lo.location = lan_c
        col_fx.objects.link(lo)

    finalize_bmesh(bm_post, "Props_Lantern_Posts", col_fx, mat=mats["Wood_DarkTrim"], smooth_angle_deg=30.0)
    finalize_bmesh(bm_iron, "Props_Lantern_Cages", col_fx, mat=mats["Iron_Dark"], smooth_angle_deg=30.0)
    finalize_bmesh(bm_glow, "Props_Lantern_GlowCores", col_fx, mat=mats["Lantern_Glow"], smooth_angle_deg=35.0)

    # =========================================================================
    # 2. 7 CRISP PURE-WHITE CHUNKY STYLIZED ROBLOX CLOUDS (#FFFFFF)
    # =========================================================================
    bm_clouds = bmesh.new()
    cloud_specs = [
        (-38.0, 36.0, 22.0, 1.35, 0.20),
        (-14.0, 41.0, 24.0, 1.05, -0.18),
        (10.0, 43.0, 26.0, 1.35, 0.12),
        (36.5, 30.0, 25.5, 1.45, -0.32),
        (46.0, 11.0, 24.5, 1.25, 0.28),
        (-48.0, 19.0, 22.5, 1.15, 0.40),
        (-2.0, 51.0, 27.5, 1.55, 0.0),
    ]
    for idx, (cx, cy, cz, sc, yaw) in enumerate(cloud_specs):
        ca, sa = math.cos(yaw), math.sin(yaw)
        # Iconic chunky beveled multi-block Roblox cloud silhouette!
        blocks = [
            (0.0, 0.0, 0.55, 4.6, 3.4, 2.2),
            (-2.3, 0.1, 0.05, 3.2, 2.7, 1.5),
            (2.4, -0.1, 0.10, 3.3, 2.8, 1.6),
            (-0.8, 0.4, 1.15, 2.8, 2.4, 1.6),
            (1.1, -0.3, 1.00, 2.7, 2.3, 1.5),
        ]
        for lx, ly, lz, sx, sy, sz in blocks:
            wx = cx + (lx * sc) * ca - (ly * sc) * sa
            wy = cy + (lx * sc) * sa + (ly * sc) * ca
            wz = cz + lz * sc
            bm_add_beveled_box(
                bm_clouds,
                (sx * sc, sy * sc, sz * sc),
                center=(wx, wy, wz),
                rot_euler=(0.0, 0.0, yaw),
                bevel=0.42 * sc,
            )

    cloud_obj = finalize_bmesh(bm_clouds, "FX_Stylized_3D_Clouds", col_fx, mat=mats["Cloud_White"], smooth_angle_deg=45.0)
    cloud_obj.visible_shadow = False

    # =========================================================================
    # 3. SUBTLE GOLDEN SUN SPARKLES FLOATING OVER MEADOWS
    # =========================================================================
    rng = random.Random(9090)
    cam_eyes = [
        Vector((-22.0, -63.0, 44.5)),
        Vector((-8.5, -7.5, 11.5)),
        Vector((5.5, 1.5, 9.5)),
    ]
    bm_flies = bmesh.new()
    for i in range(110):
        a = rng.uniform(0, 6.283)
        r = rng.uniform(15.0, 43.0)
        fx, fy = math.cos(a) * r, math.sin(a) * r
        tz = tm.get_terrain_z(fx, fy)
        if tz < 0.3 or tz > 13.5:
            continue
        fpos = Vector((fx, fy, tz + rng.uniform(0.9, 3.4)))
        if any((fpos - ce).length < 6.0 for ce in cam_eyes):
            continue
        rad = rng.uniform(0.025, 0.042)
        ret = bmesh.ops.create_icosphere(bm_flies, subdivisions=2, radius=rad)
        for v in ret["verts"]:
            v.co += fpos
    flies_obj = finalize_bmesh(bm_flies, "FX_Golden_Fireflies", col_fx, mat=mats["Firefly"], smooth_angle_deg=60.0)
    flies_obj.visible_shadow = False

    # =========================================================================
    # 4. BRIGHT GOLDEN-DAYLIGHT SUN + SHADOWLESS BOUNCE FILL + ROBLOX SKY
    # =========================================================================
    sun_data = bpy.data.lights.new(name="Sun_GoldenDaylight", type="SUN")
    sun_data.color = hex_to_linear("#FFF5DB")[:3]
    sun_data.energy = 4.6
    sun_data.angle = math.radians(3.0)
    sun_obj = bpy.data.objects.new("Sun_GoldenDaylight", sun_data)
    sun_obj.location = Vector((-32.0, -45.0, 60.0))
    sun_dir = Vector((0.52, 0.50, -0.69)).normalized()
    sun_obj.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
    col_cam.objects.link(sun_obj)

    fill_data = bpy.data.lights.new(name="Sun_SkyBounceFill", type="SUN")
    fill_data.color = hex_to_linear("#B8E2FF")[:3]
    fill_data.energy = 0.75
    fill_data.angle = math.radians(25.0)
    if hasattr(fill_data, "use_shadow"):
        fill_data.use_shadow = False
    fill_obj = bpy.data.objects.new(name="Sun_SkyBounceFill", object_data=fill_data)
    fill_obj.location = Vector((35.0, -35.0, 45.0))
    fill_dir = Vector((-0.52, 0.50, -0.69)).normalized()
    fill_obj.rotation_euler = fill_dir.to_track_quat("-Z", "Y").to_euler()
    fill_obj.visible_shadow = False
    col_cam.objects.link(fill_obj)

    _setup_world_sky()
    _setup_compositor_vibrant()


def _setup_world_sky():
    """Bright, cheerful clear blue Roblox sky (#47B5FF zenith to #A8DCFF horizon, Strength = 1.05)."""
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World_StylizedSky")
    w = scene.world
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (550, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (300, 0)
    bg.inputs["Strength"].default_value = 1.05

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-520, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-320, 0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-40, 60)
    ramp.color_ramp.elements[0].position = 0.46
    ramp.color_ramp.elements[0].color = hex_to_linear("#9AD8FF")
    el_mid = ramp.color_ramp.elements.new(0.56)
    el_mid.color = hex_to_linear("#56BDFF")
    ramp.color_ramp.elements[2].position = 0.74
    ramp.color_ramp.elements[2].color = hex_to_linear("#2E9CFF")
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _setup_compositor_vibrant():
    """Wire Blender 5.3 Compositor with Fog Glow + Hue/Saturation/Value (Saturation = 1.28) + Crisp Contrast."""
    scene = bpy.context.scene

    ng = bpy.data.node_groups.new("FishingMap_Compositor", "CompositorNodeTree")
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = ng.nodes.new("CompositorNodeRLayers")
    rl.location = (-520, 0)

    glare = ng.nodes.new("CompositorNodeGlare")
    glare.location = (-200, 0)
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 1.85
    glare.inputs["Strength"].default_value = 0.18
    glare.inputs["Size"].default_value = 0.55

    hsv = ng.nodes.new("CompositorNodeHueSat")
    hsv.location = (80, 0)
    hsv.inputs["Hue"].default_value = 0.5
    hsv.inputs["Saturation"].default_value = 1.28
    hsv.inputs["Value"].default_value = 1.03
    hsv.inputs["Factor"].default_value = 1.0

    bc = ng.nodes.new("CompositorNodeBrightContrast")
    bc.location = (320, 0)
    bc.inputs["Brightness"].default_value = 0.01
    bc.inputs["Contrast"].default_value = 0.05

    comp = ng.nodes.new("NodeGroupOutput")
    comp.location = (560, 0)

    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], hsv.inputs["Image"])
    ng.links.new(hsv.outputs["Image"], bc.inputs["Image"])
    ng.links.new(bc.outputs["Image"], comp.inputs["Image"])

    scene.compositing_node_group = ng
