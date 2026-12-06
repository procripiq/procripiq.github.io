# ProCripiq chapter objects — headless render script.
# Run:  blender -b -P tools/render_objects.py
# Outputs 1400x1400 transparent PNGs to /tmp/renders (convert to webp with ImageMagick).
import bpy, math, os, random
from mathutils import Vector

OUT = "/tmp/renders"
os.makedirs(OUT, exist_ok=True)
random.seed(7)

LIME = (0.784, 1.0, 0.18)
CREAM = (0.91, 0.863, 0.788)
DARK = (0.02, 0.02, 0.022)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = 1400
    sc.render.resolution_y = 1400
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.film_transparent = True
    sc.render.image_settings.color_depth = '8'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    # dark world so chrome has *something* to reflect; lights add the streaks
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.012, 0.014, 0.015, 1.0)
    bg.inputs[1].default_value = 1.0
    sc.world = w
    return sc


def mat_principled(name, base, metal=0.0, rough=0.5, emit=None, emit_str=0.0,
                   transmission=0.0, ior=1.45, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*base[:3], 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*emit[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    if transmission > 0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
        bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        m.surface_render_method = 'DITHERED'
    return m


CHROME = GLASS = LIMEE = CREAMM = DARKM = None


def make_mats():
    global CHROME, GLASS, LIMEE, CREAMM, DARKM
    CHROME = mat_principled("chrome", (0.62, 0.64, 0.68, 1), metal=1.0, rough=0.16)
    GLASS = mat_principled("smoked_glass", (0.05, 0.06, 0.07, 1), metal=0.0,
                           rough=0.1, transmission=0.85, ior=1.5)
    LIMEE = mat_principled("lime_emit", (0.5, 0.95, 0.02, 1),
                           emit=(0.5, 0.95, 0.02, 1), emit_str=0.8)
    CREAMM = mat_principled("cream", CREAM + (1,), metal=0.2, rough=0.35)
    DARKM = mat_principled("dark_metal", (0.05, 0.055, 0.06, 1), metal=0.85, rough=0.3)


def cube_obj(name, loc, scale, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if mat:
        o.data.materials.append(mat)
    if bevel > 0:
        mod = o.modifiers.new("bev", 'BEVEL')
        mod.width = bevel
        mod.segments = 3
    return o


def area(loc, energy, color, size, target=(0, 0, 0), shape='DISK'):
    bpy.ops.object.light_add(type='AREA', location=loc)
    l = bpy.context.object
    l.data.energy = energy
    l.data.color = color
    l.data.shape = shape
    l.data.size = size
    d = Vector(target) - l.location
    l.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return l


def studio():
    # key
    area((5, -4, 7), 1500, (0.9, 1.0, 0.8), 5)
    # cool fill
    area((-6, -2, 3), 1000, (0.7, 0.82, 1.0), 4)
    # warm top rim
    area((0, 3, 8), 1300, (1.0, 0.97, 0.88), 3)
    # long vertical strips for chrome streaks
    area((-3, 1, 5), 800, (0.85, 0.9, 1.0), 2.5, shape='RECTANGLE')
    bpy.context.object.data.shape = 'RECTANGLE'
    bpy.context.object.data.size = 0.6
    bpy.context.object.data.size_y = 8
    area((4, 2, 2), 700, (1.0, 0.95, 0.8), 2.5, shape='RECTANGLE')
    bpy.context.object.data.size = 0.6
    bpy.context.object.data.size_y = 6
    bpy.ops.object.camera_add(location=(0, -10, 2.5))
    cam = bpy.context.object
    bpy.context.scene.camera = cam
    cam.data.lens = 58
    return cam


def point_cam(cam, target=(0, 0, 0)):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def render(name):
    sc = bpy.context.scene
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("WROTE", sc.render.filepath)


# ---------------------------------------------------------------- TRADING
def obj_trading():
    reset(); make_mats(); studio()
    heights = [1.2, 2.0, 1.6, 2.6, 3.4, 2.9, 4.2, 5.0]
    ups = [True, False, True, True, False, True, True, True]
    x = -3.4
    for i, (h, up) in enumerate(zip(heights, ups)):
        cube_obj(f"c{i}", (x, 0, h / 2), (0.42, 0.42, h / 2),
                 LIMEE if up else CHROME, bevel=0.06)
        wick_h = h * 0.35
        cube_obj(f"w{i}", (x, 0, h + wick_h / 2 - 0.1), (0.055, 0.055, wick_h / 2),
                 LIMEE if up else CHROME)
        x += 1.0
    cam = bpy.context.scene.camera
    cam.location = (1.5, -11, 5.5); cam.data.lens = 60
    point_cam(cam, (0, 0, 2.2))
    render("obj-trading")


# ---------------------------------------------------------------- DATA
def obj_data():
    reset(); make_mats(); studio()
    n = 6
    s = 0.62
    for ix in range(n):
        for iy in range(n):
            for iz in range(n):
                edge = (ix in (0, n - 1)) + (iy in (0, n - 1)) + (iz in (0, n - 1))
                if edge == 0:
                    continue
                if random.random() < 0.20:
                    continue
                glow = random.random() < 0.16
                cube_obj("v", ((ix - n / 2 + .5) * s, (iy - n / 2 + .5) * s,
                               (iz - n / 2 + .5) * s),
                         (s / 2 * 0.94,) * 3, LIMEE if glow else DARKM,
                         bevel=0.04)
    cam = bpy.context.scene.camera
    cam.location = (7.5, -8, 6); cam.data.lens = 58
    point_cam(cam, (0, 0, 0))
    render("obj-data")


# ---------------------------------------------------------------- SOFTWARE
def obj_software():
    reset(); make_mats(); studio()
    slab = cube_obj("slab", (0, 0, 0), (3.4, 0.16, 2.1), GLASS, bevel=0.3)
    slab.rotation_euler = (math.radians(8), math.radians(-14), math.radians(5))
    # lime terminal lines floating just in front of the glass
    widths = [2.2, 1.4, 2.7, 0.9, 1.9, 2.4, 1.1]
    for i, w in enumerate(widths):
        bar = cube_obj("ln", (-1.5 + w / 2, -0.34, 0.75 - i * 0.25),
                       (w / 2, 0.03, 0.055), LIMEE, bevel=0.025)
        bar.rotation_euler = slab.rotation_euler
    cur = cube_obj("cur", (0.4, -0.36, -1.15), (0.18, 0.04, 0.13), CREAMM, bevel=0.03)
    cur.rotation_euler = slab.rotation_euler
    cam = bpy.context.scene.camera
    cam.location = (0.5, -9, 1.6); cam.data.lens = 62
    point_cam(cam, (0, 0, -0.1))
    render("obj-software")


# ---------------------------------------------------------------- DESIGN
def obj_design():
    reset(); make_mats(); studio()
    # interlocked chrome tori (extra-objects addon not shipped in Blender 5)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.55, minor_radius=0.52,
                                     location=(0, 0, 0),
                                     rotation=(math.radians(55), math.radians(20), 0))
    t1 = bpy.context.object
    t1.data.materials.append(CHROME)
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_torus_add(major_radius=1.55, minor_radius=0.52,
                                     location=(0.9, -1.1, 0.4),
                                     rotation=(math.radians(-40), math.radians(30), math.radians(15)))
    t2 = bpy.context.object
    t2.data.materials.append(CHROME)
    bpy.ops.object.shade_smooth()
    # lime ring slicing through
    bpy.ops.mesh.primitive_torus_add(major_radius=2.7, minor_radius=0.05,
                                     location=(0, 0, 0),
                                     rotation=(math.radians(75), 0, math.radians(20)))
    bpy.context.object.data.materials.append(LIMEE)
    cam = bpy.context.scene.camera
    cam.location = (0.5, -9.5, 2.2); cam.data.lens = 62
    point_cam(cam, (0, 0, 0))
    render("obj-design")


# ---------------------------------------------------------------- EVENTS
def obj_events():
    reset(); make_mats(); studio()
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=2.0, location=(0, 0, 0))
    ball = bpy.context.object
    ball.data.materials.append(CHROME)
    for p in ball.data.polygons:
        p.use_smooth = False
    # hanging cap + cord stub
    cube_obj("cap", (0, 0, 2.12), (0.24, 0.24, 0.16), DARKM, bevel=0.05)
    cube_obj("cord", (0, 0, 2.8), (0.05, 0.05, 0.6), DARKM)
    # lime point lights so the ball catches neon glints
    for i in range(6):
        a = i / 6 * math.tau
        bpy.ops.object.light_add(type='POINT',
            location=(math.cos(a) * 3.4, math.sin(a) * 3.4, 0.4))
        l = bpy.context.object
        l.data.energy = 60
        l.data.color = LIME
        l.data.shadow_soft_size = 0.3
    cam = bpy.context.scene.camera
    cam.location = (0.8, -8.5, 2.0); cam.data.lens = 62
    point_cam(cam, (0, 0, 0.3))
    render("obj-events")


obj_trading()
obj_data()
obj_software()
obj_design()
obj_events()
print("ALL DONE")
