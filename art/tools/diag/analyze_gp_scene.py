import bpy

def p(*a):
    print("ANA|", *a)

def sock_val(s):
    if not hasattr(s, "default_value"):
        return None
    v = s.default_value
    try:
        return tuple(round(x, 4) for x in v)
    except TypeError:
        return round(v, 4) if isinstance(v, float) else v

def dump_tree(ng, indent="  "):
    for n in ng.nodes:
        vals = []
        for s in n.inputs:
            if not s.is_linked and s.enabled:
                v = sock_val(s)
                if v is not None:
                    vals.append(f"{s.name}={v}")
        extra = []
        for attr in ("blend_type", "data_type", "operation", "filter_type", "glare_type", "image", "use_projector"):
            if hasattr(n, attr):
                extra.append(f"{attr}={getattr(n, attr)}")
        p(indent, n.bl_idname, repr(n.name), repr(n.label), " ".join(extra), "|", ", ".join(vals))
        if n.bl_idname.endswith("Group") and getattr(n, "node_tree", None):
            p(indent, "  -> group", n.node_tree.name)
    for l in ng.links:
        p(indent, "LINK", l.from_node.name, ".", l.from_socket.name, "->", l.to_node.name, ".", l.to_socket.name)

p("version", bpy.app.version_string, "file", bpy.data.filepath, "saved with", bpy.data.version)
for sc in bpy.data.scenes:
    r = sc.render
    p("SCENE", sc.name, "engine", r.engine, "res", r.resolution_x, r.resolution_y, r.resolution_percentage,
      "fps", r.fps, "frames", sc.frame_start, sc.frame_end, "camera", sc.camera and sc.camera.name)
    p("  film_transparent", r.film_transparent, "view", sc.view_settings.view_transform, sc.view_settings.look,
      "exp", sc.view_settings.exposure, "gamma", sc.view_settings.gamma)
    p("  world", sc.world and sc.world.name)
    p("  view_layers", [v.name for v in sc.view_layers])
    ng = getattr(sc, "compositing_node_group", None) or getattr(sc, "node_tree", None)
    p("  compositor", ng and ng.name, "use_nodes", getattr(sc, "use_nodes", None))
    if ng:
        dump_tree(ng, "    ")

for ng in bpy.data.node_groups:
    p("NODEGROUP", ng.name, ng.bl_idname, "users", ng.users)

for ob in bpy.data.objects:
    p("OBJ", ob.name, ob.type, "loc", tuple(round(x, 3) for x in ob.location),
      "rot", tuple(round(x, 3) for x in ob.rotation_euler), "scale", tuple(round(x, 3) for x in ob.scale),
      "parent", ob.parent and ob.parent.name, "hide_render", ob.hide_render,
      "colls", [c.name for c in ob.users_collection])
    if ob.type == "CAMERA":
        c = ob.data
        p("  cam", c.type, "ortho", c.ortho_scale, "lens", c.lens, "clip", c.clip_start, c.clip_end)
        for bg in c.background_images:
            p("  bgimg", bg.source, bg.image and bg.image.filepath, bg.clip and bg.clip.filepath, "alpha", bg.alpha)
    for m in ob.modifiers:
        p("  MOD", m.type, m.name, {k: getattr(m, k) for k in dir(m) if k in ("factor", "thickness", "noise_scale", "seed", "step", "size", "size_x")})
    if hasattr(ob, "shader_effects"):
        for fx in ob.shader_effects:
            props = {}
            for k in fx.bl_rna.properties.keys():
                if k in ("rna_type", "name", "type"):
                    continue
                try:
                    v = getattr(fx, k)
                    if hasattr(v, "__len__") and not isinstance(v, str):
                        v = tuple(round(x, 3) for x in v)
                    elif isinstance(v, float):
                        v = round(v, 4)
                    props[k] = v
                except Exception:
                    pass
            p("  FX", fx.type, fx.name, props)
    if ob.type == "MESH":
        p("  mesh verts", len(ob.data.vertices), "mats", [m and m.name for m in ob.data.materials])
    if ob.type in ("GREASEPENCIL", "GPENCIL"):
        gp = ob.data
        p("  GP data", gp.name, "mats", [m and m.name for m in gp.materials])
        for layer in gp.layers:
            frames = list(layer.frames)
            nstrokes = []
            radii = []
            used = {}
            for fr in frames:
                d = fr.drawing
                if d is None:
                    continue
                strokes = d.strokes
                nstrokes.append(len(strokes))
                if fr is frames[0] or fr is frames[len(frames)//2]:
                    for si in range(min(400, len(strokes))):
                        s = strokes[si]
                        pts = s.points
                        for pi in range(0, min(50, len(pts)), 5):
                            radii.append(pts[pi].radius)
                    # Materialnutzung je Ebene
                    for si in range(len(strokes)):
                        used.setdefault(strokes[si].material_index, 0)
                        used[strokes[si].material_index] += 1
            radii.sort()
            rinfo = (round(radii[0], 5), round(radii[len(radii)//2], 5), round(radii[-1], 5)) if radii else None
            p("  LAYER", repr(layer.name), "frames", len(frames),
              "first/last", frames and frames[0].frame_number, frames and frames[-1].frame_number,
              "frame_nums", [f.frame_number for f in frames][:30],
              "strokes min/max", (min(nstrokes), max(nstrokes)) if nstrokes else None,
              "radius min/med/max", rinfo, "opacity", round(layer.opacity, 3), "blend", layer.blend_mode,
              "hide", layer.hide, "parent", layer.parent and layer.parent.name,
              "use_lights", getattr(layer, "use_lights", None), "masks", [m.name for m in layer.mask_layers] if hasattr(layer, "mask_layers") else None)
            p("    mat use", {gp.materials[k].name if k < len(gp.materials) and gp.materials[k] else k: v for k, v in sorted(used.items())})

for mat in bpy.data.materials:
    gm = mat.grease_pencil
    if gm:
        p("GPMAT", repr(mat.name), "users", mat.users, "stroke", gm.show_stroke, gm.mode, gm.stroke_style,
          tuple(round(x, 3) for x in gm.color), "fill", gm.show_fill, gm.fill_style,
          tuple(round(x, 3) for x in gm.fill_color), "holdout", gm.use_stroke_holdout, gm.use_fill_holdout,
          "img", gm.stroke_image and gm.stroke_image.name, gm.fill_image and gm.fill_image.name)
    else:
        p("MAT", repr(mat.name), "users", mat.users)
        nt = getattr(mat, "node_tree", None)
        if nt:
            dump_tree(nt, "    ")

for img in bpy.data.images:
    p("IMG", repr(img.name), img.source, img.filepath, img.size[:], "packed", bool(img.packed_file), "users", img.users)
for clip in bpy.data.movieclips:
    p("CLIP", clip.name, clip.filepath, clip.frame_duration)
for br in bpy.data.brushes:
    if getattr(br, "gpencil_settings", None) and br.users > 0 and not br.name.startswith("Draw"):
        pass
for w in bpy.data.worlds:
    p("WORLD", w.name, getattr(w, "color", None))
for t in bpy.data.texts:
    p("TEXT", t.name, len(t.as_string()))
p("addons in file", [a.module for a in bpy.context.preferences.addons])
