"""Einzelteile fuer den PS4-Einleger -> art/cover/ps4_teile/*.png. Zusammengesetzt werden sie in Blender: cover_ps4_blender.py
Vorher: cover_manga.py ps4     (braucht pillow numpy scipy segno fonttools brotli)"""
import io, os
import numpy as np
import segno
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
AUS = os.path.join(ROOT, "art", "cover", "ps4_teile"); os.makedirs(AUS, exist_ok=True)
VORLAGE = Image.open(os.path.join(ROOT, "..", "ps4_cover_template_by_etschannel_d7tafi0-pre.jpg")).convert("RGB")
P = 3030 / 130                                                        # Pixel je mm
mm = lambda v: round(v * P)
speichern = lambda im, name: im.save(os.path.join(AUS, name + ".png"))
tt = TTFont(os.path.join(ROOT, "public", "schrift", "ferdiblock.woff2")); tt.flavor = None
buf = io.BytesIO(); tt.save(buf)
font = lambda h: ImageFont.truetype(io.BytesIO(buf.getvalue()), mm(h))

def weiss(maske, name): speichern(Image.merge("LA", (Image.new("L", maske.size, 255), maske)), name)
def zeichen(kasten, hoehe):
    g = VORLAGE.getchannel("R").crop(kasten); k = mm(hoehe) / g.height
    return g.resize((round(g.width * k), mm(hoehe)), Image.BICUBIC).point(lambda v: max(0, min(255, (v - 118) * 12)))
weiss(zeichen((630, 10, 691, 68), 13.4), "symbol")
weiss(zeichen((720, 22, 873, 61), 9), "ps4")
weiss(zeichen((720, 22, 873, 61), 9).rotate(-90, expand=True), "ps4_ruecken")
t = Image.new("L", (mm(100), mm(12))); ImageDraw.Draw(t).text((mm(50), mm(6)), "LIFE OF FERDI", font=font(11), fill=255, anchor="mm")
weiss(t.crop(t.getbbox()).rotate(-90, expand=True), "titel_ruecken")

logo = Image.open(os.path.join(ROOT, "public", "logo.webp")).convert("RGBA")
logo = logo.resize((round(logo.width * mm(63) / logo.height), mm(63)), Image.LANCZOS); r = mm(.6)
a = Image.new("L", (logo.width + 2 * r, logo.height + 2 * r)); a.paste(logo.getchannel("A"), (r, r))
saum = Image.fromarray((np.clip(r + 1 - nd.distance_transform_edt(np.asarray(a) < 128), 0, 1) * 255).astype("uint8"))
g = Image.new("L", a.size, 255); g.paste(logo.convert("L"), (r, r), logo.getchannel("A"))
speichern(Image.merge("LA", (g, saum)), "logo")

q = Image.new("L", (mm(24), mm(28.6))); d = ImageDraw.Draw(q); e = mm(.5)
d.rectangle((e, e, q.width - 1 - e, q.height - 1 - e), fill=255)
d.text((q.width / 2, mm(3.7)), "SCAN ME", font=font(4.9), fill=0, anchor="mm")
code = segno.make("https://matsnau.github.io/BecomingFerdi/", error="m", micro=False)
b = io.BytesIO(); code.save(b, kind="png", scale=mm(22.8) // code.symbol_size(border=2)[0], border=2)
c = Image.open(b).convert("L"); q.paste(c, ((q.width - c.width) // 2, q.height - c.height - mm(.7)))
speichern(q, "qr")

# Block von der Rueckseite der Vorlage: vergroessert, Kontrast hoch, damit die kleine Schrift im Druck steht
k = VORLAGE.crop((6, 352, 549, 677)).convert("L")
k = k.resize((mm(126), round(k.height * mm(126) / k.width)), Image.LANCZOS)
speichern(k.point(lambda v: max(0, min(255, round((v - 40) * 1.45)))), "rueckseite")
