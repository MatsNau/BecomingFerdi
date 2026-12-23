# Bausteine für Grease-Pencil-Zeichendateien (aus dem Anime-Projekt: Shot 08 setup_auge2d.py, Shot 04 setup_jaeger2d.py).
# Import:  sys.path.insert(0, <ReplicantCycle>/scripts); import gp_basis as gb
# Ortho-Kamera 1,92 → 1 mm = 1 px. Kamera blickt nach +Y, Bildebene = XZ. View Layer „Render“ / „Zeichnen“.
import bpy, os, math, random

W, H, FPS = 1920, 1080, 25
ORTHO = 1.92
VL_RENDER, VL_DRAW = "Render", "Zeichnen"
PAPIER = "#ebe8e1"

#  Name,               Typ,    Ø,   Einheit, Material (fest), Druck→Dicke, Stabilisator
BRUSHES = [
    ("Anime Skizze",     "DRAW", 6,   "px", "H_Skizze",     True,  False),
    ("Anime Kontur",     "DRAW", 4.0, "mm", "L_Schwarz",    True,  True),
    ("Anime Innenlinie", "DRAW", 2.6, "mm", "L_Schwarz",    True,  True),
    ("Anime Farblinie",  "DRAW", 2.6, "mm", None,           True,  True),   # Farbe = aktives Material (Neon, Licht)
    ("Anime Trennlinie", "DRAW", 4,   "px", "H_Trenn",      False, True),
    ("Anime Fuellen",    "FILL", 2,   "px", None,           False, False),
]
PRESSURE_CURVE = [(0.0, 0.15), (0.3, 0.75), (1.0, 1.0)]
SCRIBBLE = [   # (Name, Material, Farbe, Ø px Bildschirm) – roh, ohne Stabilisator (Anime-Projekt Shot 04/06)
    ("Anime Scribble", "H_Scribble", "#2a2a30", 4),
    ("Anime Scribble Rot", "H_Scribble_Rot", "#d8382c", 4),
]
SCRIBBLE_DRUCK = [(0.0, 0.25), (0.5, 0.7), (1.0, 1.0)]
LINES = [("L_Schwarz", "#0b0b0b")]
HELPERS = [("H_Skizze", "#3d8bff"), ("H_Trenn", "#ff3b30"), ("H_Rand", "#30c060")]


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgba(h, a=1.0):
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)


def px_to_world(px, py):
    return (px / W - 0.5) * ORTHO, (0.5 - py / H) * ORTHO * H / W


def radius_m(breite_px):
    return breite_px / 2 * ORTHO / W


def fcurves(id_block):
    from bpy_extras import anim_utils
    ad = id_block.animation_data
    return anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves


def stepped(fc, step, noise_strength=None):
    if noise_strength:
        m = fc.modifiers.new("NOISE")
        m.strength, m.scale, m.phase = noise_strength, 4.0, random.uniform(0, 100)
    s = fc.modifiers.new("STEPPED")
    s.frame_step, s.frame_offset = float(step), 1.0


def collection(sc, name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c


def setup_scene(name, frame_end, hintergrund=PAPIER):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = name
    r = sc.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    r.fps = FPS
    sc.frame_start, sc.frame_end = 1, frame_end
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    world = bpy.data.worlds.new("Welt")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = rgba(hintergrund)
    sc.world = world
    sc.view_layers[0].name = VL_RENDER
    draw = sc.view_layers.new(VL_DRAW)
    draw.use = False
    for win in bpy.context.window_manager.windows:
        win.view_layer = draw
    ts = sc.tool_settings
    ts.gpencil_sculpt.lock_axis = "AXIS_Y"
    ts.gpencil_stroke_placement_view3d = "ORIGIN"     # jede Zeichnung liegt in der Ebene ihres Objekts
    ts.gpencil_paint.unified_paint_settings.use_unified_size = False
    return sc


def setup_camera(sc, wackeln_px=0.0):
    cam = bpy.data.cameras.new("Kamera")
    cam.type = "ORTHO"
    cam.ortho_scale = ORTHO
    cam.clip_start, cam.clip_end = 0.1, 20
    ob = bpy.data.objects.new("Kamera", cam)
    ob.location = (0, -5, 0)
    ob.rotation_euler = (math.radians(90), 0, 0)
    sc.collection.objects.link(ob)
    sc.camera = ob
    if wackeln_px:
        for attr in ("shift_x", "shift_y"):            # Bildstand-Wackeln auf 2s
            cam.keyframe_insert(attr, frame=1)
        for fc in fcurves(cam):
            stepped(fc, 2, wackeln_px / W)
    return ob


def plane(name, w, h, y, coll):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-w, 0, -h), (w, 0, -h), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new()
    for loop, co in zip(uv.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop.uv = co
    ob = bpy.data.objects.new(name, mesh)
    ob.location = (0, y, 0)
    coll.objects.link(ob)
    ob.hide_select = True
    mat = bpy.data.materials.new(name)
    mesh.materials.append(mat)
    return ob, mat


def bild_ebene(name, pfad, mitte_px, w_px, h_px, y, coll, sequenz=0, gamma=1.0, zyklisch=False):
    """Bild/Bildfolge als unbeleuchtete Ebene (1 mm = 1 px). Für Pausvorlagen."""
    ob, mat = plane(name, w_px / 2 / 1000, h_px / 2 / 1000, y, coll)
    x, z = px_to_world(*mitte_px)
    ob.location.x, ob.location.z = x, z
    n, l = mat.node_tree.nodes, mat.node_tree.links
    n.clear()
    tex = n.new("ShaderNodeTexImage")
    img = bpy.data.images.load(pfad)
    tex.image = img
    if sequenz:
        img.source = "SEQUENCE"
        iu = tex.image_user
        iu.frame_duration, iu.frame_start, iu.frame_offset = sequenz, 1, 0
        iu.use_auto_refresh = True
        iu.use_cyclic = zyklisch
    gm = n.new("ShaderNodeGamma")
    gm.inputs["Gamma"].default_value = gamma           # < 1 hellt dunkle Vorlagen zum Abpausen auf
    em = n.new("ShaderNodeEmission")
    out = n.new("ShaderNodeOutputMaterial")
    l.new(tex.outputs["Color"], gm.inputs["Color"])
    l.new(gm.outputs["Color"], em.inputs["Color"])
    l.new(em.outputs[0], out.inputs["Surface"])
    return ob


def gp_material(name, hexcol, stroke):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    bpy.data.materials.create_gpencil_data(m)
    s = m.grease_pencil
    if stroke:
        s.color, s.fill_color = rgba(hexcol), (0, 0, 0, 0)
    else:
        s.color, s.fill_color = rgba(hexcol), rgba(hexcol)   # Linie in Flächenfarbe (sonst „fully transparent“)
        s.show_stroke, s.show_fill = False, True
    return m


def border_stroke(layer, mat_index):
    d = layer.frames.new(1).drawing
    d.add_strokes([5])
    w, h = ORTHO / 2, ORTHO * H / W / 2
    st = d.strokes[0]
    st.material_index = mat_index
    for i, (x, z) in enumerate([(-w, -h), (w, -h), (w, h), (-w, h), (-w, -h)]):
        st.points[i].position = (x, 0, z)
        st.points[i].radius = radius_m(3)
        st.points[i].opacity = 1.0


def setup_gp(coll, objekte, palette=(), retro_fx=False):
    """objekte: [(Name, y, [(Ebene, rendert, Deckkraft), …] von unten nach oben, Keys, Temp_Borders)]"""
    mats = [gp_material(n, c, True) for n, c in LINES + HELPERS] + [gp_material(n, c, False) for n, c in palette]
    obs = {}
    for name, y, layers, keys, borders in objekte:
        gp = bpy.data.grease_pencils.new(name)
        ob = bpy.data.objects.new(name, gp)
        coll.objects.link(ob)
        ob.location = (0, y, 0)
        for m in mats:
            gp.materials.append(m)
        for lname, render, opac in layers:
            lay = gp.layers.new(lname, set_active=False)
            lay.opacity = opac
            lay.use_lights = False
            if not render:
                lay.viewlayer_render = VL_DRAW
            if lname.endswith("Skizze"):
                lay.tint_color = rgba("#3d8bff")[:3]
                lay.tint_factor = 0.8
            for k in keys:
                lay.frames.new(k)
        if borders:
            b = gp.layers.new("Temp_Borders", set_active=False)
            b.viewlayer_render = VL_DRAW
            b.use_lights = False
            border_stroke(b, [m.name for m in gp.materials].index("H_Rand"))
            b.hide = True
        if retro_fx:                                   # Retro-Linie wie PolyPaint: Blur 2,5 px + schwacher Glow
            blur = ob.shader_effects.new("Blur", "FX_BLUR")
            blur.size, blur.samples = (2.5, 2.5), 8
            glow = ob.shader_effects.new("Glow", "FX_GLOW")
            glow.mode, glow.threshold = "LUMINANCE", 0.333
            glow.size, glow.opacity, glow.glow_color = (50, 50), 0.15, (1.0, 0.92, 0.92)
        for attr, wert in (("onion_mode", "RELATIVE"), ("ghost_before_range", 1), ("ghost_after_range", 1)):
            if hasattr(gp, attr):
                setattr(gp, attr, wert)
        obs[name] = ob
    return obs


def set_curve(mapping, pts):
    c = mapping.curves[0]
    while len(c.points) > 2:
        c.points.remove(c.points[1])
    c.points[0].location = pts[0]
    c.points[1].location = pts[-1]
    for p in pts[1:-1]:
        c.points.new(*p)
    mapping.update()


def _aktiviere(ob, pinsel):
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    with bpy.context.temp_override(window=win, area=area, region=region, active_object=ob, object=ob):
        if ob.mode != "PAINT_GREASE_PENCIL":
            bpy.ops.object.mode_set(mode="PAINT_GREASE_PENCIL")
        bpy.ops.brush.asset_activate(asset_library_type="LOCAL", relative_asset_identifier="Brush/" + pinsel)


def setup_brushes(ob, scribble=True, start="Anime Scribble"):
    """Pinsel als Kopien von Blenders Essentials „Pencil“/„Fill“ (nie brushes.new – sonst unsichtbare Striche)."""
    lib = os.path.join(os.path.dirname(bpy.app.binary_path), "%d.%d" % bpy.app.version[:2],
                       "datafiles", "assets", "brushes", "essentials_brushes-gp_draw.blend")
    with bpy.data.libraries.load(lib) as (src, dst):
        dst.brushes = ["Pencil", "Fill"]
    base = {"DRAW": bpy.data.brushes["Pencil"], "FILL": bpy.data.brushes["Fill"]}
    for name, typ, dia, unit, mat, pressure, stabil in BRUSHES:
        b = base[typ].copy()
        b.name = name
        if unit == "mm":
            b.use_locked_size = "SCENE"
            b.unprojected_size = dia / 1000
        else:
            b.use_locked_size = "VIEW"
            b.size = int(dia)
        b.strength = 1.0
        b.use_pressure_strength = False
        b.use_pressure_size = pressure
        gs = b.gpencil_settings
        gs.use_strength_pressure = False
        gs.pen_strength, gs.hardness, gs.caps_type = 1.0, 1.0, "ROUND"
        if pressure:
            set_curve(b.curve_size, PRESSURE_CURVE)
            set_curve(gs.curve_sensitivity, PRESSURE_CURVE)
        if mat:
            gs.use_material_pin = True
            gs.material = bpy.data.materials[mat]
        if typ == "DRAW":
            gs.active_smooth_factor = 0.35 if stabil else 0.15
            gs.use_settings_postprocess = True
            gs.pen_smooth_factor = 0.5 if stabil else 0.2
            gs.pen_smooth_steps = 1
            gs.pen_subdivision_steps = 0
            gs.simplify_factor = 0.0
            b.use_smooth_stroke = stabil
            b.smooth_stroke_radius, b.smooth_stroke_factor = 20, 0.6
            gs.use_settings_stabilizer = stabil
        else:   # Füllen: Präzision 4, Dilate 3, Größe 2 px (Anime-Projekt §9)
            gs.fill_layer_mode = "VISIBLE"
            gs.fill_extend_mode = "EXTEND"
            gs.extend_stroke_factor = 0.05
            gs.dilate = 3
            gs.fill_factor = 4
            gs.use_auto_remove_fill_guides = True
        b.asset_mark()
    if scribble:
        for name, mat, farbe, dia in SCRIBBLE:
            m = gp_material(mat, farbe, True)
            for o in [o for o in bpy.data.objects if o.type == "GREASEPENCIL"]:
                if m.name not in [x.name for x in o.data.materials if x]:
                    o.data.materials.append(m)
            b = bpy.data.brushes["Anime Skizze"].copy()
            b.name = name
            b.use_locked_size = "VIEW"
            b.size = dia
            b.use_pressure_size = True
            set_curve(b.curve_size, SCRIBBLE_DRUCK)
            gs = b.gpencil_settings
            set_curve(gs.curve_sensitivity, SCRIBBLE_DRUCK)
            gs.use_strength_pressure = True            # Bleistift-Gefühl: leichter Druck = blasser
            gs.use_material_pin, gs.material = True, m
            gs.use_settings_stabilizer = False         # roh, folgt dem Stift ohne Verzögerung
            b.use_smooth_stroke = False
            gs.use_settings_postprocess = False
            gs.active_smooth_factor = gs.pen_smooth_factor = gs.simplify_factor = 0.0
            b.asset_mark()
        ob.active_material_index = [x.name for x in ob.data.materials].index("H_Scribble")
    _aktiviere(ob, start)
    for b in [b for b in bpy.data.brushes if not b.name.startswith("Anime")]:
        bpy.data.brushes.remove(b)


def setup_viewport(onion=True):
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type == "VIEW_3D":
                sp = area.spaces.active
                sp.shading.type = "MATERIAL"
                sp.shading.use_scene_world = True
                sp.region_3d.view_perspective = "CAMERA"
                sp.overlay.show_floor = False
                sp.overlay.show_axis_x = sp.overlay.show_axis_y = False
                sp.overlay.use_gpencil_onion_skin = onion
