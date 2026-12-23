# Gefaerbte Ferdi-Bilder (art/ferdi/render/<name>/k_####.png) -> Spritesheets fuers Spiel.
#   blender -b --factory-startup -P art/tools/sprites_export.py
# Ausgabe: public/ferdi/<name>.webp (alle Zeichnungen nebeneinander) + src/render/ferdi_sprites.json
import bpy, os, json
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "art", "ferdi", "render")
OUT = os.path.join(ROOT, "public", "ferdi")
JSON_OUT = os.path.join(ROOT, "src", "render", "ferdi_sprites.json")

SPIEL_HOEHE = 82          # player.ts HEIGHT
FIGUR_PX = 709            # Mixamo-Figur (1,80 m) in der Vorlage: 1024 px / 2,6 m * 1,8 m
DICHTE = 2                # Sprite-Pixel je Spieleinheit
SKALA = SPIEL_HOEHE / FIGUR_PX * DICHTE


def lade(p):
    im = bpy.data.images.load(p)
    w, h = im.size
    a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    return a


def verkleinern(a, s):
    """Flaechenmittel auf vormultiplizierten Farben (keine dunklen Raender)."""
    h, w = a.shape[:2]
    nh, nw = max(1, int(round(h * s))), max(1, int(round(w * s)))
    pm = a.copy()
    pm[..., :3] *= pm[..., 3:4]
    ys = (np.arange(nh + 1) / s).astype(int).clip(0, h)
    xs = (np.arange(nw + 1) / s).astype(int).clip(0, w)
    c = np.cumsum(np.cumsum(np.pad(pm, ((1, 0), (1, 0), (0, 0))), 0), 1)
    tot = c[ys[1:]][:, xs[1:]] - c[ys[:-1]][:, xs[1:]] - c[ys[1:]][:, xs[:-1]] + c[ys[:-1]][:, xs[:-1]]
    n = ((ys[1:] - ys[:-1])[:, None] * (xs[1:] - xs[:-1])[None, :])[..., None].clip(1)
    o = tot / n
    o[..., :3] /= np.maximum(o[..., 3:4], 1e-6)
    return o.clip(0, 1)


def main():
    os.makedirs(OUT, exist_ok=True)
    alle = {}
    for name in sorted(os.listdir(SRC)):
        meta_p = os.path.join(SRC, name + ".json")
        d = os.path.join(SRC, name)
        if not os.path.isdir(d) or name.startswith("_") or not os.path.exists(meta_p):
            continue
        meta = json.load(open(meta_p, encoding="utf-8"))
        bilder = [lade(os.path.join(d, "k_%04d.png" % k)) for k in meta["keys"]]
        al = np.max([b[..., 3] for b in bilder], 0)
        ys, xs = np.nonzero(al > 0.01)
        ax, ay = meta["anchor_px"]
        pad = 6
        x0, x1 = max(0, xs.min() - pad), min(al.shape[1], xs.max() + pad)
        y0, y1 = max(0, ys.min() - pad), min(al.shape[0], ys.max() + pad)
        klein = [verkleinern(b[y0:y1, x0:x1], SKALA) for b in bilder]
        fh, fw = klein[0].shape[:2]
        blatt = np.concatenate(klein, 1)
        im = bpy.data.images.new(name, blatt.shape[1], blatt.shape[0], alpha=True)
        im.pixels = np.ascontiguousarray(blatt[::-1]).ravel()
        im.filepath_raw = os.path.join(OUT, name + ".webp")
        im.file_format = "WEBP"
        sc = bpy.context.scene
        sc.render.image_settings.file_format = "WEBP"
        sc.render.image_settings.color_mode = "RGBA"
        sc.render.image_settings.quality = 90
        im.save_render(im.filepath_raw, scene=sc)
        bpy.data.images.remove(im)
        alle[name] = {
            "datei": "ferdi/%s.webp" % name, "n": len(klein), "fw": fw, "fh": fh, "dichte": DICHTE,
            # Fusspunkt im Einzelbild (Sprite-Pixel)
            "ax": round((ax - x0) * SKALA, 2), "ay": round((ay - y0) * SKALA, 2),
            "halten": meta["halten_30fps"], "loop": meta["loop"], "phasen": meta.get("phasen", {}),
        }
        print("SPRITES|%-6s %2d Bilder  %dx%d" % (name, len(klein), fw, fh))
    json.dump(alle, open(JSON_OUT, "w", encoding="utf-8"), indent=1)
    print("SPRITES|fertig", JSON_OUT)


main()
