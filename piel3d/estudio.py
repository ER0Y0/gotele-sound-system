"""Estudio común para bpy 5.3 (Cycles en GPU). from estudio import *"""
import bpy, math, os, sys
from mathutils import Vector

def nuevo(ancho=1600, alto=1000, muestras=96, transparente=True):
    """Escena vacía. Cámara ortográfica de frente: el plano XZ es la pantalla (X derecha, Z arriba), la cámara mira hacia +Y.
    16 unidades de ancho; 1 unidad = ancho/16 px. Lo que tiene Y menor está más cerca."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'CUDA'; p.get_devices()
    for d in p.devices: d.use = d.type == 'CUDA'
    s.render.engine = 'CYCLES'; s.cycles.device = 'GPU'
    s.cycles.samples = int(os.environ.get('MUESTRAS', muestras)); s.cycles.use_denoising = True
    s.cycles.max_bounces = 10; s.cycles.transmission_bounces = 10; s.cycles.sample_clamp_indirect = 6
    e = float(os.environ.get('ESCALA', 1))
    s.render.resolution_x, s.render.resolution_y = int(ancho * e), int(alto * e)
    s.render.film_transparent = transparente; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    c = bpy.data.cameras.new('cam'); c.type = 'ORTHO'; c.ortho_scale = 16
    o = bpy.data.objects.new('cam', c); o.location = (0, -30, 0); o.rotation_euler = (math.pi / 2, 0, 0)
    s.collection.objects.link(o); s.camera = o
    return s

def mundo(arriba=(.75, .85, 1), medio=(.05, .06, .09), abajo=(.35, .33, .32), fuerza=1.0, horizonte=.5, dureza=.04):
    """Entorno que se refleja en el cromo: cielo, banda oscura del horizonte y suelo. El contraste de aquí ES el aspecto del cromo."""
    w = bpy.data.worlds.new('mundo'); bpy.context.scene.world = w; w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    tc, sep, r = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeValToRGB')
    m = n.new('ShaderNodeMapRange'); m.inputs[1].default_value = -1
    l.new(tc.outputs['Generated'], sep.inputs[0]); l.new(sep.outputs['Z'], m.inputs[0]); l.new(m.outputs[0], r.inputs[0])
    el = r.color_ramp.elements; el[0].position = 0; el[0].color = (*abajo, 1); el[1].position = 1; el[1].color = (*arriba, 1)
    for pos, col in ((horizonte - dureza, tuple(x * .6 for x in abajo)), (horizonte, medio), (horizonte + dureza * 1.5, tuple(x * .55 for x in arriba))):
        e = el.new(pos); e.color = (*col, 1)
    l.new(r.outputs[0], n['Background'].inputs[0]); n['Background'].inputs[1].default_value = fuerza
    return w

def panel(pos, mira=(0, 0, 0), tam=(4, 1), energia=300, color=(1, 1, 1)):
    """Luz de estudio rectangular. Alargadas y finas dan los brillos nítidos típicos del producto."""
    d = bpy.data.lights.new('panel', 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = tam; d.energy = energia; d.color = color
    o = bpy.data.objects.new('panel', d); o.location = pos
    o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o); return o

def mat(nombre, color=(.8, .8, .8), **k):
    """Material Principled. k: metal, rugosidad, transmision, ior, barniz, barniz_rug, emision(color), fuerza, anis, alfa, pelicula(nm), subsup."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs
    b['Base Color'].default_value = (*color, 1)
    for clave, ent in dict(metal='Metallic', rugosidad='Roughness', transmision='Transmission Weight', ior='IOR', barniz='Coat Weight', barniz_rug='Coat Roughness',
                           fuerza='Emission Strength', anis='Anisotropic', alfa='Alpha', pelicula='Thin Film Thickness', subsup='Subsurface Weight').items():
        if clave in k: b[ent].default_value = k[clave]
    if 'emision' in k: b['Emission Color'].default_value = (*k['emision'], 1)
    return m

cromo = lambda c=(.93, .94, .96), r=.03: mat('cromo', c, metal=1, rugosidad=r)
titanio = lambda c=(.55, .56, .58), r=.28: mat('titanio', c, metal=1, rugosidad=r, anis=.7)
anodizado = lambda c, r=.2: mat('anodizado', c, metal=1, rugosidad=r, barniz=.4, barniz_rug=.05)
iridiscente = lambda c=(.9, .9, .95), nm=420: mat('iridiscente', c, metal=1, rugosidad=.06, pelicula=nm)
cristal = lambda c=(1, 1, 1), r=0.0: mat('cristal', c, transmision=1, ior=1.45, rugosidad=r)
plastico = lambda c, r=.08: mat('plastico', c, transmision=.85, ior=1.4, rugosidad=r, barniz=1, barniz_rug=.02)
laca = lambda c, r=.25: mat('laca', c, rugosidad=r, barniz=1, barniz_rug=.02)
goma = lambda c=(.015, .016, .02): mat('goma', c, rugosidad=.6)
luz = lambda c, f=4: mat('luz', (0, 0, 0), emision=c, fuerza=f)

def pantalla(ruta, fuerza=1.0):
    """Material que emite una imagen (PNG de la interfaz) usando las UV."""
    m = bpy.data.materials.new('pantalla'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links
    t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ruta); b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Roughness'].default_value = .1
    l.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = fuerza
    return m

def objeto(malla, material=None, pos=(0, 0, 0), suave=True):
    o = bpy.data.objects.new(malla.name, malla); o.location = pos; bpy.context.scene.collection.objects.link(o)
    if material: malla.materials.append(material)
    if suave and hasattr(malla, 'polygons'): malla.shade_smooth()
    return o

def svg(d, ruta_tmp, escala, material, fondo=.3, bisel=.08, pasos=6, y=0, centro=(0, 0)):
    """Una silueta SVG (atributo d; admite huecos con varios subtrazados) convertida en pieza maciza con canto biselado.
    escala: unidades por px del SVG. centro: punto del SVG que va al origen. y: profundidad de la cara (menor = más cerca)."""
    open(ruta_tmp, 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000"><path d="{d}"/></svg>')
    antes = set(bpy.data.objects); bpy.ops.import_curve.svg(filepath=ruta_tmp); sal = []
    for o in set(bpy.data.objects) - antes:
        c = o.data; c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.resolution_u = 24
        # el importador trae 1 px = 0.0254/96*100... se mide y se corrige con el tamaño real
        k = escala / PX; c.extrude = fondo / 2 / k; c.bevel_depth = bisel / k; c.bevel_resolution = pasos; c.offset = -bisel / k
        o.scale = (k, k, k); o.rotation_euler = (math.pi / 2, 0, 0)
        o.location = (-centro[0] * escala, y + fondo / 2, -(1000 - centro[1]) * escala)
        c.materials.clear(); c.materials.append(material); sal.append(o)
    return sal[0] if len(sal) == 1 else sal

PX = .0254 / 96  # metros por px en el importador SVG

def modificar(o, tipo, **k):
    m = o.modifiers.new(tipo, tipo)
    for a, v in k.items(): setattr(m, a, v)
    return o

def render(ruta):
    s = bpy.context.scene; s.render.filepath = ruta; bpy.ops.render.render(write_still=True); print('hecho', ruta)
