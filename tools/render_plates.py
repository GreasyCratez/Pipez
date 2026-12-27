"""Pipez's oak console, its drawknobs and the pipe case, rendered in Blender 5.x (Cycles).

    python tools/panel_paint.py
    blender -b -P tools/render_plates.py -- --all [--draft]
    blender -b -P tools/render_plates.py -- --page PLAY [--draft]

Writes tools/chassis/plate_<page>.png (drawknobs in, pipes dark), pulled_<page>.png (every drawknob out), lit_play.png
(every pipe glowing) and pointer.json. make_skin.py cuts the moving parts out of those pictures, so light and shadow match.
The normal MPC build never runs Blender; the pictures are checked in. All geometry is our own.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
PAGES_TO_RENDER = G.PAGES if "--all" in ARGS else [b for a, b in zip(ARGS, ARGS[1:]) if a == "--page"]
OUT = TOOLS / "chassis"
T = math.radians(G.TILT)
ST, CT = math.sin(T), math.cos(T)
Z = G.PANEL_Z
KNOB_BODY, KNOB_TOP = (20, 17, 15), (34, 28, 24)
EXPOSURE = 0.55


def wx(px):
    return (px - G.W / 2.0) / G.PPU


def wy(py, z):
    return ((G.H / 2.0 - py) / G.PPU - z * ST) / CT


def srgb(c):
    return tuple(((v / 255.0) / 12.92) if v / 255.0 <= 0.04045 else (((v / 255.0) + 0.055) / 1.055) ** 2.4 for v in c)


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48 if DRAFT else 144
    scene.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            if any(dev.type == backend for dev in prefs.devices):
                for dev in prefs.devices:
                    dev.use = dev.type == backend
                scene.cycles.device = "GPU"
                break
        except (TypeError, RuntimeError):
            continue
    scene.render.resolution_x, scene.render.resolution_y = G.W, G.H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scene.world = bpy.data.worlds.new("Warm studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.18, 0.17, 0.19, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = EXPOSURE
    return scene


def material(name, color, metal=0.0, rough=0.4, coat=0.0, spec=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.10
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    return m


def grain(m, scale, strength):
    nt = m.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def projected(m, picture, x0, y0, w, h, z, top_only=None, emit=0.0):
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (G.PPU / w, G.PPU * CT / h, 1)
    mp.inputs["Location"].default_value = ((G.W / 2.0 - x0) / w, 1.0 - (G.H / 2.0 - y0) / h + z * ST * G.PPU / h, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / picture))
    tex.extension = "EXTEND"
    tex.interpolation = "Cubic"
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    out = tex.outputs["Color"]
    if top_only is not None:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        top = nt.nodes.new("ShaderNodeMapRange")
        top.inputs["From Min"].default_value, top.inputs["From Max"].default_value = 0.55, 0.90
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*top_only, 1)
        nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], top.inputs["Value"])
        nt.links.new(top.outputs["Result"], mix.inputs["Factor"])
        nt.links.new(out, mix.inputs["B"])
        out = mix.outputs["Result"]
    nt.links.new(out, bsdf.inputs["Base Color"])
    if emit:
        nt.links.new(out, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


# Reuse Mothz's walnut grain and finish on both sides of the panel.
def finish(o, name, mat, bevel=0.0, segments=4):
    o.name = name
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Rolled edge", "BEVEL")
        mod.width, mod.segments = bevel, segments
        normal = o.modifiers.new("Machined normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    return o


def box(name, loc, dims, mat, bevel=0.03, segments=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, mat, bevel, segments)


def slab(name, x0, y0, x1, y1, z1, h, mat, bevel=0.03, segments=4):
    ya, yb = wy(y0, z1), wy(y1, z1)
    return box(name, (wx((x0 + x1) / 2.0), (ya + yb) / 2.0, z1 - h / 2.0),
               ((x1 - x0) / G.PPU, ya - yb, h), mat, bevel, segments)


def lathe(scene, name, x, y, z0, profile, mat, flutes=0, depth=0.0, seg=200):
    bm = bmesh.new()
    loops = []
    for zf, rf, kw in profile:
        loop = []
        for i in range(seg):
            a = i * math.tau / seg
            g = (0.5 - 0.5 * math.cos(flutes * a)) ** 1.6 if flutes else 0.0
            r = rf * (1.0 - depth * kw * g)
            loop.append(bm.verts.new((r * math.cos(a), r * math.sin(a), zf)))
        loops.append(loop)
    for la, lb in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((la[i], la[j], lb[j], lb[i]))
    bm.faces.new(loops[-1])
    bm.faces.new(list(reversed(loops[0])))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = len(f.vertices) == 4
    o = bpy.data.objects.new(name, me)
    o.location = (x, y, z0)
    scene.collection.objects.link(o)
    me.materials.append(mat)
    return o


def ball(name, loc, r, mat, squash=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=r, location=loc)
    o = bpy.context.object
    o.scale = squash
    for f in o.data.polygons:
        f.use_smooth = True
    o.name = name
    o.data.materials.append(mat)
    return o


def torus(name, loc, major, minor, mat, rot=(0, 0, 0), squash=1.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=96, minor_segments=20, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = (1, 1, squash)
    for f in o.data.polygons:
        f.use_smooth = True
    o.name = name
    o.data.materials.append(mat)
    return o


def cyl(name, loc, r, h, mat, bevel=0.03, rot=(0, 0, 0), seg=96):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=seg)
    o = bpy.context.object
    return finish(o, name, mat, bevel, 3)


def wood_mat(name, col, rough=0.34):
    m = material(name, srgb(col), 0.0, rough, 0.35)
    nt = m.node_tree
    geo, mp = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (7.0, 0.7, 7.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.2, 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.34, (*srgb([int(c * 0.66) for c in col]), 1)
    e[1].position, e[1].color = 0.72, (*srgb([min(255, int(c * 1.18)) for c in col]), 1)
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def rod(name, a, b, r, mat, seg=20, caps=True):
    """a round rod between two points of the scene"""
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(b - a).length, location=(a + b) / 2, vertices=seg)
    o = bpy.context.object
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    for f in o.data.polygons:
        f.use_smooth = len(f.vertices) == 4
    o.name = name
    o.data.materials.append(mat)
    return o


def area(name, loc, power, color, size, height, aim=(0, 0, 0.3)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = (Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.energy, o.data.color = power, color
    o.data.shape = "RECTANGLE"
    o.data.size, o.data.size_y = size, height


def lights():
    area("Key softbox", (-8, 6, 15), 760, (1.0, 0.96, 0.90), 9, 6)
    area("Front fill", (2, -12, 9), 300, (1.0, 0.98, 0.96), 14, 4)
    area("Right edge", (12, 2, 7), 230, (0.92, 0.95, 1.0), 4, 8)
    area("Back strip", (0, 10, 7), 220, (1.0, 0.94, 0.86), 13, 1.2)


def camera(scene, width):
    bpy.ops.object.camera_add(location=(0, -ST * 40, CT * 40), rotation=(T, 0, 0))
    cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = width
    cam.data.clip_end = 500
    scene.camera = cam


# ---- the console ------------------------------------------------------------------------------------------------------
def local_print(name, picture, radius, dim=1.0, emit=0.0):
    """the engraved disc: the picture laid on the object's own top, whatever its place"""
    m = material(name, (0.5, 0.5, 0.5), 0.0, 0.34, 0.25)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.5 / radius, 0.5 / radius, 1)
    mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / picture))
    tex.extension = "EXTEND"
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = dim
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    if emit:
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def emissive(name, color, strength):
    m = material(name, color, 0.0, 0.5)
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Emission Color"].default_value = (*color, 1)
    p.inputs["Emission Strength"].default_value = strength
    return m


def drawknob(scene, px, py, pid, out, mats):
    """A stop: a pewter seat in the oak, a shank, a turned rosewood knob and an ivory face. Drawn = stood out and lit."""
    rose, pewter, shank, glow = mats
    x, y = wx(px), wy(py, Z)
    r = G.STOP_R / G.PPU
    torus("Seat", (x, y, Z + 0.012), r * 0.97, 0.034, pewter)
    lift = G.PULL if out else 0.0
    if out:
        torus("Candle ring", (x, y, Z + 0.016), r * 0.80, 0.030, glow)
        lathe(scene, "Shank", x, y, Z, [(0, 0.40 * r, 0), (lift + 0.04, 0.34 * r, 0)], shank)
    z0 = Z + lift
    lathe(scene, "Knob body", x, y, z0, [
        (0.0, 0.56 * r, 0), (0.025, 0.80 * r, 0), (0.08, 0.90 * r, 0), (0.14, 0.86 * r, 0), (0.19, 0.74 * r, 0), (0.23, 0.76 * r, 0),
    ], rose)
    torus("Face ring", (x, y, z0 + 0.232), 0.74 * r, 0.018, pewter)
    fr = 0.72 * r
    face_m = local_print("Face " + pid + ("o" if out else "i"), "face_%s.png" % pid, fr, 1.0 if out else 0.56, 0.22 if out else 0.0)
    lathe(scene, "Face", x, y, z0, [(0.228, fr, 0), (0.248, fr, 0), (0.256, fr * 0.96, 0), (0.262, 0.02 * fr, 0)], face_m)


def pipe(scene, lamp, px, foot_y, height, wpx, lit, pewter, dark):
    """One facade pipe lying on the case: a conical foot, the mouth, then the body up to the top."""
    base_z = Z + 0.14
    r = wpx / 2.0 / G.PPU
    x = wx(px)
    mouth_y = foot_y - 58
    top_y = foot_y - height
    yf, ym, yt = wy(foot_y, base_z), wy(mouth_y, base_z), wy(top_y, base_z)
    metal = pewter
    if lit:
        metal = material("Lit pewter %d" % lamp, (0.56, 0.52, 0.46), 1.0, 0.28)
        nt = metal.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = ym, yt
        ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.42, 0.03
        nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Y"], ramp.inputs["Value"])
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.44, 0.08, 1)
        nt.links.new(ramp.outputs["Result"], bsdf.inputs["Emission Strength"])
    rod("Pipe body", (x, ym, base_z), (x, yt, base_z), r, metal, 40)
    rod("Pipe lip", (x, yt - 0.02, base_z), (x, yt + 0.03, base_z), r * 1.07, metal, 40)
    # the foot: a cone down to the toe
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=r * 0.28, radius2=r, depth=ym - yf,
                                    location=(x, (ym + yf) / 2.0, base_z), rotation=(-math.pi / 2, 0, 0))
    cone = bpy.context.object
    cone.data.materials.append(metal)
    for f in cone.data.polygons:
        f.use_smooth = len(f.vertices) == 4
    # the mouth: a dark slot and the two flattened lips
    mouth = emissive("Mouth glow", (1.0, 0.56, 0.12), 3.0) if lit else dark
    box("Mouth", (x, ym + 0.05, base_z + r * 0.92), (r * 1.25, 0.085, r * 0.30), mouth, 0.012)
    box("Lower lip", (x, ym - 0.012, base_z + r * 0.98), (r * 1.35, 0.028, r * 0.22), metal, 0.008)
    pts = [(x + r * 0.66 * math.cos(a), ym + 0.09 + r * 0.75 * math.sin(a), base_z + r * 0.98) for a in (math.pi * k / 10 for k in range(11))]
    for a, b in zip(pts, pts[1:]):
        rod("Upper lip", a, b, 0.018, metal, 8)
    rod("Languid", (x - r, ym, base_z + 0.004), (x + r, ym, base_z + 0.004), r * 1.015 * 0.16, metal, 12)
    ball("Toe", (x, yf + 0.01, base_z), r * 0.30, dark, (1, 0.6, 1))


def curve(name, pts, r, mat):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", r, 8, True
    sp = c.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for q, p in zip(sp.points, pts):
        q.co = (*p, 1)
    o = bpy.data.objects.new(name, c)
    bpy.context.scene.collection.objects.link(o)
    c.materials.append(mat)
    return o


def case(scene, lit, pewter, dark):
    oak_d = wood_mat("Case oak", (86, 52, 28), 0.40)
    oak_l = wood_mat("Case light", (148, 98, 54), 0.34)
    recess = material("Recess", srgb((26, 15, 9)), 0.0, 0.75)
    fx0, fy0, fx1, fy1 = G.LIVE_FRAME
    slab("Case back", fx0 + 8, 98, fx1 - 8, fy1 - 8, Z + 0.02, 0.05, recess, 0.01)
    for name, y0, y1, z, m in (("Impost", 556, 578, Z + 0.34, oak_l), ("Plinth", 578, 612, Z + 0.24, oak_d), ("Cornice", 602, 614, Z + 0.34, oak_l)):
        slab(name, fx0 + 8, y0, fx1 - 8, y1, z, 0.34, m, 0.035)
    for k in range(17):                                            # carved panels along the plinth
        cx = fx0 + 40 + k * 36.5
        torus("Quatrefoil", (wx(cx), wy(590, Z + 0.25), Z + 0.245), 0.085, 0.017, oak_l)
        ball("Boss", (wx(cx), wy(590, Z + 0.25), Z + 0.25), 0.028, oak_l, (1, 1, 0.6))

    def post(px, y0, y1, w=10):
        slab("Post", px - w / 2, y0, px + w / 2, y1, Z + 0.36, 0.34, oak_d, 0.03)
        ball("Finial", (wx(px), wy(y0 - 10, Z + 0.3), Z + 0.3), 0.075, oak_l)
        ball("Finial tip", (wx(px), wy(y0 - 20, Z + 0.3), Z + 0.3), 0.038, oak_l)

    def arch(x0, x1, spring, peak):
        """a pointed arch over a tower of pipes, two curved mouldings meeting at the top"""
        mid = (x0 + x1) / 2
        for a in (x0, x1):
            pts = []
            for k in range(25):
                t = k / 24.0
                pts.append((a + (mid - a) * (1 - math.cos(t * math.pi / 2)), spring - (spring - peak) * math.sin(t * math.pi / 2)))
            curve("Arch", [(wx(px), wy(py, Z + 0.34), Z + 0.34) for px, py in pts], 0.072, oak_l)
            curve("Arch bead", [(wx(px), wy(py + 9, Z + 0.34), Z + 0.34) for px, py in pts], 0.026, oak_d)
        ball("Crown", (wx((x0 + x1) / 2), wy(peak - 6, Z + 0.36), Z + 0.36), 0.07, oak_l)

    for a, b, spring, peak in ((66, 188, 152, 100), (572, 694, 152, 100), (314, 448, 214, 112)):
        arch(a, b, spring, peak)
        post(a, spring, 560)
        post(b, spring, 560)
    for a, b, y in ((194, 308, 252), (454, 566, 252)):              # the flats' canopies, carved points
        slab("Canopy", a, y, b, y + 18, Z + 0.34, 0.2, oak_l, 0.03)
        for k in range(6):
            cx = a + 10 + k * (b - a - 20) / 5
            rod("Point", (wx(cx - 9), wy(y + 17, Z + 0.34), Z + 0.34), (wx(cx), wy(y + 34, Z + 0.34), Z + 0.34), 0.024, oak_l, 10)
            rod("Point", (wx(cx + 9), wy(y + 17, Z + 0.34), Z + 0.34), (wx(cx), wy(y + 34, Z + 0.34), Z + 0.34), 0.024, oak_l, 10)
            ball("Drop", (wx(cx), wy(y - 8, Z + 0.3), Z + 0.3), 0.05, oak_l)
    for lamp, px, foot, h, w in G.pipes():
        pipe(scene, lamp, px, foot, h, w, lit, pewter, dark)


def jamb(x0, x1, inner):
    """a carved side of the console: dark oak with gothic panels down it"""
    oak_d = wood_mat("Jamb oak", (70, 40, 20), 0.34)
    oak_l = wood_mat("Jamb carve", (140, 90, 48), 0.32)
    top = Z + 0.24
    slab("Jamb", x0, -90, x1, G.H + 140, top, 0.8, oak_d, 0.07, 8)
    cx = (G.CHEEK / 2.0) if inner > 0 else (G.W - G.CHEEK / 2.0)
    for k in range(5):
        y0, y1 = 14 + k * 124, 14 + k * 124 + 108
        for sx in (-10, 10):
            rod("Stile", (wx(cx + sx), wy(y0 + 22, top + 0.02), top + 0.02), (wx(cx + sx), wy(y1, top + 0.02), top + 0.02), 0.028, oak_l, 10)
            prev = (wx(cx + sx), wy(y0 + 22, top + 0.02), top + 0.02)
            for s in range(1, 9):
                t = s / 8.0
                pt = (wx(cx + sx * math.cos(t * math.pi / 2)), wy(y0 + 22 - 20 * math.sin(t * math.pi / 2), top + 0.02), top + 0.02)
                rod("Ogee", prev, pt, 0.028, oak_l, 10)
                prev = pt
        rod("Sill", (wx(cx - 10), wy(y1, top + 0.02), top + 0.02), (wx(cx + 10), wy(y1, top + 0.02), top + 0.02), 0.028, oak_l, 10)
        torus("Trefoil", (wx(cx), wy(y0 + 36, top + 0.01), top + 0.01), 0.062, 0.015, oak_l)
        ball("Pip", (wx(cx), wy(y0 + 36, top + 0.02), top + 0.02), 0.022, oak_l)


def render_page(page_name, drawn=False, lit=False, target=None):
    scene = setup_scene()
    black = material("Knob black", srgb(KNOB_BODY), 0.0, 0.40, 0.2, 0.30)
    captop = material("Knob cap", srgb(KNOB_TOP), 0.0, 0.46, 0.1, 0.25)
    collar = material("Pewter", (0.55, 0.55, 0.57), 1.0, 0.30)
    rim = material("Window rim", (0.20, 0.20, 0.21), 1.0, 0.36)
    slot = material("Slot", (0.002, 0.002, 0.002), 0.0, 0.8)
    glass = material("Readout glass", (0.008, 0.006, 0.005), 0.0, 0.45, 0.0, 0.10)
    base = material("Chassis", (0.012, 0.008, 0.006), 0.0, 0.6)
    rose = wood_mat("Rosewood", (96, 40, 24), 0.24)
    pewter = material("Pipe pewter", (0.52, 0.53, 0.55), 1.0, 0.40)
    dark = material("Pipe dark", (0.004, 0.003, 0.003), 0.0, 0.9)
    shank = material("Shank", (0.82, 0.66, 0.36), 1.0, 0.24)
    glow = emissive("Candle", (1.0, 0.55, 0.15), 3.2)

    R, KH = G.KNOB

    def knob(px, py):
        x, y = wx(px), wy(py, Z)
        h = KH
        lathe(scene, "Knob skirt", x, y, Z, [
            (0, 0.965 * R, 0), (0.03 * h, R, 0), (0.09 * h, R, 0),
            (0.13 * h, 0.95 * R, 0), (0.22 * h, 0.76 * R, 0), (0.24 * h, 0.70 * R, 0),
        ], black)
        lathe(scene, "Knob grip", x, y, Z, [
            (0.20 * h, 0.735 * R, 0), (0.25 * h, 0.735 * R, 1),
            (0.86 * h, 0.70 * R, 1), (0.90 * h, 0.695 * R, 0),
        ], black, flutes=28, depth=0.055, seg=336)
        lathe(scene, "Knob collar", x, y, Z, [
            (0.87 * h, 0.71 * R, 0), (0.95 * h, 0.71 * R, 0),
            (0.995 * h, 0.66 * R, 0), (1.0 * h, 0.60 * R, 0),
        ], collar)
        lathe(scene, "Knob cap", x, y, Z, [
            (0.99 * h, 0.61 * R, 0), (1.012 * h, 0.585 * R, 0),
            (1.008 * h, 0.40 * R, 0), (1.004 * h, 0.02 * R, 0),
        ], captop)

    def window(q):
        x0, y0, x1, y1 = q
        slab("Well", x0 - 2, y0 - 2, x1 + 2, y1 + 2, Z + 0.004, 0.02, slot, 0)
        slab("Glass", x0, y0, x1, y1, Z + 0.012, 0.02, glass, 0)
        w = 4
        for a in ((x0 - w, y0 - w, x1 + w, y0), (x0 - w, y1, x1 + w, y1 + w),
                  (x0 - w, y0 - w, x0, y1 + w), (x1, y0 - w, x1 + w, y1 + w)):
            slab("Rim", *a, Z + 0.045, 0.06, rim, 0.014, 3)

    slab("Chassis", -120, -120, G.W + 120, G.H + 160, 0.10, 0.4, base, 0)
    panel_m = grain(
        projected(material("Oak panel", srgb(G.OAK), 0.0, 0.46, 0.18, 0.24),
                  G.plate(page_name, "print"), 0, 0, G.W, G.H, Z, top_only=srgb(G.OAK)),
        300.0, 0.03,
    )
    slab("Panel", G.CHEEK - 2, -60, G.W - G.CHEEK + 2, G.H + 90, Z, 0.30, panel_m, 0.02, 3)
    jamb(-60, G.CHEEK, 1)
    jamb(G.W - G.CHEEK, G.W + 60, -1)
    for i, cell in G.cells(page_name):
        if G.is_stop(i):
            p = G.stop_parts(cell)
            drawknob(scene, p["knob"][0], p["knob"][1], panel.params[i][0], drawn, (rose, collar, shank, glow))
            window(p["window"])
        else:
            p = G.parts(cell)
            knob(*p["knob"])
            window(p["window"])
    if page_name == "PLAY":
        case(scene, lit, pewter, dark)
    lights()
    if page_name == "PLAY":
        area("Pipe shine", (-9, -1, 6), 190, (0.94, 0.96, 1.0), 1.6, 9)
        area("Pipe shine 2", (1, 1, 7), 90, (1.0, 0.90, 0.78), 0.8, 7)
    camera(scene, G.W / G.PPU)
    (OUT / "pointer.json").write_text(json.dumps(dict(
        dy=round(-KH * 1.008 * ST * G.PPU, 2),
        rx=round(R * G.CAP * G.PPU, 2),
        ry=round(R * G.CAP * CT * G.PPU, 2),
    ), indent=1) + "\n")
    kind = "lit" if lit else "pulled" if drawn else "plate"
    scene.render.filepath = str(target or OUT / G.plate(page_name, ("draft_" if DRAFT else "") + kind))
    bpy.ops.render.render(write_still=True)


for pname in PAGES_TO_RENDER:
    print("Rendering 3D plate:", pname, flush=True)
    render_page(pname)
    if G.stop_cells(pname):
        render_page(pname, drawn=True)
    if pname == "PLAY":
        render_page(pname, lit=True)
