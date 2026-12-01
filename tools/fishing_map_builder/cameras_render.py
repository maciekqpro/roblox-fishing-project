"""Verification cameras and Ultra-Vibrant Roblox Stud Color Management / Cycles CUDA setup."""

import os
import time
import bpy
from mathutils import Vector

from core import get_col


CAMERA_SPECS = [
    # 1. Main 3/4 Overview matching the attached reference image
    ("Cam_01_Overview_Stud", "01_overview_stud.png", (-22.0, -63.0, 44.5), (1.5, 4.5, 3.8), 25.5),
    # 2. Village, Docks, Cobblestones & Stud Terrain Close-Up
    ("Cam_02_Village_Docks_Closeup", "02_village_docks_closeup.png", (-9.0, -7.0, 11.2), (-23.5, 11.5, 2.4), 26.0),
    # 3. Bright Stepped Cliffs, Waterfall, Stone Stairs & Upper Ruins View
    ("Cam_03_Waterfall_Cave_Check", "03_waterfall_cave_check.png", (1.5, -6.5, 14.8), (25.5, 12.0, 6.8), 22.5),
    # 4. Interior Secret Chamber Verification Camera
    ("Cam_04_Secret_Cave_Interior", "04_secret_cave_interior_stud.png", (24.3, 24.1, 3.25), (32.2, 32.2, 2.4), 20.5),
]


def setup_render_settings(res_x: int = 1920, res_y: int = 1080, samples: int = 48):
    """Configure Cycles GPU (CUDA) + Bright Punchy Color Management (Exposure +0.35)."""
    scene = bpy.context.scene

    try:
        scene.render.engine = "CYCLES"
        cprefs = bpy.context.preferences.addons["cycles"].preferences
        cprefs.compute_device_type = "CUDA"
        cprefs.get_devices()
        has_gpu = False
        for d in cprefs.devices:
            if d.type == "CUDA":
                d.use = True
                has_gpu = True
            else:
                d.use = False
        scene.cycles.device = "GPU" if has_gpu else "CPU"
    except Exception:
        scene.render.engine = "BLENDER_EEVEE"

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 10

    scene.eevee.use_raytracing = True
    scene.eevee.use_shadows = True
    scene.eevee.shadow_pool_size = "1024"

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_compositing = True

    # AgX + AgX - Punchy + Exposure +0.25 + Compositor Saturation 1.28 gives ultra-vibrant colors
    # while keeping 3D stud highlights, bevels, and sunlit sky crisp without radioactive flat clipping!
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.25


def build_cameras() -> list[tuple[bpy.types.Object, str]]:
    """Create verification cameras in 08_Cameras_StudioLights."""
    col = get_col("08_Cameras_StudioLights")
    cams = []

    for name, fname, eye, target, lens in CAMERA_SPECS:
        cdata = bpy.data.cameras.new(name=name)
        cdata.lens = lens
        cdata.clip_start = 0.1
        cdata.clip_end = 500.0
        cobj = bpy.data.objects.new(name, cdata)
        cobj.location = Vector(eye)
        direction = (Vector(target) - Vector(eye)).normalized()
        cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col.objects.link(cobj)
        cams.append((cobj, fname))

    bpy.context.scene.camera = cams[0][0]
    return cams
