# Nebenfiguren aus Mixamo (Y-Bot + Tanz-Animationen) als kleine Spritesheets: Taenzer im Zelteingang, Doenermann.
#
#   blender -b --factory-startup -P art/tools/figuren.py -- [tanz1 tanz2 tanz3 doener] [--vorschau]
#
# Ausgabe:
#   public/figuren/<name>.webp      Spritesheet, Bilder nebeneinander (RGBA)
#   art/figuren/<name>.png          dasselbe als PNG
#   src/render/figuren.json         Bildgroesse, Anzahl, fps, Fusspunkt (px), Pixel je Meter
#
# Kleidung kommt aus einem Shader nach Koerperhoehe (Generated-Koordinaten des unverformten Meshes),
# damit der Roboter-Look verschwindet: Schuhe, Hose, Oberteil, Haut, Haare.
import bpy, os, sys, json, math
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS = r"C:\Programming\walpurgis\Models"
OUT_GAME = os.path.join(ROOT, "public", "figuren")
OUT_ART = os.path.join(ROOT, "art", "figuren")
JSON_OUT = os.path.join(ROOT, "src", "render", "figuren.json")
TMP = os.path.join(OUT_ART, "_frames")

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
VORSCHAU = "--vorschau" in argv

PXM = 80.0                      # Pixel je Meter im Sheet
BREITE, OBEN, UNTEN = 2.0, 2.15, 0.08   # Bildausschnitt in Metern (Fuss bei z = 0)


def hx(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c) + (1.0,)


# Kleidung je Figur: Schuhe, Hose, Oberteil, Haut, Haare
FIGUREN = {
    "tanz1": dict(fbx="Jazz Dancing.fbx", schritt=3, max=18, licht="tuer",
                  farben=["#d8d8d8", "#2b3550", "#b8323a", "#c99a78", "#2a1a12"]),
    "tanz2": dict(fbx="Dancing(1).fbx", schritt=3, max=22, licht="tuer",
                  farben=["#202020", "#3d4a5c", "#e0c040", "#8a5a3c", "#120c08"]),
    "tanz3": dict(fbx="Belly Dance.fbx", schritt=4, max=24, licht="tuer",
                  farben=["#802030", "#1a1a22", "#3aa08a", "#e0b090", "#b88a40"]),
    "doener": dict(fbx="X Bot.fbx", pose="schneiden", n=8, licht="theke",
                   farben=["#222222", "#2a2a30", "#f2f2ee", "#a8785a", "#151010"]),
}
WAHL = [a for a in argv if not a.startswith("--")] or list(FIGUREN)


def kleidung(farben):
    m = bpy.data.materials.new("Kleidung")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.8
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    schuh, hose, top, haut, haar = (hx(f) for f in farben)
    # Hoehe = lokales Y des Mixamo-Meshes (0 Fuss .. 1 Scheitel)
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "CONSTANT"
    el = cr.color_ramp.elements
    el[0].position, el[0].color = 0.0, schuh
    el[1].position, el[1].color = 0.05, hose
    for pos, col in ((0.47, top), (0.835, haut), (0.955, haar)):
        e = el.new(pos)
        e.color = col
    nt.links.new(sep.outputs["Y"], cr.inputs["Fac"])
    # Haende: weit aussen im T-Pose -> Haut
    d = nt.nodes.new("ShaderNodeMath")
    d.operation = "SUBTRACT"
    d.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], d.inputs[0])
    a = nt.nodes.new("ShaderNodeMath")
    a.operation = "ABSOLUTE"
    nt.links.new(d.outputs[0], a.inputs[0])
    g = nt.nodes.new("ShaderNodeMath")
    g.operation = "GREATER_THAN"
    g.inputs[1].default_value = 0.41
    nt.links.new(a.outputs[0], g.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    s = {x.identifier: x for x in mix.inputs}
    nt.links.new(g.outputs[0], s["Factor_Float"])
    nt.links.new(cr.outputs["Color"], s["A_Color"])
    s["B_Color"].default_value = haut
    nt.links.new(next(x for x in mix.outputs if x.identifier == "Result_Color"), b.inputs["Base Color"])
    return m


def licht(art):
    def l(name, typ, energie, farbe, rot, loc, size=1.0):
        ld = bpy.data.lights.new(name, typ)
        ld.energy = energie
        ld.color = hx(farbe)[:3]
        if typ == "AREA":
            ld.size = size
        o = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = [math.radians(v) for v in rot]
    if art == "tuer":
        # Im Zelteingang: warmes Gegenlicht von hinten (Zelt), schwache kuehle Front von draussen
        l("Gegenlicht", "AREA", 400, "#ffb060", (-60, 0, 180), (0, 3, 2.6), 3)
        l("Kante_L", "AREA", 160, "#ffc890", (0, -70, 0), (-2.5, 1, 1.4), 1.5)
        l("Kante_R", "AREA", 160, "#ffc890", (0, 70, 0), (2.5, 1, 1.4), 1.5)
        l("Front", "AREA", 70, "#8090c0", (80, 0, 0), (0, -4, 1.2), 3)
    else:
        # Hinter der Theke: Deckenlicht warm von oben vorn
        l("Decke", "AREA", 260, "#ffd8a0", (30, 0, 0), (0, -1.5, 3.2), 2)
        l("Front", "AREA", 120, "#ffc080", (80, 0, 0), (0, -4, 1.4), 3)
        l("Kante", "AREA", 120, "#ffb060", (-60, 0, 180), (0, 3, 2.4), 2)


def drehe(arm, bone, achse, grad):
    """Knochen um eine Welt-Achse durch seinen Kopf drehen (unabhaengig von den lokalen Mixamo-Achsen)."""
    pb = arm.pose.bones[bone]
    mw = arm.matrix_world
    kopf = mw @ pb.head
    r = Matrix.Rotation(math.radians(grad), 4, achse)
    neu = Matrix.Translation(kopf) @ r @ Matrix.Translation(-kopf) @ (mw @ pb.matrix)
    pb.matrix = mw.inverted() @ neu
    bpy.context.view_layer.update()


def pose_schneiden(arm, k, n):
    """Doenermann: Arme runter, linke Hand haelt, rechte schneidet am Spiess (auf und ab)."""
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    t = k / n * 2 * math.pi
    p = "mixamorig:"
    drehe(arm, p + "Hips", "Z", 4 * math.sin(t))
    drehe(arm, p + "Spine1", "X", -6)
    drehe(arm, p + "LeftArm", "Y", 72)
    drehe(arm, p + "RightArm", "Y", -70)
    drehe(arm, p + "LeftForeArm", "X", -70)
    drehe(arm, p + "RightArm", "X", -25 - 12 * math.sin(t))
    drehe(arm, p + "RightForeArm", "X", -60 - 25 * math.sin(t))
    drehe(arm, p + "Head", "X", -10)
    drehe(arm, p + "Head", "Z", -12)


def szene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"
    sc.render.film_transparent = True
    welt = bpy.data.worlds.new("Nacht")
    welt.use_nodes = True
    welt.node_tree.nodes["Background"].inputs["Color"].default_value = hx("#2a3050")
    welt.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    sc.world = welt
    cam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(BREITE, OBEN + UNTEN)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = cam
    r = sc.render
    r.resolution_x, r.resolution_y = int(BREITE * PXM), int((OBEN + UNTEN) * PXM)
    r.resolution_percentage = 100
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    return sc, cam


def main():
    os.makedirs(OUT_GAME, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    info = {}
    if os.path.exists(JSON_OUT):
        with open(JSON_OUT, encoding="utf-8") as fh:
            info = json.load(fh)
    for name in WAHL:
        f = FIGUREN[name]
        sc, cam = szene()
        bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, f["fbx"]))
        arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
        m = kleidung(f["farben"])
        for o in bpy.data.objects:
            if o.type == "MESH":
                o.data.materials.clear()
                o.data.materials.append(m)
        licht(f["licht"])
        hips = arm.pose.bones["mixamorig:Hips"]
        if "pose" in f:
            arm.animation_data_clear()               # die T-Pose-Animation wuerde die Pose ueberschreiben
            frames = list(range(f["n"]))
        else:
            a = arm.animation_data.action
            f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
            frames = list(range(f0, f1, f["schritt"]))[: f["max"]]
        bilder = []
        for i, fr in enumerate(frames):
            if "pose" in f:
                sc.frame_set(1)
                pose_schneiden(arm, fr, len(frames))
            else:
                sc.frame_set(fr)
            # Auf der Stelle tanzen: Kamera folgt der Huefte waagrecht
            hx_ = (arm.matrix_world @ hips.head).x
            cam.location = (hx_, -10, (OBEN - UNTEN) / 2)
            sc.render.filepath = os.path.join(TMP, "%s_%02d.png" % (name, i))
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(sc.render.filepath)
            w, h = im.size
            bilder.append(np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4))
            bpy.data.images.remove(im)
        h, w = bilder[0].shape[:2]
        sheet = np.concatenate(bilder, axis=1)
        out = bpy.data.images.new(name, width=w * len(bilder), height=h, alpha=True)
        out.pixels[:] = sheet.ravel()
        png = os.path.join(OUT_ART, name + ".png")
        out.filepath_raw = png
        out.file_format = "PNG"
        out.save()
        sc.render.image_settings.file_format = "WEBP"
        sc.render.image_settings.quality = 88
        out.save_render(os.path.join(OUT_GAME, name + ".webp"), scene=sc)
        fps = 30 / f.get("schritt", 30 / 10)
        info[name] = dict(datei="figuren/%s.webp" % name, n=len(bilder), fw=w, fh=h, fps=round(fps, 2),
                          pxm=PXM, ax=w / 2, ay=round(OBEN * PXM, 1))
        print("FIGUR|%s %d Bilder %dx%d" % (name, len(bilder), w, h))
    with open(JSON_OUT, "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=1)
    print("FIGUR|fertig")


main()
