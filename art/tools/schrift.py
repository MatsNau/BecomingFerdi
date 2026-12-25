"""
Baut die Spielschrift "Ferdi Block": eigene, fette Blockschrift mit schmalen Schlitzen,
passend zum Logo. Alles aus Rechtecken und Polygonen, daher frei verwendbar.

  pip install fonttools brotli skia-pathops
  python art/tools/schrift.py            -> public/schrift/ferdiblock.woff2
"""
import os
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
import pathops

CAP, X, DESC = 700, 540, -165
S = 165            # Stammbreite
G = 62             # Innenschlitz senkrecht
W = 2 * S + G      # Normalbreite
A, B = S, S + G    # Innenraum von/bis
R = 105            # Eckenradius
SIDE = 24          # Rand links/rechts
K = 0.5523


def box(x0, y0, x1, y1, tl=0, tr=0, br=0, bl=0):
    p = pathops.Path()
    n = p.getPen()
    n.moveTo((x0 + bl, y0))
    n.lineTo((x1 - br, y0))
    if br: n.curveTo((x1 - br + br * K, y0), (x1, y0 + br - br * K), (x1, y0 + br))
    n.lineTo((x1, y1 - tr))
    if tr: n.curveTo((x1, y1 - tr + tr * K), (x1 - tr + tr * K, y1), (x1 - tr, y1))
    n.lineTo((x0 + tl, y1))
    if tl: n.curveTo((x0 + tl - tl * K, y1), (x0, y1 - tl + tl * K), (x0, y1 - tl))
    n.lineTo((x0, y0 + bl))
    if bl: n.curveTo((x0, y0 + bl - bl * K), (x0 + bl - bl * K, y0), (x0 + bl, y0))
    n.closePath()
    return p


def poly(*pts):
    p = pathops.Path()
    n = p.getPen()
    n.moveTo(pts[0])
    for q in pts[1:]: n.lineTo(q)
    n.closePath()
    return p


def allr(x0, y0, x1, y1, r=R): return box(x0, y0, x1, y1, r, r, r, r)
def op(a, b, o): return pathops.op(a, b, o, fix_winding=True)


def make(add, sub=()):
    out = add[0]
    for a in add[1:]: out = op(out, a, pathops.PathOp.UNION)
    for s in sub: out = op(out, s, pathops.PathOp.DIFFERENCE)
    return out


GL = {}   # Zeichen -> (Pfad, Breite)
def g(ch, w, add, sub=()): GL[ch] = (make(add, sub), w)

def diag(h):
    """v w x y z k in der Hoehe h."""
    f = h / 700
    q = lambda *pts: poly(*[(x, y * f) for x, y in pts])
    return {
        "V": (420, [q((0, 700), (172, 700), (210, 240), (248, 700), (420, 700), (312, 0), (108, 0))]),
        "X": (430, [q((0, 700), (178, 700), (215, 515), (252, 700), (430, 700), (318, 350), (430, 0), (252, 0), (215, 185), (178, 0), (0, 0), (112, 350))]),
        "Z": (380, [q((0, 700), (380, 700), (380, 505), (212, 195), (380, 195), (380, 0), (0, 0), (0, 195), (168, 505), (0, 505))]),
    }

# ---------------------------------------------------------------- Grossbuchstaben
g("A", W, [box(0, 0, W, CAP, R, R)], [box(A, 410, B, 555), box(A, 0, B, 265)])
g("B", W, [box(0, 0, W, CAP, 0, R, R, 0)], [box(A, 425, B, 560), box(A, 140, B, 275), poly((W + 1, 405), (W - 42, 350), (W + 1, 295))])
g("C", 370, [allr(0, 0, 370, CAP)], [box(A, 145, B, 555), box(A, 275, 400, 425)])
g("D", W, [box(0, 0, W, CAP, 0, R, R, 0)], [box(A, 140, B, 560)])
g("E", 350, [box(0, 0, 350, CAP, R, 0, 0, R)], [box(A, 450, 351, 512), box(A, 188, 351, 250), box(322, 188, 351, 512)])
g("F", 345, [box(0, 0, 345, CAP, R)], [box(A, 450, 346, 512), box(A, -1, 346, 265), box(318, 200, 346, 512)])
g("G", W, [allr(0, 0, W, CAP)], [box(A, 145, B, 555), box(B, 395, W + 1, 460)])
g("H", W, [box(0, 0, W, CAP)], [box(A, 425, B, 701), box(A, -1, B, 275)])
g("I", S, [box(0, 0, S, CAP)])
g("J", 320, [box(155, 0, 320, CAP, 0, 0, R, 0), box(0, 0, 320, 175, 0, 0, R, 0)])
g("K", 425, [box(0, 0, S, CAP), poly((S - 5, 430), (235, 700), (415, 700), (318, 365), (425, 0), (240, 0), (S - 5, 285))])
g("L", 325, [box(0, 0, S, CAP), box(0, 0, 325, 175)])
g("M", 3 * S + 2 * 54, [box(0, 0, 3 * S + 108, CAP, 0, R)], [box(S, -1, S + 54, 555), box(2 * S + 54, -1, 2 * S + 108, 555)])
g("N", W, [box(0, 0, W, CAP, 0, R)], [box(A, -1, B, 555)])
g("O", W, [allr(0, 0, W, CAP)], [box(A, 145, B, 555)])
g("P", W, [box(0, 0, S, CAP), box(0, 215, W, CAP, 0, R, R, 0)], [box(A, 360, B, 555)])
g("Q", W + 30, [allr(0, 0, W, CAP), box(B - 10, -100, W + 30, 60)], [box(A, 145, B, 555)])
g("R", W, [box(0, 0, W, CAP, 0, R)], [box(A, 410, B, 560), box(A, -1, B, 255), poly((W + 1, 390), (W - 42, 335), (W + 1, 280))])
g("S", 375, [allr(0, 0, 375, CAP)], [box(A - 5, 450, 376, 512), box(-1, 188, 215, 250)])
g("T", 380, [box(0, 520, 380, CAP), box(107, 0, 273, CAP)])
g("U", W, [box(0, 0, W, CAP, 0, 0, R, R)], [box(A, 145, B, 701)])
D = diag(CAP)
for c in "VXZ": g(c, *D[c])
g("W", 3 * S + 108, [box(0, 0, 3 * S + 108, CAP, 0, 0, R, R)], [box(S, 145, S + 54, 701), box(2 * S + 54, 145, 2 * S + 108, 701)])
g("Y", 420, [poly((0, 700), (174, 700), (210, 455), (246, 700), (420, 700), (293, 270), (293, 0), (127, 0), (127, 270))])

# ---------------------------------------------------------------- Kleinbuchstaben
g("a", W, [box(0, 0, W, X, R, R, 0, R)], [box(-1, 355, B, 412), box(A, 118, B, 232)])
g("b", W, [box(0, 0, S, CAP), box(0, 0, W, X, 0, R, R, 0)], [box(A, 128, B, 412)])
g("c", 340, [allr(0, 0, 340, X)], [box(A, 128, B, 412), box(A, 205, 341, 335)])
g("d", W, [box(B, 0, W, CAP), box(0, 0, W, X, R, 0, 0, R)], [box(A, 128, B, 412)])
g("e", W, [allr(0, 0, W, X)], [box(A, 325, B, 418), box(A, 182, W + 1, 240), box(A, 122, B, 240)])
g("f", 300, [box(45, 0, 210, CAP, R), box(45, 575, 300, CAP, R), box(0, 385, 285, 520)])
g("g", W, [box(0, 0, W, X, R, 0, 0, R), box(B, DESC, W, X, 0, 0, 90, 0), box(20, DESC, W, -52, 0, 0, 90, 0)], [box(A, 128, B, 412)])
g("h", W, [box(0, 0, S, CAP), box(0, 0, W, X, 0, R)], [box(A, -1, B, 405)])
g("i", S, [box(0, 0, S, 510), box(0, 572, S, CAP)])
g("j", 235, [box(70, DESC, 235, 510, 0, 0, 90, 0), box(0, DESC, 235, -52, 0, 0, 90, 0), box(70, 572, 235, CAP)])
g("k", 410, [box(0, 0, S, CAP), poly((S - 5, 345), (225, X), (400, X), (315, 290), (410, 0), (230, 0), (S - 5, 215))])
g("l", 215, [box(0, 0, S, CAP), box(0, 0, 215, 125)])
g("m", 3 * S + 108, [box(0, 0, 3 * S + 108, X, 0, R)], [box(S, -1, S + 54, 405), box(2 * S + 54, -1, 2 * S + 108, 405)])
g("n", W, [box(0, 0, W, X, 0, R)], [box(A, -1, B, 405)])
g("o", W, [allr(0, 0, W, X)], [box(A, 128, B, 412)])
g("p", W, [box(0, DESC, S, X), box(0, 0, W, X, 0, R, R, 0)], [box(A, 128, B, 412)])
g("q", W, [box(B, DESC, W, X), box(0, 0, W, X, R, 0, 0, R)], [box(A, 128, B, 412)])
g("r", 300, [box(0, 0, S, X), box(0, 365, 300, X, 0, 0)])
g("s", 355, [allr(0, 0, 355, X, 90)], [box(A - 10, 345, 356, 403), box(-1, 137, 205, 195)])
g("t", 300, [box(45, 0, 210, 680, 0, 0, 0, 80), box(0, 400, 290, X), box(45, 0, 300, 135, 0, 0, 0, 80)])
g("u", W, [box(0, 0, W, X, 0, 0, 0, R)], [box(A, 135, B, X + 1)])
D = diag(X)
for c in "VXZ": g(c.lower(), *D[c])
g("w", 3 * S + 108, [box(0, 0, 3 * S + 108, X, 0, 0, R, R)], [box(S, 135, S + 54, X + 1), box(2 * S + 54, 135, 2 * S + 108, X + 1)])
g("y", W, [box(0, 0, W, X, 0, 0, 0, R), box(B, DESC, W, X, 0, 0, 90, 0), box(20, DESC, W, -52, 0, 0, 90, 0)], [box(A, 135, B, X + 1)])
g("ß", W, [box(0, 0, W, CAP, R, R, R, 0)], [box(A, -1, B, 565), poly((W + 1, 450), (W - 45, 395), (W + 1, 340))])
GL["ß"] = (make([GL["ß"][0], box(B - 25, 0, B + 20, 130), box(B - 25, 330, B + 20, 460)]), W)

def dots(ch, base, y):
    p, w = GL[base]
    m = w / 2
    g(ch, w, [p, box(m - 155, y, m - 30, y + 120), box(m + 30, y, m + 155, y + 120)])
for u, b in ("Ä", "A"), ("Ö", "O"), ("Ü", "U"): dots(u, b, CAP + 45)
for u, b in ("ä", "a"), ("ö", "o"), ("ü", "u"): dots(u, b, X + 50)
p, w = GL["e"]; g("é", w, [p, poly((150, 590), (230, 730), (370, 730), (260, 590))])

# ---------------------------------------------------------------- Ziffern
g("0", W, [allr(0, 0, W, CAP)], [box(A, 145, B, 555)])
g("1", 270, [box(105, 0, 270, CAP), poly((0, 500), (0, 610), (110, 700), (110, 500))])
g("2", 375, [box(0, 0, 375, CAP, R, R, 0, 0)], [box(-1, 450, 205, 512), box(A - 5, 188, 376, 250)])
g("3", 375, [box(0, 0, 375, CAP, R, R, R, R)], [box(-1, 450, 210, 512), box(-1, 188, 210, 250), poly((376, 405), (335, 350), (376, 295))])
g("4", W, [box(B, 0, W, CAP), box(0, 215, W, 385), box(0, 215, S, CAP)])
g("5", 375, [box(0, 0, 375, CAP, 0, 0, R, R)], [box(A - 5, 450, 376, 512), box(-1, 188, 210, 250)])
g("6", W, [allr(0, 0, W, CAP)], [box(A, 450, W + 1, 512), box(A, 135, B, 285)])
g("7", 370, [box(0, 520, 370, CAP), poly((370, 701), (370, 480), (235, 0), (60, 0), (195, 530))])
g("8", W, [allr(0, 0, W, CAP)], [box(A, 425, B, 560), box(A, 135, B, 280)])
g("9", W, [allr(0, 0, W, CAP)], [box(-1, 188, B, 250), box(A, 415, B, 565)])

# ---------------------------------------------------------------- Zeichen
Q = 150
dot = box(0, 0, Q, Q)
comma = poly((0, Q), (Q, Q), (Q, 10), (70, -120), (0, -120), (45, 0), (0, 0))
def moved(path, dx, dy):
    out = pathops.Path(); n = out.getPen()
    for verb, pts in path.segments:
        getattr(n, verb)(*[(x + dx, y + dy) for x, y in pts])
    return out
quote = moved(comma, 0, 550)
g(".", Q, [dot]); g(",", Q, [comma]); g(":", Q, [dot, box(0, 340, Q, 490)]); g(";", Q, [comma, box(0, 340, Q, 490)])
g("!", 165, [box(0, 0, 165, Q), box(0, 205, 165, CAP)])
g("?", 350, [box(0, 380, 350, CAP, R, R, R, 0), box(95, 205, 260, 500), box(95, 0, 260, Q)], [box(-1, 450, 185, 520)])
g("-", 230, [box(0, 280, 230, 410)]); g("–", 380, [box(0, 285, 380, 405)]); g("—", 540, [box(0, 285, 540, 405)])
g("/", 330, [poly((0, -40), (150, -40), (330, 740), (180, 740))])
g("%", 560, [box(0, 400, 190, 700, 50, 50, 50, 50), box(370, 0, 560, 300, 50, 50, 50, 50), poly((120, 0), (240, 0), (440, 700), (320, 700))], [box(75, 480, 115, 620), box(445, 80, 485, 220)])
for c in "'’": g(c, Q, [quote])
g("‘", Q, [quote]); g("‚", Q, [comma])
g('"', 340, [box(0, 440, 140, CAP), box(200, 440, 340, CAP)])
for c in "“”": g(c, 340, [quote, moved(quote, 190, 0)])
g("„", 340, [comma, moved(comma, 190, 0)])
g("…", 560, [dot, moved(dot, 205, 0), moved(dot, 410, 0)])
g("·", Q, [box(0, 270, Q, 420)]); g("•", Q, [box(0, 270, Q, 420)])
g("+", 380, [box(0, 280, 380, 420), box(120, 160, 260, 540)])
g("*", 300, [box(0, 460, 300, 560), box(100, 360, 200, 660)])
g("(", 230, [box(0, -80, 230, 760, 140, 0, 0, 140)], [box(150, 60, 231, 620)])
g(")", 230, [box(0, -80, 230, 760, 0, 140, 140, 0)], [box(-1, 60, 80, 620)])
g("&", 470, [allr(0, 0, 400, CAP), poly((230, 330), (470, 0), (290, 0), (150, 200)), box(330, 200, 470, 330)], [box(160, 430, 235, 570), box(160, 135, 235, 270)])
g("▶", 480, [poly((0, 0), (0, 640), (480, 320))]); g("◀", 480, [poly((480, 0), (480, 640), (0, 320))])
g("▲", 560, [poly((0, 40), (560, 40), (280, 620))])

# ---------------------------------------------------------------- Zusammenbauen
def outline(path, dx):
    pen = TTGlyphPen(None)
    q = Cu2QuPen(pen, 1.0, reverse_direction=False)
    for verb, pts in moved(path, dx, 0).segments: getattr(q, verb)(*pts)
    return pen.glyph()

glyphs, metrics, cmap = {".notdef": outline(box(0, 0, 300, 700), 40), "space": TTGlyphPen(None).glyph()}, {".notdef": (380, 40), "space": (215, 0)}, {32: "space", 160: "space"}
for ch, (path, w) in GL.items():
    name = "u%04X" % ord(ch)
    glyphs[name], cmap[ord(ch)] = outline(path, SIDE), name
    metrics[name] = (int(w + 2 * SIDE), SIDE)

fb = FontBuilder(1000, isTTF=True)
fb.setupGlyphOrder(list(glyphs))
fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs)
fb.setupHorizontalMetrics(metrics)
fb.setupHorizontalHeader(ascent=900, descent=-200)
fb.setupNameTable({"familyName": "Ferdi Block", "styleName": "Regular"})
fb.setupOS2(sTypoAscender=900, sTypoDescender=-200, usWinAscent=900, usWinDescent=200, sCapHeight=CAP, sxHeight=X)
fb.setupPost()
fb.font.flavor = "woff2"
out = os.path.join(os.path.dirname(__file__), "..", "..", "public", "schrift", "ferdiblock.woff2")
fb.save(out)
print(len(GL), "Zeichen,", os.path.getsize(out), "Bytes")
