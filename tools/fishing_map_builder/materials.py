"""Ultra-Vibrant Procedural Roblox 'Stud Texture' Material Library for Blender 5.3.0."""

import bpy
from core import hex_to_linear


STUD_GROUP_NAME = "NG_Roblox_Studs"


def _mix_rgba(nt, name="MixRGBA", blend_type="MIX"):
    m = nt.nodes.new("ShaderNodeMix")
    m.name = name
    m.data_type = "RGBA"
    m.blend_type = blend_type
    m.clamp_result = True
    return m


def _mix_sockets(m):
    rgba_ins = [s for s in m.inputs if s.type == "RGBA"]
    rgba_outs = [s for s in m.outputs if s.type == "RGBA"]
    return m.inputs[0], rgba_ins[0], rgba_ins[1], rgba_outs[0]


def get_or_create_roblox_stud_group() -> bpy.types.NodeTree:
    """
    Build a reusable Procedural Roblox Stud Shader Node Group:
      Inputs:
        - Base Color (Color)
        - Stud Scale (Float, studs per meter, e.g. 1.5 = ~0.67m studs)
        - Bump Strength (Float, default 0.42)
        - Color Contrast (Float, default 0.14)
        - Base Roughness (Float, default 0.60)
        - Top MaskStrength (Float, 1.0 = studs only on upward faces Normal.Z > 0.38; 0.0 = all faces via triplanar)
      Outputs:
        - Color (Color)
        - Roughness (Float)
        - Normal (Vector)
    """
    existing = bpy.data.node_groups.get(STUD_GROUP_NAME)
    if existing is not None:
        return existing

    ng = bpy.data.node_groups.new(STUD_GROUP_NAME, "ShaderNodeTree")
    iface = ng.interface

    s_col_in = iface.new_socket(name="Base Color", in_out="INPUT", socket_type="NodeSocketColor")
    s_col_in.default_value = (0.2, 0.8, 0.2, 1.0)
    s_scale = iface.new_socket(name="Stud Scale", in_out="INPUT", socket_type="NodeSocketFloat")
    s_scale.default_value = 1.55
    s_bump = iface.new_socket(name="Bump Strength", in_out="INPUT", socket_type="NodeSocketFloat")
    s_bump.default_value = 0.42
    s_contr = iface.new_socket(name="Color Contrast", in_out="INPUT", socket_type="NodeSocketFloat")
    s_contr.default_value = 0.14
    s_rough = iface.new_socket(name="Base Roughness", in_out="INPUT", socket_type="NodeSocketFloat")
    s_rough.default_value = 0.58
    s_top_only = iface.new_socket(name="Top Only", in_out="INPUT", socket_type="NodeSocketFloat")
    s_top_only.default_value = 1.0

    iface.new_socket(name="Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    iface.new_socket(name="Roughness", in_out="OUTPUT", socket_type="NodeSocketFloat")
    iface.new_socket(name="Normal", in_out="OUTPUT", socket_type="NodeSocketVector")

    gin = ng.nodes.new("NodeGroupInput")
    gin.location = (-1400, 0)
    gout = ng.nodes.new("NodeGroupOutput")
    gout.location = (950, 0)

    # World Position & Normal via New Geometry
    geom = ng.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1400, -340)

    sep_n = ng.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1180, -420)
    ng.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Upward normal mask: strictly horizontal & gently-pitched roofs (Normal.Z = 0.68 -> 0.82)
    # Prevents stretched oval rings on steep slopes or tree cones!
    mr_up = ng.nodes.new("ShaderNodeMapRange")
    mr_up.location = (-960, -420)
    mr_up.inputs["From Min"].default_value = 0.68
    mr_up.inputs["From Max"].default_value = 0.82
    ng.links.new(sep_n.outputs["Z"], mr_up.inputs["Value"])

    # Blend between 1.0 (everywhere) and mr_up (top surfaces only) via Top Only socket
    mix_mask = ng.nodes.new("ShaderNodeMix")
    mix_mask.data_type = "FLOAT"
    mix_mask.location = (-740, -420)
    f_val_ins = [s for s in mix_mask.inputs if s.type == "VALUE"]
    f_val_out = [s for s in mix_mask.outputs if s.type == "VALUE"][0]
    f_val_ins[1].default_value = 1.0  # A = 1.0 when Top Only == 0
    ng.links.new(gin.outputs["Top Only"], f_val_ins[0])
    ng.links.new(mr_up.outputs["Result"], f_val_ins[2])  # B = mr_up when Top Only == 1

    # Triplanar-ready 2D coordinates: if |Normal.Z| > 0.45 use (X, Y), else use (X+Y, Z) so side studs/seams never streak!
    sep_p = ng.nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1180, -180)
    ng.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    add_xy = ng.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    add_xy.location = (-980, -120)
    ng.links.new(sep_p.outputs["X"], add_xy.inputs[0])
    ng.links.new(sep_p.outputs["Y"], add_xy.inputs[1])

    comb_top = ng.nodes.new("ShaderNodeCombineXYZ")
    comb_top.location = (-980, 40)
    ng.links.new(sep_p.outputs["X"], comb_top.inputs["X"])
    ng.links.new(sep_p.outputs["Y"], comb_top.inputs["Y"])

    comb_side = ng.nodes.new("ShaderNodeCombineXYZ")
    comb_side.location = (-980, -260)
    ng.links.new(add_xy.outputs["Value"], comb_side.inputs["X"])
    ng.links.new(sep_p.outputs["Z"], comb_side.inputs["Y"])

    abs_nz = ng.nodes.new("ShaderNodeMath")
    abs_nz.operation = "ABSOLUTE"
    abs_nz.location = (-1000, -560)
    ng.links.new(sep_n.outputs["Z"], abs_nz.inputs[0])

    gt_nz = ng.nodes.new("ShaderNodeMath")
    gt_nz.operation = "GREATER_THAN"
    gt_nz.location = (-820, -560)
    gt_nz.inputs[1].default_value = 0.45
    ng.links.new(abs_nz.outputs["Value"], gt_nz.inputs[0])

    mix_uv = ng.nodes.new("ShaderNodeMix")
    mix_uv.data_type = "VECTOR"
    mix_uv.location = (-740, -80)
    ng.links.new(gt_nz.outputs["Value"], mix_uv.inputs[0])
    # Blender 5.3 ShaderNodeMix VECTOR sockets: [0]=Factor(float), [1]=Factor(vec), [4]=A(vec), [5]=B(vec), out[1]=Result(vec)
    ng.links.new(comb_side.outputs["Vector"], mix_uv.inputs[4])
    ng.links.new(comb_top.outputs["Vector"], mix_uv.inputs[5])

    # Scale coordinates by Stud Scale -> Fraction -> [0, 1) x [0, 1) cell
    vm_scale = ng.nodes.new("ShaderNodeVectorMath")
    vm_scale.operation = "SCALE"
    vm_scale.location = (-520, -60)
    ng.links.new(mix_uv.outputs[1], vm_scale.inputs[0])
    ng.links.new(gin.outputs["Stud Scale"], vm_scale.inputs["Scale"])

    vm_frac = ng.nodes.new("ShaderNodeVectorMath")
    vm_frac.operation = "FRACTION"
    vm_frac.location = (-340, -60)
    ng.links.new(vm_scale.outputs["Vector"], vm_frac.inputs[0])

    # 1. Circular Raised Stud Profile: Euclidean distance to (0.5, 0.5, 0.0)
    vm_dist = ng.nodes.new("ShaderNodeVectorMath")
    vm_dist.operation = "DISTANCE"
    vm_dist.location = (-140, 80)
    vm_dist.inputs[1].default_value = (0.5, 0.5, 0.0)
    ng.links.new(vm_frac.outputs["Vector"], vm_dist.inputs[0])

    # Raised beveled stud cylinder/dome: From Min MUST be < From Max!
    # d <= 0.19 -> 1.0 (flat circular stud cap); 0.19..0.31 -> beveled stud side wall; >= 0.31 -> 0.0 (plate)
    mr_stud = ng.nodes.new("ShaderNodeMapRange")
    mr_stud.location = (80, 140)
    mr_stud.interpolation_type = "LINEAR"
    mr_stud.inputs["From Min"].default_value = 0.19
    mr_stud.inputs["From Max"].default_value = 0.31
    mr_stud.inputs["To Min"].default_value = 1.0
    mr_stud.inputs["To Max"].default_value = 0.0
    ng.links.new(vm_dist.outputs["Value"], mr_stud.inputs["Value"])

    # Crisp recessed AO shadow collar right around the circular stud base (r in 0.27..0.37)
    mr_ring_in = ng.nodes.new("ShaderNodeMapRange")
    mr_ring_in.location = (80, -40)
    mr_ring_in.inputs["From Min"].default_value = 0.25
    mr_ring_in.inputs["From Max"].default_value = 0.305
    mr_ring_in.inputs["To Min"].default_value = 0.0
    mr_ring_in.inputs["To Max"].default_value = 1.0
    ng.links.new(vm_dist.outputs["Value"], mr_ring_in.inputs["Value"])

    mr_ring_out = ng.nodes.new("ShaderNodeMapRange")
    mr_ring_out.location = (80, -220)
    mr_ring_out.inputs["From Min"].default_value = 0.305
    mr_ring_out.inputs["From Max"].default_value = 0.375
    mr_ring_out.inputs["To Min"].default_value = 1.0
    mr_ring_out.inputs["To Max"].default_value = 0.0
    ng.links.new(vm_dist.outputs["Value"], mr_ring_out.inputs["Value"])

    mul_ring = ng.nodes.new("ShaderNodeMath")
    mul_ring.operation = "MULTIPLY"
    mul_ring.location = (260, -120)
    ng.links.new(mr_ring_in.outputs["Result"], mul_ring.inputs[0])
    ng.links.new(mr_ring_out.outputs["Result"], mul_ring.inputs[1])

    # 2. Crisp 1x1 Square Stud Tile Seam Groove: max(|fx - 0.5|, |fy - 0.5|) > 0.465
    sep_f = ng.nodes.new("ShaderNodeSeparateXYZ")
    sep_f.location = (-140, -300)
    ng.links.new(vm_frac.outputs["Vector"], sep_f.inputs["Vector"])

    sub_fx = ng.nodes.new("ShaderNodeMath")
    sub_fx.operation = "SUBTRACT"
    sub_fx.inputs[1].default_value = 0.5
    sub_fx.location = (40, -340)
    ng.links.new(sep_f.outputs["X"], sub_fx.inputs[0])

    abs_fx = ng.nodes.new("ShaderNodeMath")
    abs_fx.operation = "ABSOLUTE"
    abs_fx.location = (180, -340)
    ng.links.new(sub_fx.outputs["Value"], abs_fx.inputs[0])

    sub_fy = ng.nodes.new("ShaderNodeMath")
    sub_fy.operation = "SUBTRACT"
    sub_fy.inputs[1].default_value = 0.5
    sub_fy.location = (40, -480)
    ng.links.new(sep_f.outputs["Y"], sub_fy.inputs[0])

    abs_fy = ng.nodes.new("ShaderNodeMath")
    abs_fy.operation = "ABSOLUTE"
    abs_fy.location = (180, -480)
    ng.links.new(sub_fy.outputs["Value"], abs_fy.inputs[0])

    max_sq = ng.nodes.new("ShaderNodeMath")
    max_sq.operation = "MAXIMUM"
    max_sq.location = (320, -410)
    ng.links.new(abs_fx.outputs["Value"], max_sq.inputs[0])
    ng.links.new(abs_fy.outputs["Value"], max_sq.inputs[1])

    mr_seam = ng.nodes.new("ShaderNodeMapRange")
    mr_seam.location = (470, -410)
    mr_seam.inputs["From Min"].default_value = 0.455
    mr_seam.inputs["From Max"].default_value = 0.495
    mr_seam.inputs["To Min"].default_value = 0.0
    mr_seam.inputs["To Max"].default_value = 0.38
    ng.links.new(max_sq.outputs["Value"], mr_seam.inputs["Value"])

    # Total Height = (StudCap - SeamGroove) * Mask
    sub_h = ng.nodes.new("ShaderNodeMath")
    sub_h.operation = "SUBTRACT"
    sub_h.location = (460, 80)
    ng.links.new(mr_stud.outputs["Result"], sub_h.inputs[0])
    ng.links.new(mr_seam.outputs["Result"], sub_h.inputs[1])

    mul_h_mask = ng.nodes.new("ShaderNodeMath")
    mul_h_mask.operation = "MULTIPLY"
    mul_h_mask.location = (620, 40)
    ng.links.new(sub_h.outputs["Value"], mul_h_mask.inputs[0])
    ng.links.new(f_val_out, mul_h_mask.inputs[1])

    bump = ng.nodes.new("ShaderNodeBump")
    bump.location = (760, -160)
    bump.inputs["Distance"].default_value = 0.16
    ng.links.new(gin.outputs["Bump Strength"], bump.inputs["Strength"])
    ng.links.new(mul_h_mask.outputs["Value"], bump.inputs["Height"])
    ng.links.new(bump.outputs["Normal"], gout.inputs["Normal"])

    # Clean, joyful Roblox Stud Shading: raised bright circular stud cap (+1.0) - soft AO collar (-0.85) - subtle tile seam
    mul_ring_strong = ng.nodes.new("ShaderNodeMath")
    mul_ring_strong.operation = "MULTIPLY"
    mul_ring_strong.inputs[1].default_value = 0.85
    mul_ring_strong.location = (360, -20)
    ng.links.new(mul_ring.outputs["Value"], mul_ring_strong.inputs[0])

    sub_c1 = ng.nodes.new("ShaderNodeMath")
    sub_c1.operation = "SUBTRACT"
    sub_c1.location = (480, 260)
    ng.links.new(mr_stud.outputs["Result"], sub_c1.inputs[0])
    ng.links.new(mul_ring_strong.outputs["Value"], sub_c1.inputs[1])

    sub_c2 = ng.nodes.new("ShaderNodeMath")
    sub_c2.operation = "SUBTRACT"
    sub_c2.location = (600, 260)
    ng.links.new(sub_c1.outputs["Value"], sub_c2.inputs[0])
    ng.links.new(mr_seam.outputs["Result"], sub_c2.inputs[1])

    mul_c_mask = ng.nodes.new("ShaderNodeMath")
    mul_c_mask.operation = "MULTIPLY"
    mul_c_mask.location = (720, 260)
    ng.links.new(sub_c2.outputs["Value"], mul_c_mask.inputs[0])
    ng.links.new(f_val_out, mul_c_mask.inputs[1])

    mul_c_str = ng.nodes.new("ShaderNodeMath")
    mul_c_str.operation = "MULTIPLY"
    mul_c_str.location = (720, 400)
    ng.links.new(mul_c_mask.outputs["Value"], mul_c_str.inputs[0])
    ng.links.new(gin.outputs["Color Contrast"], mul_c_str.inputs[1])

    add_val = ng.nodes.new("ShaderNodeMath")
    add_val.operation = "ADD"
    add_val.inputs[0].default_value = 1.0
    add_val.location = (820, 400)
    ng.links.new(mul_c_str.outputs["Value"], add_val.inputs[1])

    hsv = ng.nodes.new("ShaderNodeHueSaturation")
    hsv.location = (780, 120)
    hsv.inputs["Saturation"].default_value = 1.04
    ng.links.new(add_val.outputs["Value"], hsv.inputs["Value"])
    ng.links.new(gin.outputs["Base Color"], hsv.inputs["Color"])
    ng.links.new(hsv.outputs["Color"], gout.inputs["Color"])

    # Roughness contrast: stud tops catch clean sunlight glints (-0.12 roughness on stud cap)
    mul_r = ng.nodes.new("ShaderNodeMath")
    mul_r.operation = "MULTIPLY"
    mul_r.inputs[1].default_value = 0.13
    mul_r.location = (620, -280)
    ng.links.new(mul_h_mask.outputs["Value"], mul_r.inputs[0])

    sub_r = ng.nodes.new("ShaderNodeMath")
    sub_r.operation = "SUBTRACT"
    sub_r.use_clamp = True
    sub_r.location = (780, -320)
    ng.links.new(gin.outputs["Base Roughness"], sub_r.inputs[0])
    ng.links.new(mul_r.outputs["Value"], sub_r.inputs[1])
    ng.links.new(sub_r.outputs["Value"], gout.inputs["Roughness"])

    return ng


def _new_mat(name: str, preview_hex: str):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = hex_to_linear(preview_hex)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _make_stud_pbr(
    name: str,
    hex_a: str,
    hex_b: str,
    stud_scale: float = 1.55,
    bump_strength: float = 0.42,
    color_contrast: float = 0.14,
    roughness: float = 0.56,
    top_only: float = 1.0,
    noise_scale: float = 2.5,
    metallic: float = 0.0,
    subsurface: float = 0.0,
    emission_hex: str | None = None,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    """Create a bright, joyful, ultra-vibrant Roblox Stud PBR material."""
    mat, nt, bsdf, _ = _new_mat(name, hex_a)
    bsdf.inputs["Metallic"].default_value = metallic
    if subsurface > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        bsdf.inputs["Subsurface Scale"].default_value = 0.06
    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_to_linear(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, 120)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, 120)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 2.0
    noise.inputs["Roughness"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_col = _mix_rgba(nt, "VibrantPair")
    mix_col.location = (-320, 140)
    fc, ac, bc, oc = _mix_sockets(mix_col)
    ac.default_value = hex_to_linear(hex_a)
    bc.default_value = hex_to_linear(hex_b)
    nt.links.new(noise.outputs["Fac"], fc)

    stud_ng = get_or_create_roblox_stud_group()
    grp = nt.nodes.new("ShaderNodeGroup")
    grp.node_tree = stud_ng
    grp.location = (0, 80)
    grp.inputs["Stud Scale"].default_value = stud_scale
    grp.inputs["Bump Strength"].default_value = bump_strength
    grp.inputs["Color Contrast"].default_value = color_contrast
    grp.inputs["Base Roughness"].default_value = roughness
    grp.inputs["Top Only"].default_value = top_only
    nt.links.new(oc, grp.inputs["Base Color"])

    nt.links.new(grp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(grp.outputs["Roughness"], bsdf.inputs["Roughness"])
    nt.links.new(grp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_emissive(name: str, hex_col: str, strength: float = 6.5, roughness: float = 0.15) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_mat(name, hex_col)
    lin = hex_to_linear(hex_col)
    bsdf.inputs["Base Color"].default_value = lin
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Emission Color"].default_value = lin
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def _make_terrain_stud_blend_material() -> bpy.types.Material:
    """Ultra-vibrant Roblox Stud Terrain blending Bright Grass, Sunny Sand, Honey Dirt, Cool Slate & Lagoon Bed."""
    mat, nt, bsdf, _ = _new_mat("Mat_Terrain_Blend", "#3EE038")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1250, 0)

    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.location = (-1000, 260)
    noise_macro.inputs["Scale"].default_value = 0.14
    noise_macro.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], noise_macro.inputs["Vector"])

    # 1. Bright Sunlit Emerald & Lime Grass (#28B834 <-> #46DC34)
    mix_grass = _mix_rgba(nt, "GrassGrad")
    mix_grass.location = (-720, 320)
    fg, ag, bg_, og = _mix_sockets(mix_grass)
    ag.default_value = hex_to_linear("#28B834")
    bg_.default_value = hex_to_linear("#48DF36")
    nt.links.new(noise_macro.outputs["Fac"], fg)

    # 2. Sunny Golden-Cream Shoreline Sand (#F5D482 <-> #E8BF68)
    mix_sand = _mix_rgba(nt, "SandGrad")
    mix_sand.location = (-720, 140)
    fs, as_, bs_, os_ = _mix_sockets(mix_sand)
    as_.default_value = hex_to_linear("#F7D786")
    bs_.default_value = hex_to_linear("#E8BF68")
    nt.links.new(noise_macro.outputs["Fac"], fs)

    # 3. Warm Golden-Ochre Dirt Path (#CC8542 <-> #B36E30)
    mix_dirt = _mix_rgba(nt, "DirtGrad")
    mix_dirt.location = (-720, -40)
    fd, ad, bd, od = _mix_sockets(mix_dirt)
    ad.default_value = hex_to_linear("#CF8946")
    bd.default_value = hex_to_linear("#B36F30")
    nt.links.new(noise_macro.outputs["Fac"], fd)

    # 4. Cool Stylized Slate-Blue Cliff Stone (#6D7A8F <-> #58657A)
    mix_rock = _mix_rgba(nt, "RockGrad")
    mix_rock.location = (-720, -220)
    fr, ar, br, or_ = _mix_sockets(mix_rock)
    ar.default_value = hex_to_linear("#707D92")
    br.default_value = hex_to_linear("#5B687D")
    nt.links.new(noise_macro.outputs["Fac"], fr)

    # 5. Bright Tropical Lagoon Underwater Bed (#38DCFA <-> #0E84E8)
    mix_uw = _mix_rgba(nt, "UWGrad")
    mix_uw.location = (-720, -400)
    fu, au, bu, ou = _mix_sockets(mix_uw)
    au.default_value = hex_to_linear("#1288EB")
    bu.default_value = hex_to_linear("#3CE0FA")
    nt.links.new(noise_macro.outputs["Fac"], fu)

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.location = (-1000, -340)
    attr.attribute_name = "TerrainWeights"

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-800, -560)
    nt.links.new(attr.outputs["Color"], sep.inputs["Color"])

    m1 = _mix_rgba(nt, "BlendSand")
    m1.location = (-440, 220)
    f1, a1, b1, o1 = _mix_sockets(m1)
    nt.links.new(sep.outputs["Red"], f1)
    nt.links.new(og, a1)
    nt.links.new(os_, b1)

    m2 = _mix_rgba(nt, "BlendDirt")
    m2.location = (-280, 160)
    f2, a2, b2, o2 = _mix_sockets(m2)
    nt.links.new(sep.outputs["Green"], f2)
    nt.links.new(o1, a2)
    nt.links.new(od, b2)

    m3 = _mix_rgba(nt, "BlendRock")
    m3.location = (-120, 100)
    f3, a3, b3, o3 = _mix_sockets(m3)
    nt.links.new(sep.outputs["Blue"], f3)
    nt.links.new(o2, a3)
    nt.links.new(or_, b3)

    m4 = _mix_rgba(nt, "BlendUW")
    m4.location = (40, 40)
    f4, a4, b4, o4 = _mix_sockets(m4)
    nt.links.new(attr.outputs["Alpha"], f4)
    nt.links.new(o3, a4)
    nt.links.new(ou, b4)

    # Apply crisp Procedural Roblox Studs across all upward terrain surfaces!
    stud_ng = get_or_create_roblox_stud_group()
    grp = nt.nodes.new("ShaderNodeGroup")
    grp.node_tree = stud_ng
    grp.location = (160, 40)
    grp.inputs["Stud Scale"].default_value = 1.35  # ~0.74m crisp, readable Roblox terrain studs!
    grp.inputs["Bump Strength"].default_value = 0.58
    grp.inputs["Color Contrast"].default_value = 0.14
    grp.inputs["Base Roughness"].default_value = 0.50
    grp.inputs["Top Only"].default_value = 1.0
    nt.links.new(o4, grp.inputs["Base Color"])

    nt.links.new(grp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(grp.outputs["Roughness"], bsdf.inputs["Roughness"])
    nt.links.new(grp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_vibrant_crystal_water_material() -> bpy.types.Material:
    """Glowing crystal-turquoise (#14C8FF) to vibrant azure (#0A84FF) water with Voronoi caustic sparkles!"""
    mat, nt, bsdf, out = _new_mat("Mat_Water_Crystal", "#14C8FF")
    mat.surface_render_method = "BLENDED"

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.location = (-960, 260)
    attr.attribute_name = "WaterDepth"

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-760, 260)
    nt.links.new(attr.outputs["Color"], sep.inputs["Color"])

    # Shallow #24E6FF -> Deep #0D8CF8 (glowing tropical Roblox water!)
    mix_col = _mix_rgba(nt, "DepthCol")
    mix_col.location = (-520, 260)
    fc, ac, bc, oc = _mix_sockets(mix_col)
    ac.default_value = hex_to_linear("#26E8FF")
    bc.default_value = hex_to_linear("#0E8EF8")
    nt.links.new(sep.outputs["Red"], fc)

    # Organic wavy sunlit water-ripple caustics (Noise-warped coordinates so ZERO straight polygon cells!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1250, -80)

    warp_n = nt.nodes.new("ShaderNodeTexNoise")
    warp_n.location = (-1040, -20)
    warp_n.inputs["Scale"].default_value = 0.55
    warp_n.inputs["Detail"].default_value = 2.5
    nt.links.new(tc.outputs["Object"], warp_n.inputs["Vector"])

    mix_vec = nt.nodes.new("ShaderNodeMix")
    mix_vec.data_type = "VECTOR"
    mix_vec.location = (-880, -40)
    mix_vec.inputs[0].default_value = 0.24
    nt.links.new(tc.outputs["Object"], mix_vec.inputs[4])
    nt.links.new(warp_n.outputs["Color"], mix_vec.inputs[5])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-700, -40)
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 0.65
    nt.links.new(mix_vec.outputs[1], vor.inputs["Vector"])

    caustic_ramp = nt.nodes.new("ShaderNodeValToRGB")
    caustic_ramp.location = (-500, -40)
    caustic_ramp.color_ramp.elements[0].position = 0.0
    caustic_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    caustic_ramp.color_ramp.elements[1].position = 0.055
    caustic_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(vor.outputs["Distance"], caustic_ramp.inputs["Fac"])

    caustic_mul = nt.nodes.new("ShaderNodeMath")
    caustic_mul.operation = "MULTIPLY"
    caustic_mul.inputs[1].default_value = 0.36
    caustic_mul.location = (-280, 40)
    nt.links.new(caustic_ramp.outputs["Color"], caustic_mul.inputs[0])

    mix_sparkle = _mix_rgba(nt, "CausticMix")
    mix_sparkle.location = (-120, 220)
    fs, as_, bs_, os_ = _mix_sockets(mix_sparkle)
    bs_.default_value = hex_to_linear("#D6FCFF")
    nt.links.new(caustic_mul.outputs["Value"], fs)
    nt.links.new(oc, as_)

    nt.links.new(os_, bsdf.inputs["Base Color"])
    nt.links.new(os_, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.42
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.60

    # Clean wave normal glints
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.location = (-800, -260)
    n1.inputs["Scale"].default_value = 0.65
    n1.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-260, -200)
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.06
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Clear shallow shoreline (0.34 alpha) so golden sand & pebbles shine through, richer center (0.68 alpha)
    mr_depth = nt.nodes.new("ShaderNodeMapRange")
    mr_depth.location = (-320, 420)
    mr_depth.inputs["To Min"].default_value = 0.34
    mr_depth.inputs["To Max"].default_value = 0.68
    nt.links.new(sep.outputs["Red"], mr_depth.inputs["Value"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (260, 260)
    transp.inputs["Color"].default_value = hex_to_linear("#8CF2FF")

    mix_surf = nt.nodes.new("ShaderNodeMixShader")
    mix_surf.location = (480, 80)
    nt.links.new(mr_depth.outputs["Result"], mix_surf.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_surf.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_surf.inputs[2])

    # Shadow ray bypass so full warm sunlight illuminates sandy riverbed!
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (260, 440)
    transp_shad = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp_shad.location = (480, 340)
    transp_shad.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    mix_shad.location = (680, 160)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_surf.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(transp_shad.outputs["BSDF"], mix_shad.inputs[2])

    out.location = (880, 160)
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_waterfall_ribbon_material() -> bpy.types.Material:
    mat, nt, bsdf, out = _new_mat("Mat_Waterfall_Ribbon", "#4CE8FF")
    mat.surface_render_method = "BLENDED"

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-960, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-760, 0)
    mapping.inputs["Scale"].default_value = (4.5, 4.5, 0.30)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, 0)
    noise.inputs["Scale"].default_value = 1.7
    noise.inputs["Detail"].default_value = 3.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-320, 120)
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = hex_to_linear("#14C8FF")
    ramp.color_ramp.elements[1].position = 0.60
    ramp.color_ramp.elements[1].color = hex_to_linear("#FFFFFF")
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.78
    bsdf.inputs["Roughness"].default_value = 0.08

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-300, -140)
    mr.inputs["From Min"].default_value = 0.34
    mr.inputs["From Max"].default_value = 0.66
    mr.inputs["To Min"].default_value = 0.52
    mr.inputs["To Max"].default_value = 0.92
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (200, 220)
    mix_surf = nt.nodes.new("ShaderNodeMixShader")
    mix_surf.location = (420, 80)
    nt.links.new(mr.outputs["Result"], mix_surf.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_surf.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_surf.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (220, 380)
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    mix_shad.location = (620, 140)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_surf.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shad.inputs[2])
    out.location = (820, 140)
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_mist_material() -> bpy.types.Material:
    mat, nt, bsdf, out = _new_mat("Mat_Waterfall_Mist", "#FFFFFF")
    mat.surface_render_method = "BLENDED"
    lin = hex_to_linear("#FFFFFF")
    bsdf.inputs["Base Color"].default_value = lin
    bsdf.inputs["Emission Color"].default_value = lin
    bsdf.inputs["Emission Strength"].default_value = 0.75
    bsdf.inputs["Roughness"].default_value = 0.85

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-360, 160)
    lw.inputs["Blend"].default_value = 0.45

    inv = nt.nodes.new("ShaderNodeMath")
    inv.location = (-160, 160)
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.location = (20, 160)
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 0.48
    nt.links.new(inv.outputs["Value"], mul.inputs[0])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (200, 220)
    mix_surf = nt.nodes.new("ShaderNodeMixShader")
    mix_surf.location = (400, 80)
    nt.links.new(mul.outputs["Value"], mix_surf.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_surf.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_surf.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (200, 380)
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    mix_shad.location = (600, 120)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_surf.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shad.inputs[2])
    out.location = (800, 120)
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_godray_material() -> bpy.types.Material:
    mat, nt, bsdf, out = _new_mat("Mat_Cave_GodRay", "#FFE59E")
    mat.surface_render_method = "BLENDED"
    lin = hex_to_linear("#FFE89E")
    bsdf.inputs["Base Color"].default_value = lin
    bsdf.inputs["Emission Color"].default_value = lin
    bsdf.inputs["Emission Strength"].default_value = 2.4
    bsdf.inputs["Roughness"].default_value = 1.0

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-520, 200)
    lw.inputs["Blend"].default_value = 0.55

    inv = nt.nodes.new("ShaderNodeMath")
    inv.location = (-320, 200)
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])

    pw = nt.nodes.new("ShaderNodeMath")
    pw.location = (-140, 200)
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.2
    nt.links.new(inv.outputs["Value"], pw.inputs[0])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-520, -40)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-320, -40)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-140, -40)
    mr.inputs["To Min"].default_value = 0.01
    mr.inputs["To Max"].default_value = 0.15
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.location = (60, 120)
    mul.operation = "MULTIPLY"
    nt.links.new(pw.outputs["Value"], mul.inputs[0])
    nt.links.new(mr.outputs["Result"], mul.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (220, 240)
    mix_surf = nt.nodes.new("ShaderNodeMixShader")
    mix_surf.location = (420, 100)
    nt.links.new(mul.outputs["Value"], mix_surf.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_surf.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_surf.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (220, 400)
    mix_shad = nt.nodes.new("ShaderNodeMixShader")
    mix_shad.location = (620, 140)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_shad.inputs["Fac"])
    nt.links.new(mix_surf.outputs["Shader"], mix_shad.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_shad.inputs[2])
    out.location = (820, 140)
    nt.links.new(mix_shad.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_cave_pool_water_material() -> bpy.types.Material:
    mat, nt, bsdf, out = _new_mat("Mat_Cave_Pool_Water", "#00E5FF")
    mat.surface_render_method = "BLENDED"
    lin = hex_to_linear("#00E5FF")
    bsdf.inputs["Base Color"].default_value = lin
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Emission Color"].default_value = hex_to_linear("#00D8FF")
    bsdf.inputs["Emission Strength"].default_value = 1.15

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (200, 220)
    transp.inputs["Color"].default_value = hex_to_linear("#7AF6FF")
    mix_s = nt.nodes.new("ShaderNodeMixShader")
    mix_s.location = (420, 80)
    mix_s.inputs["Fac"].default_value = 0.72
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_s.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (200, 380)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    mix_sh.location = (620, 120)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_s.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    out.location = (820, 120)
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_all_materials() -> dict[str, bpy.types.Material]:
    """Create the complete Bright, Ultra-Vibrant Roblox Stud Material Library."""
    get_or_create_roblox_stud_group()
    mats = {}

    # Terrain & Water
    mats["Terrain_Blend"] = _make_terrain_stud_blend_material()
    mats["Grass_Terrace"] = _make_stud_pbr("Mat_Grass_Terrace", "#44DA36", "#28B834", stud_scale=1.15, bump_strength=0.85, color_contrast=0.25, roughness=0.48, top_only=1.0)
    mats["Sand_Stud"] = _make_stud_pbr("Mat_Sand_Stud", "#F7D786", "#E8BF68", stud_scale=1.25, bump_strength=0.70, color_contrast=0.22, roughness=0.54, top_only=1.0)
    mats["Water_Crystal"] = _make_vibrant_crystal_water_material()
    mats["Water_Foam"] = _make_emissive("Mat_Water_Foam", "#FFFFFF", strength=0.85, roughness=0.25)
    mats["Waterfall_Ribbon"] = _make_waterfall_ribbon_material()
    mats["Waterfall_Mist"] = _make_mist_material()

    # Stepped Cliffs, Rocks, Paths & Mountains (Cool Stylized Slate-Blue/Light-Grey + Crisp Stud Tops!)
    mats["Cliff_Rock"] = _make_stud_pbr("Mat_Cliff_Rock", "#748399", "#606F85", stud_scale=1.15, bump_strength=0.80, color_contrast=0.24, roughness=0.56, top_only=1.0, noise_scale=1.2)
    mats["Cliff_MossCap"] = _make_stud_pbr("Mat_Cliff_MossCap", "#44DA36", "#2CC034", stud_scale=1.15, bump_strength=0.85, color_contrast=0.25, roughness=0.48, top_only=1.0, noise_scale=1.8)
    mats["Ruins_Stone"] = _make_stud_pbr("Mat_Ruins_Stone", "#8E9AAF", "#758296", stud_scale=1.55, bump_strength=0.72, color_contrast=0.22, roughness=0.56, top_only=1.0)
    mats["Masonry_Grey"] = _make_stud_pbr("Mat_Masonry_Grey", "#94A0B5", "#7C889E", stud_scale=1.65, bump_strength=0.68, color_contrast=0.20, roughness=0.56, top_only=1.0)
    mats["Mountain_Snow"] = _make_stud_pbr("Mat_Mountain_Snow", "#F5F9FF", "#FFFFFF", stud_scale=1.10, bump_strength=0.65, color_contrast=0.16, roughness=0.42, top_only=1.0, emission_hex="#F5F9FF", emission_strength=0.28)
    mats["River_Pebble"] = _make_stud_pbr("Mat_River_Pebble", "#8896AB", "#A2AFC2", stud_scale=1.65, bump_strength=0.62, color_contrast=0.20, roughness=0.50, top_only=1.0)
    mats["Mossy_Boulder"] = _make_stud_pbr("Mat_Mossy_Boulder", "#78879E", "#64738A", stud_scale=1.35, bump_strength=0.75, color_contrast=0.22, roughness=0.54, top_only=1.0)
    mats["Cobblestone"] = _make_stud_pbr("Mat_Cobblestone", "#AAB6C8", "#919EB3", stud_scale=1.55, bump_strength=0.80, color_contrast=0.24, roughness=0.50, top_only=1.0)

    # Secret Waterfall Cave (Vibrant Studded Slate + Electric Cyan #00F0FF + Golden Lanterns #FFB833)
    mats["Cave_Rock"] = _make_stud_pbr("Mat_Cave_Rock", "#4A5A75", "#394760", stud_scale=1.35, bump_strength=0.72, color_contrast=0.22, roughness=0.50, top_only=1.0)
    mats["Cave_Flagstone"] = _make_stud_pbr("Mat_Cave_Flagstone", "#7C8CA6", "#64748E", stud_scale=1.55, bump_strength=0.78, color_contrast=0.24, roughness=0.50, top_only=1.0)
    mats["Cave_Pool_Water"] = _make_cave_pool_water_material()
    mats["Cave_Crystal_Cyan"] = _make_emissive("Mat_Cave_Crystal_Cyan", "#00F0FF", strength=4.2, roughness=0.10)
    mats["Cave_Crystal_Aqua"] = _make_emissive("Mat_Cave_Crystal_Aqua", "#18FFD0", strength=3.8, roughness=0.10)
    mats["Cave_Rune_Glow"] = _make_emissive("Mat_Cave_Rune_Glow", "#00F5FF", strength=7.5)
    mats["Cave_GlowVine"] = _make_emissive("Mat_Cave_GlowVine", "#22FFB8", strength=3.2, roughness=0.35)
    mats["Cave_GlowMush"] = _make_emissive("Mat_Cave_GlowMush", "#38F8FF", strength=5.0)
    mats["Cave_GodRay"] = _make_godray_material()

    # Saturated Warm Honey/Cedar Wood & Joyful Village Palette (Top Only = 1.0 so walls/trees have zero weird side rings!)
    mats["Wood_Cedar"] = _make_stud_pbr("Mat_Wood_Cedar", "#C87A3B", "#AD6228", stud_scale=1.65, bump_strength=0.72, color_contrast=0.22, roughness=0.50, top_only=1.0)
    mats["Wood_DarkTrim"] = _make_stud_pbr("Mat_Wood_DarkTrim", "#7D401B", "#633012", stud_scale=1.75, bump_strength=0.55, color_contrast=0.16, roughness=0.54, top_only=1.0)
    mats["Wood_Honey"] = _make_stud_pbr("Mat_Wood_Honey", "#D6843C", "#BA6C28", stud_scale=1.75, bump_strength=0.58, color_contrast=0.18, roughness=0.50, top_only=1.0)
    mats["Roof_Slate"] = _make_stud_pbr("Mat_Roof_Slate", "#3874BE", "#2B5B9E", stud_scale=1.65, bump_strength=0.75, color_contrast=0.22, roughness=0.48, top_only=1.0)
    mats["Roof_Terracotta"] = _make_stud_pbr("Mat_Roof_Terracotta", "#EB5E34", "#CF4822", stud_scale=1.65, bump_strength=0.75, color_contrast=0.22, roughness=0.48, top_only=1.0)
    mats["Roof_Teal"] = _make_stud_pbr("Mat_Roof_Teal", "#249CB8", "#1B8099", stud_scale=1.65, bump_strength=0.75, color_contrast=0.22, roughness=0.48, top_only=1.0)
    mats["Wall_Cream"] = _make_stud_pbr("Mat_Wall_Cream", "#FCEBC4", "#EDD6A4", stud_scale=1.75, bump_strength=0.45, color_contrast=0.14, roughness=0.58, top_only=1.0)
    mats["Wall_ForestGreen"] = _make_stud_pbr("Mat_Wall_ForestGreen", "#2EB546", "#239638", stud_scale=1.75, bump_strength=0.45, color_contrast=0.14, roughness=0.54, top_only=1.0)
    mats["Sign_Letters"] = _make_emissive("Mat_Sign_Letters", "#FFFBE8", strength=0.65, roughness=0.35)
    mats["Awning_Blue"] = _make_stud_pbr("Mat_Awning_Blue", "#227EE0", "#1864BD", stud_scale=1.85, bump_strength=0.55, color_contrast=0.16, roughness=0.52, top_only=1.0)
    mats["Awning_Cream"] = _make_stud_pbr("Mat_Awning_Cream", "#FFF6E0", "#EFE0BE", stud_scale=1.85, bump_strength=0.55, color_contrast=0.14, roughness=0.52, top_only=1.0)
    mats["Brick_Chimney"] = _make_stud_pbr("Mat_Brick_Chimney", "#D44E34", "#B53B24", stud_scale=1.85, bump_strength=0.55, color_contrast=0.16, roughness=0.56, top_only=1.0)
    mats["Window_Glow"] = _make_emissive("Mat_Window_Glow", "#FFD04D", strength=3.6, roughness=0.12)
    mats["Iron_Dark"] = _make_stud_pbr("Mat_Iron_Dark", "#364052", "#283040", stud_scale=2.2, bump_strength=0.30, color_contrast=0.12, roughness=0.38, metallic=0.75)
    mats["Rope"] = _make_stud_pbr("Mat_Rope", "#E2B26B", "#C9964E", stud_scale=2.5, bump_strength=0.30, color_contrast=0.12, roughness=0.70)
    mats["Jar_Glass"] = _make_emissive("Mat_Jar_Glass", "#6EF2FF", strength=1.2, roughness=0.12)

    # Chunky Vibrant Roblox Foliage & Flowers (#32CD32, #4EE44E, #22B14C + Studded Top Ledges!)
    mats["Tree_Bark"] = _make_stud_pbr("Mat_Tree_Bark", "#8F4B20", "#733915", stud_scale=1.8, bump_strength=0.45, color_contrast=0.14, roughness=0.60, top_only=1.0)
    mats["Pine_Deep"] = _make_stud_pbr("Mat_Pine_Deep", "#20AD40", "#28C246", stud_scale=1.50, bump_strength=0.65, color_contrast=0.20, roughness=0.46, top_only=1.0, subsurface=0.16)
    mats["Pine_Bright"] = _make_stud_pbr("Mat_Pine_Bright", "#32CD32", "#4AE244", stud_scale=1.50, bump_strength=0.65, color_contrast=0.20, roughness=0.44, top_only=1.0, subsurface=0.20)
    mats["Broadleaf_A"] = _make_stud_pbr("Mat_Broadleaf_A", "#46DE3A", "#5CEB46", stud_scale=1.45, bump_strength=0.68, color_contrast=0.20, roughness=0.44, top_only=1.0, subsurface=0.22)
    mats["Broadleaf_B"] = _make_stud_pbr("Mat_Broadleaf_B", "#2EC432", "#40D63A", stud_scale=1.45, bump_strength=0.68, color_contrast=0.20, roughness=0.44, top_only=1.0, subsurface=0.20)
    mats["Bush_Green"] = _make_stud_pbr("Mat_Bush_Green", "#30C834", "#46DC42", stud_scale=1.60, bump_strength=0.65, color_contrast=0.20, roughness=0.46, top_only=1.0, subsurface=0.18)
    mats["LilyPad"] = _make_stud_pbr("Mat_LilyPad", "#3EE038", "#56EE48", stud_scale=2.5, bump_strength=0.35, color_contrast=0.12, roughness=0.45, top_only=1.0)
    mats["Reed_Green"] = _make_stud_pbr("Mat_Reed_Green", "#38D63A", "#52E848", stud_scale=2.5, bump_strength=0.25, color_contrast=0.10, roughness=0.52)
    mats["Cattail_Brown"] = _make_stud_pbr("Mat_Cattail_Brown", "#9E5426", "#7E3F18", stud_scale=3.0, bump_strength=0.25, color_contrast=0.10, roughness=0.68)
    mats["Flower_Pink"] = _make_emissive("Mat_Flower_Pink", "#FF3898", strength=0.65, roughness=0.38)
    mats["Flower_Yellow"] = _make_emissive("Mat_Flower_Yellow", "#FFE028", strength=0.70, roughness=0.38)
    mats["Flower_Blue"] = _make_emissive("Mat_Flower_Blue", "#1EC8FF", strength=0.65, roughness=0.38)
    mats["Flower_Purple"] = _make_emissive("Mat_Flower_Purple", "#B84DFF", strength=0.65, roughness=0.38)
    mats["Flower_White"] = _make_emissive("Mat_Flower_White", "#FFFFFF", strength=0.75, roughness=0.35)
    mats["Lotus_Pink"] = _make_emissive("Mat_Lotus_Pink", "#FF6EB4", strength=0.70, roughness=0.35)
    mats["Mushroom_Red"] = _make_stud_pbr("Mat_Mushroom_Red", "#FF3628", "#EB2418", stud_scale=3.0, bump_strength=0.30, color_contrast=0.10, roughness=0.42)
    mats["Mushroom_Stem"] = _make_emissive("Mat_Mushroom_Stem", "#FFF9EB", strength=0.35, roughness=0.55)

    # Lights, Bulbs, Pure White Clouds & Sparkles
    mats["Lantern_Glow"] = _make_emissive("Mat_Lantern_Glow", "#FFB833", strength=7.5)
    mats["Bulb_Warm"] = _make_emissive("Mat_Bulb_Warm", "#FFE47A", strength=7.5)
    mats["Bulb_Yellow"] = _make_emissive("Mat_Bulb_Yellow", "#FFE62E", strength=8.0)
    mats["Bulb_Pink"] = _make_emissive("Mat_Bulb_Pink", "#FF429E", strength=8.0)
    mats["Bulb_Cyan"] = _make_emissive("Mat_Bulb_Cyan", "#1EEBFF", strength=8.0)
    mats["Bulb_Orange"] = _make_emissive("Mat_Bulb_Orange", "#FF8824", strength=8.0)
    mats["Firefly"] = _make_emissive("Mat_Firefly", "#FFEA64", strength=10.0)
    # Pure crisp bright white clouds (#FFFFFF, strength 2.2 so even under AgX they render pure #FFFFFF!)
    mats["Cloud_White"] = _make_emissive("Mat_Cloud_White", "#FFFFFF", strength=2.2, roughness=0.80)

    return mats
