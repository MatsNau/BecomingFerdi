# Automatisches Kolorieren der gezeichneten Ferdi-Linien (laeuft headless auf einer KOPIE der Zeichendatei).
#
#   blender -b <kopie>_2d.blend --factory-startup -P art/tools/faerben_auto.py -- <name> <ausgabe-ordner>
#
# 1. rendert jede Zeichnung nur mit der Ebene Ferdi_Line (transparent)
# 2. findet die geschlossenen Flaechen zwischen den Linien
# 3. gibt jeder Flaeche die Farbe des Koerperteils, das in der Mixamo-Maske darunter liegt
#    (art/vorlage/<name>/teile/k_####.png aus ferdi_vorlage.py --labels); ferne Seite = dunkler
# 4. schreibt <ausgabe>/<name>/k_####.png (Farbe + Linie, RGBA) und <ausgabe>/<name>_bogen.png
#
# Laeuft Farbe aus (Luecke in der Linie), bleibt die Flaeche leer oder zwei Teile bekommen eine Farbe:
# Luecke in Blender schliessen, Skript neu laufen lassen.
import bpy, os, sys, json
import numpy as np

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index("--") + 1:]
NAME, OUT = argv[0], os.path.abspath(argv[1])


def hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def misch(a, b, t):
    return hx(a) * (1 - t) + hx(b) * t


LUECKE = int(os.environ.get("LUECKE", "3"))
FERN = 0.6   # wie weit die ferne Seite zur Schattenfarbe geht
FARBE = {
    "haut": hx("#cfa995"), "haare": hx("#3d322d"), "kragen": hx("#2b2621"),
    "mantel_n": hx("#7d5a37"), "mantel_f": misch("#7d5a37", "#4f3a2e", FERN),
    "hand_n": hx("#cfa995"), "hand_f": misch("#cfa995", "#9a716f", FERN),
    "bein_n": hx("#34333a"), "bein_f": misch("#34333a", "#201f27", FERN),
    "fuss_n": hx("#d8d4cc"), "fuss_f": misch("#d8d4cc", "#9895a3", FERN),
    "linie": hx("#1e1816"),
}
ID = {1: "kopf", 2: "kragen", 3: "mantel_n", 4: "mantel_f", 5: "hand_n", 6: "hand_f",
      7: "bein_n", 8: "bein_f", 9: "fuss_n", 10: "fuss_f", 11: "haut"}
NL = 12
HINWEISE = []


def lade(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]   # oben = Zeile 0
    bpy.data.images.remove(im)
    return a


def speichere(arr, path):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("o", w, h, alpha=True)
    im.pixels = np.ascontiguousarray(arr[::-1]).ravel()
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def seg_max(lab, free):
    h, w = lab.shape
    fl, f = lab.ravel(), free.ravel()
    prev = np.r_[False, f[:-1]]
    prev[::w] = False
    starts = np.flatnonzero(f & ~prev)
    m = np.maximum.reduceat(fl, starts)
    out = np.repeat(m, np.diff(np.r_[starts, fl.size]))
    return np.where(f, out, 0).reshape(h, w)


def flaechen(free):
    h, w = free.shape
    lab = np.where(free, np.arange(1, h * w + 1).reshape(h, w), 0)
    while True:
        alt = lab
        lab = seg_max(lab, free)
        lab = np.ascontiguousarray(seg_max(np.ascontiguousarray(lab.T), np.ascontiguousarray(free.T)).T)
        if np.array_equal(lab, alt):
            return lab


def dehnen(m, n=1):
    for _ in range(n):
        d = m.copy()
        d[1:] |= m[:-1]; d[:-1] |= m[1:]; d[:, 1:] |= m[:, :-1]; d[:, :-1] |= m[:, 1:]
        m = d
    return m


def kolorieren(linie, teile):
    h, w = linie.shape[:2]
    alpha = linie[..., 3]
    tid = np.clip(np.rint(teile[..., 0] * 255 / 16), 0, NL - 1).astype(np.int64)
    zu = dehnen(alpha > 0.5, LUECKE)                # schliesst Luecken bis ~2*LUECKE px
    lab = flaechen(~zu)
    rand = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    rand = rand[rand > 0]
    hinter = np.isin(lab, rand)

    ys, xs = np.nonzero((tid == 1) | (tid == 11))                   # Kopf-Rahmen fuer Haare/Gesicht
    kx0, kx1, ky0, ky1 = (xs.min(), xs.max(), ys.min(), ys.max()) if len(xs) else (0, 1, 0, 1)

    ids, inv = np.unique(lab, return_inverse=True)
    inv = inv.reshape(h, w)
    hist = np.bincount((inv * NL + tid).ravel(), minlength=len(ids) * NL).reshape(len(ids), NL)
    flaeche = hist.sum(1)
    yy, xx = np.mgrid[0:h, 0:w]
    cy = np.bincount(inv.ravel(), yy.ravel(), len(ids)) / np.maximum(flaeche, 1)
    cx = np.bincount(inv.ravel(), xx.ravel(), len(ids)) / np.maximum(flaeche, 1)

    farbe = np.zeros((len(ids), 3), np.float32)
    gefuellt = np.zeros(len(ids), bool)
    kopf_geteilt = []     # Kopfflaeche ohne Haarlinie: pixelweise Gesicht (Maske), Rest Haare
    ausgelaufen = []      # Kopf in fremde Flaeche ausgelaufen (Kinnlinie offen): nur Kopfpixel nach Maske
    for i, rid in enumerate(ids):
        if rid == 0 or rid in rand:
            continue
        gefuellt[i] = True
        c = hist[i].astype(np.float64)
        c[3] *= 1.5; c[4] *= 1.5                    # Mantel gewinnt, wo er Huefte/Beine ueberdeckt
        if flaeche[i] < 30:
            farbe[i] = FARBE["linie"]; continue
        kopf = c[1] + c[11]
        if kopf > 0.5 * c[1:].sum() and kopf > 0:   # Kopfflaeche
            if min(c[1], c[11]) > 0.15 * kopf:
                kopf_geteilt.append(i)
            farbe[i] = FARBE["haut" if c[11] >= c[1] else "haare"]; continue
        if kopf > 300:
            ausgelaufen.append(i)
            HINWEISE.append("Kopf offen zum Mantel/Koerper (Haar- oder Kinnlinie schliessen)")
        if c[0] > 0.4 * flaeche[i]:                 # ausserhalb des Mixamo-Koerpers: Mantelschoss oder Haarspitzen
            farbe[i] = FARBE["haare" if cy[i] < ky1 else "mantel_n"]; continue
        farbe[i] = FARBE[ID[int(np.argmax(c[1:]) + 1)]]

    rgb = farbe[inv]
    leer = (tid > 0) & hinter & (alpha < 0.02)       # Koerper laut Maske, aber Farbe ausgelaufen
    if leer.sum() > 2500:
        yy_, xx_ = np.nonzero(leer)
        HINWEISE.append("ungefuellt %d px um x=%d y=%d (von oben) - Linie dort offen" % (leer.sum(), xx_.mean(), yy_.mean()))
    if kopf_geteilt:
        m = np.isin(inv, kopf_geteilt)
        rgb[m & (tid == 11)] = FARBE["haut"]
        rgb[m & (tid != 11)] = FARBE["haare"]
    if ausgelaufen:
        m = np.isin(inv, ausgelaufen)
        rgb[m & (tid == 11)] = FARBE["haut"]
        rgb[m & (tid == 1)] = FARBE["haare"]
    voll = gefuellt[inv]
    # Farbe unter die Linien wachsen lassen (keine weissen Raender), aber nie ueber die Aussenlinie hinaus
    ziel = ~hinter & ((alpha > 0.02) | ~dehnen(hinter, LUECKE + 1))
    for _ in range(LUECKE + 12):
        offen = ziel & ~voll
        if not offen.any():
            break
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            src_v = np.roll(voll, (dy, dx), (0, 1))
            src_c = np.roll(rgb, (dy, dx), (0, 1))
            neu = offen & src_v & ~voll
            rgb[neu] = src_c[neu]
            voll = voll | neu
            offen = offen & ~neu

    out = np.zeros((h, w, 4), np.float32)
    out[..., :3] = rgb
    out[..., 3] = voll
    la = alpha[..., None]
    out[..., :3] = linie[..., :3] * la + out[..., :3] * (1 - la)   # Linie (vormultipliziert? s. unten) drueber
    out[..., 3] = np.maximum(out[..., 3], alpha)
    undicht = sum(1 for i, rid in enumerate(ids) if rid in rand) - 1
    return out, int(gefuellt.sum())


def main():
    sc = bpy.context.scene
    info = json.load(open(os.path.join(ART, "vorlage", NAME + ".json"), encoding="utf-8"))
    for vl in sc.view_layers:
        vl.use = vl.name == "Render"
    gp = next(o for o in sc.objects if o.type == "GREASEPENCIL")
    if sum(len(f.drawing.strokes) for f in gp.data.layers["Ferdi_Line"].frames) == 0:
        print("FAERBEN|%s noch nicht gezeichnet - uebersprungen" % NAME)
        return
    for l in gp.data.layers:
        l.hide = l.name != "Ferdi_Line"
    r = sc.render
    r.film_transparent = True
    r.image_settings.color_mode = "RGBA"
    r.resolution_x = r.resolution_y = info["w"]
    r.resolution_percentage = 100
    tmp = os.path.join(OUT, "_linien", NAME)
    ziel = os.path.join(OUT, NAME)
    os.makedirs(tmp, exist_ok=True)
    os.makedirs(ziel, exist_ok=True)
    # Die Zeichnungen koennen umgetimt sein (schritt_timing.py): echte Keyframes der Linienebene nehmen
    bildnr = sorted(f.frame_number for f in gp.data.layers["Ferdi_Line"].frames)
    if len(bildnr) != len(info["keys"]):
        bildnr = list(info["keys"])
    ende = max(sc.frame_end, bildnr[-1])
    halten = [b - a for a, b in zip(bildnr, bildnr[1:])] + [ende - bildnr[-1] + 1]
    json.dump({"name": NAME, "keys": info["keys"], "halten_30fps": halten, "loop": info["loop"],
               "phasen": info.get("phasen", {}), "anchor_px": info["anchor_px"], "w": info["w"], "h": info["h"]},
              open(os.path.join(OUT, NAME + ".json"), "w", encoding="utf-8"), indent=1)
    bilder = []
    for k, bn in zip(info["keys"], bildnr):
        sc.frame_set(bn)
        lp = os.path.join(tmp, "k_%04d.png" % k)
        r.filepath = lp
        bpy.ops.render.render(write_still=True)
        linie = lade(lp)
        teile = lade(os.path.join(ART, "vorlage", NAME, "teile", "k_%04d.png" % k))
        bild, n = kolorieren(linie, teile)
        speichere(bild, os.path.join(ziel, "k_%04d.png" % k))
        bilder.append(bild[::4, ::4])
        print("FAERBEN|%s k%02d Flaechen %d" % (NAME, k, n))
        for h_ in dict.fromkeys(HINWEISE):
            print("FAERBEN|   !! Zeichnung %d (Bild %d): %s" % (info["keys"].index(k) + 1, bn, h_))
        HINWEISE.clear()
    sp = 6
    zl = (len(bilder) + sp - 1) // sp
    h4, w4 = bilder[0].shape[:2]
    b = np.ones((zl * h4, sp * w4, 4), np.float32)
    b[..., :3] = 0.85
    for i, bild in enumerate(bilder):
        z, s_ = divmod(i, sp)
        a = bild[..., 3:4]
        feld = b[z * h4:(z + 1) * h4, s_ * w4:(s_ + 1) * w4]
        feld[..., :3] = bild[..., :3] * a + feld[..., :3] * (1 - a)
    speichere(b, os.path.join(OUT, NAME + "_bogen.png"))
    print("FAERBEN|fertig", ziel)


main()
