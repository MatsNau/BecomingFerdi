import DATA from "./figuren.json";

/**
 * Nebenfiguren aus Mixamo (art/tools/figuren.py): kleine Spritesheets, Bilder nebeneinander,
 * Fusspunkt (ax, ay) in Pixeln, pxm = Pixel je Meter.
 */
interface Figur {
  datei: string;
  n: number;
  fw: number;
  fh: number;
  fps: number;
  pxm: number;
  ax: number;
  ay: number;
}

export type FigurName = "tanz1" | "tanz2" | "tanz3" | "doener";
const F = DATA as Record<FigurName, Figur>;

/** Die Figuren erscheinen als schwarze Silhouetten (Scherenschnitt vor dem Licht). */
const SILHOUETTE = "#050305";

const imgs: Partial<Record<FigurName, HTMLImageElement>> = {};
const sheets: Partial<Record<FigurName, HTMLCanvasElement>> = {};
for (const name of Object.keys(F) as FigurName[]) {
  const img = new Image();
  img.decoding = "async";
  img.onload = () => {
    // einmal eingefaerbt zwischenspeichern: Form aus dem Alpha, Farbe schwarz
    const c = document.createElement("canvas");
    c.width = img.naturalWidth;
    c.height = img.naturalHeight;
    const g = c.getContext("2d");
    if (!g) return;
    g.drawImage(img, 0, 0);
    g.globalCompositeOperation = "source-in";
    g.fillStyle = SILHOUETTE;
    g.fillRect(0, 0, c.width, c.height);
    sheets[name] = c;
  };
  img.src = F[name].datei;
  imgs[name] = img;
}

export function figurReady(name: FigurName): boolean {
  return !!sheets[name];
}

/**
 * Zeichnet die Figur mit den Fuessen bei (x, footY). unitsPerMeter = Massstab in Spieleinheiten
 * (Ferdi ~ 41, im Zelt hinten etwas kleiner). t = Zeit in s, offset verschiebt die Animation.
 */
export function drawFigur(
  ctx: CanvasRenderingContext2D,
  name: FigurName,
  x: number,
  footY: number,
  unitsPerMeter: number,
  t: number,
  offset = 0,
): void {
  const f = F[name];
  const img = sheets[name];
  if (!f || !img) return;
  const i = Math.floor((t + offset) * f.fps) % f.n;
  const s = unitsPerMeter / f.pxm;
  ctx.drawImage(img, i * f.fw, 0, f.fw, f.fh, x - f.ax * s, footY - f.ay * s, f.fw * s, f.fh * s);
}
