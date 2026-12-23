# Im LAUFENDEN Blender ausführen (Scripting → Text → Öffnen → Run Script / Alt+P).
# Schreibt diag_out/report.txt und diag_out/screenshot.png, damit Claude den GUI-Zustand sehen kann.
import bpy, os

OUT = r"C:\Programming\ReplicantCycle\diag_out"
os.makedirs(OUT, exist_ok=True)
lines = []
def p(*a):
    lines.append(" ".join(str(x) for x in a))

ctx = bpy.context
sc = ctx.scene
win = ctx.window_manager.windows[0]
p("datei", bpy.data.filepath, "| version", bpy.app.version_string)
p("frame", sc.frame_current, "| fenster-viewlayer", win.view_layer.name,
  "| viewlayers", [(v.name, v.use) for v in sc.view_layers])
ts = sc.tool_settings
p("placement", ts.gpencil_stroke_placement_view3d, "| achse", ts.gpencil_sculpt.lock_axis,
  "| autokey", ts.use_keyframe_insert_auto, "| additive", ts.use_gpencil_draw_additive)
b = ts.gpencil_paint.brush
if b:
    g = b.gpencil_settings
    p("pinsel", b.name, b.gpencil_brush_type, "| lock", b.use_locked_size, "| size px", b.size,
      "| unproj m", round(b.unprojected_size, 5), "| strength", b.strength,
      "| pin", g.use_material_pin, g.material and g.material.name)
# Füll-Pinsel komplett (27.10.: Lücke zwischen Füllung und Linie)
fb = b if b and b.gpencil_brush_type == "FILL" else next(
    (x for x in bpy.data.brushes if x.name.endswith("Fuellen") and x.name != "Anime Fuellen"),
    bpy.data.brushes.get("Anime Fuellen"))
p("fuellpinsel name", fb and fb.name)
for obj, name in ((fb, "fuellpinsel"), (fb and fb.gpencil_settings, "fuellpinsel.gp")):
    if obj:
        werte = []
        for pr in obj.bl_rna.properties:
            k = pr.identifier.lower()
            if pr.type in ("BOOLEAN", "INT", "FLOAT", "ENUM") and not getattr(pr, "is_array", False) and any(
                    w in k for w in ("fill", "dilate", "extend", "simpl", "solver", "precision", "threshold",
                                     "factor", "size", "layer", "guide", "gap", "sample")):
                werte.append(f"{pr.identifier}={getattr(obj, pr.identifier, '?')}")
        p(name, " ".join(werte))
ob = ctx.active_object
p("aktives objekt", ob and ob.name, ob and ob.type, "| modus", ob and ob.mode,
  "| sichtbar", ob and ob.visible_get(), "| loc", ob and tuple(round(v, 3) for v in ob.location),
  "| scale", ob and tuple(round(v, 3) for v in ob.scale))
for o in sc.objects:
    p("  obj", o.name, o.type, "| hide_viewport", o.hide_viewport, "| hide_get", o.hide_get(),
      "| loc", tuple(round(v, 3) for v in o.location))
if ob and ob.type == "GREASEPENCIL":
    gp = ob.data
    p("aktive ebene", gp.layers.active and gp.layers.active.name, "| aktives material",
      ob.active_material and ob.active_material.name)
    for l in gp.layers:
        n = [(f.frame_number, len(f.drawing.strokes)) for f in l.frames if len(f.drawing.strokes)]
        p("  ebene", l.name, "| hide", l.hide, "| lock", l.lock, "| opac", round(l.opacity, 2),
          "| vl", repr(l.viewlayer_render), "| frames", len(l.frames), "| mit strichen", n)
        for f in l.frames:
            d = f.drawing
            alle = f.frame_number == sc.frame_current           # aktueller Frame: alle Striche, sonst die letzten 3
            for i in range(len(d.strokes) if alle else min(len(d.strokes), 3)):
                s = d.strokes[len(d.strokes) - 1 - i]
                pts = s.points
                r = [pts[k].radius for k in range(len(pts))]
                o = [pts[k].opacity for k in range(len(pts))]
                xs = [pts[k].position[0] for k in range(len(pts))]
                zs = [pts[k].position[2] for k in range(len(pts))]
                p("     strich f%d" % f.frame_number, "| punkte", len(pts),
                  "| box x %.4f..%.4f z %.4f..%.4f" % (min(xs), max(xs), min(zs), max(zs)) if xs else "",
                  "| zyklisch", getattr(s, "cyclic", "?"),
                  "| mat", gp.materials[s.material_index].name if s.material_index < len(gp.materials) else s.material_index,
                  "| radius mm %.3f-%.3f" % (min(r) * 1000, max(r) * 1000) if r else "",
                  "| opac %.2f-%.2f" % (min(o), max(o)) if o else "",
                  "| erster punkt", tuple(round(v, 3) for v in pts[0].position) if len(pts) else "")
for scr in bpy.data.screens:                      # alle Arbeitsbereiche (Layout, Scripting …), nicht nur den offenen
    for area in scr.areas:
        if area.type != "VIEW_3D":
            continue
        sp = area.spaces.active
        sh, ov = sp.shading, sp.overlay
        gpo = {k: getattr(ov, k) for k in dir(ov) if k.startswith(("gpencil", "use_gpencil", "show_fade")) or "grease" in k}
        p("viewport", scr.name, "| offen" if scr == win.screen else "", "| shading", sh.type,
          "| xray", getattr(sh, "show_xray", "?"), getattr(sh, "show_xray_wireframe", "?"), "| farbe", sh.color_type,
          "| perspektive", sp.region_3d.view_perspective, "| overlays", ov.show_overlays, "| gp-overlay", gpo)

with open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
try:
    bpy.ops.screen.screenshot(filepath=os.path.join(OUT, "screenshot.png"))
except Exception as e:
    lines.append(f"screenshot fehlgeschlagen: {e}")
print("\n".join(lines))
print("Bericht geschrieben nach", OUT)
