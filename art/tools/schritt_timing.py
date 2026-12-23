# Im offenen Blender ausfuehren (Scripting -> Text -> Oeffnen -> Run Script -> Strg+S). Mehrfach ausfuehrbar.
# Fuer Animationen mit festen Keys (jump): legt die Zeichnungen auf das Timing des Mixamo-Originals,
# statt 1 Bild pro Zeichnung. Die Zeichnungen selbst bleiben unveraendert, sie werden nur verschoben.
# Danach zeigt die Vorschau in Blender (Leertaste) das echte Tempo.
import bpy, json, os

HALTEN_ENDE = 8          # so viele Bilder bleibt die Landung am Ende stehen (Vorschau-Schleife)

sc = bpy.context.scene
gp = next(o for o in sc.objects if o.type == "GREASEPENCIL")
name = os.path.basename(bpy.data.filepath).replace("_2d.blend", "")
info = json.load(open(bpy.path.abspath("//../vorlage/%s.json" % name), encoding="utf-8"))
mk = info.get("mixamo_keys")
if not mk:
    raise SystemExit("Diese Animation hat kein Mixamo-Timing (nur jump) - nichts zu tun.")

ziel = [1 + k - mk[0] for k in mk]
linie = gp.data.layers["Ferdi_Line"]
jetzt = sorted(f.frame_number for f in linie.frames)
if jetzt == ziel:
    print("TIMING| schon auf Mixamo-Timing:", ziel)
else:
    if len(jetzt) != len(ziel):
        raise SystemExit("TIMING| %d Zeichnungen, erwartet %d - bitte Claude fragen" % (len(jetzt), len(ziel)))
    for layer in gp.data.layers:
        nummern = sorted(f.frame_number for f in layer.frames)
        if nummern != jetzt:
            continue
        for i, n in enumerate(nummern):           # erst weit weg, dann an die Zielstelle (keine Kollision)
            layer.frames.move(n, 10000 + i)
        for i in range(len(nummern)):
            layer.frames.move(10000 + i, ziel[i])
    print("TIMING|", jetzt, "->", ziel)

sc.frame_start, sc.frame_end = 1, ziel[-1] + HALTEN_ENDE - 1
sc.frame_step = 1
ref = sc.objects.get("REF_" + name)
if ref and ref.active_material:                    # Pausvorlage laeuft mit (r_####.png ist passend erzeugt)
    for nd in ref.active_material.node_tree.nodes:
        if nd.type == "TEX_IMAGE":
            nd.image_user.frame_duration = sc.frame_end
sc.frame_set(1)
print("TIMING| fertig, Bilder 1-%d. Jetzt Strg+S." % sc.frame_end)
