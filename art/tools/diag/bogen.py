# Vergleichsbogen aus PNGs (gleiche Größe), verkleinert, Raster mit n Spalten.
# blender -b --factory-startup -P scripts/diag/bogen.py -- <out.png> spalten=3 teiler=3 <bild1.png> <bild2.png> …
import bpy, sys
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]
opt = dict(a.split("=", 1) for a in argv[1:] if "=" in a)
bilder = [a for a in argv[1:] if "=" not in a]
sp, t = int(opt.get("spalten", 3)), int(opt.get("teiler", 3))
kacheln = []
for p in bilder:
    im = bpy.data.images.load(p)
    w, h = im.size
    a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
    kacheln.append(a[::t, ::t])
    bpy.data.images.remove(im)
kh, kw = kacheln[0].shape[:2]
zeilen = (len(kacheln) + sp - 1) // sp
g = 6
bild = np.ones((zeilen * (kh + g), sp * (kw + g), 4), np.float32)
for i, k in enumerate(kacheln):
    z, s = divmod(i, sp)
    bild[z * (kh + g):z * (kh + g) + kh, s * (kw + g):s * (kw + g) + kw] = k
bild = bild[::-1]
h, w = bild.shape[:2]
o = bpy.data.images.new("bogen", w, h, alpha=True)
o.pixels[:] = bild.ravel()
o.filepath_raw, o.file_format = out, "PNG"
o.save()
print("BOGEN|", out, len(kacheln), "Bilder")
