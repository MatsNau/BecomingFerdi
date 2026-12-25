# PS4-Einleger "Life of Ferdi" in Blender zusammensetzen und als PDF ausgeben.
#
#   In Blender: Reiter "Scripting" > Open > diese Datei > Run Script (Alt+P)
#
# 1. Lauf:   legt die Szene "PS4_Cover" an und schreibt ps4_cover.png + ps4_cover.pdf.
# Danach:    Objekte in der Szene verschieben oder skalieren (G / S), Skript nochmal starten -> neues PDF.
#            Deine Aenderungen bleiben dabei erhalten. Andere Szenen (deine Zeichnung) werden nicht angefasst.
# Neue Masse: unten aendern UND NEU_AUFBAUEN = True setzen (setzt verschobene Objekte zurueck).
import bpy, os, math, zlib
import numpy as np

# ------------------------------------------------------------------ Einstellungen (Millimeter)
ORDNER = r"C:\Programming\LifeOfFerdi\BecomingFerdi\art\cover"
SEITE = 130.0          # Breite Vorder- und Rueckseite
HOEHE = 165.0
RUECKEN = 10.0
BESCHNITT = 2.0        # Motiv laeuft so weit ueber die Schnittkante
NEU_AUFBAUEN = False
RENDERN = True

# ------------------------------------------------------------------ ab hier nichts aendern noetig
NAME = "PS4_Cover"
A4 = (297.0, 210.0)
PX = 3030 / 130                                     # Pixel je mm (592 dpi), passend zum Punktraster
X = (A4[0] - 2 * SEITE - RUECKEN) / 2               # linke Schnittkante; Ursprung = Blatt oben links
Y = (A4[1] - HOEHE) / 2
XR, XF, XE = X + SEITE, X + SEITE + RUECKEN, X + 2 * SEITE + RUECKEN
E = 0.01                                            # 1 mm = 0,01 Blender-Einheiten


def material(name, grau=None, bild=None):
    m = bpy.data.materials.new(NAME + "_" + name)
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    em, aus = n.new("ShaderNodeEmission"), n.new("ShaderNodeOutputMaterial")
    if bild is None:
        em.inputs["Color"].default_value = (grau, grau, grau, 1)
        l.new(em.outputs[0], aus.inputs["Surface"])
        return m
    tex, tr, mix = n.new("ShaderNodeTexImage"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader")
    tex.image, tex.extension = bild, "EXTEND"
    l.new(tex.outputs["Color"], em.inputs["Color"])
    l.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    l.new(tr.outputs[0], mix.inputs[1])
    l.new(em.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], aus.inputs["Surface"])
    return m


def flaeche(sc, name, x0, y0, x1, y1, ebene, mat, uv=(0, 0, 1, 1), fest=False):
    """Rechteck in mm (y nach unten), Objektursprung in der Mitte. ebene: groesser = weiter vorne."""
    w, h = (x1 - x0) / 2 * E, (y1 - y0) / 2 * E
    me = bpy.data.meshes.new(NAME + "_" + name)
    me.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    lay = me.uv_layers.new()
    for d, co in zip(lay.data, [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]):
        d.uv = co
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = (((x0 + x1) / 2 - A4[0] / 2) * E, (A4[1] / 2 - (y0 + y1) / 2) * E, ebene * 0.01)
    ob.hide_select = fest
    sc.collection.objects.link(ob)
    return ob


def lade(datei):
    pfad = os.path.join(ORDNER, datei)
    if not os.path.exists(pfad):
        raise FileNotFoundError("Es fehlt: %s  (ORDNER oben im Skript pruefen)" % pfad)
    img = bpy.data.images.load(pfad, check_existing=True)
    img.reload()
    return img


def teil(sc, name, datei, ebene, breite=None, hoehe=None, links=None, rechts=None, mitte=None, oben=None, unten=None):
    img = lade(os.path.join("ps4_teile", datei + ".png"))
    v = img.size[0] / img.size[1]
    b, h = (breite, breite / v) if breite else (hoehe * v, hoehe)
    x = links if links is not None else rechts - b if rechts is not None else mitte - b / 2
    y = oben if oben is not None else unten - h
    return flaeche(sc, name, x, y, x + b, y + h, ebene, material(name, bild=img))


def aufbauen():
    alt = bpy.data.scenes.get(NAME)
    sc = bpy.data.scenes.new(NAME)
    if alt:
        for o in list(alt.collection.all_objects):
            bpy.data.objects.remove(o)
        for w in bpy.context.window_manager.windows:
            if w.scene == alt:
                w.scene = sc
        bpy.data.scenes.remove(alt)
        sc.name = NAME
    for sammlung in (bpy.data.materials, bpy.data.meshes):
        for d in [d for d in sammlung if d.name.startswith(NAME + "_") and d.users == 0]:
            sammlung.remove(d)

    r = sc.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = round(A4[0] * PX), round(A4[1] * PX), 100
    r.filter_size = 0.8
    r.dither_intensity = 0                           # sonst rauscht das Weiss
    sc.eevee.taa_render_samples = 8
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "BW"
    r.filepath = os.path.join(ORDNER, "ps4_cover.png")
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    welt = bpy.data.worlds.get(NAME) or bpy.data.worlds.new(NAME)
    welt.use_nodes = True
    welt.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    sc.world = welt

    cam = bpy.data.objects.new("Kamera_A4", bpy.data.cameras.new(NAME + "_Kamera"))
    cam.data.type, cam.data.sensor_fit, cam.data.ortho_scale = "ORTHO", "HORIZONTAL", A4[0] * E
    cam.location = (0, 0, 5)
    cam.hide_select = True
    sc.collection.objects.link(cam)
    sc.camera = cam

    schwarz, weiss, grau = material("Schwarz", 0.0), material("Weiss", 1.0), material("Grau", 0.2)

    # Vorderseite: Bild liegt unten an, die PS4-Leiste fuellt den Rest. Der Beschnitt wiederholt den Bildrand.
    front = lade("ps4_front.png")
    ph = SEITE * front.size[1] / front.size[0]
    if ph > HOEHE - 12:
        ph = HOEHE - 12                              # flache Huelle: Bild oben abschneiden, Leiste bleibt
    v0 = ph / (SEITE * front.size[1] / front.size[0])
    kante = Y + HOEHE - ph
    flaeche(sc, "Vorderseite", XF, kante, XE + BESCHNITT, Y + HOEHE + BESCHNITT, 1, material("Vorderseite", bild=front),
            uv=(0, -BESCHNITT / ph * v0, 1 + BESCHNITT / SEITE, v0), fest=True)
    flaeche(sc, "Leiste", XF, Y - BESCHNITT, XE + BESCHNITT, kante, 2, schwarz, fest=True)
    flaeche(sc, "Leiste_Linie", XF, kante - 0.9, XE + BESCHNITT, kante, 3, weiss, fest=True)
    leiste = kante - Y - 0.9
    teil(sc, "PS_Symbol", "symbol", 4, hoehe=13.4, links=XF + 4.4, oben=Y + (leiste - 13.4) / 2)
    teil(sc, "PS4_Schrift", "ps4", 4, hoehe=9, links=XF + 24.6, oben=Y + (leiste - 9) / 2)
    teil(sc, "Logo", "logo", 5, hoehe=64.2, mitte=XF + SEITE / 2, unten=Y + HOEHE - 4)
    teil(sc, "QR_Code", "qr", 5, breite=24, rechts=XE - 4.5, unten=Y + HOEHE - 4.5)

    flaeche(sc, "Ruecken", XR, Y - BESCHNITT, XF, Y + HOEHE + BESCHNITT, 2, schwarz, fest=True)
    rm, rb = (XR + XF) / 2, RUECKEN
    teil(sc, "Ruecken_Symbol", "symbol", 4, breite=rb * 0.64, mitte=rm, oben=Y + 4.5)
    teil(sc, "Ruecken_PS4", "ps4_ruecken", 4, breite=rb * 0.4, mitte=rm, oben=Y + 13.5)
    flaeche(sc, "Ruecken_Linie", XR, Y + 33, XF, Y + 33.9, 3, weiss, fest=True)
    teil(sc, "Ruecken_Titel", "titel_ruecken", 4, breite=rb * 0.62, mitte=rm, oben=Y + 62)

    teil(sc, "Rueckseite_Block", "rueckseite", 2, breite=SEITE - 4, mitte=X + SEITE / 2, unten=Y + HOEHE - 2)

    # Schnittlinie um die weisse Rueckseite, Marken: durchgezogen = schneiden, gestrichelt = falzen
    s = 0.1
    linien = [(X, Y, XR, Y + s, grau), (X, Y + HOEHE - s, XR, Y + HOEHE, grau), (X, Y, X + s, Y + HOEHE, grau)]
    for x in (X, XE):
        linien += [(x - s, Y - 9, x + s, Y - 3, schwarz), (x - s, Y + HOEHE + 3, x + s, Y + HOEHE + 9, schwarz)]
    for y in (Y, Y + HOEHE):
        linien += [(X - 7, y - s, X - 3, y + s, schwarz), (XE + 3, y - s, XE + 7, y + s, schwarz)]
    for x in (XR, XF):
        for y0 in (Y - 9, Y + HOEHE + 3):
            linien += [(x - s, y0 + i * 2.2, x + s, y0 + i * 2.2 + 1.3, schwarz) for i in range(3)]
    ky = Y + HOEHE + 13                              # Kontrolllinie, genau 50 mm
    linien += [(X, ky - .15, X + 50, ky + .15, schwarz), (X, ky - 1, X + .3, ky + 1, schwarz), (X + 49.7, ky - 1, X + 50, ky + 1, schwarz)]
    for i, (x0, y0, x1, y1, m) in enumerate(linien):
        flaeche(sc, "Marke_%02d" % i, x0, y0, x1, y1, 6, m, fest=True)
    txt = bpy.data.curves.new(NAME + "_Hinweis", "FONT")
    txt.body = "Kontrolle: genau 5 cm.  Mit 100 % drucken, durchgezogene Marken schneiden, gestrichelte falzen."
    txt.size, txt.align_y = 3.4 * E, "CENTER"
    txt.materials.append(schwarz)
    o = bpy.data.objects.new("Hinweis", txt)
    o.location = ((X + 53 - A4[0] / 2) * E, (A4[1] / 2 - ky) * E, 0.06)
    o.hide_select = True
    sc.collection.objects.link(o)
    return sc


def schreibe_pdf(png, pdf):
    """Graustufenbild verlustfrei als A4-Seite, ohne Zusatzmodule."""
    img = bpy.data.images.load(png, check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * img.channels, np.float32)
    img.pixels.foreach_get(a)
    g = (a.reshape(h, w, img.channels)[::-1, :, 0] * 255 + 0.5).clip(0, 255).astype(np.uint8)
    bpy.data.images.remove(img)
    g[g >= 250], g[g <= 5] = 255, 0                  # reines Papierweiss, volles Schwarz
    daten = zlib.compress(g.tobytes(), 9)
    pw, ph = A4[0] / 25.4 * 72, A4[1] / 25.4 * 72
    inhalt = b"q %.4f 0 0 %.4f 0 0 cm /B Do Q" % (pw, ph)
    teile = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
             b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 %.4f %.4f]/Resources<</XObject<</B 5 0 R>>>>/Contents 4 0 R>>" % (pw, ph),
             b"<</Length %d>>stream\n" % len(inhalt) + inhalt + b"\nendstream",
             b"<</Type/XObject/Subtype/Image/Width %d/Height %d/ColorSpace/DeviceGray/BitsPerComponent 8/Filter/FlateDecode/Length %d>>stream\n" % (w, h, len(daten)) + daten + b"\nendstream"]
    out, stellen = b"%PDF-1.4\n", []
    for i, t in enumerate(teile, 1):
        stellen.append(len(out))
        out += b"%d 0 obj" % i + t + b"endobj\n"
    x = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % s for s in stellen)
    out += b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % x
    with open(pdf, "wb") as f:
        f.write(out)


def main():
    sc = bpy.data.scenes.get(NAME)
    if sc is None or NEU_AUFBAUEN:
        sc = aufbauen()
    fenster = bpy.context.window
    if fenster:
        fenster.scene = sc
        for area in fenster.screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.type = "RENDERED"
                area.spaces.active.region_3d.view_perspective = "CAMERA"
    if RENDERN:
        bpy.ops.render.render(write_still=True, scene=NAME)
        pdf = os.path.join(ORDNER, "ps4_cover.pdf")
        schreibe_pdf(bpy.path.abspath(sc.render.filepath), pdf)
        print("PS4_COVER| fertig:", pdf)


main()
