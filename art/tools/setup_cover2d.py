# Zeichendatei fuers Cover (A4 hoch, 300 dpi, 1 mm in Blender = 1 px): art/cover/cover_2d.blend
# Ueberschreibt nie eine vorhandene Datei, ausser mit --force (dann sind Zeichnungen WEG).
#   blender -b --factory-startup -P art/tools/setup_cover2d.py
import bpy, sys, os, json
T = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, T)
import gp_basis as gb

COVER = os.path.join(os.path.dirname(T), "cover")
OUT = os.path.join(COVER, "cover_2d.blend")
if os.path.exists(OUT) and "--force" not in sys.argv:
    sys.exit("COVER|%s existiert schon - nichts veraendert." % OUT)
L = json.load(open(os.path.join(T, "cover_layout.json"), encoding="utf8"))
gb.W, gb.H, gb.FPS, gb.ORTHO = L["breite"], L["hoehe"], 25, L["breite"] / 1000

# GTA-Look: kraeftige Kontur. 12 px = 1 mm auf dem Papier.
MM = {"Anime Kontur": 16.0, "Anime Innenlinie": 9.0, "Anime Farblinie": 9.0}
gb.BRUSHES = [(n, t, MM.get(n, d), e, m, p, s) for n, t, d, e, m, p, s in gb.BRUSHES]
# Nur Grautoene, weit genug auseinander, damit der Drucker sie unterscheidet
PALETTE = [("F_1_Weiss", "#ffffff"), ("F_2_Hell", "#cfcfcf"), ("F_3_Mittel", "#969696"), ("F_4_Dunkel", "#565656"), ("F_5_Schwarz", "#0b0b0b")]
EBENEN = [("Cover_Fill", True, 1.0), ("Cover_Schatten", True, 1.0), ("Cover_Line", True, 1.0), ("Skizze", False, 0.6)]

sc = gb.setup_scene("Cover", 1, "#ffffff")
sc.render.film_transparent = True
sc.render.image_settings.color_mode = "RGBA"
sc.render.filepath = "//cover_zeichnung.png"
sc.render.use_file_extension = True
cam = gb.setup_camera(sc)
cam.data.sensor_fit = "HORIZONTAL"
zeichnung, vorlage = gb.collection(sc, "Zeichnung"), gb.collection(sc, "Vorlage")
os.makedirs(COVER, exist_ok=True)
for y, name, sichtbar in ((1.5, "Foto", True), (1.4, "Stufen", False)):   # Stufen liegt vor dem Foto, erst ausgeblendet
    gb.bild_ebene("REF_" + name, os.path.join(os.path.dirname(COVER), "referenz", "cover_%s.jpg" % name.lower()),
                        (gb.W / 2, gb.H / 2), gb.W, gb.H, y, vorlage)
ob = gb.setup_gp(zeichnung, [("Cover", 0.5, EBENEN, [1], False)], palette=PALETTE)["Cover"]
sc.view_layers[gb.VL_RENDER].layer_collection.children["Vorlage"].exclude = True
sc.tool_settings.use_keyframe_insert_auto = False
bpy.context.view_layer.update()
bpy.data.objects["REF_Stufen"].hide_set(True, view_layer=sc.view_layers[gb.VL_DRAW])   # Auge im Outliner
gb.setup_viewport(onion=False)
ob.data.layers.active = ob.data.layers["Skizze"]
for vl in sc.view_layers:
    vl.objects.active = ob
    ob.select_set(True, view_layer=vl)
bpy.context.view_layer.update()
gb.setup_brushes(ob, start="Anime Skizze")
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True)
print("COVER|gespeichert", OUT)
