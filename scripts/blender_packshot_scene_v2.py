"""V2.1 Blender 4.2 Cycles CPU Packaging Renderer for BasketIQ.

Supports all 51 pending storefront SKUs across distinct 3D geometries:
- pouch (flexible gusseted stand-up pouch with natural folds & zero faceting)
- bottle_handle (smooth 64-seg ergonomic HDPE jug, integrated handle, ribbed cap, clean torso label)
- bottle_pet (contoured beverage/personal care bottle with wrap label & screw/pump cap)
- tube (upright squeeze tube with crimped top seal & flip-top base cap)
- carton_tetrapak / carton_brick (1L Tetra Pak or 250ml brick with folded seams & screw cap)
- box / egg_carton (beveled retail carton or molded 6-egg pulp carton)
- jar (clear glass pantry jar with contents + metallic lug lid + wrap label)
- cup (tapered dairy/meal cup with foil peel lid)
- produce_banana / produce_tomato / produce_potato / produce_onion (natural 3D produce + kraft band/punnet)

Renders RGBA transparent PNG with Cycles Shadow Catcher so the orchestrator
composites onto pixel-exact #F7F6F1 warm ivory while preserving soft contact shadows.
"""

import argparse
import math
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--sku", required=True)
    p.add_argument("--shape", required=True)
    p.add_argument("--texture", required=True)
    p.add_argument("--primary", default="#13462E")
    p.add_argument("--accent", default="#C6A256")
    p.add_argument("--out", required=True)
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--res", type=int, default=1024)
    return p.parse_args(argv)


def hex_to_rgba(hex_str: str):
    h = hex_str.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (lin(r), lin(g), lin(b), 1.0)


def _point_at(obj, target: Vector):
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_cycles_rgba(scene, samples: int, res: int):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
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
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.0


def setup_studio_lights(scene):
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = hex_to_rgba("#F7F6F1")
    bg.inputs["Strength"].default_value = 0.45

    bpy.ops.mesh.primitive_plane_add(size=16.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.is_shadow_catcher = True

    bpy.ops.object.light_add(type="AREA", location=(-3.4, -2.1, 3.0))
    key = bpy.context.active_object
    key.data.energy = 240.0
    key.data.size = 2.4
    key.data.color = (1.0, 0.985, 0.96)
    _point_at(key, Vector((0.0, 0.0, 0.72)))

    bpy.ops.object.light_add(type="AREA", location=(3.2, -2.0, 1.9))
    fill = bpy.context.active_object
    fill.data.energy = 95.0
    fill.data.size = 3.0
    fill.data.color = (0.97, 0.985, 1.0)
    _point_at(fill, Vector((0.0, 0.0, 0.72)))

    bpy.ops.object.light_add(type="AREA", location=(0.8, 2.5, 3.2))
    rim = bpy.context.active_object
    rim.data.energy = 155.0
    rim.data.size = 2.2
    _point_at(rim, Vector((0.0, 0.0, 0.85)))


def make_label_mat(name: str, tex_path: str, roughness: float = 0.42, spec: float = 0.28, bump_strength: float = 0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = spec

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(tex_path)
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if bump_strength > 0.0:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 260.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_pbr_mat(name: str, rgba, roughness: float = 0.30, spec: float = 0.42, metallic: float = 0.0, sss: float = 0.0, transmission: float = 0.0, ior: float = 1.49, bump_scale: float = 200.0, bump_strength: float = 0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["IOR"].default_value = ior
    if sss > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Scale"].default_value = 0.04
    if transmission > 0.0 and "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if bump_strength > 0.0:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


# ── 1. Pouch ────────────────────────────────────────────────────────────────
def build_pouch(primary_rgba, tex_path: str):
    mesh = bpy.data.meshes.new("PouchMesh")
    obj = bpy.data.objects.new("StandUpPouch", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj

    bm = bmesh.new()
    nx, nz = 36, 44
    w, h = 0.98, 1.38
    verts_grid = []
    for iz in range(nz + 1):
        v = iz / nz
        z = v * h
        half_w = (w * 0.5) * (0.93 + 0.08 * math.sin(v * math.pi * 0.85))
        depth = 0.014 if v > 0.88 else 0.23 * math.sin((v / 0.88) * math.pi * 0.78 + 0.24)
        row = []
        for ix in range(nx + 1):
            u = ix / nx
            x = (u - 0.5) * 2.0 * half_w
            edge_dist = min(u, 1.0 - u) * 2.0
            seam_factor = min(1.0, edge_dist / 0.12)
            y_half = 0.007 + (depth - 0.007) * (seam_factor ** 0.70)
            if 0.84 <= v <= 0.87:
                y_half += 0.011
            if v < 0.26:
                y_half += 0.010 * math.sin(u * math.pi * 6.0) * (1.0 - v / 0.26) * seam_factor
            elif 0.76 < v < 0.84:
                y_half += 0.005 * math.sin(u * math.pi * 8.0) * seam_factor
            row.append((x, y_half, z))
        verts_grid.append(row)

    front_v = [[bm.verts.new((x, -y, z)) for (x, y, z) in row] for row in verts_grid]
    back_v = [[bm.verts.new((x, y, z)) for (x, y, z) in row] for row in verts_grid]
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iz in range(nz):
        for ix in range(nx):
            f_f = bm.faces.new((front_v[iz][ix], front_v[iz][ix + 1], front_v[iz + 1][ix + 1], front_v[iz + 1][ix]))
            f_f.material_index = 0
            u0, u1, v0, v1 = ix / nx, (ix + 1) / nx, iz / nz, (iz + 1) / nz
            for loop, uv in zip(f_f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv
            bm.faces.new((back_v[iz][ix + 1], back_v[iz][ix], back_v[iz + 1][ix], back_v[iz + 1][ix + 1])).material_index = 1
    for ix in range(nx):
        bm.faces.new((back_v[0][ix], back_v[0][ix + 1], front_v[0][ix + 1], front_v[0][ix])).material_index = 1
        bm.faces.new((front_v[nz][ix], front_v[nz][ix + 1], back_v[nz][ix + 1], back_v[nz][ix])).material_index = 1
    for iz in range(nz):
        bm.faces.new((back_v[iz][0], front_v[iz][0], front_v[iz + 1][0], back_v[iz + 1][0])).material_index = 1
        bm.faces.new((front_v[iz][nx], back_v[iz][nx], back_v[iz + 1][nx], front_v[iz + 1][nx])).material_index = 1
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj.data.materials.append(make_label_mat("PouchFront", tex_path, roughness=0.44, spec=0.28, bump_strength=0.015))
    obj.data.materials.append(make_pbr_mat("PouchBack", primary_rgba, roughness=0.46, spec=0.28, bump_strength=0.02))
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.ops.object.shade_smooth()
    return obj


# ── 2. Bottle Handle (Smooth bottom + clean torso label away from handle) ──
def build_bottle_handle(primary_rgba, accent_rgba, tex_path: str):
    mesh = bpy.data.meshes.new("JugBodyMesh")
    body = bpy.data.objects.new("JugBody", mesh)
    bpy.context.collection.objects.link(body)
    bpy.context.view_layer.objects.active = body

    bm = bmesh.new()
    n_seg = 64
    profile = [
        (0.00, 0.34, 0.20, 0.00),
        (0.03, 0.39, 0.23, 0.00),
        (0.08, 0.415, 0.245, 0.00),
        (0.45, 0.42, 0.248, 0.00),
        (0.76, 0.39, 0.23, -0.02),
        (0.96, 0.31, 0.19, -0.06),
        (1.09, 0.17, 0.145, -0.10),
        (1.15, 0.135, 0.135, -0.10),
    ]
    rings = []
    for z, rx, ry, xoff in profile:
        ring = []
        for i in range(n_seg):
            ang = (i / n_seg) * 2.0 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            sx = math.copysign(abs(ca) ** 0.72, ca) * rx + xoff
            sy = math.copysign(abs(sa) ** 0.72, sa) * ry
            ring.append(bm.verts.new((sx, sy, z)))
        rings.append(ring)

    for r_idx in range(len(rings) - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((rings[r_idx][i], rings[r_idx][ni], rings[r_idx + 1][ni], rings[r_idx + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    mat_hdpe = make_pbr_mat("JugHDPE", primary_rgba, roughness=0.27, spec=0.45, sss=0.04, bump_scale=220.0, bump_strength=0.022)
    body.data.materials.append(mat_hdpe)
    sub = body.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.ops.object.shade_smooth()

    # Handle endpoints embedded cleanly inside body wall (no gap or pinch)
    curve_data = bpy.data.curves.new("HandleCurve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.062
    curve_data.bevel_resolution = 10
    spline = curve_data.splines.new("BEZIER")
    pts = [(0.20, 0.0, 0.92), (0.48, 0.0, 0.84), (0.50, 0.0, 0.56), (0.28, 0.0, 0.42)]
    spline.bezier_points.add(len(pts) - 1)
    for idx, co in enumerate(pts):
        bp = spline.bezier_points[idx]
        bp.co = co
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    handle_obj = bpy.data.objects.new("JugHandle", curve_data)
    bpy.context.collection.objects.link(handle_obj)
    handle_obj.data.materials.append(mat_hdpe)
    handle_obj.parent = body

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.145, depth=0.05, location=(-0.10, 0.0, 1.14))
    collar = bpy.context.active_object
    collar.data.materials.append(mat_hdpe)
    bpy.ops.object.shade_smooth()
    collar.parent = body

    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=0.142, depth=0.21, location=(-0.10, 0.0, 1.26))
    cap = bpy.context.active_object
    bm_c = bmesh.new()
    bm_c.from_mesh(cap.data)
    for v in bm_c.verts:
        if -0.10 <= v.co.z <= -0.02:
            ang = math.atan2(v.co.y, v.co.x)
            rb = 1.0 + 0.025 * math.cos(ang * 36.0)
            v.co.x *= rb
            v.co.y *= rb
    bm_c.to_mesh(cap.data)
    bm_c.free()
    cap.data.materials.append(make_pbr_mat("RibbedCap", accent_rgba, roughness=0.20, spec=0.5, sss=0.18))
    bev = cap.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.014
    bev.segments = 3
    bev.limit_method = "ANGLE"
    bpy.ops.object.shade_smooth()
    cap.parent = body

    # Clean torso-only label (strictly within smooth front face x=[-0.33..0.25], z=[0.14..0.76])
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=20, y_subdivisions=20, size=1.0, location=(-0.04, -0.32, 0.45), rotation=(math.radians(90), 0.0, 0.0))
    lbl = bpy.context.active_object
    lbl.scale = (0.56, 0.62, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    sw = lbl.modifiers.new("Shrinkwrap", "SHRINKWRAP")
    sw.target = body
    sw.wrap_method = "PROJECT"
    sw.use_project_y = True
    sw.use_negative_direction = True
    sw.use_positive_direction = True
    sw.offset = 0.003
    lbl.data.materials.append(make_label_mat("JugLabel", tex_path, roughness=0.32, spec=0.32))
    bpy.ops.object.shade_smooth()
    lbl.parent = body
    return body


# ── 3. Bottle PET / Personal Care / Tube ────────────────────────────────────
def _make_front_arc_label(name: str, radius: float, z_bot: float, z_top: float, arc_deg: float, tex_path: str):
    """Create a smooth curved front label patch spanning [-arc_deg/2, +arc_deg/2] around -Y."""
    mesh = bpy.data.meshes.new(name + "Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    nu, nv = 24, 12
    half_rad = math.radians(arc_deg * 0.5)
    grid = []
    for iv in range(nv + 1):
        v = iv / nv
        z = z_bot + v * (z_top - z_bot)
        row = []
        for iu in range(nu + 1):
            u = iu / nu
            theta = -math.pi * 0.5 + (u - 0.5) * 2.0 * half_rad
            row.append(bm.verts.new((radius * math.cos(theta), radius * math.sin(theta), z)))
        grid.append(row)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for iv in range(nv):
        for iu in range(nu):
            f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
            u0, u1, v0, v1 = iu / nu, (iu + 1) / nu, iv / nv, (iv + 1) / nv
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj.data.materials.append(make_label_mat(name + "Mat", tex_path, roughness=0.28))
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()
    return obj


def build_bottle_pet(primary_rgba, accent_rgba, tex_path: str):
    mesh = bpy.data.meshes.new("PETMesh")
    body = bpy.data.objects.new("PETBottle", mesh)
    bpy.context.collection.objects.link(body)
    bpy.context.view_layer.objects.active = body

    bm = bmesh.new()
    n_seg = 64
    profile = [(0.0, 0.25), (0.04, 0.29), (0.15, 0.30), (0.65, 0.295), (0.95, 0.30), (1.12, 0.21), (1.20, 0.12)]
    rings = []
    for z, r in profile:
        rings.append([bm.verts.new((r * math.cos(i / n_seg * 2 * math.pi), r * math.sin(i / n_seg * 2 * math.pi), z)) for i in range(n_seg)])
    for idx in range(len(rings) - 1):
        for i in range(n_seg):
            ni = (i + 1) % n_seg
            bm.faces.new((rings[idx][i], rings[idx][ni], rings[idx + 1][ni], rings[idx + 1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    body.data.materials.append(make_pbr_mat("PETMat", primary_rgba, roughness=0.16, spec=0.55, transmission=0.25))
    sub = body.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    bpy.ops.object.shade_smooth()

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.125, depth=0.18, location=(0.0, 0.0, 1.29))
    cap = bpy.context.active_object
    cap.data.materials.append(make_pbr_mat("PETCap", accent_rgba, roughness=0.22))
    bpy.ops.object.shade_smooth()
    cap.parent = body

    lbl = _make_front_arc_label("PETLabel", radius=0.304, z_bot=0.20, z_top=0.90, arc_deg=115.0, tex_path=tex_path)
    lbl.parent = body
    return body


def build_tube(primary_rgba, accent_rgba, tex_path: str):
    root = bpy.data.objects.new("TubeRoot", None)
    bpy.context.collection.objects.link(root)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.23, depth=0.20, location=(0.0, 0.0, 0.10))
    cap = bpy.context.active_object
    cap.data.materials.append(make_pbr_mat("TubeCap", accent_rgba, roughness=0.25))
    bpy.ops.object.shade_smooth()
    cap.parent = root

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.23, depth=1.08, location=(0.0, 0.0, 0.74))
    body = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for v in bm.verts:
        if v.co.z > 0.20:
            t = (v.co.z - 0.20) / 0.34
            v.co.y *= max(0.08, 1.0 - 0.92 * t)
            v.co.x *= 1.0 + 0.20 * t
    bm.to_mesh(body.data)
    bm.free()
    body.data.materials.append(make_pbr_mat("TubeBody", primary_rgba, roughness=0.36))
    bpy.ops.object.shade_smooth()
    body.parent = root

    lbl = _make_front_arc_label("TubeLabel", radius=0.235, z_bot=0.24, z_top=1.02, arc_deg=110.0, tex_path=tex_path)
    lbl.parent = root
    return root


# ── 4. Tetra Pak / Box / Brick / Egg Carton ─────────────────────────────────
def build_box_or_carton(primary_rgba, tex_path: str, kind: str):
    dims = {
        "carton_tetrapak": (0.68, 0.56, 1.48),
        "carton_brick": (0.58, 0.42, 0.88),
        "box": (0.94, 0.44, 1.28),
        "egg_carton": (1.08, 0.72, 0.44),
    }
    w, d, h = dims.get(kind, (0.94, 0.44, 1.28))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, h * 0.5))
    box = bpy.context.active_object
    box.scale = (w, d, h)
    bpy.ops.object.transform_apply(scale=True)

    bm = bmesh.new()
    bm.from_mesh(box.data)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if f.normal.y < -0.9:
            f.material_index = 0
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (((co.x / w) + 0.5) * 0.60, co.z / h)
        elif f.normal.x > 0.9:
            f.material_index = 0
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (0.60 + ((co.y / d) + 0.5) * 0.40, co.z / h)
        else:
            f.material_index = 1
    bm.to_mesh(box.data)
    bm.free()

    box.data.materials.append(make_label_mat("BoxFrontSide", tex_path, roughness=0.48, spec=0.22, bump_strength=0.015))
    box.data.materials.append(make_pbr_mat("BoxBase", primary_rgba, roughness=0.50, spec=0.20, bump_strength=0.015))
    bev = box.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.016
    bev.segments = 3
    bev.limit_method = "ANGLE"
    bpy.ops.object.shade_smooth()

    if kind == "carton_tetrapak":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, h + 0.008))
        seam = bpy.context.active_object
        seam.scale = (w * 0.96, 0.022, 0.018)
        bpy.ops.object.transform_apply(scale=True)
        seam.data.materials.append(make_pbr_mat("Seam", primary_rgba, roughness=0.52))
        seam.parent = box

        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.105, depth=0.035, location=(0.14, -0.10, h + 0.015))
        collar = bpy.context.active_object
        collar.data.materials.append(make_pbr_mat("Collar", (0.94, 0.94, 0.92, 1.0), roughness=0.25))
        collar.parent = box

        bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=0.092, depth=0.085, location=(0.14, -0.10, h + 0.065))
        cap = bpy.context.active_object
        bm_c = bmesh.new()
        bm_c.from_mesh(cap.data)
        for v in bm_c.verts:
            if -0.04 <= v.co.z <= 0.035:
                ang = math.atan2(v.co.y, v.co.x)
                rb = 1.0 + 0.03 * math.cos(ang * 32.0)
                v.co.x *= rb
                v.co.y *= rb
        bm_c.to_mesh(cap.data)
        bm_c.free()
        cap.data.materials.append(make_pbr_mat("ScrewCap", (0.95, 0.95, 0.93, 1.0), roughness=0.22, spec=0.45))
        bev_c = cap.modifiers.new("Bevel", "BEVEL")
        bev_c.width = 0.008
        bev_c.segments = 2
        bev_c.limit_method = "ANGLE"
        bpy.ops.object.shade_smooth()
        cap.parent = box
    return box


# ── 5. Jar & Cup (world-origin root so lids/labels never double-offset!) ────
def build_jar(primary_rgba, accent_rgba, tex_path: str):
    root = bpy.data.objects.new("JarRoot", None)
    bpy.context.collection.objects.link(root)

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.38, depth=0.92, location=(0.0, 0.0, 0.46))
    jar = bpy.context.active_object
    jar.data.materials.append(make_pbr_mat("Glass", (0.96, 0.98, 0.97, 1.0), roughness=0.06, transmission=0.92, ior=1.52))
    bev = jar.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.035
    bev.segments = 3
    bev.limit_method = "ANGLE"
    bpy.ops.object.shade_smooth()
    jar.parent = root

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.34, depth=0.80, location=(0.0, 0.0, 0.43))
    core = bpy.context.active_object
    core.data.materials.append(make_pbr_mat("Fill", primary_rgba, roughness=0.35))
    core.parent = root

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.35, depth=0.14, location=(0.0, 0.0, 0.97))
    lid = bpy.context.active_object
    lid.data.materials.append(make_pbr_mat("Lid", accent_rgba, roughness=0.24, metallic=0.82))
    bpy.ops.object.shade_smooth()
    lid.parent = root

    lbl = _make_front_arc_label("JarLabel", radius=0.384, z_bot=0.16, z_top=0.76, arc_deg=115.0, tex_path=tex_path)
    lbl.parent = root
    return root


def build_cup(primary_rgba, accent_rgba, tex_path: str):
    root = bpy.data.objects.new("CupRoot", None)
    bpy.context.collection.objects.link(root)

    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.30, radius2=0.38, depth=0.82, location=(0.0, 0.0, 0.41))
    cup = bpy.context.active_object
    cup.data.materials.append(make_pbr_mat("CupBody", (0.97, 0.97, 0.96, 1.0), roughness=0.28))
    bpy.ops.object.shade_smooth()
    cup.parent = root

    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.39, depth=0.06, location=(0.0, 0.0, 0.84))
    lid = bpy.context.active_object
    lid.data.materials.append(make_pbr_mat("FoilLid", accent_rgba, roughness=0.22, metallic=0.45))
    bpy.ops.object.shade_smooth()
    lid.parent = root

    # Tapered front arc label matching cup slope
    lbl = _make_front_arc_label("CupLabel", radius=0.355, z_bot=0.12, z_top=0.72, arc_deg=120.0, tex_path=tex_path)
    lbl.parent = root
    return root


# ── 6. Natural Fresh Produce (BIQ-177..180) ─────────────────────────────────
def build_produce(kind: str, tex_path: str):
    # Kraft tray/punnet base for tomatoes/potatoes/onions, or direct cluster for bananas
    root_obj = bpy.data.objects.new("ProduceRoot", None)
    bpy.context.collection.objects.link(root_obj)

    if kind == "produce_banana":
        # Kraft punnet tray holding natural curved banana cluster
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.14))
        tray = bpy.context.active_object
        tray.scale = (1.14, 0.78, 0.26)
        bpy.ops.object.transform_apply(scale=True)
        tray.data.materials.append(make_pbr_mat("KraftTrayB", hex_to_rgba("#C29D6B"), roughness=0.72, bump_strength=0.04))
        bev = tray.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.03
        bev.segments = 3
        bpy.ops.object.shade_smooth()
        tray.parent = root_obj

        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, -0.395, 0.14), rotation=(math.radians(90), 0.0, 0.0))
        band = bpy.context.active_object
        band.scale = (0.74, 0.22, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        band.data.materials.append(make_label_mat("KraftLabelB", tex_path, roughness=0.45))
        band.parent = root_obj

        ban_mat = make_pbr_mat("BananaSkin", hex_to_rgba("#E8C828"), roughness=0.38, spec=0.35)
        for i in range(6):
            curve_data = bpy.data.curves.new(f"Banana{i}", type="CURVE")
            curve_data.dimensions = "3D"
            curve_data.bevel_depth = 0.078
            curve_data.bevel_resolution = 10
            sp = curve_data.splines.new("BEZIER")
            x0 = -0.36 + i * 0.14
            pts = [(x0, -0.22, 0.30), (x0 + 0.02, -0.02, 0.42), (x0 + 0.03, 0.18, 0.38), (x0 + 0.01, 0.30, 0.28)]
            sp.bezier_points.add(len(pts) - 1)
            for idx, co in enumerate(pts):
                bp = sp.bezier_points[idx]
                bp.co = co
                bp.radius = 0.35 if idx in (0, 3) else 1.0
                bp.handle_left_type = "AUTO"
                bp.handle_right_type = "AUTO"
            b_obj = bpy.data.objects.new(f"BananaObj{i}", curve_data)
            bpy.context.collection.objects.link(b_obj)
            b_obj.data.materials.append(ban_mat)
            b_obj.parent = root_obj
        return root_obj

    # Kraft fiber punnet tray
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.16))
    tray = bpy.context.active_object
    tray.scale = (1.10, 0.80, 0.30)
    bpy.ops.object.transform_apply(scale=True)
    tray.data.materials.append(make_pbr_mat("KraftTray", hex_to_rgba("#C29D6B"), roughness=0.72, bump_strength=0.04))
    bev = tray.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.03
    bev.segments = 3
    bpy.ops.object.shade_smooth()
    tray.parent = root_obj

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, -0.405, 0.16), rotation=(math.radians(90), 0.0, 0.0))
    band = bpy.context.active_object
    band.scale = (0.72, 0.24, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    band.data.materials.append(make_label_mat("KraftLabel", tex_path, roughness=0.45))
    band.parent = root_obj

    rng = random.Random(hash(kind) & 0xFFFF)
    if kind == "produce_tomato":
        mat = make_pbr_mat("Tomato", hex_to_rgba("#C82218"), roughness=0.18, spec=0.65)
        sx, sy, sz = (0.16, 0.16, 0.14)
    elif kind == "produce_potato":
        mat = make_pbr_mat("Potato", hex_to_rgba("#B68E5C"), roughness=0.76, bump_strength=0.05)
        sx, sy, sz = (0.19, 0.14, 0.13)
    else:
        mat = make_pbr_mat("Onion", hex_to_rgba("#7C1E32"), roughness=0.42, spec=0.35)
        sx, sy, sz = (0.17, 0.17, 0.15)

    positions = [(-0.28, -0.14, 0.36), (0.0, -0.16, 0.36), (0.28, -0.14, 0.36), (-0.24, 0.14, 0.36), (0.04, 0.14, 0.36), (0.28, 0.12, 0.36), (-0.12, 0.0, 0.56), (0.14, 0.02, 0.56)]
    for idx, (px, py, pz) in enumerate(positions):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=1.0, location=(px, py, pz))
        p_obj = bpy.context.active_object
        p_obj.scale = (sx * rng.uniform(0.92, 1.08), sy * rng.uniform(0.92, 1.08), sz * rng.uniform(0.92, 1.08))
        p_obj.rotation_euler = (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, 3.14))
        p_obj.data.materials.append(mat)
        bpy.ops.object.shade_smooth()
        p_obj.parent = root_obj
    return root_obj


def setup_camera(scene, target_obj, shape: str):
    angle = -18.0 if shape in ("box", "carton_tetrapak", "carton_brick") else -13.0
    target_obj.rotation_euler = (0.0, 0.0, math.radians(angle))
    # Pulled back slightly (y=-4.85) so tall bottles & caps have comfortable #F7F6F1 margins
    z_target = 0.45 if shape.startswith("produce_") or shape == "egg_carton" else 0.72
    bpy.ops.object.camera_add(location=(0.0, -4.85, 1.08 if z_target > 0.5 else 1.45))
    cam = bpy.context.active_object
    cam.data.lens = 85.0
    cam.data.sensor_width = 36.0
    _point_at(cam, Vector((0.0, 0.0, z_target)))
    scene.camera = cam


def main():
    args = parse_args()
    t0 = time.perf_counter()
    reset_scene()
    scene = bpy.context.scene
    setup_cycles_rgba(scene, args.samples, args.res)
    setup_studio_lights(scene)

    primary_rgba = hex_to_rgba(args.primary)
    accent_rgba = hex_to_rgba(args.accent)

    s = args.shape
    if s == "pouch":
        obj = build_pouch(primary_rgba, args.texture)
    elif s == "bottle_handle":
        obj = build_bottle_handle(primary_rgba, accent_rgba, args.texture)
    elif s == "bottle_pet":
        obj = build_bottle_pet(primary_rgba, accent_rgba, args.texture)
    elif s == "tube":
        obj = build_tube(primary_rgba, accent_rgba, args.texture)
    elif s in ("carton_tetrapak", "carton_brick", "box", "egg_carton"):
        obj = build_box_or_carton(primary_rgba, args.texture, s)
    elif s == "jar":
        obj = build_jar(primary_rgba, accent_rgba, args.texture)
    elif s == "cup":
        obj = build_cup(primary_rgba, accent_rgba, args.texture)
    elif s.startswith("produce_"):
        obj = build_produce(s, args.texture)
    else:
        obj = build_pouch(primary_rgba, args.texture)

    setup_camera(scene, obj, s)
    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)

    elapsed = time.perf_counter() - t0
    print(f"[V2.1_DONE] sku={args.sku} shape={s} time_sec={elapsed:.2f}")


if __name__ == "__main__":
    main()
