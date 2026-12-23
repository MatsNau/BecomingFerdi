import DATA from "./kulissen.json";

/**
 * Vordergrund-Kulissen aus Blender (art/tools/kulissen.py): gemalte Sprites mit Fusspunkt
 * und Markierungen (Fenster, Lampen) in Spieleinheiten relativ zum Fusspunkt, y nach oben.
 */
export interface Marker {
  x: number;
  y: number;
  w?: number;
  h?: number;
}

interface Kulisse {
  datei: string;
  w: number;
  h: number;
  dichte: number;
  ax: number;
  ay: number;
  marker: Record<string, Marker>;
}

export type KulissenName = "haus" | "diyaro" | "bagger";
const K = DATA as unknown as Record<KulissenName, Kulisse>;

const imgs: Partial<Record<KulissenName, HTMLImageElement>> = {};
for (const name of Object.keys(K) as KulissenName[]) {
  const img = new Image();
  img.decoding = "async";
  img.src = K[name].datei;
  imgs[name] = img;
}

export function kulisseReady(name: KulissenName): boolean {
  const i = imgs[name];
  return !!i && i.complete && i.naturalWidth > 0;
}

/** Zeichnet die Kulisse mit Fusspunkt (x, gy). */
export function drawKulisse(ctx: CanvasRenderingContext2D, name: KulissenName, x: number, gy: number): void {
  const k = K[name];
  const img = imgs[name];
  if (!img) return;
  const s = 1 / k.dichte;
  ctx.drawImage(img, x - k.ax * s, gy - k.ay * s, k.w * s, k.h * s);
}

/** Markierung in Weltkoordinaten (y nach unten). */
export function markerAt(name: KulissenName, key: string, x: number, gy: number): Marker | null {
  const m = K[name]?.marker[key];
  if (!m) return null;
  return { x: x + m.x, y: gy - m.y, w: m.w, h: m.h };
}
