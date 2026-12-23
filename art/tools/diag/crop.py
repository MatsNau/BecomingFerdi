# Ausschnitt aus einem PNG (Pixelkoordinaten von oben links), optional Kontrast-Streckung, plus Farbproben.
# blender -b --factory-startup -P scripts/diag/crop.py -- <in.png> <out.png> x0 y0 x1 y1 [stretch=0] [px,py ...]
import bpy, sys
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst = argv[0], argv[1]
x0, y0, x1, y1 = map(int, argv[2:6])
stretch = float(argv[6]) if len(argv) > 6 else 0
probes = [tuple(map(int, p.split(","))) for p in argv[7:]]

im = bpy.data.images.load(src)
im.colorspace_settings.name = "Non-Color"  # Werte so lassen, wie sie im PNG stehen (sRGB)
w, h = im.size
a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]  # oben = Zeile 0

for px, py in probes:
    c = a[max(py - 3, 0):py + 4, max(px - 3, 0):px + 4, :3].reshape(-1, 3).mean(0)
    print("PROBE|%d,%d #%02x%02x%02x" % (px, py, *(int(round(v * 255)) for v in c)))

c = a[y0:y1, x0:x1].copy()
if stretch:
    lo, hi = np.percentile(c[..., :3], [1, 99])
    c[..., :3] = np.clip((c[..., :3] - lo) / (hi - lo), 0, 1)
out = bpy.data.images.new("crop", x1 - x0, y1 - y0)
out.colorspace_settings.name = "Non-Color"
out.pixels = c[::-1].ravel()
out.filepath_raw = dst
out.file_format = "PNG"
out.save()
