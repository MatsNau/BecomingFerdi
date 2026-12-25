import { clamp, lerp, mixHex, mulberry32, smoothstep } from "../core/math.ts";
import type { PixelCanvas } from "../core/pixel.ts";

/**
 * Das Zuhause als Pixel-Art. Alle Koordinaten sind die der gemalten Kulisse
 * (public/kulissen/haus.webp, Fusspunkt 1040/712, 2 Bildpunkte je Einheit), damit
 * es beim Aktwechsel genau auf dem gemalten Haus liegt.
 */
const AX = 1040;
const AY = 712;

type Seg = readonly [number, number, number, number, number];

/** Kahle Magnolie: [x0, y0, x1, y1, Dicke] in Kulissenkoordinaten. */
const BRANCHES: Seg[] = [];
{
  const rng = mulberry32(12);
  const grow = (x: number, y: number, a: number, len: number, depth: number): void => {
    const x1 = x + Math.cos(a) * len;
    const y1 = y - Math.sin(a) * len;
    BRANCHES.push([x, y, x1, y1, depth > 3 ? 2 : 1]);
    if (depth === 0) return;
    const n = depth > 3 ? 3 : 2;
    for (let i = 0; i < n; i++) {
      const spread = (i - (n - 1) / 2) * (depth > 3 ? 0.62 : 0.7);
      grow(x1, y1, lerp(a, 1.4, 0.08) + spread + (rng() - 0.5) * 0.3, len * (0.72 + rng() * 0.14), depth - 1);
    }
  };
  grow(1260, 712, 1.6, 90, 5);
}

export interface HouseView {
  /** Bildschirm-x des Fusspunkts, in Spielpixeln. */
  x: number;
  /** Bodenlinie, in Spielpixeln. */
  y: number;
  /** Spielpixel je Kulissen-Bildpunkt. */
  k: number;
}

export function kitchenWindow(v: HouseView): { x: number; y: number } {
  return { x: v.x + (1536 - AX) * v.k, y: v.y + (583 - AY) * v.k };
}

/** @param sun 0 = Nacht, 0.5 = Morgenrot, 1 = heller Morgen */
export function drawSunrise(p: PixelCanvas, v: HouseView, sun: number, time: number): void {
  const dawn = 1 - Math.abs(clamp(sun, 0, 1) - 0.5) * 2;
  const day = smoothstep(0.45, 1, sun);
  const lit = smoothstep(0.2, 0.9, sun);
  const tone = (night: string, light: string): string => mixHex(mixHex(night, light, lit), "#ff9a6a", dawn * 0.16);
  const sky = (night: string, red: string, light: string): string =>
    sun < 0.5 ? mixHex(night, red, sun * 2) : mixHex(red, light, sun * 2 - 1);

  // ---------------------------------------------------------------- Himmel
  const top = sky("#070b16", "#3c3f7a", "#6fb2e4");
  const mid = sky("#101a30", "#c0607c", "#a9d5ee");
  const low = sky("#2b3b57", "#ffb066", "#fbe6c0");
  const bands = 18;
  const bh = Math.ceil(v.y / bands);
  for (let i = 0; i < bands; i++) {
    const t = i / (bands - 1);
    const c = t < 0.5 ? mixHex(top, mid, t * 2) : mixHex(mid, low, t * 2 - 1);
    p.rect(0, i * bh, p.w, bh, c);
    if (i > 0) for (let x = i % 2; x < p.w; x += 2) p.rect(x, i * bh - 1, 1, 1, c); // gerasterte Kante
  }
  const rng = mulberry32(41);
  const stars = 1 - smoothstep(0.1, 0.45, sun);
  for (let i = 0; i < 70; i++) {
    const x = rng() * p.w;
    const y = rng() * v.y * 0.8;
    const tw = 0.5 + 0.5 * Math.sin(time * 2 + i * 1.7);
    p.ctx.globalAlpha = stars * tw;
    p.rect(x, y, 1, 1, "#dfe8f6");
  }
  p.ctx.globalAlpha = 1;

  // ---------------------------------------------------------------- Sonne, geht hinter dem Dach auf
  const ridge = v.y - 572 * v.k;
  const sx = Math.round(v.x + (1000 - AX) * v.k);
  const sy = Math.round(lerp(v.y - 20, Math.max(16, ridge - 13), smoothstep(0.1, 1, sun)));
  if (sun > 0.05) {
    for (const [r, a] of [[46, 0.1], [32, 0.14], [21, 0.22]] as const) {
      p.ctx.globalAlpha = a * smoothstep(0.05, 0.4, sun);
      disc(p, sx, sy, r, "#ffe08a");
    }
    p.ctx.globalAlpha = 1;
    disc(p, sx, sy, 12, mixHex("#ff7a3a", "#fff0a8", day));
  }
  // Woelkchen
  for (let i = 0; i < 4; i++) {
    const x = ((i * 97 + 30 + time * 1.5) % (p.w + 60)) - 30;
    const y = 14 + ((i * 31) % 40);
    p.ctx.globalAlpha = 0.55 * lit;
    const c = sky("#1d2b45", "#ff9f8a", "#ffffff");
    p.rect(x, y, 26, 3, c);
    p.rect(x + 5, y - 2, 13, 2, c);
    p.rect(x - 6, y + 3, 24, 2, c);
  }
  p.ctx.globalAlpha = 1;

  // ---------------------------------------------------------------- Hecke und Wiese
  for (let x = 0; x < p.w; x += 5) {
    const h = 9 + Math.round(4 * Math.sin(x * 0.09) + 3 * Math.sin(x * 0.23 + 1));
    p.rect(x, v.y - h, 5, h, tone("#0a1122", "#5f8a5c"));
  }

  // ---------------------------------------------------------------- Haus
  const r = (x0: number, y0: number, x1: number, y1: number, c: string): void => {
    const l = Math.round(v.x + (x0 - AX) * v.k);
    const t = Math.round(v.y + (y0 - AY) * v.k);
    p.rect(l, t, Math.max(1, Math.round(v.x + (x1 - AX) * v.k) - l), Math.max(1, Math.round(v.y + (y1 - AY) * v.k) - t), c);
  };
  const wall = tone("#474e63", "#efe6d8");
  const wallDim = tone("#232c48", "#c9bfb2");
  const roof = tone("#26242c", "#6a5148");
  const gutter = tone("#2d3a54", "#9aa2ac");
  const frame = tone("#262d40", "#6c737e");
  const glass = tone("#050818", "#8fb8d4");
  const lamp = mixHex("#ffe79a", "#ffe9b8", lit);

  r(1464, 108, 1504, 160, tone("#1c2338", "#8a5a48")); // Schornstein
  for (let i = 0; i < 5; i++) {
    const t = (time * 0.16 + i * 0.2) % 1;
    p.ctx.globalAlpha = (1 - t) * 0.5;
    const s = 2 + Math.floor(t * 4);
    p.rect(v.x + (1484 - AX) * v.k + Math.sin(t * 5 + i) * 3 + t * 10, v.y + (100 - AY) * v.k - t * 22, s, s, tone("#5a6480", "#ffffff"));
  }
  p.ctx.globalAlpha = 1;

  r(720, 260, 1616, 440, wall); // Obergeschoss
  r(720, 268, 1616, 312, wallDim);
  r(680, 140, 1656, 270, roof);
  for (const [a, b] of [[704, 1088], [1100, 1232], [1244, 1632]] as const) {
    r(a, 142, b, 226, tone("#16213f", "#2f4a86"));
    r(a, 180, b, 186, tone("#3a4766", "#8aa0cc"));
    for (let x = a + 80; x < b - 20; x += 80) r(x, 142, x + 6, 226, tone("#3a4766", "#8aa0cc"));
    // Morgensonne spiegelt sich auf den Solarplatten
    p.ctx.globalAlpha = dawn * 0.4;
    r(a, 142, b, 160, "#ffb880");
    p.ctx.globalAlpha = 1;
  }
  r(680, 262, 1656, 272, gutter);
  r(790, 290, 932, 418, frame);
  r(800, 312, 858, 408, glass);
  r(866, 312, 924, 408, glass);
  r(1116, 286, 1282, 432, lamp);
  r(1196, 286, 1204, 432, frame);
  r(1370, 284, 1556, 432, glass);
  r(1370, 284, 1556, 310, frame);
  for (let x = 1060; x < 1616; x += 26) r(x, 364, x + 6, 444, tone("#3c4a66", "#b8c2cc"));
  r(1050, 362, 1620, 370, tone("#4a5876", "#d4dce4"));

  r(272, 478, 1640, 712, wall); // Erdgeschoss
  r(272, 478, 1640, 536, wallDim);
  r(648, 432, 1672, 482, roof);
  r(248, 460, 656, 500, roof);
  r(248, 492, 656, 502, gutter);
  r(648, 474, 1672, 484, gutter);
  r(256, 500, 270, 712, gutter);
  r(1634, 484, 1648, 712, gutter);
  r(272, 696, 1640, 712, tone("#2a3048", "#a89c90"));

  r(328, 538, 592, 712, tone("#4a3a34", "#a8744c")); // Garagentor, jetzt zu
  for (let y = 566; y < 712; y += 28) r(328, y, 592, y + 5, tone("#33282a", "#84583a"));
  r(444, 512, 476, 526, mixHex("#fff0c0", "#d8d0c4", lit));

  r(718, 530, 814, 628, frame);
  r(728, 538, 764, 618, glass);
  r(772, 538, 806, 618, glass);
  r(908, 530, 990, 604, frame);
  r(920, 538, 982, 594, glass);
  r(1118, 522, 1412, 704, lamp); // Wohnzimmer
  for (const x of [1212, 1308]) r(x, 522, x + 8, 704, frame);
  r(1478, 526, 1590, 642, frame);
  r(1488, 536, 1584, 632, mixHex("#fff6d0", "#fff0c8", lit)); // Kueche
  r(1532, 536, 1540, 632, frame);

  // Stern im Vorgarten
  const stx = Math.round(v.x + (776 - AX) * v.k);
  const sty = Math.round(v.y + (650 - AY) * v.k);
  const sc = mixHex("#ffffff", "#ffe6a0", lit);
  p.rect(stx, sty - 6, 1, 13, sc);
  p.rect(stx - 6, sty - 1, 13, 2, sc);
  p.rect(stx - 3, sty - 3, 7, 6, sc);

  // Fichte mit Lichterkette
  for (let y = 20; y < 690; y += 12) {
    const t = (y - 20) / 670;
    const w = 6 + t * 116 + ((y / 12) % 5) * 5 * t;
    r(1808 - w, y, 1808 + w, y + 13, (y / 12) % 5 > 2 ? tone("#0a1c1c", "#2f6a48") : tone("#10282a", "#3d7d55"));
  }
  const lights = mulberry32(8);
  for (let i = 0; i < 34; i++) {
    const t = Math.sqrt(lights());
    const x = 1808 + (lights() * 2 - 1) * (t * 100);
    const on = Math.sin(time * 2.2 + i * 2.4) > -0.6;
    if (on) r(x, 30 + t * 630, x + 5, 35 + t * 630, "#fff2c8");
  }

  for (const [bx, bw] of [[856, 34], [956, 32], [1080, 32], [1500, 32]] as const) {
    r(bx - bw, 690, bx + bw, 712, tone("#0c1a20", "#3f7048"));
    r(bx - bw + 10, 682, bx + bw - 10, 692, tone("#0c1a20", "#4c8054"));
  }
  const bark = tone("#17151e", "#5f4a40");
  for (const [x0, y0, x1, y1, d] of BRANCHES) line(p, v.x + (x0 - AX) * v.k, v.y + (y0 - AY) * v.k, v.x + (x1 - AX) * v.k, v.y + (y1 - AY) * v.k, d, bark);

  // Boden
  p.rect(0, v.y, p.w, p.h - v.y, tone("#0b1220", "#6f9a58"));
  p.rect(0, v.y, p.w, 1, tone("#1a2638", "#94bd74"));
  const grass = mulberry32(3);
  for (let i = 0; i < p.w / 3; i++) p.rect(grass() * p.w, v.y + 2 + grass() * (p.h - v.y), 2, 1, tone("#121c2c", "#5d8649"));
}

function disc(p: PixelCanvas, x: number, y: number, r: number, c: string): void {
  for (let dy = -r; dy <= r; dy++) {
    const w = Math.round(Math.sqrt(r * r - dy * dy));
    p.rect(x - w, y + dy, w * 2, 1, c);
  }
}

function line(p: PixelCanvas, x0: number, y0: number, x1: number, y1: number, d: number, c: string): void {
  const n = Math.max(1, Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
  for (let i = 0; i <= n; i++) p.rect(lerp(x0, x1, i / n), lerp(y0, y1, i / n), d, d, c);
}
