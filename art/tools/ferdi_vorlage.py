# Pausvorlagen fuer Ferdi aus den Mixamo-FBX (Muster: ReplicantCycle replikant_vorlage.py).
# Reines Profil, Ferdi schaut nach rechts, Boden immer auf derselben Bildzeile, gleicher Massstab fuer alle.
# Nahe Koerperseite warm/hell, ferne Seite kuehl/dunkel -> im Profil sieht man sofort, welches Bein vorne ist.
#
#   blender -b --factory-startup -P art/tools/ferdi_vorlage.py -- [walk run ...] [--step 3]
#
# Ausgabe je Animation:
#   art/vorlage/<name>/k_####.png   je Zeichnung (jede DRAW_STEP-te Pose)
#   art/vorlage/<name>/r_####.png   je Bild (Bildfolge fuer die Zeichendatei, haelt die Zeichnung)
#   art/vorlage/<name>/bogen.png    Kontaktbogen
#   art/vorlage/<name>.json         Bilder, Keys, Anker (Fusspunkt) usw.
import bpy, os, sys, json, shutil
import numpy as np

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIX = os.path.join(ART, "mixamo")
OUT_ROOT = os.path.join(ART, "vorlage")

W = H = 1024
ORTHO = 2.6            # m Bildbreite/-hoehe. Figur ~1,8 m -> ~700 px, Platz fuer Sprung und Arme
GROUND_PX = 0.86 * H   # Bildzeile des Bodens (von oben)
DRAW_STEP = 2          # Mixamo 30 fps -> jede 2. Pose = 15 Zeichnungen/s ("auf 2s")
NAH, FERN = "#e8d9c4", "#7d88a3"

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if "--step" in argv:
    i = argv.index("--step")
    DRAW_STEP = int(argv[i + 1])
    del argv[i:i + 2]
LABELS = "--labels" in argv
if LABELS:
    argv.remove("--labels")
NUR = set(argv)
STEP_CLI = "--step" in sys.argv

with open(os.path.join(ART, "anims.json"), encoding="utf-8") as fh:
    ANIMS = {k: v for k, v in json.load(fh).items() if not k.startswith("_")}


def srgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def import_fbx(path):
    try:
        bpy.ops.import_scene.fbx(filepath=path)
    except (AttributeError, RuntimeError):
        bpy.ops.wm.fbx_import(filepath=path)


def faerben(meshes):
    """Vertex-Farbe nach Weltseite in der Ruhepose: -X (zur Kamera) = nah, +X = fern."""
    nah, fern = np.array(srgb(NAH)), np.array(srgb(FERN))
    for ob in meshes:
        me = ob.data
        mw = ob.matrix_world
        attr = me.color_attributes.new("seite", "BYTE_COLOR", "POINT")
        for v, c in zip(me.vertices, attr.data):
            x = (mw @ v.co).x
            t = min(1.0, max(0.0, (x + 0.05) / 0.10))
            t = t * t * (3 - 2 * t)
            rgb = nah * (1 - t) + fern * t
            c.color_srgb = (*rgb, 1.0)
        me.color_attributes.active_color = attr


# Koerperteil-Masken fuer das automatische Kolorieren (faerben_auto.py): R-Kanal = Teil-ID * 16
TEILE = {"kopf": 1, "hals": 2, "mantel_n": 3, "mantel_f": 4, "hand_n": 5, "hand_f": 6,
         "bein_n": 7, "bein_f": 8, "fuss_n": 9, "fuss_f": 10, "gesicht": 11}


def teil_von(gruppe, nah):
    g = gruppe.split(":")[-1]
    seite = "_n" if g.startswith(nah) else "_f"
    if "Head" in g:
        return "kopf"
    if "Neck" in g:
        return "hals"
    if any(t in g for t in ("Hand", "Thumb", "Index", "Middle", "Ring", "Pinky")):
        return "hand" + seite
    if "Foot" in g or "Toe" in g:
        return "fuss" + seite
    if "Leg" in g:
        return "bein" + seite
    if g.startswith(("Left", "Right")):
        return "mantel" + seite
    return "mantel_n"


def teile_faerben(meshes, arm):
    lb = next(b for b in arm.data.bones if b.name.endswith("LeftUpLeg"))
    nah = "Left" if (arm.matrix_world @ lb.head_local).x < 0 else "Right"
    hk = arm.matrix_world @ next(b for b in arm.data.bones if b.name.endswith(":Head") or b.name == "Head").head_local
    ht = arm.matrix_world @ next(b for b in arm.data.bones if b.name.endswith("HeadTop_End")).head_local
    kh = ht.z - hk.z
    for ob in meshes:
        me = ob.data
        namen = {vg.index: vg.name for vg in ob.vertex_groups}
        vid = []
        for v in me.vertices:
            best = max(v.groups, key=lambda g: g.weight, default=None)
            t = teil_von(namen[best.group], nah) if best and best.group in namen else "mantel_n"
            if t == "kopf":                       # Gesicht = vorne (-Y) und unter dem Haaransatz, dreht mit dem Kopf
                p = ob.matrix_world @ v.co
                if hk.y - p.y > 0.12 * kh and p.z < hk.z + 0.72 * kh:
                    t = "gesicht"
            vid.append(TEILE[t])
        attr = me.color_attributes.new("teil", "BYTE_COLOR", "CORNER")
        for poly in me.polygons:
            ids = [vid[i] for i in poly.vertices]
            t = max(set(ids), key=ids.count)
            for li in poly.loop_indices:
                attr.data[li].color_srgb = (t * 16 / 255, 0, 0, 1)
        me.color_attributes.active_color = attr


def vorlage(path):
    name = os.path.splitext(os.path.basename(path))[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    import_fbx(path)

    arm = next((o for o in sc.objects if o.type == "ARMATURE"), None)
    if not arm or not arm.animation_data or not arm.animation_data.action:
        print("VORLAGE|FEHLER keine Animation in", name)
        return None
    a0, a1 = (int(round(v)) for v in arm.animation_data.action.frame_range)
    cfg = ANIMS.get(name, {})
    step = DRAW_STEP if STEP_CLI or "step" not in cfg else int(cfg["step"])
    loop = bool(cfg.get("loop", False))
    fs = a0 + int(cfg.get("start", 1)) - 1
    n = int(cfg.get("laenge", a1 - fs + 1))
    n = min(n, a1 - fs + (0 if loop else 1))
    fe = fs + n - 1                          # letztes gezeichnetes Bild
    f_end_ref = fs + n if loop else fe       # Bezug fuer die Kamerafahrt (bei Schleifen = wieder Bild 1)
    hb = next(pb for pb in arm.pose.bones if pb.name.endswith("Hips"))
    meshes = [o for o in sc.objects if o.type == "MESH"]
    for o in sc.objects:
        o.hide_render = o.type != "MESH"

    # Wandert die Figur (kein "In Place")? Dann laeuft die Kamera gleichmaessig mit,
    # das Wippen der Huefte bleibt erhalten.
    def hips(f):
        sc.frame_set(f)
        return arm.matrix_world @ hb.head
    y0, y1 = hips(fs).y, hips(f_end_ref).y
    travel = abs(y1 - y0)
    moving = travel > 0.25
    heben_weg = cfg.get("heben") == "weg"
    z_ruhe = hips(a1).z                      # Hueftehoehe im Stand (letztes Bild des Clips)

    sc.frame_set(fs)
    if LABELS:
        teile_faerben(meshes, arm)
    else:
        faerben(meshes)

    cam = bpy.data.objects.new("Vorlage_Kamera", bpy.data.cameras.new("Vorlage_Kamera"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", ORTHO
    cam.data.clip_start, cam.data.clip_end = 0.1, 60
    # Steht bei -X, schaut nach +X. Mixamo-Figuren schauen nach -Y = im Bild nach rechts.
    zc = GROUND_PX / H * ORTHO - ORTHO / 2
    cam.rotation_euler = (1.5707963, 0.0, -1.5707963)
    sc.camera = cam

    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    r.engine = "BLENDER_WORKBENCH"
    r.film_transparent = False
    r.image_settings.media_type, r.image_settings.file_format = "IMAGE", "PNG"
    r.image_settings.color_mode = "RGB"
    s = sc.display.shading
    s.light, s.color_type = "STUDIO", "VERTEX"
    s.show_object_outline, s.object_outline_color = True, (0.1, 0.1, 0.12)
    s.show_cavity = True
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"
    papier = bpy.data.worlds.new("Papier")
    papier.color = (0.92, 0.91, 0.88)
    sc.world = papier

    # Bodenlinie als duenner Balken hinter der Figur (Orientierung beim Zeichnen)
    me = bpy.data.meshes.new("Boden")
    me.from_pydata([(0.5, -50, -0.004), (0.5, 50, -0.004), (0.5, 50, 0.0), (0.5, -50, 0.0)], [], [(0, 1, 2, 3)])
    boden = bpy.data.objects.new("Boden", me)
    sc.collection.objects.link(boden)
    battr = me.color_attributes.new("seite", "BYTE_COLOR", "POINT")
    for c in battr.data:
        c.color_srgb = (0.55, 0.55, 0.6, 1.0)

    if LABELS:
        s.light, s.show_object_outline, s.show_cavity = "FLAT", False, False
        sc.display.render_aa = "OFF"
        papier.color = (0, 0, 0)
        boden.hide_render = True
    out = os.path.join(OUT_ROOT, name, "teile") if LABELS else os.path.join(OUT_ROOT, name)
    if LABELS:
        os.makedirs(out, exist_ok=True)
    elif os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out, exist_ok=True)

    # Feste Keys (z. B. Sprungphasen): jede Pose wird ein eigenes Bild 1, 2, 3 ... - das Timing macht das Spiel.
    quelle = sorted(cfg["keys"]) if "keys" in cfg else None
    if quelle:
        n = len(quelle)
        keys = list(range(1, n + 1))
    else:
        keys = list(range(1, n + 1, step))
    for k in keys:
        f = fs + (quelle[k - 1] if quelle else k) - 1
        hp = hips(f)
        hz = hp.z
        if cfg.get("mitte") == "huefte":         # Einzelposen: Huefte immer in der Bildmitte
            yc = hp.y
        else:
            yc = (y0 + (y1 - y0) * (f - fs) / max(1, f_end_ref - fs)) if moving else 0.0
        dz = max(0.0, hz - z_ruhe) if heben_weg else 0.0
        cam.location = (-20.0, yc, zc + dz)
        bpy.context.view_layer.update()
        r.filepath = os.path.join(out, "k_%04d.png" % k)
        bpy.ops.render.render(write_still=True)

    if LABELS:
        print("VORLAGE|%-8s Teile-Masken %d" % (name, len(keys)))
        return None
    for f in range(1, n + 1):
        k = max(x for x in keys if x <= f)
        shutil.copyfile(os.path.join(out, "k_%04d.png" % k), os.path.join(out, "r_%04d.png" % f))

    info = {"name": name, "frames": n, "keys": keys, "fps": 30, "step": step, "loop": loop,
            "mixamo_start": fs - a0 + 1, "phasen": {p: [quelle.index(x) + 1 for x in v] for p, v in cfg.get("phasen", {}).items()} if quelle else {},
            "mixamo_keys": quelle, "w": W, "h": H,
            "ortho": ORTHO, "anchor_px": [W / 2, GROUND_PX], "moving": moving, "travel_m": round(travel, 3)}
    with open(os.path.join(OUT_ROOT, name + ".json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=1)

    bogen(out, keys)
    print("VORLAGE|%-8s Bilder %3d  Zeichnungen %2d  %s" % (
        name, n, len(keys), ("laeuft %.1f m -> Kamera folgt" % travel) if moving else "auf der Stelle"))
    return info


def bogen(out, keys, spalten=6):
    bilder = []
    for k in keys:
        im = bpy.data.images.load(os.path.join(out, "k_%04d.png" % k))
        bilder.append(np.array(im.pixels[:], np.float32).reshape(H, W, 4)[::4, ::4])
        bpy.data.images.remove(im)
    h4, w4 = bilder[0].shape[:2]
    zeilen = (len(bilder) + spalten - 1) // spalten
    b = np.ones((zeilen * h4, spalten * w4, 4), np.float32)
    for i, bild in enumerate(bilder):
        z, sp = divmod(i, spalten)
        y = (zeilen - 1 - z) * h4
        b[y:y + h4, sp * w4:sp * w4 + w4] = bild
    o = bpy.data.images.new("bogen", spalten * w4, zeilen * h4)
    o.pixels = b.ravel()
    o.filepath_raw = os.path.join(out, "bogen.png")
    o.file_format = "PNG"
    o.save()


def main():
    files = sorted(f for f in os.listdir(MIX) if f.lower().endswith(".fbx"))
    if NUR:
        files = [f for f in files if os.path.splitext(f)[0] in NUR]
    if not files:
        sys.exit("VORLAGE|keine FBX in " + MIX)
    os.makedirs(OUT_ROOT, exist_ok=True)
    for f in files:
        vorlage(os.path.join(MIX, f))
    print("VORLAGE|fertig ->", OUT_ROOT)


main()
