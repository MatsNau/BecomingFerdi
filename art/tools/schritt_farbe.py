# Ferdi - Farben + Fuellpinsel (Muster: ReplicantCycle schritt_farbe_techniker.py).
# Fuer jede art/ferdi/<name>_2d.blend, im offenen Blender:
#   Scripting -> Text -> Oeffnen -> schritt_farbe.py -> Run Script -> Strg+S.
# Mehrfach ausfuehrbar, die Zeichnung bleibt unberuehrt.
#
# Palette aus dem Foto (000458500012_01.jpg, Median je Bereich gemessen), leicht entsaettigt:
#   Haut  Stirn #cba999 / Wange #d4b19e / Hals im Schatten #9b6845
#   Haare #444144 (dunkelbraun, Himmel spiegelt)   Mantel #805c38 Licht / #563f21 Falte
#   Rollkragen #282418                              Augen #836557
# Gezeichnet wird in diesen "Tag"-Toenen. Die Nacht in Akt 1 macht das Spiel (Toenung je Lichtzone:
# Mond kalt, Doener/Zelt/Kuechenfenster warm) - so bleibt Ferdi erkennbar und Akt 2 kann dieselben
# Sprites benutzen.
#
# Ablauf beim Fuellen:
#   Ebene Ferdi_Fill ist aktiv (macht das Skript), Pinsel "Anime Fuellen". Farbe = Material in der Liste anklicken.
#   JEDEN Key: erst Mantel, dann Rollkragen, Hose, Schuhe, Haut (Gesicht, Hals, Haende), Haare.
#   Vor dem Fuellen Strg+S (DELAUNAY stuerzte frueher einmal ab).
#   Offene Luecken in der Linie -> "No fill created"/Ausfliessen: Luecke mit der Kontur schliessen
#   oder mit "Anime Trennlinie" (rot, rendert nicht) zumachen.
# Schatten (_SH) und Glanz (_GL) kommen danach - per Automatik oder von Hand, nicht jetzt.
import bpy

#  Name                    Grund       (Schatten, Glanz)   alte Namen
FARBEN = [
    ("F_Ferdi_Mantel",     "#7d5a37", "#4f3a2e", "#a27c53", ("F_Ferdi_Jacke",)),
    ("F_Ferdi_Rollkragen", "#2b2621", "#18161a", None,      ("F_Ferdi_Shirt",)),
    ("F_Ferdi_Hose",       "#34333a", "#201f27", None,      ()),
    ("F_Ferdi_Schuhe",     "#d8d4cc", "#9895a3", None,      ()),
    ("F_Ferdi_Haut",       "#cfa995", "#9a716f", "#e8cdbb", ()),
    ("F_Ferdi_Haare",      "#3d322d", "#231c1d", "#5a4a42", ()),
    ("F_Ferdi_Augen",      "#5e5246", None,      None,      ()),
    ("F_Ferdi_Mund",       "#a8705f", None,      None,      ()),
]
LINIEN = [   # Farblinien (iro-tore): fuer Nadelstreifen/Details, falls gewuenscht
    ("L_Ferdi", "#1e1816"),
    ("L_Ferdi_Streifen", "#a08a6c"),
]


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


ob = bpy.data.objects["Ferdi"]
gp = ob.data


def material(name, hexcol, fill, alt=()):
    m = bpy.data.materials.get(name)
    if m is None:
        m = next((bpy.data.materials[a] for a in alt if bpy.data.materials.get(a)), None)
        if m is not None:
            m.name = name                    # umbenennen: bereits gefuellte Flaechen behalten ihr Material
    if m is None:
        m = bpy.data.materials.new(name)
    if not m.grease_pencil:
        bpy.data.materials.create_gpencil_data(m)
    g = m.grease_pencil
    g.stroke_style, g.fill_style = "SOLID", "SOLID"
    if fill:
        g.show_stroke, g.show_fill = True, True     # Rand in Flaechenfarbe -> keine Luecke zur Linie
        g.color = g.fill_color = lin(hexcol) + (1.0,)
    else:
        g.show_stroke, g.show_fill = True, False
        g.color = lin(hexcol) + (1.0,)
        g.fill_color = (0, 0, 0, 0)
    g.hide = False
    if name not in [x.name for x in gp.materials if x]:
        gp.materials.append(m)
    return m


for name, grund, sh, gl, alt in FARBEN:
    material(name, grund, True, alt)
    for suffix, farbe, alt2 in (("_SH", sh, tuple(a + "_SH" for a in alt)), ("_GL", gl, ())):
        if farbe:
            material(name + suffix, farbe, True, alt2).use_fake_user = True
for name, farbe in LINIEN:
    material(name, farbe, False)

# Fuellpinsel: DELAUNAY + Grenze = alle sichtbaren Ebenen, Farbe = aktives Material
b = bpy.data.brushes.get("Anime Fuellen")
if b is not None:
    g = b.gpencil_settings
    g.use_material_pin = False
    g.fill_solver = "DELAUNAY"
    g.fill_layer_mode = "VISIBLE"
    g.fill_factor = 4
    g.dilate = 3
    g.fill_extend_mode = "EXTEND"
    g.extend_stroke_factor = 0.05
    b.size = 2

# Skizze ist sonst eine Grenze fuers Fuellen
if gp.layers.get("Skizze"):
    gp.layers["Skizze"].hide = True
fill = gp.layers["Ferdi_Fill"]
fill.lock = fill.hide = False
fill.use_lights = False
gp.layers["Ferdi_Line"].lock = True            # Linien beim Fuellen nicht aus Versehen veraendern

# Fuell-Reste mit Linien-/Hilfsmaterial auf der Fill-Ebene loeschen (falsch aktives Material)
mats = [m.name if m else "" for m in gp.materials]
geloescht = 0
for fr in fill.frames:
    d = fr.drawing
    weg = [i for i, s in enumerate(d.strokes)
           if s.material_index < len(mats) and mats[s.material_index].startswith(("L_", "H_"))]
    if weg:
        d.remove_strokes(indices=weg)
        geloescht += len(weg)

gp.layers.active = fill
ob.active_material_index = mats.index("F_Ferdi_Mantel")
for win in bpy.context.window_manager.windows:
    area = next((a for a in win.screen.areas if a.type == "VIEW_3D"), None)
    if area is None:
        continue
    region = next(r for r in area.regions if r.type == "WINDOW")
    try:
        with bpy.context.temp_override(window=win, area=area, region=region, active_object=ob, object=ob):
            if ob.mode != "PAINT_GREASE_PENCIL":
                bpy.ops.object.mode_set(mode="PAINT_GREASE_PENCIL")
            bpy.ops.brush.asset_activate(asset_library_type="LOCAL", relative_asset_identifier="Brush/Anime Fuellen")
    except Exception as e:
        print("FARBE|Pinsel nicht aktiviert:", e)
    break

print("FARBE| Palette Ferdi gesetzt | aktiv Ferdi_Fill + F_Ferdi_Mantel | Ferdi_Line gesperrt, Skizze aus |",
      geloescht, "Fuell-Reste geloescht - jetzt Strg+S")
