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

const imgs: Partial<Record<FigurName, HTMLImageElement>> = {};
for (const name of Object.keys(F) as FigurName[]) {
  const img = new Image();
  img.decoding = "async";
  img.src = F[name].datei;
  imgs[name] = img;
}

export function figurReady(name: FigurName): boolean {
  const i = imgs[name];
  return !!i && i.complete && i.naturalWidth > 0;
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
  const img = imgs[name];
  if (!f || !img) return;
  const i = Math.floor((t + offset) * f.fps) % f.n;
  const s = unitsPerMeter / f.pxm;
  ctx.drawImage(img, i * f.fw, 0, f.fw, f.fh, x - f.ax * s, footY - f.ay * s, f.fw * s, f.fh * s);
}
