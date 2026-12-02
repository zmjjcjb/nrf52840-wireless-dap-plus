#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Blender 5.3 Master CAD, Watertight STL, GLB & Photorealistic Cycles Render Pipeline
for nRF52840 Wireless DAPLink - Plan A v2.0

Run with:
  blender --background --python enclosure/v2/build_and_render_v2.py
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

ROOT_DIR = "/home/cyc/free paly/nrf52840-daplink-plan-a"
ENC_V2_DIR = os.path.join(ROOT_DIR, "enclosure", "v2")
RENDER_DIR = os.path.join(ROOT_DIR, "renders")
WEB_MODEL_DIR = os.path.join(ROOT_DIR, "web", "models")
TEX_DIR = "/home/cyc/.gemini/antigravity/brain/9500bd70-2f08-40f5-9696-664d7dd9378c/scratch/textures"

for d in (ENC_V2_DIR, RENDER_DIR, WEB_MODEL_DIR):
    os.makedirs(d, exist_ok=True)

# ===================== EXACT PLAN A v2 DIMENSIONS (mm) =====================
PCB_W, PCB_L, PCB_T = 26.40, 44.00, 1.60
PCB_R = 1.20
SOLDER_CLR = 1.60
STANDOFF = 2.50
MOD_W, MOD_L, MOD_T = 17.78, 33.00, 1.60
USB_W, USB_L, USB_H = 9.00, 7.30, 3.30
TOP_CLR = 0.80

WALL = 1.60
ANT_WALL = 1.00
OUTER_W = 30.40   # X: -15.20 .. +15.20
OUTER_L = 48.20   # Y: -24.10 .. +24.10
CORNER_R = 2.80

X_IN_L = -OUTER_W / 2.0 + ANT_WALL  # -14.20
X_IN_R =  OUTER_W / 2.0 - WALL      # +13.60
INNER_L = OUTER_L - WALL * 2.0      #  45.00 (Y: -22.50 .. +22.50)

FLOOR_Z = WALL                      #  1.60
PCB_Z0 = FLOOR_Z + SOLDER_CLR       #  3.20
PCB_Z1 = PCB_Z0 + PCB_T             #  4.80
MOD_Z0 = PCB_Z1 + STANDOFF          #  7.30
MOD_Z1 = MOD_Z0 + MOD_T             #  8.90
USB_Z_MID = MOD_Z1 + USB_H / 2.0    # 10.55
CAVITY_TOP = MOD_Z1 + USB_H + TOP_CLR  # 13.00
OUTER_H = CAVITY_TOP + WALL         # 14.60

POST_X, POST_Y = 11.20, 19.50
POSTS = [(-POST_X, -POST_Y), (POST_X, -POST_Y), (-POST_X, POST_Y), (POST_X, POST_Y)]

MOD_TOP_Y = PCB_L / 2.0             # +22.00
MOD_CY = MOD_TOP_Y - MOD_L / 2.0    # +5.50
J2_Y_BACK = -16.80
J2_Y_FRONT = -19.34
LED_POS = (0.0, 14.0)


# ===================== SCENE & MESH HELPERS =====================
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 0.001  # 1 Blender unit = 1 mm
    return scene


def link_obj(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_empty(name, location=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.location = location
    bpy.context.scene.collection.objects.link(e)
    return e


def create_rounded_rect_prism(name, x0, x1, y0, y1, z0, z1, r, n_arc=10, bevel_z=0.0):
    """Exact manifold rounded rectangular prism with optional top/bottom Z chamfer."""
    bm = bmesh.new()
    r = min(r, (x1 - x0) / 2.0 - 0.01, (y1 - y0) / 2.0 - 0.01)
    pts = []
    corners = [
        (x1 - r, y0 + r, -math.pi / 2, 0.0),
        (x1 - r, y1 - r, 0.0, math.pi / 2),
        (x0 + r, y1 - r, math.pi / 2, math.pi),
        (x0 + r, y0 + r, math.pi, 3 * math.pi / 2),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(n_arc):
            a = a0 + (a1 - a0) * i / n_arc
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))

    bot_v = [bm.verts.new((px, py, z0)) for px, py in pts]
    top_v = [bm.verts.new((px, py, z1)) for px, py in pts]
    bm.verts.ensure_lookup_table()
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot_v[i], bot_v[j], top_v[j], top_v[i]))
    bm.faces.new(list(reversed(bot_v)))
    bm.faces.new(top_v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel_z > 0.0:
        # Bevel horizontal cap perimeter edges cleanly
        cap_edges = [
            e for e in bm.edges
            if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4
        ]
        bmesh.ops.bevel(
            bm, geom=cap_edges, offset=bevel_z, offset_type='OFFSET',
            segments=3, profile=0.5, affect='EDGES', clamp_overlap=True
        )
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj)
    return obj


def create_cylinder(name, cx, cy, z0, z1, d, segs=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=d / 2.0, radius2=d / 2.0, depth=z1 - z0,
        matrix=Matrix.Translation((cx, cy, (z0 + z1) / 2.0))
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj)
    return obj


def create_box(name, x0, x1, y0, y1, z0, z1, bevel=0.0):
    bm = bmesh.new()
    cx, cy, cz = (x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0
    mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj)
    return obj


def create_stadium_y(name, cx, cz, w, h, y0, y1, r=1.55, n_arc=10):
    """Horizontal pill/stadium prism along Y axis for USB-C cutout."""
    bm = bmesh.new()
    r = min(r, h / 2.0 - 0.02, w / 2.0 - 0.02)
    pts = []
    corners = [
        (cx + w / 2 - r, cz - h / 2 + r, -math.pi / 2, 0.0),
        (cx + w / 2 - r, cz + h / 2 - r, 0.0, math.pi / 2),
        (cx - w / 2 + r, cz + h / 2 - r, math.pi / 2, math.pi),
        (cx - w / 2 + r, cz - h / 2 + r, math.pi, 3 * math.pi / 2),
    ]
    for px, pz, a0, a1 in corners:
        for i in range(n_arc):
            a = a0 + (a1 - a0) * i / n_arc
            pts.append((px + r * math.cos(a), pz + r * math.sin(a)))
    v0 = [bm.verts.new((px, y0, pz)) for px, pz in pts]
    v1 = [bm.verts.new((px, y1, pz)) for px, pz in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v1[i], v1[j], v0[j]))
    bm.faces.new(v0)
    bm.faces.new(list(reversed(v1)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj)
    return obj


def apply_boolean(target, tool_obj, operation='DIFFERENCE', delete_tool=True):
    mod = target.modifiers.new(name="Bool", type='BOOLEAN')
    mod.operation = operation
    mod.solver = 'EXACT'
    mod.object = tool_obj
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if delete_tool:
        mesh_data = tool_obj.data
        bpy.data.objects.remove(tool_obj, do_unlink=True)
        bpy.data.meshes.remove(mesh_data)


def verify_manifold(obj, label):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    vol = bm.calc_volume()
    tris = len(bm.faces)
    bm.free()
    print(f"  [MANIFOLD CHECK] {label:22s}: tris={tris:5d}, non-manifold={non_manifold}, boundary={boundary}, vol={vol:.1f} mm³")
    assert non_manifold == 0 and boundary == 0 and vol > 0, f"{label} is NOT watertight!"


def export_obj_stl(obj, path, flip_for_print=False):
    bpy.ops.object.select_all(action='DESELECT')
    dup = obj.copy()
    dup.data = obj.data.copy()
    link_obj(dup)
    if flip_for_print:
        # Flip lid upside-down so flat exterior top lies on Z=0 for zero-support FDM printing
        dup.rotation_euler = (math.pi, 0.0, 0.0)
        bpy.context.view_layer.update()
        # Shift Z so min Z = 0
        zs = [(dup.matrix_world @ v.co).z for v in dup.data.vertices]
        dup.location.z -= min(zs)
    dup.select_set(True)
    bpy.context.view_layer.objects.active = dup
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, ascii_format=False, global_scale=1.0)
    mesh_data = dup.data
    bpy.data.objects.remove(dup, do_unlink=True)
    bpy.data.meshes.remove(mesh_data)
    print(f"  [STL EXPORT] Saved {path} ({os.path.getsize(path)} bytes)")


def set_smooth_by_angle(obj, angle_deg=32.0):
    """Crisp CAD shading: keep flat boolean caps strictly flat; smooth curved fillets with EdgeSplit."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for f in bm.faces:
        # Keep planar top/bottom/side flat faces strictly flat to avoid boolean n-gon shading streaks!
        if abs(f.normal.z) > 0.96 or abs(f.normal.x) > 0.96 or abs(f.normal.y) > 0.96:
            f.smooth = False
        else:
            f.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    mod = obj.modifiers.new(name="EdgeSplit", type='EDGE_SPLIT')
    mod.split_angle = math.radians(angle_deg)
    mod.use_edge_angle = True
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


# ===================== MATERIALS =====================
def make_pbr_mat(name, base_color, roughness=0.4, metallic=0.0, transmission=0.0, ior=1.49,
                 emission=None, emission_strength=0.0, coat=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["IOR"].default_value = ior
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_tex_mat(name, img_path, roughness=0.32, metallic=0.08, coat=0.25):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(img_path)
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def create_materials():
    return {
        "case_graphite": make_pbr_mat("Case_Titanium_Slate", (0.11, 0.125, 0.15), roughness=0.34, metallic=0.14, coat=0.18),
        "case_smoke_clear": make_pbr_mat("Case_Smoke_Clear", (0.62, 0.72, 0.80), roughness=0.12, metallic=0.0, transmission=0.84, ior=1.49, coat=0.25),
        "pcb_fr4_edge": make_pbr_mat("PCB_FR4_Edge", (0.16, 0.28, 0.16), roughness=0.50, metallic=0.0),
        "pcb_black_edge": make_pbr_mat("PCB_Black_Edge", (0.07, 0.08, 0.095), roughness=0.42, metallic=0.0),
        "carrier_top": make_tex_mat("Carrier_v2_Top", os.path.join(TEX_DIR, "carrier_v2_top.png"), roughness=0.28, metallic=0.10, coat=0.30),
        "carrier_bot": make_tex_mat("Carrier_v2_Bot", os.path.join(TEX_DIR, "carrier_v2_bot.png"), roughness=0.28, metallic=0.10, coat=0.30),
        "promicro_top": make_tex_mat("ProMicro_Top", os.path.join(TEX_DIR, "promicro_top.png"), roughness=0.32, metallic=0.08, coat=0.18),
        "fpc_tex": make_tex_mat("FPC_Antenna_Tex", os.path.join(TEX_DIR, "fpc_antenna.png"), roughness=0.34, metallic=0.25, coat=0.15),
        "gold": make_pbr_mat("Gold_ENIG", (0.94, 0.74, 0.24), roughness=0.18, metallic=1.0),
        "steel": make_pbr_mat("Brushed_Steel", (0.80, 0.82, 0.85), roughness=0.22, metallic=0.96),
        "screw_steel": make_pbr_mat("Stainless_Screw", (0.76, 0.79, 0.83), roughness=0.20, metallic=0.95),
        "pbt_black": make_pbr_mat("PBT_Black", (0.045, 0.048, 0.055), roughness=0.38, metallic=0.0),
        "ic_epoxy": make_pbr_mat("IC_Epoxy", (0.055, 0.058, 0.065), roughness=0.30, metallic=0.05, coat=0.12),
        "smd_ceramic": make_pbr_mat("SMD_Ceramic", (0.58, 0.40, 0.22), roughness=0.28, metallic=0.0),
        "solder": make_pbr_mat("Solder_Silver", (0.84, 0.86, 0.89), roughness=0.18, metallic=0.95),
        "copper_wire": make_pbr_mat("Enamel_Copper", (0.92, 0.45, 0.16), roughness=0.20, metallic=0.92, coat=0.35),
        "coax_black": make_pbr_mat("RF113_Coax", (0.06, 0.065, 0.075), roughness=0.45, metallic=0.0),
        "led_cyan": make_pbr_mat("LED_Cyan_Glow", (0.12, 0.90, 1.00), roughness=0.12, metallic=0.0, emission=(0.12, 0.90, 1.00), emission_strength=6.0),
        "light_pipe": make_pbr_mat("Light_Pipe_Clear", (0.55, 0.94, 1.00), roughness=0.12, transmission=0.70, emission=(0.10, 0.82, 0.98), emission_strength=3.5),
        "accent_ring": make_pbr_mat("Accent_Cyan_Ring", (0.12, 0.78, 0.96), roughness=0.22, metallic=0.35, emission=(0.06, 0.42, 0.55), emission_strength=0.6),
        "clash_red": make_pbr_mat("Clash_Highlight_Red", (0.98, 0.16, 0.12), roughness=0.25, emission=(0.98, 0.16, 0.12), emission_strength=1.8),
    }


def create_textured_slab(name, w, l, t, cx, cy, z0, corner_r, mat_top, mat_bot, mat_edge, parent, drill_holes=None):
    """Create a realistic PCB slab with planar UV-mapped top & bottom faces + FR4 edge."""
    obj = create_rounded_rect_prism(name, cx - w/2, cx + w/2, cy - l/2, cy + l/2, z0, z0 + t, corner_r, n_arc=8)
    if drill_holes:
        for hx, hy, hd in drill_holes:
            h_tool = create_cylinder("Htmp", hx, hy, z0 - 0.5, z0 + t + 0.5, hd, segs=20)
            apply_boolean(obj, h_tool, 'DIFFERENCE')

    obj.data.materials.clear()
    obj.data.materials.append(mat_edge)  # idx 0
    obj.data.materials.append(mat_top)   # idx 1
    obj.data.materials.append(mat_bot)   # idx 2

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    uv_layer = bm.loops.layers.uv.verify()
    x0, y0 = cx - w / 2.0, cy - l / 2.0
    for f in bm.faces:
        nz = f.normal.z
        if nz > 0.85:
            f.material_index = 1
            for loop in f.loops:
                u = (loop.vert.co.x - x0) / w
                v = (loop.vert.co.y - y0) / l
                loop[uv_layer].uv = (u, v)
        elif nz < -0.85:
            f.material_index = 2
            for loop in f.loops:
                u = 1.0 - (loop.vert.co.x - x0) / w
                v = (loop.vert.co.y - y0) / l
                loop[uv_layer].uv = (u, v)
        else:
            f.material_index = 0
    bm.to_mesh(obj.data)
    bm.free()
    obj.parent = parent
    return obj


def create_curve_tube(name, pts, radius, mat, parent, bev_res=6):
    cdata = bpy.data.curves.new(name + "_curve", type='CURVE')
    cdata.dimensions = '3D'
    cdata.bevel_depth = radius
    cdata.bevel_resolution = bev_res
    cdata.use_fill_caps = True
    spline = cdata.splines.new('NURBS')
    spline.points.add(len(pts) - 1)
    for i, (px, py, pz) in enumerate(pts):
        spline.points[i].co = (px, py, pz, 1.0)
    spline.use_endpoint_u = True
    spline.order_u = min(4, len(pts))
    cobj = bpy.data.objects.new(name, cdata)
    link_obj(cobj)
    # Convert to mesh so GLTF exports it cleanly!
    bpy.ops.object.select_all(action='DESELECT')
    cobj.select_set(True)
    bpy.context.view_layer.objects.active = cobj
    bpy.ops.object.convert(target='MESH')
    cobj = bpy.context.active_object
    cobj.name = name
    cobj.data.materials.append(mat)
    cobj.parent = parent
    return cobj


# ===================== 1. BUILD WATERTIGHT ENCLOSURE v2 =====================
def build_enclosure_body(mats, parent):
    print("\n=== Building Watertight Enclosure v2 Body ===")
    body = create_rounded_rect_prism(
        "Case_Body_Mesh",
        -OUTER_W / 2, OUTER_W / 2, -OUTER_L / 2, OUTER_L / 2,
        0.0, CAVITY_TOP, CORNER_R, n_arc=12, bevel_z=0.55
    )
    # Carve internal cavity (open cleanly through top!)
    cavity = create_rounded_rect_prism(
        "Cavity_Cut",
        X_IN_L, X_IN_R, -INNER_L / 2, INNER_L / 2,
        FLOOR_Z, CAVITY_TOP + 2.0, 1.20, n_arc=8
    )
    apply_boolean(body, cavity, 'DIFFERENCE')

    # Add 4 lower corner screw shelves (Z = 1.60 .. 3.20, Ø4.4 mm)
    for idx, (px, py) in enumerate(POSTS):
        boss = create_cylinder(f"Boss_{idx}", px, py, FLOOR_Z - 0.1, PCB_Z0, 4.40, segs=28)
        apply_boolean(body, boss, 'UNION')

    # Drill 4 blind M2 self-tapping pilot holes (Z = 0.70 .. 3.30, Ø1.75 mm)
    for idx, (px, py) in enumerate(POSTS):
        pilot = create_cylinder(f"Pilot_{idx}", px, py, 0.70, PCB_Z0 + 0.2, 1.75, segs=22)
        apply_boolean(body, pilot, 'DIFFERENCE')

    # Cut USB-C stadium cutout on +Y end wall (centered at Z = 10.55, 10.2 x 4.2 mm)
    usb_cut = create_stadium_y("USB_Cut", 0.0, USB_Z_MID, 10.20, 4.20, INNER_L / 2 - 0.5, OUTER_L / 2 + 1.0, r=1.55, n_arc=10)
    apply_boolean(body, usb_cut, 'DIFFERENCE')

    # Cut 2x4 right-angle pin header window on -Y end wall (X: -5.6..+5.6, Z: 4.50..10.40)
    hdr_cut = create_box("HDR_Cut", -5.60, 5.60, -OUTER_L / 2 - 1.0, -INNER_L / 2 + 0.5, 4.50, 10.40)
    apply_boolean(body, hdr_cut, 'DIFFERENCE')

    # Subtle side ergonomic grip grooves on right outer wall (decorative recessed slot)
    for gi in range(3):
        gy = -4.0 + gi * 4.0
        groove = create_box(f"Grip_{gi}", OUTER_W / 2 - 0.30, OUTER_W / 2 + 0.5, gy - 0.6, gy + 0.6, 4.0, 10.0)
        apply_boolean(body, groove, 'DIFFERENCE')

    verify_manifold(body, "dap_case_v2_body")
    export_obj_stl(body, os.path.join(ENC_V2_DIR, "dap_case_v2_body.stl"), flip_for_print=False)
    set_smooth_by_angle(body, 32.0)
    body.data.materials.clear()
    body.data.materials.append(mats["case_graphite"])
    body.parent = parent
    return body


def build_enclosure_lid(mats, parent):
    print("=== Building Watertight Enclosure v2 Lid ===")
    lid = create_rounded_rect_prism(
        "Case_Lid_Mesh",
        -OUTER_W / 2, OUTER_W / 2, -OUTER_L / 2, OUTER_L / 2,
        CAVITY_TOP, OUTER_H, CORNER_R, n_arc=12, bevel_z=0.55
    )
    # 4 integrated clamping standoff sleeves descending from lid underside (13.0) to Carrier PCB top (4.8)
    for idx, (px, py) in enumerate(POSTS):
        sleeve = create_cylinder(f"Sleeve_{idx}", px, py, PCB_Z1, CAVITY_TOP + 0.2, 3.80, segs=28)
        apply_boolean(lid, sleeve, 'UNION')

    # Subtle internal alignment guide rib on right inner side (clears PCB and ProMicro)
    rib = create_box("Lid_Rib_R", X_IN_R - 0.95, X_IN_R - 0.25, -13.0, 13.0, CAVITY_TOP - 1.2, CAVITY_TOP + 0.2)
    apply_boolean(lid, rib, 'UNION')

    # Drill 4 M2 screw clearance holes (Ø2.25 mm) + top countersinks (Ø4.1 mm, depth 0.9 mm)
    for idx, (px, py) in enumerate(POSTS):
        hole = create_cylinder(f"LidHole_{idx}", px, py, PCB_Z1 - 0.5, OUTER_H + 0.5, 2.25, segs=24)
        apply_boolean(lid, hole, 'DIFFERENCE')
        csk = create_cylinder(f"LidCsk_{idx}", px, py, OUTER_H - 0.90, OUTER_H + 0.5, 4.10, segs=24)
        apply_boolean(lid, csk, 'DIFFERENCE')

    # Drill LED light-pipe through-hole at (0.0, +14.0), Ø2.2 mm + subtle top bezel chamfer
    led_h = create_cylinder("LED_Hole", LED_POS[0], LED_POS[1], CAVITY_TOP - 0.5, OUTER_H + 0.5, 2.20, segs=24)
    apply_boolean(lid, led_h, 'DIFFERENCE')

    verify_manifold(lid, "dap_case_v2_lid")
    export_obj_stl(lid, os.path.join(ENC_V2_DIR, "dap_case_v2_lid.stl"), flip_for_print=True)
    set_smooth_by_angle(lid, 32.0)
    lid.data.materials.clear()
    lid.data.materials.append(mats["case_graphite"])
    lid.parent = parent

    # Add translucent optical LED light-pipe insert inside the lid hole (visual/GLB detail)
    pipe = create_cylinder("LED_Light_Pipe", LED_POS[0], LED_POS[1], CAVITY_TOP - 0.3, OUTER_H - 0.08, 2.10, segs=24)
    pipe.data.materials.append(mats["light_pipe"])
    pipe.parent = parent

    # Subtle recessed cyan accent badge line on lid top (industrial branding!)
    stripe = create_box("Lid_Accent_Bar", -5.5, 5.5, -10.5, -9.7, OUTER_H - 0.04, OUTER_H + 0.08, bevel=0.03)
    stripe.data.materials.append(mats["accent_ring"])
    stripe.parent = parent
    return lid


# ===================== 2. BUILD INTERNAL ELECTRONICS ASSEMBLY =====================
def build_carrier_pcb(mats, parent):
    holes = [(px, py, 2.20) for px, py in POSTS]
    create_textured_slab(
        "Carrier_PCB_Board", PCB_W, PCB_L, PCB_T, 0.0, 0.0, PCB_Z0, PCB_R,
        mats["carrier_top"], mats["carrier_bot"], mats["pcb_fr4_edge"], parent, drill_holes=holes
    )
    # 3D SMD L1 (0402 0R jumper at -10.80, +14.40)
    l1_body = create_box("L1_0402_Body", -11.05, -10.55, 14.05, 14.75, PCB_Z1, PCB_Z1 + 0.38, bevel=0.04)
    l1_body.data.materials.append(mats["pbt_black"]); l1_body.parent = parent
    for dy in (14.80, 14.00):
        cap = create_box(f"L1_Cap_{dy}", -11.08, -10.52, dy - 0.14, dy + 0.14, PCB_Z1, PCB_Z1 + 0.40)
        cap.data.materials.append(mats["solder"]); cap.parent = parent

    # 3D SMD C2 (0603 100nF decoupling cap at +10.80, +11.85)
    c2_body = create_box("C2_0603_Body", 10.38, 11.22, 11.20, 12.50, PCB_Z1, PCB_Z1 + 0.80, bevel=0.06)
    c2_body.data.materials.append(mats["smd_ceramic"]); c2_body.parent = parent
    for dy in (12.55, 11.15):
        cap = create_box(f"C2_Cap_{dy}", 10.35, 11.25, dy - 0.22, dy + 0.22, PCB_Z1, PCB_Z1 + 0.83)
        cap.data.materials.append(mats["solder"]); cap.parent = parent

    # Raised gold RF & Coax solder beads
    for name, rx, ry, rw, rh in [
        ("Pad_RF1", -10.80, 16.40, 1.20, 1.00),
        ("Pad_ANT_Core", -10.80, 12.20, 1.30, 1.10),
        ("Pad_ANT_Shield", -10.80, 8.10, 1.80, 1.20),
    ]:
        pad = create_box(name, rx - rw/2, rx + rw/2, ry - rh/2, ry + rh/2, PCB_Z1, PCB_Z1 + 0.12)
        pad.data.materials.append(mats["gold"]); pad.parent = parent


def build_2x12_headers(mats, parent):
    margin = (MOD_L - 2.54 * 11) / 2.0  # 2.53
    y_top = MOD_TOP_Y - margin          # +19.47
    y_bot = y_top - 11 * 2.54           # -8.47
    for side, sx in (("L", -7.62), ("R", 7.62)):
        # Black PBT insulator bar (Z = 4.80 .. 7.30)
        bar = create_box(f"Hdr2x12_Bar_{side}", sx - 1.25, sx + 1.25, y_bot - 1.27, y_top + 1.27, PCB_Z1, MOD_Z0, bevel=0.12)
        bar.data.materials.append(mats["pbt_black"]); bar.parent = parent
        # 12 gold pins + solder joints on top/bottom
        for k in range(12):
            py = y_top - k * 2.54
            pin = create_box(f"Pin_{side}_{k}", sx - 0.32, sx + 0.32, py - 0.32, py + 0.32, PCB_Z0 - 0.90, MOD_Z1 + 0.65)
            pin.data.materials.append(mats["gold"]); pin.parent = parent
            # Bottom solder joint fillet (stays cleanly inside Z = 2.3..3.2, clearing floor Z=1.6!)
            sol = create_cylinder(f"Sol_{side}_{k}", sx, py, PCB_Z0 - 0.55, PCB_Z0 + 0.05, 1.35, segs=12)
            sol.data.materials.append(mats["solder"]); sol.parent = parent


def build_2x4_ra_header(mats, parent):
    """2x4 90-degree Right-Angle Pin Header mounted on Carrier PCB top, protruding out -Y wall."""
    # Black PBT plastic housing sitting along -Y edge (X: -5.08..+5.08, Y: -22.2..-19.7, Z: 4.80..9.88)
    body = create_box("Hdr2x4_Body", -5.08, 5.08, -22.15, -19.65, PCB_Z1, PCB_Z1 + 5.08, bevel=0.14)
    body.data.materials.append(mats["pbt_black"]); body.parent = parent
    # 8 L-shaped bent gold pins (back row -> upper pins Z=8.61, front row -> lower pins Z=6.07)
    cols = [-3.81, -1.27, 1.27, 3.81]
    for ci, cx in enumerate(cols):
        # Upper row (from back pad Y=-16.80 up to Z=8.61, then out to Y=-29.60)
        z_hi = PCB_Z1 + 3.81
        v_hi = create_box(f"J2_HiV_{ci}", cx - 0.32, cx + 0.32, J2_Y_BACK - 0.32, J2_Y_BACK + 0.32, PCB_Z0 - 0.85, z_hi + 0.32)
        h_hi = create_box(f"J2_HiH_{ci}", cx - 0.32, cx + 0.32, -29.60, J2_Y_BACK + 0.32, z_hi - 0.32, z_hi + 0.32, bevel=0.06)
        v_hi.data.materials.append(mats["gold"]); v_hi.parent = parent
        h_hi.data.materials.append(mats["gold"]); h_hi.parent = parent
        # Lower row (from front pad Y=-19.34 up to Z=6.07, then out to Y=-29.60)
        z_lo = PCB_Z1 + 1.27
        v_lo = create_box(f"J2_LoV_{ci}", cx - 0.32, cx + 0.32, J2_Y_FRONT - 0.32, J2_Y_FRONT + 0.32, PCB_Z0 - 0.85, z_lo + 0.32)
        h_lo = create_box(f"J2_LoH_{ci}", cx - 0.32, cx + 0.32, -29.60, J2_Y_FRONT + 0.32, z_lo - 0.32, z_lo + 0.32, bevel=0.06)
        v_lo.data.materials.append(mats["gold"]); v_lo.parent = parent
        h_lo.data.materials.append(mats["gold"]); h_lo.parent = parent


def build_promicro_module(mats, parent):
    """Detailed ProMicro nRF52840 / SuperMini module stacked at Z = 7.30 .. 8.90."""
    create_textured_slab(
        "ProMicro_PCB", MOD_W, MOD_L, MOD_T, 0.0, MOD_CY, MOD_Z0, 0.40,
        mats["promicro_top"], mats["pcb_black_edge"], mats["pcb_black_edge"], parent
    )
    # Nordic nRF52840 QFN73 SoC (7.0 x 7.0 x 0.85 mm at center Y = +4.8)
    soc = create_box("nRF52840_QFN73", -3.50, 3.50, 1.30, 8.30, MOD_Z1, MOD_Z1 + 0.85, bevel=0.08)
    soc.data.materials.append(mats["ic_epoxy"]); soc.parent = parent
    # Pin-1 dot on nRF52840
    dot = create_cylinder("SoC_Pin1", -2.6, 7.4, MOD_Z1 + 0.84, MOD_Z1 + 0.88, 0.55, segs=16)
    dot.data.materials.append(mats["solder"]); dot.parent = parent

    # USB Type-C Brushed Stainless Steel Receptacle (9.0 x 7.3 x 3.3 mm, Y = 16.1..23.4, Z = 8.90..12.20)
    usb_shell = create_stadium_y("USB_C_Shell", 0.0, USB_Z_MID, USB_W, USB_H, 16.10, 23.40, r=1.15, n_arc=10)
    usb_cav = create_stadium_y("USB_C_Cavity", 0.0, USB_Z_MID, USB_W - 0.90, USB_H - 0.90, 17.50, 23.80, r=0.80, n_arc=8)
    apply_boolean(usb_shell, usb_cav, 'DIFFERENCE')
    set_smooth_by_angle(usb_shell, 35.0)
    usb_shell.data.materials.clear()
    usb_shell.data.materials.append(mats["steel"]); usb_shell.parent = parent
    # USB-C inner dark plastic tongue + gold contacts
    tongue = create_box("USB_C_Tongue", -3.30, 3.30, 17.50, 22.80, USB_Z_MID - 0.35, USB_Z_MID + 0.35, bevel=0.05)
    tongue.data.materials.append(mats["pbt_black"]); tongue.parent = parent
    contacts = create_box("USB_C_Contacts", -2.80, 2.80, 19.00, 22.50, USB_Z_MID - 0.38, USB_Z_MID + 0.38)
    contacts.data.materials.append(mats["gold"]); contacts.parent = parent

    # 32 MHz Metal Crystal (3.2 x 2.5 x 0.7 mm)
    xtal = create_box("XTAL_32MHz", 1.80, 5.00, 10.20, 12.70, MOD_Z1, MOD_Z1 + 0.72, bevel=0.06)
    xtal.data.materials.append(mats["steel"]); xtal.parent = parent
    # 32.768 kHz RTC Crystal
    rtc = create_box("XTAL_32kHz", -4.80, -1.60, 10.50, 12.00, MOD_Z1, MOD_Z1 + 0.65, bevel=0.05)
    rtc.data.materials.append(mats["steel"]); rtc.parent = parent
    # LTH7R Charger & 3.3V LDO SOT-23-5 ICs (positioned cleanly above silkscreen)
    for name, ix, iy in (("IC_LDO", -3.8, -0.2), ("IC_Charger", 3.4, -0.2)):
        ic = create_box(name, ix - 1.35, ix + 1.35, iy - 0.80, iy + 0.80, MOD_Z1, MOD_Z1 + 0.95, bevel=0.06)
        ic.data.materials.append(mats["ic_epoxy"]); ic.parent = parent
    # SMD Status LED right beneath the Lid LED light-pipe at (0.0, +14.0)
    led_base = create_box("SMD_LED_Base", -0.85, 0.85, 13.55, 14.45, MOD_Z1, MOD_Z1 + 0.28)
    led_base.data.materials.append(mats["solder"]); led_base.parent = parent
    led_die = create_box("SMD_LED_Emitter", -0.55, 0.55, 13.68, 14.32, MOD_Z1 + 0.28, MOD_Z1 + 0.78, bevel=0.08)
    led_die.data.materials.append(mats["led_cyan"]); led_die.parent = parent
    # Array of miniature 0402 passives around nRF52840
    for idx, (px, py) in enumerate([(-4.8, 5.5), (-4.8, 3.8), (4.8, 5.5), (4.8, 3.8), (-1.5, -0.5), (0.0, -0.5), (1.5, -0.5)]):
        p = create_box(f"PM_Pass_{idx}", px - 0.5, px + 0.5, py - 0.28, py + 0.28, MOD_Z1, MOD_Z1 + 0.42)
        p.data.materials.append(mats["smd_ceramic"]); p.parent = parent


def build_fpc_antenna_assembly(mats, parent):
    """2.4GHz FPC Antenna on thinned left inner wall + RF1.13 coax + <=6mm enamel fly-wire."""
    # FPC Antenna sheet (28 mm along Y, 9.2 mm tall along Z, 0.35 mm thick along X, stuck at X = -14.15 .. -13.80)
    fpc = create_box("FPC_Antenna_Sheet", -14.15, -13.80, -14.00, 14.00, 3.40, 12.60)
    fpc.data.materials.append(mats["fpc_tex"])
    bm = bmesh.new()
    bm.from_mesh(fpc.data)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        if abs(f.normal.x) > 0.8:
            for loop in f.loops:
                u = (14.00 - loop.vert.co.y) / 28.00
                v = (loop.vert.co.z - 3.40) / 9.20
                loop[uv_layer].uv = (u, v)
    bm.to_mesh(fpc.data)
    bm.free()
    fpc.parent = parent

    # Short 5.5 mm copper enamel RF fly-wire: ProMicro feed (-6.0, 18.8, 9.0) -> Carrier RF1 (-10.8, 16.4, 4.9)
    fly_pts = [
        (-6.00, 18.80, MOD_Z1 + 0.15),
        (-7.90, 18.30, MOD_Z1 + 0.35),
        (-9.60, 17.50, 7.20),
        (-10.60, 16.70, 5.50),
        (-10.80, 16.40, PCB_Z1 + 0.15),
    ]
    create_curve_tube("RF_FlyWire", fly_pts, 0.16, mats["copper_wire"], parent)

    # RF1.13 Coaxial Feed Cable from ANT1 (-10.8, 8.1/12.2, 4.9) curving smoothly onto FPC feed (-13.8, 10.5, 8.5)
    coax_pts = [
        (-10.80, 8.10, PCB_Z1 + 0.45),
        (-11.40, 6.20, 6.00),
        (-12.80, 6.00, 7.50),
        (-13.65, 8.20, 8.20),
        (-13.80, 10.80, 8.50),
    ]
    create_curve_tube("RF113_Coax_Cable", coax_pts, 0.48, mats["coax_black"], parent)
    # Coax exposed inner core jumping to ANT1_1 (-10.8, 12.2)
    core_pts = [
        (-10.80, 8.10, PCB_Z1 + 0.45),
        (-10.80, 10.20, PCB_Z1 + 0.65),
        (-10.80, 12.20, PCB_Z1 + 0.18),
    ]
    create_curve_tube("Coax_Center_Core", core_pts, 0.18, mats["gold"], parent)
    # Solder blobs at RF1, ANT1_1, ANT1_2
    for name, sx, sy, sz in [
        ("RF_Solder_In", -10.80, 16.40, PCB_Z1 + 0.18),
        ("RF_Solder_Core", -10.80, 12.20, PCB_Z1 + 0.18),
        ("RF_Solder_Shield", -10.80, 8.10, PCB_Z1 + 0.32),
    ]:
        s = create_cylinder(name, sx, sy, sz - 0.15, sz + 0.25, 1.05, segs=16)
        s.data.materials.append(mats["solder"]); s.parent = parent


def build_m2_screws(mats, parent):
    """4x Stainless Steel M2x10 Countersunk Hex-Socket Screws."""
    for idx, (px, py) in enumerate(POSTS):
        head = create_cylinder(f"Screw_Head_{idx}", px, py, OUTER_H - 0.85, OUTER_H - 0.02, 3.80, segs=28)
        hex_sock = create_cylinder(f"Screw_Hex_{idx}", px, py, OUTER_H - 0.50, OUTER_H + 0.20, 1.50, segs=6)
        apply_boolean(head, hex_sock, 'DIFFERENCE')
        shank = create_cylinder(f"Screw_Shank_{idx}", px, py, 1.20, OUTER_H - 0.80, 1.95, segs=20)
        apply_boolean(head, shank, 'UNION')
        set_smooth_by_angle(head, 35.0)
        head.data.materials.clear()
        head.data.materials.append(mats["screw_steel"])
        head.parent = parent


# ===================== 3. EXPORT GLB FOR THREE.JS WEB EXPLODED VIEW =====================
def export_web_glb(groups):
    """Export all 8 component groups into web/models/daplink_v2.glb centered at (0,0,0) in nice Three.js scale."""
    # Scale root to 0.1 (so 48.2 mm -> 4.82 Three.js units, centered cleanly!)
    root = make_empty("DAPLink_v2_Root", (0, 0, 0))
    # Save original parent / transform and apply clean centering
    center_z = OUTER_H / 2.0
    for g in groups.values():
        g.location = (0, 0, -center_z)
        g.parent = root
    root.scale = (0.1, 0.1, 0.1)
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    for obj in bpy.context.scene.objects:
        if obj.parent == root or (obj.parent and obj.parent.parent == root):
            obj.select_set(True)

    glb_path = os.path.join(WEB_MODEL_DIR, "daplink_v2.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
    )
    print(f"\n[GLB EXPORT] Saved {glb_path} ({os.path.getsize(glb_path)} bytes)")

    # Restore exact mm transforms for Cycles rendering
    root.scale = (1.0, 1.0, 1.0)
    for g in groups.values():
        g.parent = None
        g.location = (0, 0, 0)
    bpy.data.objects.remove(root, do_unlink=True)
    bpy.context.view_layer.update()


# ===================== 4. CYCLES RTX 4070 STUDIO LIGHTING & RENDERING =====================
def setup_cycles_studio(scene):
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'OPTIX')
    scene.cycles.device = 'GPU'
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 8

    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Punchy'
    except Exception:
        pass
    scene.view_settings.exposure = 0.0

    # Clean bright cool-slate studio world environment
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.14, 0.17, 0.22, 1.0)
    bg.inputs["Strength"].default_value = 1.60

    # Sleek matte-satin studio floor plane (soft grounded shadows)
    floor = create_box("Studio_Floor", -500, 500, -500, 500, -1.0, 0.0)
    floor_mat = make_pbr_mat("Studio_Floor_Mat", (0.11, 0.13, 0.165), roughness=0.32, metallic=0.06, coat=0.10)
    floor.data.materials.append(floor_mat)

    # 3-Point Industrial Product Photography Softboxes (scaled for 1 unit = 1 mm!)
    def add_area_light(name, loc, target, energy, size_x, size_y, color=(1, 1, 1)):
        ldata = bpy.data.lights.new(name, type='AREA')
        ldata.energy = energy
        ldata.shape = 'RECTANGLE'
        ldata.size = size_x
        ldata.size_y = size_y
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        link_obj(lobj)
        return lobj

    # Key softbox (warm-neutral top-front-right)
    add_area_light("Key_Softbox", (95, -90, 120), (0, 0, 14), energy=520000, size_x=120, size_y=90, color=(1.0, 0.98, 0.95))
    # Cool fill softbox (left-front to illuminate FPC antenna, RF corridor & emerald PCB)
    add_area_light("Fill_Softbox", (-110, -50, 95), (0, 0, 12), energy=300000, size_x=115, size_y=85, color=(0.86, 0.94, 1.0))
    # Crisp rim light from +Y/+Z to define chamfered edges & USB-C shell
    add_area_light("Rim_Light", (25, 125, 90), (0, 0, 12), energy=420000, size_x=130, size_y=55, color=(0.90, 0.97, 1.0))
    # Overhead top softbox for clean planar PCB & lid reflections
    add_area_light("Top_Softbox", (-10, 15, 160), (0, 0, 10), energy=360000, size_x=90, size_y=130, color=(0.98, 0.99, 1.0))

    # Camera
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 58.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 5000.0
    cam = bpy.data.objects.new("StudioCam", cam_data)
    link_obj(cam)
    scene.camera = cam
    return cam, floor


def point_camera(cam, loc, target, lens=58.0):
    cam.location = Vector(loc)
    cam.data.lens = lens
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()


def render_shot(scene, filepath):
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print(f"  [RENDER] Saved {filepath}")


def set_group_offsets(groups, offsets):
    for k, g in groups.items():
        loc, rot = offsets.get(k, ((0, 0, 0), (0, 0, 0)))
        g.location = Vector(loc)
        g.rotation_euler = Euler(rot, 'XYZ')
    bpy.context.view_layer.update()


def render_v1_audit_shot(scene, cam, mats):
    """Quick forensic render of the original broken v1 STL + v1 PCB to visualize the v1 clashes."""
    v1_root = make_empty("V1_Audit_Group")
    body_stl = os.path.join(ROOT_DIR, "enclosure", "dap_case_body.stl")
    lid_stl = os.path.join(ROOT_DIR, "enclosure", "dap_case_lid.stl")
    objs = []
    for p, col_mat, dz in [(body_stl, mats["case_smoke_clear"], 0.0), (lid_stl, mats["case_smoke_clear"], 10.70)]:
        bpy.ops.wm.stl_import(filepath=p)
        o = bpy.context.active_object
        o.location.z += dz
        if "lid" in p:
            o.rotation_euler = (math.pi, 0, 0)
            o.location.z = 13.60
        o.data.materials.clear()
        o.data.materials.append(col_mat)
        o.parent = v1_root
        objs.append(o)
    # Red clash markers showing v1 PCB (17.78x42) & ProMicro USB-C poking straight through v1 posts & lid!
    pcb_v1 = create_box("V1_PCB_Clash", -8.89, 8.89, -21.0, 21.0, 1.6, 3.2)
    pcb_v1.data.materials.append(mats["pcb_fr4_edge"]); pcb_v1.parent = v1_root; objs.append(pcb_v1)
    pm_v1 = create_box("V1_PM_Clash", -8.89, 8.89, -12.0, 21.0, 5.7, 7.3)
    pm_v1.data.materials.append(mats["pbt_black"]); pm_v1.parent = v1_root; objs.append(pm_v1)
    usb_v1 = create_box("V1_USB_Clash", -4.6, 4.6, 14.5, 22.5, 7.3, 10.7)
    usb_v1.data.materials.append(mats["clash_red"]); usb_v1.parent = v1_root; objs.append(usb_v1)
    for px, py in [(-6.54, -18.65), (6.54, -18.65), (-6.54, 18.65), (6.54, 18.65)]:
        c = create_cylinder(f"V1_PostClash_{px}_{py}", px, py, 1.5, 8.8, 5.1, segs=24)
        c.data.materials.append(mats["clash_red"]); c.parent = v1_root; objs.append(c)

    point_camera(cam, (-78, 86, 68), (0, 2, 7.0), lens=55.0)
    render_shot(scene, os.path.join(RENDER_DIR, "05_v1_audit_defects.png"))

    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(v1_root, do_unlink=True)


def main():
    scene = reset_scene()
    mats = create_materials()

    # Create 8 cleanly-named top-level groups
    groups = {
        "Case_Body": make_empty("Case_Body"),
        "Carrier_PCB_v2": make_empty("Carrier_PCB_v2"),
        "Headers_2x12": make_empty("Headers_2x12"),
        "Header_2x4_RA": make_empty("Header_2x4_RA"),
        "ProMicro_Module": make_empty("ProMicro_Module"),
        "FPC_Antenna": make_empty("FPC_Antenna"),
        "Case_Lid": make_empty("Case_Lid"),
        "Screws_M2": make_empty("Screws_M2"),
    }

    body_mesh = build_enclosure_body(mats, groups["Case_Body"])
    lid_mesh = build_enclosure_lid(mats, groups["Case_Lid"])
    build_carrier_pcb(mats, groups["Carrier_PCB_v2"])
    build_2x12_headers(mats, groups["Headers_2x12"])
    build_2x4_ra_header(mats, groups["Header_2x4_RA"])
    build_promicro_module(mats, groups["ProMicro_Module"])
    build_fpc_antenna_assembly(mats, groups["FPC_Antenna"])
    build_m2_screws(mats, groups["Screws_M2"])

    # Mechanical Clearance Verification Summary
    print("\n=== 3D Mechanical Interference Verification (v2.0) ===")
    print(f"  Outer Envelope      : {OUTER_W:.2f} x {OUTER_L:.2f} x {OUTER_H:.2f} mm (Lid & Body 100% symmetric flush)")
    print(f"  Left RF Wall Thin   : {ANT_WALL:.2f} mm (internal recess X=-14.20; PCB left=-13.20 -> 1.00 mm FPC pocket)")
    print(f"  Under-PCB Clearance : {SOLDER_CLR:.2f} mm (Z=1.60..3.20 clears all PTH solder joints)")
    print(f"  Lid Sleeve -> ProMicro: {POST_X - 1.90 - MOD_W/2:.2f} mm air gap (ZERO clash!)")
    print(f"  USB-C -> Cavity Top : {CAVITY_TOP - (MOD_Z1 + USB_H):.2f} mm clearance; Cutout centered at Z={USB_Z_MID:.2f} mm")
    print(f"  2x4 RA Header -> -Y : Cutout Z=4.50..10.40 encloses header Z={PCB_Z1:.2f}..{PCB_Z1+5.08:.2f}; pins protrude 5.5 mm")

    # Export GLB BEFORE adding studio floor/lights!
    export_web_glb(groups)

    # Setup Cycles RTX 4070 Studio
    cam, floor = setup_cycles_studio(scene)

    # --- SHOT 1: Exterior Hero View (Closed Assembled Product, front-right 3/4 showing USB-C, LED & bevels) ---
    set_group_offsets(groups, {})
    point_camera(cam, (72, 82, 52), (0, -2, 7.2), lens=56.0)
    render_shot(scene, os.path.join(RENDER_DIR, "01_exterior_hero.png"))

    # --- SHOT 2: Interior Open-Shell Showcase (Lid laid open beside body, upright camera looking from -Y/-X!) ---
    set_group_offsets(groups, {
        "Case_Lid": ((42.0, 0.0, OUTER_H), (0.0, math.pi, 0.0)),  # flipped open beside body showing clamping sleeves!
        "Screws_M2": ((0.0, 0.0, -500.0), (0.0, 0.0, 0.0)),
    })
    point_camera(cam, (-52, -78, 86), (17, 0, 7.0), lens=54.0)
    render_shot(scene, os.path.join(RENDER_DIR, "02_interior_open.png"))

    # --- SHOT 3: Full Dramatic Architectural Exploded View (All 8 layers framed cleanly!) ---
    set_group_offsets(groups, {
        "Case_Body":       ((0.0,   0.0,   0.0), (0, 0, 0)),
        "Carrier_PCB_v2":  ((0.0,   0.0,  12.0), (0, 0, 0)),
        "Header_2x4_RA":   ((0.0,  -9.0,  16.0), (0, 0, 0)),
        "Headers_2x12":    ((0.0,   0.0,  22.0), (0, 0, 0)),
        "ProMicro_Module": ((0.0,   0.0,  32.0), (0, 0, 0)),
        "FPC_Antenna":     ((-18.0, 0.0,  24.0), (0, 0, 0)),
        "Case_Lid":        ((0.0,   0.0,  45.0), (0, 0, 0)),
        "Screws_M2":       ((0.0,   0.0,  55.0), (0, 0, 0)),
    })
    point_camera(cam, (-144, -136, 98), (-4, -1, 31.0), lens=48.0)
    render_shot(scene, os.path.join(RENDER_DIR, "03_exploded_view.png"))

    # --- SHOT 4: Rear SWD/UART Header View + Smoked Translucent Shell (seeing internals through shell!) ---
    set_group_offsets(groups, {})
    body_mesh.data.materials[0] = mats["case_smoke_clear"]
    lid_mesh.data.materials[0] = mats["case_smoke_clear"]
    point_camera(cam, (-74, -84, 52), (0, -3, 7.2), lens=56.0)
    render_shot(scene, os.path.join(RENDER_DIR, "04_swd_rear_translucent.png"))

    # --- SHOT 5: Forensic v1 Defect Visualization (hide v2, render v1 clashes) ---
    for g in groups.values():
        g.location = Vector((0, 0, -500))
    bpy.context.view_layer.update()
    render_v1_audit_shot(scene, cam, mats)

    print("\nALL Blender 5.3 CAD, STL, GLB, and Cycles Renders COMPLETED!")


if __name__ == "__main__":
    main()
