"""Blender 4.2 Cycles CPU Packaging Renderer for BasketIQ.

Invoked headless per SKU:
  blender.exe --background --python scripts/blender_packshot_scene.py -- \
    --sku BIQ-012 --shape pouch --texture data/assets_staging/blender_textures/BIQ-012.png \
    --primary "#13462E" --accent "#C6A256" --out data/assets_staging/blender_samples/BIQ-012.png \
    --samples 96
"""

import argparse
import math
import sys
import time
import tracemalloc
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--sku", required=True)
    parser.add_argument("--shape", required=True)
    parser.add_argument("--texture", required=True)
    parser.add_argument("--primary", default="#13462E")
    parser.add_argument("--accent", default="#C6A256")
    parser.add_argument("--out", required=True)
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--res", type=int, default=1024)
    return parser.parse_args(argv)


def hex_to_rgba(hex_str: str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    # Convert sRGB to linear for Blender shader
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (lin(r), lin(g), lin(b), 1.0)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_cycles_cpu(scene, samples: int, res: int):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    # Color management: AgX or Filmic for clean commercial highlights
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.15


def setup_studio_environment(scene):
    # Warm off-white backdrop (#F7F6F1) — exact match to BasketIQ 29 reference packshots
    bg_rgba = hex_to_rgba("#F7F6F1")
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    lp = nt.nodes.new("ShaderNodeLightPath")
    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.inputs["Color"].default_value = bg_rgba
    bg_lit.inputs["Strength"].default_value = 0.65
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = bg_rgba
    bg_cam.inputs["Strength"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Shadow-catcher floor plane for clean grounded contact shadow on #F7F6F1
    bpy.ops.mesh.primitive_plane_add(size=18.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.is_shadow_catcher = True
    mat = bpy.data.materials.new("StudioFloorMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = bg_rgba
    bsdf.inputs["Roughness"].default_value = 0.85
    floor.data.materials.append(mat)

    # Key softbox (front-left elevated)
    bpy.ops.object.light_add(type="AREA", location=(-2.4, -2.8, 3.2))
    key = bpy.context.active_object
    key.name = "KeySoftbox"
    key.data.energy = 260.0
    key.data.size = 2.6
    key.data.color = (1.0, 0.985, 0.96)
    _point_at(key, Vector((0.0, 0.0, 0.75)))

    # Fill softbox (right)
    bpy.ops.object.light_add(type="AREA", location=(2.9, -2.1, 2.2))
    fill = bpy.context.active_object
    fill.name = "FillSoftbox"
    fill.data.energy = 115.0
    fill.data.size = 3.2
    fill.data.color = (0.97, 0.98, 1.0)
    _point_at(fill, Vector((0.0, 0.0, 0.75)))

    # Rim / edge separation light (back-right)
    bpy.ops.object.light_add(type="AREA", location=(1.8, 2.6, 2.8))
    rim = bpy.context.active_object
    rim.name = "RimLight"
    rim.data.energy = 140.0
    rim.data.size = 2.0
    rim.data.color = (1.0, 0.99, 0.97)
    _point_at(rim, Vector((0.0, 0.0, 0.85)))


def _point_at(obj, target: Vector):
    direction = target - obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def make_label_material(name: str, tex_path: str, roughness: float = 0.34, coat: float = 0.18):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.2

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(tex_path)
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def make_solid_material(name: str, rgba, roughness: float = 0.3, metallic: float = 0.0, coat: float = 0.15, transmission: float = 0.0, ior: float = 1.49):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["IOR"].default_value = ior
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    return mat


def add_bevel_and_subsurf(obj, bevel_w=0.015, segs=3, sub_levels=2):
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = bevel_w
    bev.segments = segs
    bev.limit_method = "ANGLE"
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub_levels
    sub.render_levels = sub_levels
    bpy.ops.object.shade_smooth()


def build_pouch(primary_rgba, accent_rgba, tex_path: str):
    """Stand-up gusseted retail pouch with rounded bulge, side seals, and zip-lock ridge."""
    mesh = bpy.data.meshes.new("PouchMesh")
    obj = bpy.data.objects.new("StandUpPouch", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj

    bm = bmesh.new()
    nx, nz = 18, 22
    w, h = 0.96, 1.38
    verts_grid = []
    for iz in range(nz + 1):
        v = iz / nz
        z = v * h
        # Slightly wider at top/bottom shoulder, gentle taper
        half_w = (w * 0.5) * (0.94 + 0.08 * math.sin(v * math.pi * 0.85))
        # Realistic pouch thickness profile: plump lower-mid belly, pinched flat at top seal
        if v > 0.86:
            depth = 0.018
        else:
            depth = 0.24 * math.sin((v / 0.86) * math.pi * 0.78 + 0.25)
        row = []
        for ix in range(nx + 1):
            u = ix / nx
            x = (u - 0.5) * 2.0 * half_w
            # Pinch left/right heat-seal seams
            edge_dist = min(u, 1.0 - u) * 2.0
            seam_factor = min(1.0, edge_dist / 0.14)
            y_half = 0.008 + (depth - 0.008) * (seam_factor ** 0.65)
            # Zip-lock ridge near v ~ 0.84
            if 0.82 < v < 0.86:
                y_half += 0.012
            row.append((x, y_half, z))
        verts_grid.append(row)

    # Front & Back faces
    front_verts = [[bm.verts.new((x, -y, z)) for (x, y, z) in row] for row in verts_grid]
    back_verts = [[bm.verts.new((x, y, z)) for (x, y, z) in row] for row in verts_grid]

    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iz in range(nz):
        for ix in range(nx):
            f_front = bm.faces.new((front_verts[iz][ix], front_verts[iz][ix + 1], front_verts[iz + 1][ix + 1], front_verts[iz + 1][ix]))
            f_front.material_index = 0
            u0, u1 = ix / nx, (ix + 1) / nx
            v0, v1 = iz / nz, (iz + 1) / nz
            for loop, uv in zip(f_front.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

            f_back = bm.faces.new((back_verts[iz][ix + 1], back_verts[iz][ix], back_verts[iz + 1][ix], back_verts[iz + 1][ix + 1]))
            f_back.material_index = 1

    # Stitch perimeter
    for ix in range(nx):
        bm.faces.new((back_verts[0][ix], back_verts[0][ix + 1], front_verts[0][ix + 1], front_verts[0][ix])).material_index = 1
        bm.faces.new((front_verts[nz][ix], front_verts[nz][ix + 1], back_verts[nz][ix + 1], back_verts[nz][ix])).material_index = 1
    for iz in range(nz):
        bm.faces.new((back_verts[iz][0], front_verts[iz][0], front_verts[iz + 1][0], back_verts[iz + 1][0])).material_index = 1
        bm.faces.new((front_verts[iz][nx], back_verts[iz][nx], back_verts[iz + 1][nx], front_verts[iz + 1][nx])).material_index = 1

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    mat_front = make_label_material("PouchFrontMat", tex_path, roughness=0.33, coat=0.16)
    mat_body = make_solid_material("PouchBodyMat", primary_rgba, roughness=0.36, coat=0.14)
    obj.data.materials.append(mat_front)
    obj.data.materials.append(mat_body)

    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.ops.object.shade_smooth()
    return obj


def build_box(primary_rgba, accent_rgba, tex_path: str, is_tetrapak: bool = False):
    """Beveled cardboard retail box or 1L Tetra Pak carton with pour spout & cap."""
    w, d, h = (0.80, 0.58, 1.38) if is_tetrapak else (0.94, 0.42, 1.32)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, h * 0.5))
    box = bpy.context.active_object
    box.name = "CartonBody"
    box.scale = (w, d, h)
    bpy.ops.object.transform_apply(scale=True)

    # Assign front face UV cleanly
    bm = bmesh.new()
    bm.from_mesh(box.data)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if f.normal.y < -0.9:
            f.material_index = 0
            for loop in f.loops:
                co = loop.vert.co
                u = (co.x / w) + 0.5
                v = co.z / h
                loop[uv_layer].uv = (u, v)
        else:
            f.material_index = 1
    bm.to_mesh(box.data)
    bm.free()

    mat_front = make_label_material("BoxFrontMat", tex_path, roughness=0.40, coat=0.12)
    mat_body = make_solid_material("BoxBodyMat", primary_rgba, roughness=0.44, coat=0.08)
    box.data.materials.append(mat_front)
    box.data.materials.append(mat_body)
    add_bevel_and_subsurf(box, bevel_w=0.018, segs=3, sub_levels=1)

    if is_tetrapak:
        # Pour spout collar & ribbed screw cap on top
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.095, depth=0.09, location=(0.12, -0.06, h + 0.045))
        cap = bpy.context.active_object
        cap.name = "PourCap"
        cap.data.materials.append(make_solid_material("CapWhiteMat", (0.93, 0.93, 0.91, 1.0), roughness=0.22, coat=0.25))
        add_bevel_and_subsurf(cap, bevel_w=0.008, segs=2, sub_levels=1)
        cap.parent = box

    return box


def build_bottle_handle(primary_rgba, accent_rgba, tex_path: str):
    """Ergonomic HDPE household handle jug with sloped shoulder, ribbed measuring cap, and front label."""
    # Main jug body (rounded rectangular profile)
    w, d, h = 0.86, 0.48, 1.12
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, h * 0.5))
    body = bpy.context.active_object
    body.name = "JugBody"
    body.scale = (w, d, h)
    bpy.ops.object.transform_apply(scale=True)

    # Taper shoulder on upper vertices
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for v in bm.verts:
        if v.co.z > h * 0.8:
            v.co.x *= 0.72
            v.co.y *= 0.78
    bm.to_mesh(body.data)
    bm.free()

    mat_hdpe = make_solid_material("JugHDPEMat", primary_rgba, roughness=0.26, coat=0.18)
    body.data.materials.append(mat_hdpe)
    add_bevel_and_subsurf(body, bevel_w=0.08, segs=4, sub_levels=2)

    # Ergonomic side handle arch
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.24, minor_radius=0.068,
        major_segments=32, minor_segments=16,
        location=(0.35, 0.0, 0.72),
        rotation=(math.radians(90), 0.0, 0.0),
    )
    handle = bpy.context.active_object
    handle.name = "JugHandle"
    handle.scale = (0.75, 1.0, 1.25)
    bpy.ops.object.transform_apply(scale=True)
    handle.data.materials.append(mat_hdpe)
    bpy.ops.object.shade_smooth()
    handle.parent = body

    # Neck + translucent measuring cap
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.145, depth=0.24, location=(-0.06, 0.0, h + 0.10))
    cap = bpy.context.active_object
    cap.name = "MeasuringCap"
    cap_mat = make_solid_material("CapMat", accent_rgba, roughness=0.18, coat=0.30, transmission=0.35)
    cap.data.materials.append(cap_mat)
    add_bevel_and_subsurf(cap, bevel_w=0.015, segs=2, sub_levels=1)
    cap.parent = body

    # Front label patch conformed to jug surface via Shrinkwrap
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=12, y_subdivisions=12, size=1.0, location=(0.0, -d * 0.5 - 0.02, 0.48), rotation=(math.radians(90), 0.0, 0.0))
    lbl = bpy.context.active_object
    lbl.name = "JugLabel"
    lbl.scale = (0.50, 0.54, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    sw = lbl.modifiers.new("Shrinkwrap", "SHRINKWRAP")
    sw.target = body
    sw.wrap_method = "PROJECT"
    sw.use_project_y = True
    sw.use_negative_direction = True
    sw.use_positive_direction = True
    sw.offset = 0.003
    lbl.data.materials.append(make_label_material("JugLabelMat", tex_path, roughness=0.28, coat=0.22))
    bpy.ops.object.shade_smooth()
    lbl.parent = body

    return body


def build_bottle_pet(primary_rgba, accent_rgba, tex_path: str):
    """Contoured PET/personal care bottle with neck collar, screw cap, and wrap-around label."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.30, depth=1.18, location=(0.0, 0.0, 0.59))
    body = bpy.context.active_object
    body.name = "BottleBody"
    mat_body = make_solid_material("BottleMat", primary_rgba, roughness=0.18, coat=0.30, transmission=0.25)
    body.data.materials.append(mat_body)
    add_bevel_and_subsurf(body, bevel_w=0.04, segs=3, sub_levels=1)

    # Cap
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.13, depth=0.22, location=(0.0, 0.0, 1.29))
    cap = bpy.context.active_object
    cap.name = "BottleCap"
    cap.data.materials.append(make_solid_material("BottleCapMat", accent_rgba, roughness=0.22, coat=0.25))
    add_bevel_and_subsurf(cap, bevel_w=0.015, segs=2, sub_levels=1)
    cap.parent = body

    # Cylindrical wrap label
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.304, depth=0.72, location=(0.0, 0.0, 0.56), end_fill_type="NOTHING")
    lbl = bpy.context.active_object
    lbl.name = "BottleLabel"
    lbl.data.materials.append(make_label_material("BottleLabelMat", tex_path, roughness=0.26, coat=0.2))
    bpy.ops.object.shade_smooth()
    lbl.parent = body
    return body


def build_jar(primary_rgba, accent_rgba, tex_path: str):
    """Clear glass pantry jar with inner product core, metal lug lid, and front wrap label."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.38, depth=0.92, location=(0.0, 0.0, 0.46))
    jar = bpy.context.active_object
    jar.name = "GlassJar"
    jar.data.materials.append(make_solid_material("GlassMat", (0.96, 0.98, 0.97, 1.0), roughness=0.06, coat=0.25, transmission=0.92, ior=1.52))
    add_bevel_and_subsurf(jar, bevel_w=0.04, segs=3, sub_levels=1)

    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.33, depth=0.78, location=(0.0, 0.0, 0.43))
    core = bpy.context.active_object
    core.data.materials.append(make_solid_material("ContentsMat", primary_rgba, roughness=0.35))
    core.parent = jar

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.35, depth=0.14, location=(0.0, 0.0, 0.99))
    lid = bpy.context.active_object
    lid.data.materials.append(make_solid_material("MetalLidMat", accent_rgba, roughness=0.25, metallic=0.82))
    add_bevel_and_subsurf(lid, bevel_w=0.015, segs=2, sub_levels=1)
    lid.parent = jar

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.383, depth=0.52, location=(0.0, 0.0, 0.44), end_fill_type="NOTHING")
    lbl = bpy.context.active_object
    lbl.data.materials.append(make_label_material("JarLabelMat", tex_path, roughness=0.32))
    bpy.ops.object.shade_smooth()
    lbl.parent = jar
    return jar


def setup_camera_and_frame(scene, target_obj):
    # Subtle 3/4 commercial angle with ~78% frame height and clean margins
    target_obj.rotation_euler = (0.0, 0.0, math.radians(-14.0))
    bpy.ops.object.camera_add(location=(0.0, -4.65, 1.08))
    cam = bpy.context.active_object
    cam.name = "PackshotCamera"
    cam.data.lens = 85.0
    cam.data.sensor_width = 36.0
    _point_at(cam, Vector((0.0, 0.0, 0.74)))
    scene.camera = cam


def main():
    args = parse_args()
    tracemalloc.start()
    t0 = time.perf_counter()

    reset_scene()
    scene = bpy.context.scene
    setup_cycles_cpu(scene, args.samples, args.res)
    setup_studio_environment(scene)

    primary_rgba = hex_to_rgba(args.primary)
    accent_rgba = hex_to_rgba(args.accent)

    shape = args.shape
    if shape == "pouch":
        obj = build_pouch(primary_rgba, accent_rgba, args.texture)
    elif shape == "carton_tetrapak":
        obj = build_box(primary_rgba, accent_rgba, args.texture, is_tetrapak=True)
    elif shape == "box":
        obj = build_box(primary_rgba, accent_rgba, args.texture, is_tetrapak=False)
    elif shape == "bottle_handle":
        obj = build_bottle_handle(primary_rgba, accent_rgba, args.texture)
    elif shape == "jar":
        obj = build_jar(primary_rgba, accent_rgba, args.texture)
    else:
        obj = build_bottle_pet(primary_rgba, accent_rgba, args.texture)

    setup_camera_and_frame(scene, obj)

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)

    elapsed = time.perf_counter() - t0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"[BLENDER_RENDER_DONE] sku={args.sku} shape={shape} out={out_path} time_sec={elapsed:.2f} py_peak_mb={peak_bytes / 1048576:.1f}")


if __name__ == "__main__":
    main()
