"""Pausvorlagen fuers Cover aus dem Foto (braucht pillow). Private Bilder, per .gitignore ausgenommen:
  art/referenz/cover_foto.jpg    Foto, auf A4 zugeschnitten
  art/referenz/cover_stufen.jpg  dasselbe in den fuenf Graustufen der Palette, zeigt wo Schatten hingehoeren"""
import json, os
from PIL import Image, ImageDraw, ImageFilter, ImageOps

T = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(T)
L = json.load(open(os.path.join(T, "cover_layout.json"), encoding="utf8"))
W, H = L["breite"], L["hoehe"]
foto = ImageOps.exif_transpose(Image.open(os.path.join(ART, "..", "..", L["foto"]))).convert("RGB")
foto = foto.resize((W, round(foto.height * W / foto.width)), Image.LANCZOS).crop((0, 0, W, H))

STUFEN = [(46, 11), (92, 86), (142, 150), (188, 207), (256, 255)]     # Helligkeit bis ... -> Grauwert
g = foto.convert("L").filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.GaussianBlur(9))
g = ImageOps.autocontrast(g, cutoff=1).point([next(v for m, v in STUFEN if i < m) for i in range(256)])
stufen = g.filter(ImageFilter.ModeFilter(13)).convert("RGB")

for bild, name in ((foto, "cover_foto.jpg"), (stufen, "cover_stufen.jpg")):
    d = ImageDraw.Draw(bild)
    for k in ("logo", "qr"):                      # hier liegt spaeter etwas drueber
        d.rectangle(L[k], outline="#ff3b30", width=5)
    bild.save(os.path.join(ART, "referenz", name), quality=93)
