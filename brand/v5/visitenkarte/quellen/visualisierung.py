"""Photorealistic visualisation of the RN INVEST business card (Blender / Cycles).
Usage: python3 scene.py <shot> <samples> <width> <out.png>
1 scene unit = 10 cm. Card: 85 x 55 mm, 0.85 mm thick (about 650 g/m2).
"""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'pylib'))
import bpy
from mathutils import Vector

SHOT = sys.argv[1] if len(sys.argv) > 1 else 'hero'
SAMPLES = int(sys.argv[2]) if len(sys.argv) > 2 else 48
WIDTH = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
OUT = sys.argv[4] if len(sys.argv) > 4 else os.path.join(HERE, 'render', SHOT + '.png')

CW, CH, CT = 0.85, 0.55, 0.0085
TEX = os.path.join(HERE, 'tex')

def srgb(hexcol):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    h = hexcol.lstrip('#')
    return (lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1.0)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- materials ----------
def image(name, colorspace='sRGB'):
    img = bpy.data.images.load(os.path.join(TEX, name))
    img.colorspace_settings.name = colorspace
    return img

def paper_bump(nt, strength, scale):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 6.0
    noise.inputs['Roughness'].default_value = 0.6
    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = strength
    bump.inputs['Distance'].default_value = 0.0004
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    return bump

def mat_front():
    m = bpy.data.materials.new('front'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = image('front.png'); t.extension = 'EXTEND'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.62
    b.inputs['Specular IOR Level'].default_value = 0.35
    bump = paper_bump(nt, 0.06, 900.0)
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def mat_back():
    m = bpy.data.materials.new('back'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = image('back.png'); t.extension = 'EXTEND'
    g = nt.nodes.new('ShaderNodeTexImage'); g.image = image('gloss.png', 'Non-Color'); g.extension = 'EXTEND'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    # matte soft-touch surface, glossy UV varnish inside the monogram
    rough = nt.nodes.new('ShaderNodeMapRange')
    rough.inputs['From Min'].default_value = 0.0; rough.inputs['From Max'].default_value = 1.0
    rough.inputs['To Min'].default_value = 0.58; rough.inputs['To Max'].default_value = 0.035
    nt.links.new(g.outputs['Color'], rough.inputs['Value'])
    nt.links.new(rough.outputs['Result'], b.inputs['Roughness'])
    nt.links.new(g.outputs['Color'], b.inputs['Coat Weight'])
    b.inputs['Coat Roughness'].default_value = 0.06
    b.inputs['Specular IOR Level'].default_value = 0.28
    # the varnish sits slightly raised on the sheet
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    bump.inputs['Distance'].default_value = 0.0006
    nt.links.new(g.outputs['Color'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Coat Normal'])
    return m

def mat_edge():
    m = bpy.data.materials.new('edge'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb('#4535E8')
    b.inputs['Roughness'].default_value = 0.5
    bump = paper_bump(nt, 0.12, 1400.0)
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def mat_ground():
    m = bpy.data.materials.new('ground'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = srgb('#D2D2CE')
    b.inputs['Roughness'].default_value = 0.72
    b.inputs['Specular IOR Level'].default_value = 0.3
    bump = paper_bump(nt, 0.03, 260.0)
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return m

M_FRONT, M_BACK, M_EDGE, M_GROUND = mat_front(), mat_back(), mat_edge(), mat_ground()

# ---------- card mesh ----------
def card(name, top, loc, rot_z=0.0, tilt=(0.0, 0.0)):
    """A card lying on its back face; `top` is 'front' or 'back' (the face that looks up)."""
    x, y, t = CW / 2, CH / 2, CT
    verts = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, t), (x, -y, t), (x, y, t), (-x, y, t)]
    faces = [(4, 5, 6, 7), (3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new(name='UV')
    top_uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    bottom_uv = [(1, 1), (0, 1), (0, 0), (1, 0)]      # mirrored: seen from below
    for poly in me.polygons:
        for k, li in enumerate(poly.loop_indices):
            uv.data[li].uv = top_uv[k] if poly.index == 0 else bottom_uv[k] if poly.index == 1 else (0.5, 0.5)
    top_m, bot_m = (M_FRONT, M_BACK) if top == 'front' else (M_BACK, M_FRONT)
    me.materials.append(top_m); me.materials.append(bot_m); me.materials.append(M_EDGE)
    for poly in me.polygons:
        poly.material_index = 0 if poly.index == 0 else 1 if poly.index == 1 else 2
    ob = bpy.data.objects.new(name, me); scene.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = (tilt[0], tilt[1], rot_z)
    return ob

def ground():
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    g = bpy.context.active_object; g.data.materials.append(M_GROUND); return g

def area(name, loc, target, size, power, color=(1, 1, 1), size_y=None):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.color = color
    ld.shape = 'RECTANGLE'; ld.size = size; ld.size_y = size_y or size
    ob = bpy.data.objects.new(name, ld); scene.collection.objects.link(ob); ob.location = loc
    d = Vector(target) - Vector(loc); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob

def softbox(name, loc, target, sx, sy, strength):
    """Emissive panel that fades towards its edges, so reflections in the varnish get a soft border."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    ob = bpy.context.active_object; ob.name = name; ob.scale = (sx, sy, 1)
    d = Vector(target) - Vector(loc); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['UV'], sep.inputs['Vector'])
    def bell(sock):
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'      # 2u - 1
        a.inputs[1].default_value = 2.0; a.inputs[2].default_value = -1.0; nt.links.new(sock, a.inputs[0])
        b = nt.nodes.new('ShaderNodeMath'); b.operation = 'POWER'; b.inputs[1].default_value = 2.0
        nt.links.new(a.outputs[0], b.inputs[0])
        c = nt.nodes.new('ShaderNodeMath'); c.operation = 'SUBTRACT'; c.inputs[0].default_value = 1.0
        nt.links.new(b.outputs[0], c.inputs[1])
        e = nt.nodes.new('ShaderNodeMath'); e.operation = 'POWER'; e.inputs[1].default_value = 1.6
        nt.links.new(c.outputs[0], e.inputs[0]); return e.outputs[0]
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(bell(sep.outputs['X']), mul.inputs[0]); nt.links.new(bell(sep.outputs['Y']), mul.inputs[1])
    amp = nt.nodes.new('ShaderNodeMath'); amp.operation = 'MULTIPLY'; amp.inputs[1].default_value = strength
    nt.links.new(mul.outputs[0], amp.inputs[0]); nt.links.new(amp.outputs[0], em.inputs['Strength'])
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    ob.data.materials.append(m); ob.visible_camera = False
    return ob

def camera(loc, target, lens, fstop=None, focus=None):
    cd = bpy.data.cameras.new('cam'); cd.lens = lens; cd.sensor_width = 36
    cd.clip_start = 0.01; cd.clip_end = 100
    ob = bpy.data.objects.new('cam', cd); scene.collection.objects.link(ob); ob.location = loc
    d = Vector(target) - Vector(loc); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    scene.camera = ob
    return ob

def world(strength):
    w = bpy.data.worlds.new('world'); w.use_nodes = True; scene.world = w
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.9, 0.9, 0.92, 1); bg.inputs['Strength'].default_value = strength

def stack(n, loc, rot_z, top='back', jitter=0.012, seed=3):
    rnd = random.Random(seed); obs = []
    for i in range(n):
        last = i == n - 1
        dx, dy = (0, 0) if last else (rnd.uniform(-jitter, jitter), rnd.uniform(-jitter, jitter))
        dr = 0 if last else rnd.uniform(-0.02, 0.02)
        obs.append(card(f'stack{i}', top, (loc[0] + dx, loc[1] + dy, loc[2] + i * (CT + 0.0003)), rot_z + dr))
    return obs

ground()

if SHOT == 'hero':
    # front and back lying next to each other, seen from above at an angle
    card('front', 'front', (-0.49, 0.03, 0.0), math.radians(-6))
    card('back', 'back', (0.49, -0.05, 0.0), math.radians(5))
    world(0.16)
    area('key', (-1.8, 1.6, 2.6), (0, 0, 0), 2.4, 60)
    softbox('gloss', (1.15, 1.75, 3.6), (0.49, -0.05, 0), 1.7, 1.5, 3.2)
    area('fill', (0.5, -2.6, 1.4), (0, 0, 0), 2.4, 5)
    camera((0.0, -1.75, 3.6), (0.0, -0.03, 0.0), 72)
    ASPECT = 16 / 10
elif SHOT == 'perspective':
    # stack with painted edges, top card shows the varnished back; a single card shows the front
    stack(12, (0.22, 0.16, 0.0), math.radians(22), top='back', jitter=0.007)
    card('single', 'front', (-0.50, -0.36, 0.0), math.radians(-12))
    world(0.14)
    area('key', (-1.9, -0.9, 2.0), (0.0, 0.0, 0.05), 2.2, 46)
    softbox('gloss', (1.05, 2.60, 1.20), (0.22, 0.16, 0.1), 1.7, 1.0, 0.95)
    area('rim', (2.4, -1.2, 0.7), (0.2, 0.0, 0.05), 1.4, 8)
    camera((-0.62, -2.05, 0.86), (-0.06, -0.08, 0.03), 85, fstop=22, focus=(0.05, -0.2, 0.08))
    ASPECT = 16 / 10
elif SHOT == 'edge':
    # macro: thickness and edge colour
    stack(9, (0.0, 0.0, 0.0), math.radians(33), top='back', jitter=0.012, seed=7)
    world(0.14)
    area('key', (-1.4, -1.4, 1.4), (0, 0, 0.04), 1.8, 28)
    softbox('gloss', (1.10, 2.10, 0.72), (0, 0, 0.08), 1.3, 0.7, 0.8)
    camera((-0.62, -1.25, 0.34), (0.0, -0.08, 0.035), 100, fstop=32, focus=(-0.1, -0.33, 0.04))
    ASPECT = 16 / 10

# ---------- render settings ----------
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = SAMPLES
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.02
try:
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception as exc:  # denoiser not built in
    print('denoiser unavailable:', exc); scene.cycles.use_denoising = False
scene.cycles.max_bounces = 6
scene.render.threads_mode = 'AUTO'
scene.render.resolution_x = WIDTH
scene.render.resolution_y = int(WIDTH / ASPECT)
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = 0.38
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('rendered', OUT)
