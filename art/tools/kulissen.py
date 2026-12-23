# Vordergrund-Kulissen fuer Akt 1 (Zuhause, Diyaro): 3D in Blender, nachts beleuchtet, Kuwahara-gemalt.
#
#   blender -b --factory-startup -P art/tools/kulissen.py -- [haus] [diyaro] [--vorschau]
#
# Ausgabe:
#   public/kulissen/<name>.webp     Sprite fuer das Spiel (RGBA, 2 px je Spieleinheit)
#   art/kulissen/<name>.png         dasselbe als PNG
#   art/kulissen/<name>.blend       Szene zum Weiterbauen
#   src/render/kulissen.json        Groesse, Fusspunkt und Markierungen (Fenster, Lampen ...) in Spieleinheiten
#
# Gebaut wird in Metern. Im Spiel ist 1 m = M Einheiten (Ferdi 82 Einheiten ~ 2 m, leicht comichaft).
# Lokales x = 0 ist die x-Position der Kulisse im Level, z = 0 der Boden.
import bpy, bmesh, os, sys, json, math, random
from mathutils import Vector, Matrix, noise

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_GAME = os.path.join(ROOT, "public", "kulissen")
OUT_ART = os.path.join(ROOT, "art", "kulissen")
REF = os.path.join(ROOT, "art", "referenz")
JSON_OUT = os.path.join(ROOT, "src", "render", "kulissen.json")

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
VORSCHAU = "--vorschau" in argv
WAHL = [a for a in argv if not a.startswith("--")] or ["haus", "diyaro", "bagger"]

M = 40.0                       # Spieleinheiten je Meter
DICHTE = 1.0 if VORSCHAU else 2.0  # Pixel je Spieleinheit
PXM = M * DICHTE               # Pixel je Meter


def hx(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c) + (a,)


WARM = hx("#ffb662")
WARM2 = hx("#ffd59a")


# ------------------------------------------------------------------ Materialien

def _bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def mat(name, farbe, emit=0.0, rau=0.9, farbe2=None, skala=2.0, metall=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = _bsdf(m)
    b.inputs["Base Color"].default_value = farbe
    if farbe2:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = skala
        nz.inputs["Detail"].default_value = 4
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        cr = nt.nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = 0.35, 0.65
        cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = farbe, farbe2
        nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
        nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rau
    b.inputs["Metallic"].default_value = metall
    if emit:
        b.inputs["Emission Color"].default_value = farbe
        b.inputs["Emission Strength"].default_value = emit
    return m


def mat_ziegel(name, a, b_, fuge, w=0.24, h=0.075, fugbreite=0.012, emit_fuge=False):
    """Mauerwerk/Dachziegel/Solarzellen ueber den Brick-Knoten (Objektkoordinaten, Meter)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = a
    br.inputs["Color2"].default_value = b_
    br.inputs["Mortar"].default_value = fuge
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = fugbreite
    br.inputs["Brick Width"].default_value = w
    br.inputs["Row Height"].default_value = h
    # Fassaden und Daecher werden von vorn gesehen: Reihen entlang x, gestapelt in z
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    com = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], com.inputs["X"])
    nt.links.new(sep.outputs["Z"], com.inputs["Y"])
    nt.links.new(com.outputs[0], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], _bsdf(m).inputs["Base Color"])
    _bsdf(m).inputs["Roughness"].default_value = 0.85
    return m


def mat_streifen(name, a, b_, breite=0.32):
    """Markise: senkrechte Streifen rot/weiss."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mth = nt.nodes.new("ShaderNodeMath")
    mth.operation = "PINGPONG"
    mth.inputs[1].default_value = breite
    nt.links.new(sep.outputs["X"], mth.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "CONSTANT"
    cr.color_ramp.elements[0].color = a
    cr.color_ramp.elements[1].position = 0.5 * breite
    cr.color_ramp.elements[1].color = b_
    nt.links.new(mth.outputs[0], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], _bsdf(m).inputs["Base Color"])
    return m


def mat_bild(name, pfad, emit=1.2):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(pfad)
    tex.extension = "CLIP"
    b = _bsdf(m)
    # weisser Grund hinter dem transparenten Logo
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    s = {x.identifier: x for x in mix.inputs}
    s["A_Color"].default_value = (0.92, 0.92, 0.88, 1)
    nt.links.new(tex.outputs["Color"], s["B_Color"])
    nt.links.new(tex.outputs["Alpha"], s["Factor_Float"])
    out = next(x for x in mix.outputs if x.identifier == "Result_Color")
    nt.links.new(out, b.inputs["Base Color"])
    nt.links.new(out, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = emit
    return m


# ------------------------------------------------------------------ Geometrie-Helfer (Meter)

COLL = None
MARKER = {}


def obj(name, me, m=None):
    o = bpy.data.objects.new(name, me)
    COLL.objects.link(o)
    if m:
        if isinstance(m, (list, tuple)):
            for x in m:
                o.data.materials.append(x)
        else:
            o.data.materials.append(m)
    return o


def box(name, x0, x1, y0, y1, z0, z1, m):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((x0 + (v.co.x + 0.5) * (x1 - x0), y0 + (v.co.y + 0.5) * (y1 - y0), z0 + (v.co.z + 0.5) * (z1 - z0)))
    bm.to_mesh(me)
    bm.free()
    return obj(name, me, m)


def poly(name, vs, fs, m):
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    return obj(name, me, m)


def schraeg(name, x0, x1, y_hinten, z_hinten, y_vorn, z_vorn, dicke, m):
    """Schraege Platte (Pultdach, Markise), faellt zur Kamera hin ab."""
    vs = [(x0, y_hinten, z_hinten), (x1, y_hinten, z_hinten), (x1, y_vorn, z_vorn), (x0, y_vorn, z_vorn)]
    vs += [(x, y, z - dicke) for (x, y, z) in vs]
    fs = [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1)]
    return poly(name, vs, fs, m)


def satteldach(name, x0, x1, y0, y1, z, h, m, ueber=0.35):
    yc = (y0 + y1) / 2
    a, b = y0 - ueber, y1 + ueber
    k = h / (yc - y0)
    zt = z - ueber * k
    vs = [(x0, a, zt), (x1, a, zt), (x1, b, zt), (x0, b, zt), (x0, yc, z + h), (x1, yc, z + h)]
    fs = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    return poly(name, vs, fs, m)


def zyl(name, x, y, z, r0, r1, h, m, ecken=12):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=ecken, radius1=r0, radius2=r1, depth=h)
    for v in bm.verts:
        v.co = Vector((x + v.co.x, y + v.co.y, z + v.co.z + h / 2))
    bm.to_mesh(me)
    bm.free()
    return obj(name, me, m)


def kugel(name, x, y, z, r, m, sub=2):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        v.co += Vector((x, y, z))
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def marker(name, x, z, **extra):
    MARKER[name] = dict(x=round(x * M, 1), y=round(z * M, 1), **extra)


def fenster(name, x0, x1, z0, z1, y, glas, rahmen, sprossen=1, quer=0, rahmenbreite=0.07):
    """Fenster auf der Wand bei y: leuchtendes Glas knapp vor der Wand, Rahmen und Sprossen davor."""
    box(name + "_Glas", x0, x1, y - 0.03, y - 0.015, z0, z1, glas)
    rb = rahmenbreite
    for (a, b, c, d) in [(x0 - rb, x1 + rb, z0 - rb, z0), (x0 - rb, x1 + rb, z1, z1 + rb),
                         (x0 - rb, x0, z0, z1), (x1, x1 + rb, z0, z1)]:
        box(name + "_Rahmen", a, b, y - 0.1, y - 0.01, c, d, rahmen)
    for i in range(1, sprossen + 1):
        xs = x0 + (x1 - x0) * i / (sprossen + 1)
        box(name + "_Sprosse", xs - rb / 2, xs + rb / 2, y - 0.08, y - 0.02, z0, z1, rahmen)
    for i in range(1, quer + 1):
        zs = z0 + (z1 - z0) * i / (quer + 1)
        box(name + "_Kaempfer", x0, x1, y - 0.08, y - 0.02, zs - rb / 2, zs + rb / 2, rahmen)


def glas_mat(name, farbe, staerke):
    return mat(name, farbe, emit=staerke)


def raumlicht(name, x, y, z, energie, farbe=WARM, groesse=1.2):
    """Licht, das aus einem Fenster nach draussen faellt."""
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energie
    ld.color = farbe[:3]
    ld.size = groesse
    o = bpy.data.objects.new(name, ld)
    COLL.objects.link(o)
    o.location = (x, y, z)
    o.rotation_euler = (math.radians(90), 0, 0)  # strahlt Richtung -y (zur Kamera)
    return o


def punktlicht(name, x, y, z, energie, farbe=WARM, radius=0.08):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energie
    ld.color = farbe[:3]
    ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld)
    COLL.objects.link(o)
    o.location = (x, y, z)
    return o


# ------------------------------------------------------------------ Baeume

def ast_mesh(name, wurzeln, m, rng, tiefe=6, laenge=1.3, radius=0.16, spreiz=0.55, aufwaerts=0.25, kinder=(2, 3)):
    """Kahler Laubbaum (Winter): rekursive, sich verjuengende Aeste in einem Mesh."""
    bm = bmesh.new()

    def stueck(p, d, l, r0, r1):
        q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        mm = Matrix.Translation(p + d * (l / 2)) @ q
        bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=r0, radius2=r1, depth=l * 1.04, matrix=mm)

    def wachse(p, d, l, r, n):
        # leicht krumm: in zwei Stuecken mit Knick
        knick = Vector((rng.uniform(-1, 1), rng.uniform(-0.4, 0.4), rng.uniform(-0.3, 0.5))) * 0.25
        d1 = (d + knick).normalized()
        mitte = p + d1 * (l * 0.5)
        stueck(p, d1, l * 0.5, r, r * 0.86)
        d2 = (d - knick * 0.6).normalized()
        ende = mitte + d2 * (l * 0.5)
        stueck(mitte, d2, l * 0.5, r * 0.86, r * 0.72)
        if n <= 0 or r < 0.012:
            return
        k = rng.randint(*kinder)
        for i in range(k):
            ang = (i - (k - 1) / 2) * spreiz * 2 / max(1, k - 1) + rng.uniform(-0.25, 0.25)
            rot = Matrix.Rotation(ang, 3, Vector((0, 1, 0))) @ Matrix.Rotation(rng.uniform(-0.6, 0.6), 3, Vector((1, 0, 0)))
            nd = (rot @ d2 + Vector((0, 0, aufwaerts))).normalized()
            wachse(ende, nd, l * rng.uniform(0.66, 0.8), r * 0.68, n - 1)

    for (p, d, l, r) in wurzeln:
        wachse(Vector(p), Vector(d).normalized(), l, r, tiefe)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return obj(name, me, m)


def konifere(name, x, y, h, r, m, seed):
    """Fichte/Thuja: Ikosphaere zu einem zerzausten Kegel verformt."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    off = Vector((seed * 1.7, seed * 2.9, seed * 0.7))
    for v in bm.verts:
        n = v.co.normalized()
        t = (n.z + 1) / 2                                  # 0 unten .. 1 Spitze
        rad = r * (1 - t) ** 0.95
        stufen = 0.2 * max(0, math.sin(t * 34 + noise.noise(n * 3 + off) * 2))  # Astetagen
        d = 1 + 0.22 * noise.noise(n * 4 + off) + 0.12 * noise.noise(n * 11 + off) + stufen
        xy = Vector((n.x, n.y, 0))
        if xy.length > 1e-6:
            xy.normalize()
        v.co = Vector((x, y, 0.4)) + xy * rad * d * math.sqrt(max(0.0, 1 - n.z * n.z)) ** 0.3 + Vector((0, 0, t * h))
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def busch(name, x, y, z, rx, rz, m, seed, rauh=0.3):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    off = Vector((seed * 3.7, seed * 1.3, seed * 5.1))
    for v in bm.verts:
        n = v.co.normalized()
        d = 1 + rauh * noise.noise(n * 2.2 + off) + 0.15 * noise.noise(n * 6 + off)
        v.co = Vector((x + n.x * rx * d, y + n.y * rx * d, max(0.0, z + n.z * rz * d)))
    bm.to_mesh(me)
    bm.free()
    o = obj(name, me, m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def stern(name, x, y, z, r, m, dicke=0.05):
    vs = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        vs.append((x + math.cos(a) * rr, y, z + math.sin(a) * rr))
    vs += [(a, b + dicke, c) for (a, b, c) in vs]
    fs = [tuple(range(10)), tuple(range(19, 9, -1))]
    for i in range(10):
        j = (i + 1) % 10
        fs.append((i, j, j + 10, i + 10))
    return poly(name, vs, fs, m)


# ------------------------------------------------------------------ Zuhause

def baue_haus():
    rng = random.Random(15)
    putz = mat("Putz", hx("#d9d6d0"), farbe2=hx("#c4c2bf"), skala=6)
    sockel = mat("Sockel", hx("#5c5d63"))
    anthrazit = mat("Anthrazit", hx("#34373d"), rau=0.6)
    tor = mat_ziegel("Garagentor", hx("#3b4048"), hx("#3b4048"), hx("#2a2e35"), w=8.0, h=0.18, fugbreite=0.02)
    dachstein = mat_ziegel("Dachstein", hx("#4a3d38"), hx("#3e3431"), hx("#231c1a"), w=0.33, h=0.12, fugbreite=0.018)
    solar = mat_ziegel("Solar", hx("#2c3e5c"), hx("#33476a"), hx("#9aa6b8"), w=1.0, h=0.55, fugbreite=0.025)
    zink = mat("Zink", hx("#8e939a"), rau=0.4, metall=0.6)
    gelaender = mat("Gelaender", hx("#b8bcc2"), rau=0.35, metall=0.7)
    milchglas = mat("Milchglas", hx("#c9d0d6"), rau=0.2)
    glas_warm = glas_mat("Glas_warm", WARM, 5.0)
    glas_hell = glas_mat("Glas_hell", WARM2, 3.5)
    glas_dunkel = mat("Glas_dunkel", hx("#1a2233"), rau=0.08)
    tuer = mat("Haustuer", hx("#2e3238"))
    rinde = mat("Rinde", hx("#5a524c"), farbe2=hx("#3c3633"), skala=8)
    nadeln = mat("Nadeln", hx("#1d3a2c"), farbe2=hx("#2f5a3e"), skala=3)
    hecke = mat("Hecke", hx("#1f3428"), farbe2=hx("#2d4a35"), skala=4)
    rost = mat("Rost", hx("#8a4a26"), farbe2=hx("#6b3519"), skala=5)
    granit = mat("Granit", hx("#9a9a9e"), farbe2=hx("#7d7e84"), skala=20)
    lichterkette = mat("Lichterkette", WARM2, emit=12.0)
    sternlicht = mat("Sternlicht", WARM2, emit=6.0)

    # --- Garage links (Pultdach zur Kamera)
    box("Garage", -9.6, -4.8, 0.0, 6.5, 0, 2.75, putz)
    box("Garage_Sockel", -9.6, -4.8, -0.02, 6.5, 0, 0.18, sockel)
    # Ferdi kommt durch die Garage rein: Tor einen Spalt offen, drinnen brennt Licht
    box("Garage_Innen", -8.9, -5.6, -0.04, -0.03, 0.0, 0.5, mat("Garage_Licht", WARM, emit=1.4))
    box("Garagentor", -8.9, -5.6, -0.07, -0.04, 0.5, 2.2, tor)
    raumlicht("Garage_Schein", -7.25, -0.3, 0.25, 30, WARM, 2.6)
    marker("garage", -7.25, 0.25, w=3.3 * M, h=0.5 * M)
    box("Garage_Leuchte", -7.4, -7.1, -0.1, 0.0, 2.32, 2.45, mat("Lampe", WARM2, emit=5.0))
    punktlicht("Garagenlampe", -7.25, -0.4, 2.3, 28, WARM2)
    marker("tuerlampe", -7.25, 2.38)
    schraeg("Garagendach", -9.9, -4.8, 6.5, 3.15, -0.45, 2.78, 0.16, dachstein)
    box("Garage_Rinne", -9.9, -4.8, -0.6, -0.42, 2.62, 2.75, zink)
    zyl("Garage_Fallrohr", -9.75, -0.5, 0, 0.05, 0.05, 2.7, zink)

    # --- Hauptbau Erdgeschoss
    box("EG", -4.8, 7.6, 0.0, 9.0, 0, 3.0, putz)
    box("EG_Sockel", -4.8, 7.6, -0.02, 9.0, 0, 0.2, sockel)
    fenster("Gaeste_WC", -1.5, -0.7, 1.5, 2.2, 0.0, glas_dunkel, anthrazit, sprossen=0)
    # grosse Terrassenfenster (Wohnzimmer, Licht an)
    fenster("Wohnzimmer", 1.0, 4.6, 0.12, 2.35, 0.0, glas_warm, anthrazit, sprossen=2)
    raumlicht("Wohnzimmer_Licht", 2.8, -0.2, 1.3, 90, WARM, 3.0)
    marker("fenster_eg", 2.8, 1.25, w=3.6 * M, h=2.2 * M)
    fenster("Kueche", 5.6, 6.8, 1.0, 2.2, 0.0, glas_hell, anthrazit)
    raumlicht("Kueche_Licht", 6.2, -0.2, 1.6, 25, WARM2, 1.0)
    marker("fenster_kueche", 6.2, 1.6)
    fenster("Flur", -3.9, -2.9, 1.2, 2.2, 0.0, glas_dunkel, anthrazit)
    zyl("EG_Fallrohr", 7.45, -0.5, 0, 0.05, 0.05, 3.0, zink)

    # --- Pultdach ueber dem Erdgeschoss (Ziegelband zwischen den Geschossen)
    schraeg("EG_Dach", -4.9, 7.9, 2.2, 3.5, -0.45, 3.02, 0.16, dachstein)
    box("EG_Rinne", -4.9, 7.9, -0.62, -0.44, 2.86, 3.0, zink)

    # --- Obergeschoss, zurueckgesetzt, mit Balkon rechts
    box("OG", -4.0, 7.2, 2.2, 9.0, 3.0, 5.7, putz)
    fenster("OG_links", -3.0, -1.4, 3.8, 5.2, 2.2, glas_dunkel, anthrazit, sprossen=1)
    fenster("OG_mitte", 1.0, 3.0, 3.6, 5.3, 2.2, glas_warm, anthrazit, sprossen=1)
    raumlicht("OG_Licht", 2.0, 2.0, 4.4, 40, WARM, 1.6)
    marker("fenster_og", 2.0, 4.45)
    fenster("OG_rechts", 4.2, 6.4, 3.6, 5.3, 2.2, glas_dunkel, anthrazit, sprossen=1)
    # Balkongelaender auf dem Pultdach
    yb = 1.0
    zb = 3.5 - (2.2 - yb) / 2.65 * 0.48 + 0.02
    box("Balkon_Boden", 0.3, 7.25, yb - 0.1, 2.2, zb - 0.08, zb, anthrazit)
    box("Balkon_Handlauf", 0.3, 7.25, yb - 0.04, yb + 0.04, zb + 1.0, zb + 1.06, gelaender)
    box("Balkon_Milchglas", 0.35, 7.2, yb, yb + 0.02, zb + 0.05, zb + 0.5, milchglas)
    x = 0.3
    while x <= 7.26:
        box("Balkon_Stab", x - 0.02, x + 0.02, yb - 0.03, yb + 0.01, zb, zb + 1.0, gelaender)
        x += 0.14
    # Hauptdach mit Solarfeld
    satteldach("Dach", -4.5, 7.7, 2.2, 9.0, 5.7, 1.45, dachstein, ueber=0.45)
    k = 1.45 / ((9.0 - 2.2) / 2)
    for (a, b) in [(-4.2, 0.6), (0.75, 2.4), (2.55, 7.4)]:
        def zdach(y):
            return 5.7 + (y - 2.2) * k + 0.08
        y0, y1 = 2.9, 5.4
        vs = [(a, y0, zdach(y0)), (b, y0, zdach(y0)), (b, y1, zdach(y1)), (a, y1, zdach(y1))]
        poly("Solar", vs, [(0, 1, 2, 3)], solar)
    box("Dach_Rinne", -4.5, 7.7, 1.55, 1.75, 5.5, 5.65, zink)
    box("Schornstein", 5.3, 5.8, 5.0, 5.5, 6.0, 7.55, mat("Schornsteinblech", hx("#6e7178"), rau=0.5, metall=0.5))
    zyl("Dachrohr", 5.95, 1.6, 3.0, 0.05, 0.05, 2.6, zink)

    # --- Garten: kahle Magnolie, Fichte mit Lichterkette, Stern, Feuerschale, Granitmauer, Hecke
    wurzeln = []
    for i in range(4):
        a = -0.7 + i * 0.47 + rng.uniform(-0.1, 0.1)
        wurzeln.append(((2.6 + i * 0.1, -4.5, 0.0), (math.sin(a), rng.uniform(-0.3, 0.2), math.cos(a) * 1.2), 1.6, 0.15))
    ast_mesh("Magnolie", wurzeln, rinde, rng, tiefe=6, spreiz=0.55, aufwaerts=0.3)
    konifere("Fichte", 9.6, 3.0, 8.4, 1.9, nadeln, 3)
    lr = random.Random(24)
    for i in range(70):
        t = lr.uniform(0.05, 0.9)
        h = 0.4 + t * 8.4
        r = 1.9 * (1 - t) ** 0.95 * 0.92
        kugel("Lichtlein", 9.6 + lr.uniform(-1, 1) * r, 3.0 - r * 0.9 - 0.15, h, 0.045, lichterkette, sub=1)
    punktlicht("Fichte_Schimmer", 9.6, 0.8, 3.5, 30, WARM2, 1.2)
    marker("fichte", 9.6, 4.0)
    stern("Stern", -3.3, -2.2, 0.75, 0.55, sternlicht)
    zyl("Stern_Stab", -3.3, -2.15, 0, 0.02, 0.02, 0.25, rost)
    punktlicht("Stern_Licht", -3.3, -2.6, 0.75, 12, WARM2, 0.3)
    marker("stern", -3.3, 0.75)
    zyl("Feuerschale_Sockel", 8.0, -3.2, 0, 0.42, 0.42, 0.62, rost, ecken=24)
    zyl("Feuerschale", 8.0, -3.2, 0.62, 0.35, 0.72, 0.22, rost, ecken=24)
    box("Granitmauer", -12.2, -9.8, -5.5, -4.9, 0, 0.75, granit)
    busch("Hecke", -11.0, 2.0, 0.0, 1.8, 1.7, hecke, 7)
    busch("Hecke2", -12.6, 1.0, 0.0, 1.5, 1.3, hecke, 8)
    for i in range(6):
        busch("Beet", -2.5 + i * 1.6 + lr.uniform(-0.3, 0.3), -1.2, 0.0, 0.45, 0.35, hecke, 30 + i)
    return dict(x0=-13.0, x1=11.6, z1=8.9)


# ------------------------------------------------------------------ Diyaro

def baue_diyaro():
    rng = random.Random(7)
    klinker = mat_ziegel("Klinker", hx("#9a5a3e"), hx("#86492f"), hx("#c9b9a6"), w=0.24, h=0.075, fugbreite=0.012)
    holz = mat("Holz", hx("#4b3424"), farbe2=hx("#3b281c"), skala=6)
    putz = mat("Putz_hell", hx("#d8c4a0"), farbe2=hx("#c7b28e"), skala=5)
    dachstein = mat_ziegel("Dachpfanne", hx("#5a3a34"), hx("#4c302b"), hx("#2a1b18"), w=0.3, h=0.11, fugbreite=0.018)
    markise = mat_streifen("Markise", hx("#c8323a"), hx("#ece6e0"), breite=0.3)
    zink = mat("Zink", hx("#8e939a"), rau=0.4, metall=0.6)
    glas_warm = glas_mat("Glas_warm", WARM, 4.5)
    glas_hell = glas_mat("Glas_hell", WARM2, 3.0)
    weiss = mat("Weiss_lack", hx("#e8e8e4"), rau=0.4)
    rattan = mat("Rattan", hx("#5b3f2a"), farbe2=hx("#3e2a1c"), skala=30)
    alu = mat("Alu", hx("#a7a49c"), rau=0.35, metall=0.8)
    tischglas = mat("Tischglas", hx("#7f9a9a"), rau=0.05)
    plakat = mat("Plakat", hx("#c94a3a"), farbe2=hx("#e8c050"), skala=9, emit=0.6)
    gruen = mat("Schild_gruen", hx("#7ab648"), emit=1.0)
    blau = mat("P_blau", hx("#1d5fb4"))

    # Baukoerper: links Holzfassade mit Fenster/Tuer unter Vordach, rechts Klinkerpfeiler mit Laterne und Schild
    box("Bau", -4.6, 4.6, 0.0, 8.0, 0, 3.4, putz)
    box("Klinker_rechts", 1.7, 4.6, -0.12, 0.0, 0, 3.4, klinker)
    box("Klinker_links", -4.6, -4.2, -0.12, 0.0, 0, 3.0, klinker)
    for xp in (1.7, 3.15, 4.5):
        box("Fachwerk", xp - 0.09, xp + 0.09, -0.16, -0.1, 0, 3.4, holz)
    box("Fachwerk_Riegel", 1.7, 4.6, -0.16, -0.1, 1.55, 1.7, holz)
    # Verkaufsfenster in der Mitte (hier steht der Doenermann), Tuer links mit Speisekarte
    box("Holzfront", -4.2, 1.7, -0.1, 0.0, 0, 2.75, holz)
    fenster("Theke", -1.35, 1.35, 0.75, 2.4, -0.1, glas_warm, holz, sprossen=0, rahmenbreite=0.09)
    marker("theke", 0.0, 1.55, w=2.7 * M, h=1.65 * M)
    raumlicht("Theke_Licht", 0.0, -0.4, 1.6, 120, WARM, 2.4)
    fenster("Tuer", -3.3, -2.3, 0.02, 2.3, -0.1, glas_mat("Tuerglas", WARM, 1.6), weiss, sprossen=0, rahmenbreite=0.08)
    box("Speisekarte", -3.15, -2.45, -0.14, -0.12, 0.9, 2.0, plakat)
    raumlicht("Tuer_Licht", -2.8, -0.4, 1.2, 40, WARM2, 1.0)
    box("Aufsteller", -4.0, -3.55, -0.9, -0.82, 0, 1.25, plakat)
    # Vordach mit Pfannen, darunter die rot-weisse Markise
    schraeg("Vordach", -5.0, 1.75, 1.8, 3.75, -1.35, 3.0, 0.14, dachstein)
    box("Vordach_Brett", -5.0, 1.75, -1.42, -1.3, 2.78, 3.0, holz)
    box("Rinne", -5.0, 1.75, -1.55, -1.38, 2.85, 2.97, zink)
    zyl("Fallrohr", -4.85, -1.45, 0, 0.05, 0.05, 2.9, zink)
    schraeg("Markise", -4.2, 1.45, -0.08, 2.7, -0.95, 2.25, 0.03, markise)
    box("Markise_Volant", -4.2, 1.45, -0.98, -0.94, 2.05, 2.25, markise)
    # Satteldach hinten
    satteldach("Dach", -4.9, 4.9, 0.0, 8.0, 3.4, 1.3, dachstein, ueber=0.4)
    box("Ortgang", 4.6, 4.75, -0.4, 8.4, 3.25, 3.45, holz)
    # Wandlaterne und Leuchtkasten mit Logo
    box("Laterne_Arm", 2.32, 2.38, -0.5, -0.12, 2.75, 2.8, weiss)
    box("Laterne", 2.2, 2.5, -0.6, -0.4, 2.35, 2.75, mat("Laterne_Licht", WARM2, emit=10.0))
    box("Laterne_Dach", 2.15, 2.55, -0.62, -0.38, 2.75, 2.82, weiss)
    punktlicht("Laterne_Lampe", 2.35, -0.75, 2.5, 40, WARM2)
    marker("laterne", 2.35, 2.55)
    sx0, sx1, sz0, sz1 = 2.05, 4.35, 2.95, 4.95
    box("Schild_Rahmen", sx0 - 0.08, sx1 + 0.08, -0.62, -0.42, sz0 - 0.08, sz1 + 0.08, gruen)
    me = bpy.data.meshes.new("Logo")
    me.from_pydata([(sx0, -0.63, sz0), (sx1, -0.63, sz0), (sx1, -0.63, sz1), (sx0, -0.63, sz1)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    # Logo ist fast quadratisch (464x466): auf das Schild (2.3 x 2.0) zentriert einpassen
    for li, (u, v) in zip(range(4), [(-0.075, 0), (1.075, 0), (1.075, 1), (-0.075, 1)]):
        uv.data[li].uv = (u, v)
    obj("Logo", me, mat_bild("Logo", os.path.join(REF, "diyaro_logo.png"), emit=0.85))
    box("Schild_Halter", 3.1, 3.3, -0.42, -0.12, 4.0, 4.15, alu)
    punktlicht("Schild_Schein", 3.2, -1.4, 3.9, 25, (0.95, 1.0, 0.9, 1), 0.6)
    marker("schild", 3.2, 3.95, w=2.3 * M, h=2.0 * M)
    # Terrasse: Glastische und Rattanstuehle
    for (tx, ty) in [(-3.0, -2.4), (2.9, -2.6)]:
        box("Tisch_Platte", tx - 0.55, tx + 0.55, ty - 0.45, ty + 0.45, 0.72, 0.75, tischglas)
        for dx in (-0.48, 0.48):
            zyl("Tisch_Bein", tx + dx, ty - 0.38, 0, 0.025, 0.025, 0.72, alu, ecken=6)
        for (cx, cy, d) in [(tx - 1.05, ty + 0.1, 1), (tx + 1.05, ty + 0.1, -1)]:
            box("Stuhl_Sitz", cx - 0.3, cx + 0.3, cy - 0.3, cy + 0.3, 0.42, 0.5, rattan)
            box("Stuhl_Lehne", cx - d * 0.3 - 0.05, cx - d * 0.3 + 0.05, cy - 0.3, cy + 0.3, 0.5, 1.05, rattan)
            for (ax, ay) in [(-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25)]:
                zyl("Stuhl_Bein", cx + ax, cy + ay, 0, 0.03, 0.03, 0.42, alu, ecken=6)
            box("Stuhl_Arm", cx - 0.3, cx + 0.3, cy - 0.33, cy - 0.27, 0.65, 0.7, alu)
    # Gestapelte Stuehle rechts am Pfeiler
    for i in range(3):
        box("Stapel", 4.0, 4.55, -0.9, -0.35, 0.45 + i * 0.12, 0.52 + i * 0.12, rattan)
    box("Stapel_Lehne", 4.45, 4.55, -0.9, -0.35, 0.5, 1.15, rattan)
    # Parkschild links
    zyl("P_Mast", -6.2, -1.2, 0, 0.04, 0.04, 2.2, alu, ecken=8)
    box("P_Schild", -6.55, -5.85, -1.3, -1.26, 1.65, 2.25, blau)
    box("P_Buchstabe", -6.33, -6.07, -1.32, -1.3, 1.78, 2.12, weiss)
    for i in range(3):
        busch("Busch", -7.2 + i * 0.7, 1.5, 0.0, 0.7, 0.8, mat("Busch", hx("#2a3a2a"), farbe2=hx("#3a4a34"), skala=4), 60 + i)
    return dict(x0=-7.9, x1=5.6, z1=5.4)


def balken(name, x0, z0, x1, z1, dicke, y0, y1, m):
    """Gerader Balken in der Bildebene von (x0,z0) nach (x1,z1), Tiefe y0..y1."""
    dx, dz = x1 - x0, z1 - z0
    l = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / l * dicke / 2, dx / l * dicke / 2
    q = [(x0 + nx, z0 + nz), (x1 + nx, z1 + nz), (x1 - nx, z1 - nz), (x0 - nx, z0 - nz)]
    vs = [(x, y0, z) for (x, z) in q] + [(x, y1, z) for (x, z) in q]
    fs = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return poly(name, vs, fs, m)


def gitter(name, x0, z0, x1, z1, hoehe, felder, dicke, y0, y1, m):
    """Gittermast/Fachwerkausleger: zwei Gurte im Abstand hoehe, dazwischen Diagonalen."""
    dx, dz = x1 - x0, z1 - z0
    l = math.hypot(dx, dz)
    nx, nz = -dz / l * hoehe, dx / l * hoehe
    balken(name + "_Gurt", x0, z0, x1, z1, dicke, y0, y1, m)
    balken(name + "_Gurt2", x0 + nx, z0 + nz, x1 + nx, z1 + nz, dicke, y0, y1, m)
    for i in range(felder):
        a, b = i / felder, (i + 1) / felder
        ax, az = x0 + dx * a, z0 + dz * a
        bx, bz = x0 + dx * b, z0 + dz * b
        balken(name + "_Diag", ax, az, bx + nx, bz + nz, dicke * 0.6, y0, y1, m)
        balken(name + "_Pfosten", bx, bz, bx + nx, bz + nz, dicke * 0.6, y0, y1, m)


def baue_bagger():
    """Schwimm-/Eimerkettenbagger am Baggersee nach dem Referenzfoto (Bagger.png): Raupe, Bunker auf
    Stelzen, schraeges Foerderband, Gitterausleger mit Abspannseilen, Band bis ins Wasser."""
    gruen = mat("Bagger_gruen", hx("#4f7d4c"), farbe2=hx("#3d6440"), skala=1.5, rau=0.7)
    gruen_d = mat("Bagger_gruen_dunkel", hx("#35573a"), rau=0.75)
    stahl = mat("Stahl", hx("#3a3f44"), rau=0.6, metall=0.5)
    rost = mat("Rost", hx("#5a3a28"), farbe2=hx("#3c2a20"), skala=3)
    sand = mat("Sand", hx("#b8ad94"), farbe2=hx("#9c917a"), skala=0.8)
    seil = mat("Seil", hx("#20252a"), metall=0.6, rau=0.4)
    fenster_l = mat("Kabine_Licht", WARM, emit=3.0)
    # Sandbank, auf der die Raupe steht
    box("Sandbank", -11.5, 3.0, -1.5, 3.0, -0.3, 0.25, sand)
    # Raupenfahrwerk und Maschinenhaus
    for y in (-0.9, 1.6):
        box("Raupe", -3.4, 0.6, y - 0.4, y + 0.4, 0.2, 1.1, stahl)
    box("Maschinenhaus", -2.9, 0.2, -0.6, 1.6, 1.1, 2.9, gruen)
    box("Kabinenfenster", -2.4, -1.4, -0.62, -0.6, 1.9, 2.5, fenster_l)
    marker("licht", -1.9, 2.2)
    punktlicht("Kabine", -1.9, -1.2, 2.2, 8, WARM)
    # Bunker auf Stelzen (links) mit Trichtern und Gelaender
    for xs in (-9.4, -6.6):
        for y in (-0.6, 1.2):
            box("Stelze", xs - 0.12, xs + 0.12, y - 0.12, y + 0.12, 0.25, 6.0, stahl)
    balken("Kreuz", -9.4, 0.8, -6.6, 5.0, 0.12, -0.75, -0.6, stahl)
    balken("Kreuz2", -6.6, 0.8, -9.4, 5.0, 0.12, -0.75, -0.6, stahl)
    box("Bunker", -10.2, -5.8, -0.8, 1.4, 6.0, 7.6, gruen)
    box("Bunker_Kopf", -10.4, -8.6, -0.8, 1.4, 7.6, 8.3, gruen_d)
    for xt in (-9.2, -7.0):
        poly("Trichter", [(xt - 1.0, -0.7, 6.0), (xt + 1.0, -0.7, 6.0), (xt + 0.3, -0.7, 4.8), (xt - 0.3, -0.7, 4.8),
                          (xt - 1.0, 1.3, 6.0), (xt + 1.0, 1.3, 6.0), (xt + 0.3, 1.3, 4.8), (xt - 0.3, 1.3, 4.8)],
             [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)], rost)
    box("Plattform", -10.3, -4.6, -0.9, 1.5, 5.9, 6.0, stahl)
    for i in range(8):
        xg = -10.2 + i * 0.75
        box("Gelaender", xg - 0.03, xg + 0.03, -0.95, -0.9, 6.0, 6.9, stahl)
    box("Handlauf", -10.3, -4.6, -0.95, -0.9, 6.85, 6.92, stahl)
    marker("warn1", -9.5, 8.35)
    # Schraeges Hauptfoerderband vom Maschinenhaus hinauf zum Bunker
    balken("Hauptband", -7.8, 8.0, -0.4, 2.4, 1.1, -0.5, 1.3, gruen)
    balken("Hauptband_Kante", -7.8, 8.6, -0.4, 3.0, 0.14, -0.55, -0.5, gruen_d)
    # Gitterausleger schraeg nach rechts oben, Zugstange zum Bunker, Abspannseile ins Wasser
    gitter("Ausleger", 0.0, 2.6, 6.2, 8.6, 0.55, 9, 0.13, -0.2, 0.6, gruen)
    balken("Zugstange", -8.8, 8.4, 6.0, 8.9, 0.12, 0.1, 0.25, gruen_d)
    marker("warn2", 6.2, 9.1)
    for i, (ex, ez) in enumerate([(10.6, 0.0), (11.0, 0.05), (11.4, 0.1)]):
        balken("Seil", 6.3 + i * 0.12, 8.9 - i * 0.1, ex, ez, 0.045, -0.3, -0.25, seil)
    # Unteres Band (Fachwerk mit Rollen) vom Fahrwerk schraeg hinunter ins Wasser
    gitter("Unterband", 0.4, 1.6, 11.2, -0.3, 0.45, 14, 0.11, -1.2, -1.0, gruen_d)
    for i in range(14):
        t = (i + 0.5) / 14
        xr, zr = 0.4 + 10.8 * t, 1.6 - 1.9 * t + 0.5
        zyl("Rolle", xr, -1.25, zr - 0.1, 0.12, 0.12, 0.2, stahl, ecken=8)
    balken("Stuetze", -0.2, 1.1, 1.6, 2.6, 0.18, -1.1, -0.9, stahl)
    return dict(x0=-11.8, x1=11.8, z1=9.5, z0=-0.35)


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
    bg.inputs["Strength"].default_value = 0.45
    sc.world = welt
    mond = bpy.data.objects.new("Mond", bpy.data.lights.new("Mond", "SUN"))
    sc.collection.objects.link(mond)
    mond.data.color = hx("#b8c8ec")[:3]
    mond.data.energy = 1.6
    mond.data.angle = math.radians(3)
    richtung = Vector((-0.55, 0.6, -0.58)).normalized()    # wie im Hintergrund: Mond rechts oben
    mond.rotation_euler = richtung.to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.clip_start, cam.data.clip_end = 1, 200
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = cam
    return sc, cam


def kompositor(sc, groesse, hell):
    ng = bpy.data.node_groups.new("Kulisse", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    sc.compositing_node_group = ng
    rl = ng.nodes.new("CompositorNodeRLayers")
    ueber = ng.nodes.new("CompositorNodeAlphaOver")
    ueber.inputs["Background"].default_value = hx("#141b2b")
    ng.links.new(rl.outputs["Image"], ueber.inputs["Foreground"])
    ex = ng.nodes.new("CompositorNodeExposure")
    ex.inputs["Exposure"].default_value = math.log2(hell)
    ng.links.new(ueber.outputs[0], ex.inputs["Image"])
    k = ng.nodes.new("CompositorNodeKuwahara")
    k.inputs["Size"].default_value = groesse
    k.inputs["High Precision"].default_value = True
    ng.links.new(ex.outputs[0], k.inputs["Image"])
    ka = ng.nodes.new("CompositorNodeKuwahara")
    ka.inputs["Size"].default_value = groesse
    ng.links.new(rl.outputs["Alpha"], ka.inputs["Image"])
    sa = ng.nodes.new("CompositorNodeSetAlpha")
    ng.links.new(k.outputs[0], sa.inputs["Image"])
    ng.links.new(ka.outputs[0], sa.inputs["Alpha"])
    o = ng.nodes.new("NodeGroupOutput")
    ng.links.new(sa.outputs[0], o.inputs[0])
    sc.render.use_compositing = True


KULISSEN = {
    "haus": dict(bau=baue_haus, kuwa=4, hell=0.72),
    "diyaro": dict(bau=baue_diyaro, kuwa=3, hell=1.0),
    # weit hinten ueberm See: kleinerer Massstab (18 statt 40 Einheiten je Meter), etwas dunkler
    "bagger": dict(bau=baue_bagger, kuwa=3, hell=0.8, m=18.0),
}


def main():
    global COLL, M, PXM
    os.makedirs(OUT_GAME, exist_ok=True)
    os.makedirs(OUT_ART, exist_ok=True)
    info = {}
    if os.path.exists(JSON_OUT):
        with open(JSON_OUT, encoding="utf-8") as fh:
            info = json.load(fh)
    for name in WAHL:
        k = KULISSEN[name]
        sc, cam = szene()
        COLL = sc.collection
        MARKER.clear()
        M = k.get("m", 40.0)
        PXM = M * DICHTE
        rahmen = k["bau"]()
        x0, x1, z1 = rahmen["x0"], rahmen["x1"], rahmen["z1"]
        z0 = rahmen.get("z0", -0.15)                 # etwas unter den Boden, damit nichts schwebt
        w, h = x1 - x0, z1 - z0
        r = sc.render
        r.resolution_percentage = 100
        r.resolution_x, r.resolution_y = int(round(w * PXM)), int(round(h * PXM))
        cam.data.ortho_scale = max(w, h)
        cam.location = ((x0 + x1) / 2, -60, (z0 + z1) / 2)
        kompositor(sc, k["kuwa"] * DICHTE / 2, k["hell"])
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_ART, name + ".blend"))
        r.image_settings.media_type = "IMAGE"
        r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
        r.filepath = os.path.join(OUT_ART, name + ".png")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(r.filepath)
        r.image_settings.file_format = "WEBP"
        r.image_settings.quality = 86
        im.save_render(os.path.join(OUT_GAME, name + ".webp"), scene=sc)
        info[name] = dict(datei="kulissen/%s.webp" % name, w=r.resolution_x, h=r.resolution_y, dichte=DICHTE,
                          ax=round(-x0 * PXM, 1), ay=round(z1 * PXM, 1), marker=dict(MARKER))
        print("KULISSE|%s %dx%d px" % (name, r.resolution_x, r.resolution_y))
    with open(JSON_OUT, "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=1)
    print("KULISSE|fertig")


main()
