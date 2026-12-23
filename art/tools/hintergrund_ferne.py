# Ferner Hintergrund fuer Akt 1: 3D-Landschaft bei Nacht -> je Parallax-Ebene ein Render -> Kuwahara (gemalt).
#
#   blender -b --factory-startup -P art/tools/hintergrund_ferne.py -- [--nur 0,2] [--vorschau]
#
# Ausgabe:
#   public/bg/ferne_<i>.webp       Ebenen fuer das Spiel (RGBA)
#   art/hintergrund/ferne_<i>.png  dieselben als PNG zum Anschauen
#   src/render/bg_layers.json      Lage der Ebenen (Parallax-Faktor, Ankerzeile, Lichter)
#   art/hintergrund/ferne.blend    die Szene zum Weiterbauen
#
# Einheiten: 1 Blender-Einheit = 1 virtuelle Spieleinheit (Spielhoehe 500). Gerendert mit PX Pixeln je Einheit.
# Kamera orthografisch und waagrecht: Bildzeile = (oben - z) * PX, die Tiefe (y) verschiebt nichts.
import bpy, bmesh, os, sys, json, math, random
from mathutils import Vector, noise

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_GAME = os.path.join(ROOT, "public", "bg")
OUT_ART = os.path.join(ROOT, "art", "hintergrund")
JSON_OUT = os.path.join(ROOT, "src", "render", "bg_layers.json")

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
VORSCHAU = "--vorschau" in argv
NUR = None
if "--nur" in argv:
    NUR = {int(v) for v in argv[argv.index("--nur") + 1].split(",")}
PX = 1.0 if VORSCHAU else 2.0

# Kamera im Spiel: camX von -300 bis 5300 + 260 - 720 (schmalstes Bild); Bild bis 1280 breit
CAM_MIN, CAM_MAX, VIEW_MAX, RAND = -300, 4840, 1280, 40

# Ebenen: Parallax-Faktor (wie backdrop.ts), Grundlinie relativ zum Horizont, Bildhoehe ueber/unter der Grundlinie
EBENEN = [
    dict(name="horizont", f=0.10, base=-22, oben=170, unten=60, kuwa=10, dunst=0.5, hell=0.72),
    dict(name="huegel", f=0.20, base=4, oben=120, unten=60, kuwa=12, dunst=0.3, hell=0.56),
    dict(name="baeume", f=0.34, base=30, oben=150, unten=60, kuwa=16, dunst=0.12, hell=0.42),
    dict(name="felder", f=0.52, base=52, oben=90, unten=50, kuwa=16, dunst=0.04, hell=0.32),
]
for e in EBENEN:
    e["w"] = int(math.ceil((CAM_MAX - CAM_MIN) * e["f"] + VIEW_MAX + 2 * RAND))
    e["h"] = e["oben"] + e["unten"]

FENSTER = (1.0, 0.72, 0.38)


def hx(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c) + (a,)


DUNST = hx("#1f2b44")[:3]


# ------------------------------------------------------------------ Materialien

def mat(name, farbe, emit=0.0, rau=1.0, farbe2=None, skala=0.05):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = farbe
    if farbe2:                                       # Farbflecken -> Futter fuer den Kuwahara-Pinsel
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz_ = nt.nodes.new("ShaderNodeTexNoise")
        nz_.inputs["Scale"].default_value = skala
        nz_.inputs["Detail"].default_value = 3
        nz_.inputs["Roughness"].default_value = 0.55
        nt.links.new(tc.outputs["Object"], nz_.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = 0.38, 0.62
        cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = farbe, farbe2
        nt.links.new(nz_.outputs["Fac"], cr.inputs["Fac"])
        nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rau
    if emit:
        b.inputs["Emission Color"].default_value = farbe
        b.inputs["Emission Strength"].default_value = emit
    return m


M = {}


def materialien():
    M["acker"] = mat("Acker", hx("#202d45"), farbe2=hx("#3a4862"), skala=0.035)
    M["acker2"] = mat("Acker_dunkel", hx("#121b2b"), farbe2=hx("#222c40"), skala=0.05)
    M["wiese"] = mat("Wiese", hx("#1c2e3e"), farbe2=hx("#33485a"), skala=0.025)
    M["baum"] = mat("Baum", hx("#18283a"), farbe2=hx("#34505e"), skala=0.18)
    M["baum2"] = mat("Baum_dunkel", hx("#111d2c"), farbe2=hx("#2a4048"), skala=0.2)
    M["stamm"] = mat("Stamm", hx("#15161d"))
    M["wand"] = mat("Wand", hx("#4a5468"))
    M["wand2"] = mat("Wand_Ziegel", hx("#4b3e44"))
    M["dach"] = mat("Dach", hx("#2a2a38"))
    M["dach2"] = mat("Dach_rot", hx("#4a2e35"))
    M["schloss"] = mat("Schloss", hx("#5a6276"))
    M["turm"] = mat("Windrad", hx("#8d99b0"), rau=0.6)
    M["fenster"] = mat("Fenster", FENSTER + (1,), emit=6.0)
    M["laterne"] = mat("Laterne", hx("#ffc46e"), emit=10.0)
    M["rot"] = mat("Warnlicht", hx("#ff3020"), emit=8.0)


# ------------------------------------------------------------------ Geometrie-Helfer

def obj(name, me, coll, m=None):
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    if m:
        o.data.materials.append(m)
    return o


def quader(coll, name, x, y, z, sx, sy, sz, m):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((x + v.co.x * sx, y + v.co.y * sy, z + (v.co.z + 0.5) * sz))
    bm.to_mesh(me)
    bm.free()
    return obj(name, me, coll, m)


def dach(coll, name, x, y, z, sx, sy, h, m):
    """Satteldach, First laeuft in x-Richtung (Traufseite zur Kamera)."""
    me = bpy.data.meshes.new(name)
    a, b = sx / 2, sy / 2
    vs = [(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z),
          (x - a, y, z + h), (x + a, y, z + h)]
    fs = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    me.from_pydata(vs, [], fs)
    return obj(name, me, coll, m)


def kegel(coll, name, x, y, z, r, h, m, ecken=8):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=ecken, radius1=r, radius2=0, depth=h)
    for v in bm.verts:
        v.co = Vector((x + v.co.x, y + v.co.y, z + v.co.z + h / 2))
    bm.to_mesh(me)
    bm.free()
    return obj(name, me, coll, m)


def zylinder(coll, name, x, y, z, r0, r1, h, m, ecken=10):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=ecken, radius1=r0, radius2=r1, depth=h)
    for v in bm.verts:
        v.co = Vector((x + v.co.x, y + v.co.y, z + v.co.z + h / 2))
    bm.to_mesh(me)
    bm.free()
    return obj(name, me, coll, m)


def krone(coll, name, x, y, z, rx, rz, m, seed, rauh=0.32):
    """Knubbelige Baumkrone: Ikosphaere mit Rauschen verbeult."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    off = Vector((seed * 3.7, seed * 1.3, seed * 5.1))
    for v in bm.verts:
        n = v.co.normalized()
        d = 1 + rauh * noise.noise(n * 2.2 + off) + 0.2 * noise.noise(n * 5.5 + off) + 0.08 * noise.noise(n * 11 + off)
        v.co = Vector((x + n.x * rx * d, y + n.y * rx * d, z + n.z * rz * d))
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, coll, m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def gelaende(coll, name, x0, x1, tiefe, rise, unten, hoehe, m):
    """Gelaende-Band: hinten (y = tiefe) liegt die Kante bei z = hoehe(x), vorne faellt es auf -rise und
    dann senkrecht bis unter den Bildrand. hoehe(x, t) mit t = 0 vorne .. 1 hinten."""
    me = bpy.data.meshes.new(name)
    nx = int((x1 - x0) / 4) + 1
    ny = 8
    vs, fs = [], []
    for j in range(ny):
        t = j / (ny - 1)
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1)
            vs.append((x, t * tiefe, hoehe(x, t) - (1 - t) * rise))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            fs.append((a, a + 1, a + nx + 1, a + nx))
    base = len(vs)
    for i in range(nx):                              # Schuerze nach unten
        x = vs[i][0]
        vs.append((x, 0, -unten - 20))
    for i in range(nx - 1):
        fs.append((base + i, base + i + 1, i + 1, i))
    me.from_pydata(vs, [], fs)
    o = obj(name, me, coll, m)
    for p in o.data.polygons:
        p.use_smooth = True
    return lambda x, t: hoehe(x, t) - (1 - t) * rise   # Bodenhoehe fuer Objekte in Tiefe t


def nz(x, f, s):
    return noise.noise(Vector((x * f, s * 1.7, s * 0.3)))


# ------------------------------------------------------------------ Bausteine

def haus(coll, x, y, z, rng, gross=1.0, licht=0.5, lichter=None):
    w = (26 + rng.random() * 22) * gross
    d = 18 * gross
    h = (14 + rng.random() * 6) * gross
    wand = M["wand2"] if rng.random() < 0.5 else M["wand"]
    quader(coll, "Haus", x, y, z, w, d, h, wand)
    dach(coll, "Dach", x, y, z + h, w + 2, d + 2, h * (0.55 + rng.random() * 0.3),
         M["dach2"] if rng.random() < 0.5 else M["dach"])
    n = max(1, int(w / 9))
    for k in range(n):
        if rng.random() < licht:
            fx = x - w / 2 + (k + 0.5) * w / n
            quader(coll, "Fenster", fx, y - d / 2 - 0.3, z + h * 0.35, 2.6 * gross, 0.4, 3.2 * gross, M["fenster"])
            if lichter is not None:
                lichter.append((fx, z + h * 0.5))
    return w


def kirche(coll, x, y, z, s=1.0):
    quader(coll, "Kirchenschiff", x + 22 * s, y, z, 40 * s, 20 * s, 20 * s, M["wand"])
    dach(coll, "Kirchendach", x + 22 * s, y, z + 20 * s, 42 * s, 22 * s, 14 * s, M["dach"])
    quader(coll, "Kirchturm", x, y, z, 13 * s, 13 * s, 48 * s, M["wand"])
    kegel(coll, "Turmspitze", x, y, z + 48 * s, 9.5 * s, 42 * s, M["dach"], ecken=4)
    quader(coll, "Turmuhr", x, y - 6.8 * s, z + 38 * s, 3 * s, 0.4, 3 * s, M["laterne"])


def schloss(coll, x, y, z, s=1.0):
    """Neugotisches Schloss als ferne Silhouette auf dem Berg."""
    quader(coll, "Schloss", x, y, z, 70 * s, 26 * s, 26 * s, M["schloss"])
    dach(coll, "Schlossdach", x, y, z + 26 * s, 72 * s, 28 * s, 12 * s, M["dach"])
    for dx, h, r in ((-36, 46, 7), (34, 40, 6), (-8, 58, 6.5), (14, 34, 4.5)):
        zylinder(coll, "Schlossturm", x + dx * s, y - 4, z, r * s, r * s, h * s, M["schloss"])
        kegel(coll, "Turmhelm", x + dx * s, y - 4, z + h * s, r * 1.25 * s, r * 2.6 * s, M["dach"])
    for k in range(5):
        quader(coll, "Schlossfenster", x - 26 * s + k * 13 * s, y - 13.3 * s, z + 12 * s, 2.4 * s, 0.4, 4 * s,
               M["fenster"])


def windrad(coll, x, y, z, h, rng, lichter, oben):
    zylinder(coll, "Windradturm", x, y, z, h * 0.028, h * 0.014, h, M["turm"])
    quader(coll, "Gondel", x, y, z + h - h * 0.02, h * 0.06, h * 0.12, h * 0.04, M["turm"])
    w0 = rng.random() * 120
    for k in range(3):
        a = math.radians(w0 + k * 120)
        L = h * 0.62
        me = bpy.data.meshes.new("Fluegel")
        c, s_ = math.cos(a), math.sin(a)
        b = h * 0.022
        hub = Vector((x, y - h * 0.07, z + h))
        pts = [hub + Vector((-s_ * b, 0, c * b)), hub + Vector((c * L, 0, s_ * L)), hub + Vector((s_ * b, 0, -c * b))]
        me.from_pydata([tuple(p) for p in pts], [], [(0, 1, 2)])
        obj("Fluegel", me, coll, M["turm"])
    quader(coll, "Warnlicht", x, y - h * 0.07, z + h + h * 0.025, 1.4, 0.5, 1.4, M["rot"])
    lichter.append({"x": x, "y": oben - (z + h + h * 0.03), "art": "warn"})


# ------------------------------------------------------------------ Ebenen

def ebene_horizont(coll, e, rng, lichter):
    w, x0 = e["w"], 0.0
    def hoehe(x, t):
        # sanfte Hoehenzuege, rechts (Richtung Pattensen) flacher; Schlossberg bei x ~ 760
        berg = 46 * math.exp(-((x - 760) / 150) ** 2)
        return 10 * nz(x, 0.0025, 1) + 7 * nz(x, 0.009, 2) + berg + 14 * (1 - min(1, x / w * 1.4))
    hoehe = gelaende(coll, "Horizont", x0 - 20, w + 20, 80, 30, e["unten"], hoehe, M["wiese"])
    schloss(coll, 760, 60, hoehe(760, 0.75) - 4, 0.55)
    # Baumtupfer auf dem Kamm
    for i in range(160):
        x = rng.random() * w
        if abs(x - 760) < 40:
            continue
        t = 0.7 + rng.random() * 0.3
        krone(coll, "Kammbaum", x, t * 80, hoehe(x, t) - 4, 5 + rng.random() * 6, 4 + rng.random() * 5, M["baum"], i)
    # Windpark links (Zeltdisco-Seite) und rechts
    for x in (180, 255, 330, 1420, 1500):
        windrad(coll, x, 70, hoehe(x, 0.85) - 2, 66 + rng.random() * 12, rng, lichter, e["oben"])
    # Pattensen am Ende: Kirche + Haeuserzeile mit Lichtern
    kirche(coll, 1320, 40, hoehe(1320, 0.5) - 3, 0.8)
    x = 1120
    while x < 1560:
        if abs(x - 1330) > 30:
            haus(coll, x, 30 + rng.random() * 10, hoehe(x, 0.4) - 3, rng, 0.6 + rng.random() * 0.2, 0.7)
        x += 18 + rng.random() * 12
    for i in range(46):                              # Strassenlaternen als Lichtpunkte
        lx = 1100 + rng.random() * 480
        quader(coll, "Laterne", lx, 20, hoehe(lx, 0.25) - 1, 1.2, 0.5, 1.2, M["laterne"])


def ebene_huegel(coll, e, rng, lichter):
    w = e["w"]
    def hoehe(x, t):
        return 12 * nz(x, 0.003, 11) + 6 * nz(x, 0.011, 12)
    hoehe = gelaende(coll, "Huegel", -20, w + 20, 70, 26, e["unten"], hoehe, M["acker"])
    # Hoefe mit Baumgruppen
    for hx_ in (260, 900, 1520, 2150):
        y = 40
        z = hoehe(hx_, 0.55) - 2
        haus(coll, hx_, y, z, rng, 0.8, 0.5, None)
        haus(coll, hx_ + 34, y + 6, z, rng, 0.7, 0.2, None)
        for k in range(7):
            krone(coll, "Hofbaum", hx_ - 30 + rng.random() * 90, y + 14, z + 12 + rng.random() * 10,
                  9 + rng.random() * 7, 10 + rng.random() * 8, M["baum"], 100 + hx_ + k)
    # Hecken/Baumgruppen verstreut
    for i in range(70):
        x = rng.random() * w
        t = 0.5 + rng.random() * 0.5
        krone(coll, "Gruppe", x, t * 70, hoehe(x, t) + 3, 6 + rng.random() * 9, 6 + rng.random() * 9,
              M["baum2"], 300 + i)


def ebene_baeume(coll, e, rng, lichter):
    w = e["w"]
    def hoehe(x, t):
        return 4 * nz(x, 0.004, 21)
    hoehe = gelaende(coll, "Baumgrund", -20, w + 20, 40, 18, e["unten"], hoehe, M["wiese"])
    x = -10
    while x < w + 10:
        art = rng.random()
        if art < 0.18:                               # Luecke - Blick auf die Huegel
            x += 60 + rng.random() * 120
            continue
        if art < 0.45:                               # Pappel
            h = 80 + rng.random() * 50
            zylinder(coll, "Stamm", x, 20, hoehe(x, 0.5), 2.2, 1.2, h * 0.4, M["stamm"])
            krone(coll, "Pappel", x, 20, hoehe(x, 0.5) + h * 0.55, 9 + rng.random() * 4, h * 0.45, M["baum2"],
                  500 + int(x), 0.22)
            x += 18 + rng.random() * 16
        else:                                        # Laubbaum
            h = 50 + rng.random() * 45
            r = 18 + rng.random() * 16
            zylinder(coll, "Stamm", x, 20, hoehe(x, 0.5), 3.0, 2.0, h * 0.55, M["stamm"])
            krone(coll, "Laub", x, 20, hoehe(x, 0.5) + h * 0.62, r, h * 0.42, M["baum"], 900 + int(x))
            x += r * 1.3 + rng.random() * 20


def ebene_felder(coll, e, rng, lichter):
    w = e["w"]
    def hoehe(x, t):
        return 3 * nz(x, 0.005, 31) + 2 * t
    hoehe = gelaende(coll, "Feld", -20, w + 20, 60, 30, e["unten"], hoehe, M["acker2"])
    # Hecken als niedrige Baender, vereinzelte Buesche und Strommasten
    for i in range(46):
        x = rng.random() * w
        krone(coll, "Busch", x, 30 + rng.random() * 20, hoehe(x, 0.6) + 2, 7 + rng.random() * 12,
              5 + rng.random() * 6, M["baum2"], 1500 + i)
    for k in range(int(w / 260)):
        x = 120 + k * 260 + rng.random() * 40
        z = hoehe(x, 0.4)
        quader(coll, "Mast", x, 24, z, 1.8, 1.8, 46, M["stamm"])
        quader(coll, "Traverse", x, 24, z + 40, 14, 1.4, 1.4, M["stamm"])


BAU = [ebene_horizont, ebene_huegel, ebene_baeume, ebene_felder]


# ------------------------------------------------------------------ Szene, Licht, Kompositor

def szene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"
    sc.render.film_transparent = True
    welt = bpy.data.worlds.new("Nacht")
    welt.use_nodes = True
    bg = welt.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = hx("#2a3c66")
    bg.inputs["Strength"].default_value = 0.3
    sc.world = welt
    mond = bpy.data.objects.new("Mond", bpy.data.lights.new("Mond", "SUN"))
    sc.collection.objects.link(mond)
    mond.data.color = hx("#b8c8ec")[:3]
    mond.data.energy = 4.5
    mond.data.angle = math.radians(3)
    # Mond steht oben rechts im Bild und leicht hinter der Szene -> helle Kanten rechts oben
    richtung = Vector((-0.78, 0.18, -0.6)).normalized()       # Mond rechts oben: rechte Seiten hell
    mond.rotation_euler = richtung.to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.clip_start, cam.data.clip_end = 1, 2000
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = cam
    return sc, cam


def kompositor(sc, e):
    ng = bpy.data.node_groups.get("Ferne") or bpy.data.node_groups.new("Ferne", "CompositorNodeTree")
    for n in list(ng.nodes):
        ng.nodes.remove(n)
    if not ng.interface.items_tree:
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    sc.compositing_node_group = ng
    rl = ng.nodes.new("CompositorNodeRLayers")
    # Farbe auf Dunstgrund (keine schwarzen Kanten), dann malen
    ueber = ng.nodes.new("CompositorNodeAlphaOver")
    ueber.inputs["Background"].default_value = DUNST + (1,)
    ng.links.new(rl.outputs["Image"], ueber.inputs["Foreground"])
    k = ng.nodes.new("CompositorNodeKuwahara")
    k.inputs["Size"].default_value = e["kuwa"] * PX / 2
    k.inputs["High Precision"].default_value = True
    ex = ng.nodes.new("CompositorNodeExposure")      # nahe Ebenen dunkler -> Tiefe
    ex.inputs["Exposure"].default_value = math.log2(e["hell"])
    ng.links.new(ueber.outputs[0], ex.inputs["Image"])
    ng.links.new(ex.outputs[0], k.inputs["Image"])
    dunst = ng.nodes.new("ShaderNodeMix")
    dunst.data_type = "RGBA"
    sock = {x.identifier: x for x in dunst.inputs}
    sock["Factor_Float"].default_value = e["dunst"]
    ng.links.new(k.outputs[0], sock["A_Color"])
    sock["B_Color"].default_value = DUNST + (1,)
    # Alpha getrennt malen -> weiche, gemalte Silhouette
    ka = ng.nodes.new("CompositorNodeKuwahara")
    ka.inputs["Size"].default_value = e["kuwa"] * PX / 2
    ng.links.new(rl.outputs["Alpha"], ka.inputs["Image"])
    sa = ng.nodes.new("CompositorNodeSetAlpha")
    ng.links.new(next(x for x in dunst.outputs if x.identifier == "Result_Color"), sa.inputs["Image"])
    ng.links.new(ka.outputs[0], sa.inputs["Alpha"])
    o = ng.nodes.new("NodeGroupOutput")
    ng.links.new(sa.outputs[0], o.inputs[0])
    sc.render.use_compositing = True


def main():
    os.makedirs(OUT_GAME, exist_ok=True)
    os.makedirs(OUT_ART, exist_ok=True)
    sc, cam = szene()
    materialien()
    rng = random.Random(1907)
    colls, info = [], []
    for i, e in enumerate(EBENEN):
        c = bpy.data.collections.new("Ebene_%d_%s" % (i, e["name"]))
        sc.collection.children.link(c)
        lichter = []
        BAU[i](c, e, random.Random(1907 + i), lichter)
        colls.append(c)
        info.append(dict(datei="bg/ferne_%d.webp" % i, f=e["f"], base=e["base"], w=e["w"], h=e["h"], anker=e["oben"],
                         px=PX, x0=-RAND, cam_min=CAM_MIN,
                         lichter=[dict(l, y=round(l["y"], 1), x=round(l["x"], 1)) for l in lichter]))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_ART, "ferne.blend"))

    r = sc.render
    r.resolution_percentage = 100
    r.image_settings.media_type = "IMAGE"
    for i, e in enumerate(EBENEN):
        if NUR is not None and i not in NUR:
            continue
        for j, c in enumerate(colls):
            c.hide_render = j != i
        r.resolution_x, r.resolution_y = int(e["w"] * PX), int(e["h"] * PX)
        cam.data.ortho_scale = e["w"]
        cam.location = (e["w"] / 2, -400, e["oben"] - e["h"] / 2)
        kompositor(sc, e)
        r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
        r.filepath = os.path.join(OUT_ART, "ferne_%d.png" % i)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(r.filepath)
        im.file_format = "WEBP"
        sc.render.image_settings.file_format = "WEBP"
        sc.render.image_settings.quality = 82
        im.save_render(os.path.join(OUT_GAME, "ferne_%d.webp" % i), scene=sc)
        bpy.data.images.remove(im)
        print("FERNE|Ebene %d %-9s %dx%d px" % (i, e["name"], r.resolution_x, r.resolution_y))
    with open(JSON_OUT, "w", encoding="utf-8") as fh:
        json.dump({"ebenen": info}, fh, indent=1)
    print("FERNE|fertig")


main()
