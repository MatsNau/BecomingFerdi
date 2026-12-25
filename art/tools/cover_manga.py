"""Koloriert die Cover-Linien im Manga-Stil (nur Schwarz und Weiss, Grau als Punktraster) und baut das Cover.
Braucht: pillow numpy scipy segno fonttools brotli.   Koordinaten im 992 x 1403-Raster (= A4 / 2,5).
  python art/tools/cover_manga.py            liest art/cover/cover_zeichnung.png (5_cover_rendern.cmd)
  Mit "ps4" dahinter: nur das breitere Bild fuer die PS4-Huelle -> art/cover/ps4_front.png (weiter mit cover_ps4_teile.py)
  -> art/cover/ferdi_manga.png (Figur, durchsichtig), art/cover/cover.png, art/cover/cover.pdf"""
import io, json, os, sys
import numpy as np
import segno
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

T = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(T, "..", "..")
COVER = os.path.join(ROOT, "art", "cover")
L = json.load(open(os.path.join(T, "cover_layout.json"), encoding="utf8"))
W, H, K = L["breite"], L["hoehe"], 2.5
PS4 = "ps4" in sys.argv
OX, OY = (-110, 47) if PS4 else (0, 0)          # linke obere Ecke im 992er-Raster
if PS4: W, H = 3030, 3390                       # 1212 x 1356 Einheiten, Figur braucht links und rechts mehr Platz
GROB = 1.3 if PS4 else 1.0                     # wird mit 594 dpi gedruckt, Punkte daher groesser
URL = "https://matsnau.github.io/BecomingFerdi/"
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
xx += OX * K; yy += OY * K
punkt = lambda x, y: ((x - OX) * K, (y - OY) * K)


def kurve(p, zu=False, n=14):
    """Weiche Kurve durch die Punkte (Catmull-Rom), in Druckpixeln."""
    p = [np.array(punkt(*q), float) for q in p]
    p = [p[-1]] + p + p[:2] if zu else [p[0]] + p + [p[-1]]
    o = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.arange(n) / n:
            o.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return o if zu else o + [tuple(p[-1])]

def flaeche(p):
    im = Image.new("L", (W, H)); ImageDraw.Draw(im).polygon(kurve(p, True), fill=255)
    return np.asarray(im) > 0

def strich(p, dick, spitz=True):
    """Tuschestrich, laeuft an den Enden spitz zu. Dicke in Druckpixeln."""
    im = Image.new("L", (W, H)); d = ImageDraw.Draw(im); q = kurve(p, n=60)
    for i, (x, y) in enumerate(q):
        r = dick / 2 * (np.sin(np.pi * i / (len(q) - 1)) ** .6 if spitz else 1)
        if r > .4: d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return np.asarray(im) > 0

def raster(deckung, zelle=13):
    """45-Grad-Punktraster. deckung 0..1 (Zahl oder Feld) = Schwarzanteil. Liefert Schwarz 0..1, weich an der Kante."""
    zelle *= GROB
    u, v = (xx + yy) / np.sqrt(2) / zelle, (xx - yy) / np.sqrt(2) / zelle
    s = (np.cos(2 * np.pi * u) + np.cos(2 * np.pi * v)) / 4 + .5
    schwelle = np.quantile(s[:400, :400], np.linspace(1, 0, 65))
    return np.clip((s - np.interp(deckung, np.linspace(0, 1, 65), schwelle)) * zelle * .55 + .5, 0, 1)

# ------------------------------------------------------------------ Linien und Flaechen
alpha = Image.new("L", (W, H))
alpha.paste(Image.open(os.path.join(COVER, "cover_zeichnung.png")).convert("RGBA").getchannel("A"), tuple(int(v) for v in punkt(0, 0)))
linie = np.asarray(alpha).astype(np.float32) / 255
if PS4:                                                                    # Schultern ueber den Rand der Zeichnung hinaus
    for p in ([(6, 1002), (-12, 1062), (-36, 1160), (-56, 1290), (-62, 1420)], [(982, 747), (1026, 776), (1058, 840), (1080, 960), (1090, 1140), (1092, 1420)]):
        linie = np.maximum(linie, strich(p, 15, False))
# Jackenkanten laufen bis zum Blattrand weiter
for p in ([(272, 1308), (280, 1326), (291, 1342)], [(294, 1338), (298, 1368), (306, 1412)], [(668, 1343), (671, 1375), (675, 1412)], [(732, 1317), (726, 1352), (712, 1412)]):
    linie = np.maximum(linie, strich(p, 15, False))
# Luecken nur fuers Fuellen schliessen, nicht sichtbar
zaun = Image.new("L", (W, H)); zd = ImageDraw.Draw(zaun)
for p in ([(383, 352), (377, 372)], [(634, 618), (646, 606)], [(407, 603), (407, 620)], [(721, 550), (722, 566)], [(724, 604), (737, 607)],
          [(400, 630), (408, 622)], [(394, 712), (404, 748)], [(717, 680), (722, 652)], [(380, 719), (392, 711)], [(320, 743), (332, 750)],
          [(736, 659), (727, 650)], [(466, 357), (467, 369)], [(388, 288), (384, 306)], [(690, 303), (704, 312)], [(734, 428), (752, 422)], [(692, 550), (700, 542)]):
    zd.line([punkt(x, y) for x, y in p], fill=255, width=9)
sperre = (linie > .5) | (np.asarray(zaun) > 0)
label, _ = nd.label(~sperre)

def fuelle(*seeds):
    m = np.zeros((H, W), bool)
    for x, y in seeds:
        n = label[tuple(int(v) for v in punkt(x, y)[::-1])]
        if n: m |= label == n
    return nd.binary_dilation(m, iterations=9) & ~((label > 0) & ~m)      # bis unter die Linie

haar = fuelle((450, 200), (733, 350))
brauen = fuelle((430, 306), (590, 300))
gesicht = fuelle((430, 450))
hals = fuelle((540, 690))
pulli = fuelle((480, 1000), (394, 680), (712, 640))
revers = fuelle((255, 1000), (760, 900))
jacke = fuelle((100, 1100), (900, 1000))
aussen = fuelle((100, 100), (960, 300))
flaechen = dict(haar=haar, brauen=brauen, gesicht=gesicht, hals=hals, pulli=pulli, revers=revers, jacke=jacke, aussen=aussen)
print({k: round(float(v.mean()) * 100, 1) for k, v in flaechen.items()})
figur = nd.binary_fill_holes(~aussen | (linie > .5))

# ------------------------------------------------------------------ Kolorierung (schwarz: 0 = Papier, 1 = Tusche)
schwarz = np.zeros((H, W), np.float32)
def setze(m, wert):
    schwarz[m] = (wert[m] if isinstance(wert, np.ndarray) else wert)

# Haut: Schatten von rechts, unter dem Kinn, unter Pony und Nase
hell, mittel = raster(.17), raster(.34)
schatten = flaeche([(700, 262), (672, 330), (655, 400), (650, 465), (622, 535), (585, 580), (545, 625), (700, 640), (830, 540), (830, 380), (740, 300)])
ponyschatten = nd.shift(haar.astype(np.uint8), (44, -12), order=0) > 0
nase = flaeche([(489, 362), (502, 405), (524, 436), (518, 452), (499, 460), (470, 444), (468, 428)])
setze(gesicht & (schatten | ponyschatten | nase), hell)
setze(gesicht & flaeche([(742, 440), (770, 438), (764, 478), (738, 520), (722, 508), (738, 478)]), mittel)      # Ohrmuschel
setze(hals, hell)
setze(hals & flaeche([(400, 596), (420, 652), (482, 688), (565, 690), (640, 662), (735, 612), (735, 540), (640, 600), (520, 606)]), mittel)

# Augen: Lidschatten, Iris dunkel mit Lichtpunkt
for (x, y), r, (lx, ly) in (((437, 368), 9.5, (433, 364)), ((585, 356), 12.5, (580, 351))):
    iris = (xx / K - x) ** 2 + (yy / K - y) ** 2 < r * r
    setze(iris & ~aussen, 1.0)
    setze((xx / K - lx) ** 2 + (yy / K - ly) ** 2 < 10, 0.0)
glanz_auge = [((433, 364), 3.2), ((580, 351), 3.8)]
unterlippe = strich([(470, 524), (494, 530), (518, 526)], 9)

# Haare: Vollschwarz mit Glanzstraehnen entlang des Kopfes
setze(haar | brauen, 1.0)
glanz = np.zeros((H, W), bool)
for p, d in (([(428, 232), (456, 204), (494, 186)], 15), ([(446, 236), (470, 212), (500, 198)], 8), ([(520, 178), (560, 172), (602, 184)], 17),
             ([(530, 192), (566, 187), (600, 198)], 8), ([(626, 188), (658, 204), (684, 228)], 14), ([(622, 202), (648, 216), (668, 234)], 7),
             ([(733, 318), (738, 350), (738, 384)], 7)):
    glanz |= strich(p, d)
setze(glanz & haar, 0.0)

# Rollkragen: Vollschwarz, Rippen und Falten als weisse Tuschestriche
setze(pulli, 1.0)
weiss = np.zeros((H, W), bool)
weiss |= strich([(432, 752), (478, 786), (536, 792), (606, 768), (690, 700)], 8)      # Umschlagkante
for i in range(21):                                                                      # Rippen im Umschlag
    t = (i + 1) / 22
    a = np.array([(414, 706), (482, 762), (532, 762), (598, 736), (712, 642)], float); b = np.array([(434, 744), (480, 780), (536, 786), (604, 762), (694, 688)], float)
    f = lambda q: np.array([np.interp(t * 4, range(5), q[:, 0]), np.interp(t * 4, range(5), q[:, 1])])
    u, v = f(a), f(b)
    weiss |= strich([u + (v - u) * .15, u + (v - u) * .85], 4)
for p in ([(392, 800), (372, 880), (352, 960)], [(410, 830), (392, 900), (380, 950)], [(676, 780), (668, 850), (662, 930)], [(655, 830), (648, 880), (645, 920)]):
    weiss |= strich(p, 6)
setze(weiss & pulli, 0.0)

# Jacke: Raster, Schattenfalten, Nadelstreifen; Revers eine Stufe heller
j = np.full((H, W), .44, np.float32)
for p in ([(0, 1000), (36, 930), (70, 900), (62, 1010), (92, 1130), (70, 1260), (110, 1420), (-120, 1420), (-120, 1000)],
          [(150, 1050), (196, 1000), (222, 930), (226, 1180), (272, 1320), (292, 1420), (210, 1420), (170, 1230)],
          [(1000, 800), (1110, 860), (1110, 1420), (992, 1420), (900, 1420), (946, 1260), (930, 1080), (962, 900)],
          [(850, 880), (880, 960), (850, 1090), (800, 1260), (770, 1420), (716, 1420), (736, 1300), (790, 1100)]):
    j[nd.gaussian_filter(flaeche(p).astype(np.float32), 2) > .5] = .68
setze(jacke, raster(j, 12))
setze(revers, raster(.27, 12))
streifen = np.zeros((H, W), bool)
for i in range(-5, 9):
    streifen |= strich([(20 + i * 34, 700), (4 + i * 36, 1050), (16 + i * 36, 1420)], 11, False)
for i in range(13):
    streifen |= strich([(800 + i * 34, 640), (790 + i * 34, 1000), (742 + i * 36, 1420)], 11, False)
setze(streifen & jacke, 0.0)
rs = np.zeros((H, W), bool)
for d in (0, 34, 68): rs |= strich([(330 + d, 740), (246 + d, 900), (242 + d, 1150), (290 + d, 1420)], 9, False)
for d in (0, 34, 68, 102): rs |= strich([(748 + d, 680), (738 + d, 900), (690 + d, 1200), (674 + d, 1420)], 9, False)
setze(rs & revers, 0.0)
setze(revers & strich([(394, 770), (346, 900), (306, 1050), (292, 1230)], 34), raster(.6, 12))      # Schatten an der Kante
setze(revers & strich([(722, 700), (700, 900), (676, 1100), (662, 1250)], 34), raster(.6, 12))

schwarz = np.maximum(schwarz, linie)
schwarz = np.maximum(schwarz, unterlippe.astype(np.float32) * .999)
for (x, y), r in glanz_auge: schwarz[(xx / K - x) ** 2 + (yy / K - y) ** 2 < r * r] = 0
kante = nd.gaussian_filter(figur.astype(np.float32), 1)
if not PS4: Image.fromarray(np.dstack([((1 - schwarz) * 255).astype(np.uint8)] * 3 + [(kante * 255).astype(np.uint8)]), "RGBA").save(os.path.join(COVER, "ferdi_manga.png"))

# ------------------------------------------------------------------ Cover: Hintergrund
bg = raster(np.clip(.62 - .62 * yy / (930 * K), .05, .62), 16)          # Himmel, oben dunkel

def silhouette(datei, x, y, breite, spiegel=False):
    """Schwarze Silhouette aus den Spielkulissen mit weissem Rand; y = Fusslinie."""
    global bg
    im = Image.open(os.path.join(ROOT, "public", "kulissen", datei)).convert("RGBA")
    rgb = np.asarray(im).astype(int)                                      # erleuchtete Fenster und Lampen bleiben weiss
    licht = (rgb[..., 0] > 215) & (rgb[..., 1] > 165) & (rgb[..., 3] > 200)
    im = Image.merge("LA", (Image.fromarray((~licht * 255).astype(np.uint8)), im.getchannel("A")))
    if spiegel: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    b = int(breite * K); im = im.resize((b, int(im.height * b / im.width)), Image.LANCZOS)
    voll = Image.new("LA", (W, H)); voll.paste(im, (int(punkt(x, y)[0]), int(punkt(x, y)[1]) - im.height))
    farbe, m = [np.asarray(c).astype(np.float32) / 255 for c in voll.split()]
    rand = nd.grey_dilation(m, size=(17, 17))
    bg = bg * (1 - rand) + m * farbe
silhouette("bagger.webp", -100 if PS4 else 8, 742, 480 if PS4 else 385)
silhouette("haus.webp", 566, 668, 520 if PS4 else 412)
boden = yy > np.where(xx < 575 * K, 736, 663) * K
bg[boden] = 1
rand = nd.distance_transform_edt(~figur) <= 14
bild = np.where(rand, 0, bg)
bild = bild * (1 - kante) + schwarz * kante
cover = Image.fromarray(((1 - bild) * 255).astype(np.uint8)).convert("RGB")
if PS4:
    cover.convert("L").save(os.path.join(COVER, "ps4_front.png"))
    sys.exit()

# ------------------------------------------------------------------ Logo, QR-Code, Rahmen
d = ImageDraw.Draw(cover)
x0, y0, x1, y1 = L["logo"]
logo = Image.open(os.path.join(ROOT, "public", "logo.webp")).convert("RGBA")
k = min((x1 - x0) / logo.width, (y1 - y0) / logo.height)
logo = logo.resize((int(logo.width * k), int(logo.height * k)), Image.LANCZOS)
lx, ly = int((x0 + x1 - logo.width) / 2), int(y1 - logo.height)
a = np.zeros((H, W), np.uint8); a[ly:ly + logo.height, lx:lx + logo.width] = np.asarray(logo.getchannel("A"))
saum = (np.clip(15 - nd.distance_transform_edt(a < 128), 0, 1) * 255).astype(np.uint8)          # weisser Saum trennt vom Schwarz
cover.paste((255, 255, 255), (0, 0), Image.fromarray(saum))
cover.paste(logo, (lx, ly), logo)

tt = TTFont(os.path.join(ROOT, "public", "schrift", "ferdiblock.woff2")); tt.flavor = None
buf = io.BytesIO(); tt.save(buf)
font = lambda s: ImageFont.truetype(io.BytesIO(buf.getvalue()), s)
q = L["qr"]
d.rectangle((q[0] - 24, q[1] - 90, q[2] + 24, q[3] + 24), fill="white", outline="black", width=10)
d.text(((q[0] + q[2]) / 2, q[1] - 40), "SCAN ME", font=font(58), fill="black", anchor="mm")
qr = segno.make(URL, error="m", micro=False)
n = qr.symbol_size(border=2)[0]; s = (q[2] - q[0]) // n
qb = io.BytesIO(); qr.save(qb, kind="png", scale=s, border=2)
qi = Image.open(qb).convert("RGB")
cover.paste(qi, ((q[0] + q[2] - qi.width) // 2, (q[1] + q[3] - qi.height) // 2))
d.rectangle((0, 0, W - 1, H - 1), outline="white", width=60)
d.rectangle((60, 60, W - 61, H - 61), outline="black", width=14)
cover = cover.convert("L")
cover.save(os.path.join(COVER, "cover.png"), dpi=(300, 300))
cover.save(os.path.join(COVER, "cover.pdf"), resolution=300)
