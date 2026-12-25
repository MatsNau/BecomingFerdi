import { GAME_FONT } from "./font.ts";

/**
 * Pixel-Leinwand fuer Akt 2: Rechtecke liegen auf einem groben Raster aus
 * ganzen Spielpixeln, Text wird in voller Geraeteaufloesung gezeichnet. Mindestens 284 x 160 Pixel sind immer sichtbar,
 * breite Handys sehen links und rechts einfach mehr Kueche.
 */
export const MIN_PW = 284;
export const MIN_PH = 160;

/** Schriftgrad in Spielpixeln: Grossbuchstaben sind damit 7 Pixel hoch. */
const FONT_PX = 10;
const CAP_PX = 7;

const measureCtx = document.createElement("canvas").getContext("2d");
const widths = new Map<string, number>();

/** Breite in Spielpixeln, aufgerundet. */
export function textWidth(text: string): number {
  let w = widths.get(text);
  if (w === undefined) {
    if (!measureCtx) return text.length * 5;
    // gross messen, damit nichts gerundet wird
    measureCtx.font = `100px ${GAME_FONT}`;
    w = Math.ceil((measureCtx.measureText(text).width * FONT_PX) / 100);
    if (widths.size > 500) widths.clear();
    widths.set(text, w);
  }
  return w;
}

/** Bricht an Leerzeichen um, sobald eine Zeile breiter als maxW wuerde. */
export function wrapText(text: string, maxW: number): string[] {
  const out: string[] = [];
  let line = "";
  for (const word of text.split(" ")) {
    const next = line ? `${line} ${word}` : word;
    if (line && textWidth(next) > maxW) {
      out.push(line);
      line = word;
    } else line = next;
  }
  if (line) out.push(line);
  return out;
}

export type Align = "left" | "center" | "right";

export class PixelCanvas {
  readonly canvas: HTMLCanvasElement;
  readonly ctx: CanvasRenderingContext2D;
  w = MIN_PW;
  h = MIN_PH;
  /** Geraetepixel je Spielpixel. */
  scale = 1;
  private dpr = 1;

  constructor() {
    this.canvas = document.createElement("canvas");
    const ctx = this.canvas.getContext("2d");
    if (!ctx) throw new Error("Pixel-Canvas nicht verfuegbar.");
    this.ctx = ctx;
  }

  /** @returns true, wenn sich die Groesse geaendert hat. */
  fit(target: HTMLCanvasElement, dpr: number): boolean {
    this.dpr = dpr;
    const s = Math.max(1, Math.floor(Math.min(target.width / MIN_PW, target.height / MIN_PH)));
    const w = Math.ceil(target.width / s);
    const h = Math.ceil(target.height / s);
    if (s === this.scale && w === this.w && h === this.h && this.canvas.width === w * s && this.canvas.height === h * s) return false;
    this.scale = s;
    this.w = w;
    this.h = h;
    this.canvas.width = w * s;
    this.canvas.height = h * s;
    this.ctx.scale(s, s);
    return true;
  }

  /** Bildschirmposition (CSS-Pixel) in Spielpixel. */
  toPixel(clientX: number, clientY: number): { x: number; y: number } {
    const k = this.dpr / this.scale;
    return { x: clientX * k, y: clientY * k };
  }

  present(ctx: CanvasRenderingContext2D): void {
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.drawImage(this.canvas, 0, 0);
    ctx.restore();
  }

  rect(x: number, y: number, w: number, h: number, color: string): void {
    this.ctx.fillStyle = color;
    this.ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
  }

  /** y = Oberkante der Grossbuchstaben. */
  text(text: string, x: number, y: number, color: string, align: Align = "left", scale = 1): void {
    this.setFont(align, scale);
    this.ctx.fillStyle = color;
    this.ctx.fillText(text, x, y + CAP_PX * scale);
  }

  private setFont(align: Align, scale: number): void {
    this.ctx.font = `${FONT_PX * scale}px ${GAME_FONT}`;
    this.ctx.textAlign = align;
    this.ctx.textBaseline = "alphabetic";
  }

  /** Text mit dunklem Rand, lesbar auf jedem Hintergrund. */
  textOutlined(text: string, x: number, y: number, color: string, align: Align = "left", scale = 1): void {
    this.setFont(align, scale);
    this.ctx.strokeStyle = "#100a16";
    this.ctx.lineWidth = 2 + scale;
    this.ctx.lineJoin = "round";
    this.ctx.strokeText(text, x, y + CAP_PX * scale);
    this.text(text, x, y, color, align, scale);
  }
}

/** Groesste Blockkante beim Aktwechsel, in Einheiten von Akt 1. */
export const MOSAIC_MAX = 26;

let small: HTMLCanvasElement | undefined;

/** Verpixelt das fertige Bild. block = Kantenlaenge in Geraetepixeln. */
export function mosaic(ctx: CanvasRenderingContext2D, block: number): void {
  if (block < 2) return;
  const { width, height } = ctx.canvas;
  small ??= document.createElement("canvas");
  const w = (small.width = Math.max(1, Math.ceil(width / block)));
  const h = (small.height = Math.max(1, Math.ceil(height / block)));
  const c = small.getContext("2d");
  if (!c) return;
  c.imageSmoothingEnabled = true;
  c.drawImage(ctx.canvas, 0, 0, width / block, height / block);
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = 1;
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(small, 0, 0, w * block, h * block);
  ctx.restore();
}
