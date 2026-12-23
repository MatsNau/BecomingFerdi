# Zeichendateien fuer Ferdi: je Animation art/ferdi/<name>_2d.blend (Muster: ReplicantCycle setup_replikant2d.py).
# Pausvorlage = art/vorlage/<name>/r_####.png (ferdi_vorlage.py), Keys aus art/vorlage/<name>.json.
# Neu bauen nur mit --force (UEBERSCHREIBT Zeichnungen!).
#
#   blender -b --factory-startup -P art/tools/setup_ferdi2d.py -- [walk run ...] [--force]
import bpy, sys, os, json

TOOLS = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import gp_basis as gb

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FORCE = "--force" in argv
NUR = {a for a in argv if not a.startswith("--")}

# Zeichenflaeche = Vorlage: 1024 x 1024, 1 mm = 1 px
gb.W, gb.H, gb.FPS = 1024, 1024, 30
gb.ORTHO = 1.024

# Linien: Figur ist hier ~700 px hoch, im Spiel ~250 Geraete-px (Faktor ~0,35).
# Kontur 7 mm -> ~2,5 px im Spiel, Innenlinie 4,5 mm -> ~1,6 px.
KONTUR_MM, INNEN_MM = 7.0, 4.5
gb.LINES = [("L_Ferdi", "#1e1816")]       # warmes Fast-Schwarz statt reinem Schwarz
gb.BRUSHES = [(n, t, {"Anime Kontur": KONTUR_MM, "Anime Innenlinie": INNEN_MM, "Anime Farblinie": INNEN_MM}.get(n, d),
               e, "L_Ferdi" if m == "L_Schwarz" else m, p, s) for n, t, d, e, m, p, s in gb.BRUSHES]

# Palette aus dem Foto von Ferdi (Details und Herkunft in schritt_farbe.py, das sie auch in bestehende Dateien schreibt).
PALETTE = [
    ("F_Ferdi_Mantel", "#7d5a37"), ("F_Ferdi_Mantel_SH", "#4f3a2e"),
    ("F_Ferdi_Rollkragen", "#2b2621"), ("F_Ferdi_Rollkragen_SH", "#18161a"),
    ("F_Ferdi_Hose", "#34333a"), ("F_Ferdi_Hose_SH", "#201f27"),
    ("F_Ferdi_Schuhe", "#d8d4cc"), ("F_Ferdi_Schuhe_SH", "#9895a3"),
    ("F_Ferdi_Haut", "#cfa995"), ("F_Ferdi_Haut_SH", "#9a716f"),
    ("F_Ferdi_Haare", "#3d322d"), ("F_Ferdi_Haare_SH", "#231c1d"),
    ("F_Ferdi_Augen", "#5e5246"), ("F_Ferdi_Mund", "#a8705f"),
]
# von unten nach oben: (Name, rendert, Deckkraft)
EBENEN = [("Skizze", False, 0.6), ("Ferdi_Fill", True, 1.0), ("Ferdi_Line", True, 1.0)]


def zeichendatei(info):
    name, frames, keys = info["name"], info["frames"], info["keys"]
    out = os.path.join(ART, "ferdi", name + "_2d.blend")
    if os.path.exists(out) and not FORCE:
        print("FERDI2D|%s existiert schon (evtl. mit Zeichnungen) - uebersprungen. Neu nur mit --force." % out)
        return
    sc = gb.setup_scene("Ferdi_" + name, frames)
    sc.render.film_transparent = True           # Sprites mit Alpha
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = "//render/%s/" % name
    sc.frame_step = info["step"]
    gb.setup_camera(sc)
    zeichnung = gb.collection(sc, "Zeichnung")
    vorlage = gb.collection(sc, "Vorlage")
    seq = os.path.join(ART, "vorlage", name, "r_0001.png")
    gb.bild_ebene("REF_" + name, seq, (gb.W / 2, gb.H / 2), gb.W, gb.H, 1.5, vorlage, sequenz=frames)
    ob = gb.setup_gp(zeichnung, [("Ferdi", 0.5, EBENEN, keys, False)], palette=PALETTE)["Ferdi"]
    sc.view_layers[gb.VL_RENDER].layer_collection.children["Vorlage"].exclude = True
    sc.tool_settings.use_keyframe_insert_auto = False

    # Fusspunkt der Figur (Bodenzeile) fuer den Sprite-Export
    sc["anker_px"] = info["anchor_px"]
    sc["zeichnungen"] = len(keys)

    gb.setup_viewport()
    ob.data.layers.active = ob.data.layers["Ferdi_Line"]
    try:
        ob.data.layers["Ferdi_Line"].use_onion_skinning = True
    except AttributeError:
        pass
    for vl in sc.view_layers:
        vl.objects.active = ob
        ob.select_set(True, view_layer=vl)
    bpy.context.view_layer.update()
    sc.frame_set(1)
    gb.setup_brushes(ob, start="Anime Kontur")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, relative_remap=True)
    print("FERDI2D|%-8s gespeichert  %d Bilder, %d Zeichnungen -> %s" % (name, frames, len(keys), out))


def main():
    vdir = os.path.join(ART, "vorlage")
    infos = []
    for f in sorted(os.listdir(vdir)) if os.path.isdir(vdir) else []:
        if f.endswith(".json"):
            with open(os.path.join(vdir, f), encoding="utf-8") as fh:
                infos.append(json.load(fh))
    if NUR:
        infos = [i for i in infos if i["name"] in NUR]
    if not infos:
        sys.exit("FERDI2D|keine Vorlagen - zuerst ferdi_vorlage.py laufen lassen")
    for info in infos:
        zeichendatei(info)


main()
