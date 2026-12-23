# Setzt die fernen Ebenen wie im Spiel zusammen (Himmel + Parallax), drei Kamerapositionen untereinander.
#   blender -b --factory-startup -P art/tools/diag/ferne_vorschau.py -- <ausgabe.png> [camX ...]
import bpy, os, sys, json
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
CAMS = [float(v) for v in a[1:]] or [0.0, 2300.0, 4840.0]
VW, VH = 1100, 500
info = json.load(open(os.path.join(ROOT, "src", "render", "bg_layers.json"), encoding="utf-8"))


def lade(p):
    im = bpy.data.images.load(p)
    w, h = im.size
    arr = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    return arr


def hexf(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


ebenen = [(e, lade(os.path.join(ROOT, "art", "hintergrund", os.path.basename(e["datei"]).replace(".webp", ".png"))))
          for e in info["ebenen"]]
bilder = []
for cam in CAMS:
    yy = np.linspace(0, 1, VH)[:, None]
    stops = [(0, "#070b16"), (0.42, "#101a30"), (0.76, "#1d2b45"), (1, "#2b3b57")]
    sky = np.zeros((VH, VW, 3), np.float32)
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        m = (yy >= t0) & (yy <= t1)
        f = (yy - t0) / (t1 - t0)
        sky = np.where(m[..., None], (hexf(c0) * (1 - f) + hexf(c1) * f)[..., None, :].repeat(VW, 1) if False else
                       ((1 - f)[..., None] * hexf(c0) + f[..., None] * hexf(c1)) * np.ones((1, VW, 1)), sky)
    bild = sky.copy()
    horizon = VH * 0.58
    for e, arr in ebenen:
        px = e["px"]
        top = horizon + e["base"] - e["anker"]
        ix0 = (cam - e["cam_min"]) * e["f"] + 40
        h, w = arr.shape[:2]
        for y in range(VH):
            sy = int((y - top) * px)
            if sy < 0 or sy >= h:
                continue
            xs = ((np.arange(VW) + ix0) * px).astype(int)
            ok = (xs >= 0) & (xs < w)
            row = arr[sy, np.clip(xs, 0, w - 1)]
            al = row[:, 3:4] * ok[:, None]
            bild[y] = row[:, :3] * al + bild[y] * (1 - al)
    # naher Feldstreifen + Boden wie im Spiel (grob)
    bild[int(horizon + 84):] = hexf("#080d19")
    bilder.append(bild)
out = np.concatenate(bilder, 0)
rgba = np.concatenate([out, np.ones(out.shape[:2] + (1,), np.float32)], 2)
im = bpy.data.images.new("v", VW, out.shape[0])
im.pixels = np.ascontiguousarray(rgba[::-1]).ravel()
im.filepath_raw = OUT
im.file_format = "PNG"
im.save()
print("VORSCHAU|", OUT)
