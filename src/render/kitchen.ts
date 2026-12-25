import { mixHex, mulberry32 } from "../core/math.ts";
import { textWidth, wrapText, type PixelCanvas } from "../core/pixel.ts";
import type { Look, Vessel } from "../game/storyKitchen.ts";

/** Pixel-Art fuer Akt 2. Alles aus Rechtecken, keine Bilddateien. */

const INK = "#1a1220";

/** Hoehe der Arbeitsplatte ueber dem unteren Bildrand. */
export const COUNTER_H = 52;

/** Waagerechte Positionen, relativ zur Bildmitte. */
export const STATION_X = [-80, 0, 80] as const;
export const DIRT_X = [-117, -40, 40, 117] as const;
export const GUEST_X = { claudi: -122, kira: -40, nina: 40, claus: 122 } as const;

function shade(hex: string, k: number): string {
  const c = [1, 3, 5].map((i) => Math.min(255, Math.round(parseInt(hex.slice(i, i + 2), 16) * k)));
  return `rgb(${c.join(",")})`;
}

// ------------------------------------------------------------------- Kulisse
// Nach Fotos der echten Kueche und des echten Esszimmers.

/** Fenster mit zwei Fluegeln: Glasflaechen relativ zum linken Fensterrand. */
const SASH_GAP = 6;

function sashes(x: number, w: number): [number, number][] {
  const sw = Math.floor((w - SASH_GAP) / 2);
  return [[x, sw], [x + w - sw, sw]];
}

/** Rahmen und halb heruntergelassene Rolllaeden, ueber der Aussicht. */
function drawWindowFrame(p: PixelCanvas, x: number, y: number, w: number, h: number, light: string, dim: string, slits: string): void {
  const f = 4;
  p.rect(x - f, y - f, w + f * 2, f, light);
  p.rect(x - f, y + h, w + f * 2, f, light);
  p.rect(x - f, y, f, h, light);
  p.rect(x + w, y, f, h, light);
  const [a, b] = sashes(x, w) as [[number, number], [number, number]];
  p.rect(a[0] + a[1], y, b[0] - a[0] - a[1], h, light);
  p.rect(x + w / 2, y - f, 1, h + f * 2, dim);
  p.rect(x - f - 1, y - f, 1, h + f * 2, dim);
  p.rect(x + w + f, y - f, 1, h + f * 2, dim);
  p.rect(x - f, y - f - 1, w + f * 2, 1, dim);
  p.rect(x + w / 2 - 2, y + h * 0.56, 1, 7, dim); // Griffe
  p.rect(x + w / 2 + 2, y + h * 0.56, 1, 7, dim);
  const sh = Math.round(h * 0.34);
  for (const [sx, sw] of [a, b]) {
    p.rect(sx, y, sw, sh, "#8d897a");
    for (let sy = y + 3; sy < y + sh; sy += 4) {
      p.rect(sx, sy, sw, 1, "#6a675c");
      for (let dx = 1; dx < sw; dx += 3) p.rect(sx + dx, sy, 1, 1, slits);
    }
    p.rect(sx, y + sh - 1, sw, 1, "#a8a494");
    p.rect(sx, y, 1, h, "#2a2c34");
  }
}

function kitchenWindowRect(cx: number, c: number): [number, number, number, number] {
  return [cx - 132, c - 88, 92, 56];
}

/**
 * Aussicht aus dem Kuechenfenster: die Hecke mit Zaun und Lichterkette.
 * @param day 0 = noch fast dunkel, 1 = heller Vormittag
 */
export function drawWindowLife(p: PixelCanvas, cx: number, c: number, time: number, day: number): void {
  const [x, y, w, h] = kitchenWindowRect(cx, c);
  p.rect(x, y, w, h, mixHex("#0d1c26", "#4f7d68", day));
  const rng = mulberry32(77);
  const leaves = [mixHex("#14303a", "#6b9c78", day), mixHex("#0a141c", "#38604f", day), mixHex("#1d3d44", "#86b48a", day)];
  for (let i = 0; i < 90; i++) p.rect(x + rng() * (w - 3), y + rng() * (h - 2), 3, 2, leaves[i % 3] as string);
  // Maschendraht
  const wire = mixHex("#2c4650", "#9ab8a8", day);
  for (let i = 0; i < w; i++) {
    p.rect(x + i, y + h - 14 + (i % 6), 1, 1, wire);
    p.rect(x + i, y + h - 9 - (i % 6), 1, 1, wire);
  }
  for (let i = 0; i < w; i += 4) {
    const on = Math.sin(time * 1.6 + i * 1.3) > -0.75;
    p.rect(x + i, y + h - 16 - Math.round(Math.sin((i / w) * Math.PI) * -2), 1, 1, on ? "#fff4c8" : "#a89a6a");
  }
  drawWindowFrame(p, x, y, w, h, "#f2eee6", "#c2bab0", mixHex("#3a4048", "#dff0f4", day));
}

/** Alles Unbewegte der Kueche. Wird einmal je Bildgroesse gezeichnet. */
export function drawKitchenBack(p: PixelCanvas): void {
  const cx = Math.floor(p.w / 2);
  const c = p.h - COUNTER_H;

  // Helle Wand mit Deckenspots
  p.rect(0, 0, p.w, p.h, "#d9cabb");
  for (const lx of [cx - 150, cx - 92, cx - 28]) {
    for (let i = 0; i < 5; i++) p.rect(lx - 6 - i * 5, 0, 12 + i * 10, Math.max(4, c - 92 - i * 9), "#fff4e210");
  }
  p.rect(0, c - 22, cx - 2, 22, "#cdbdae");
  // Laibung ums Fenster
  const [wx, wy, ww, wh] = kitchenWindowRect(cx, c);
  p.rect(wx - 8, wy - 8, ww + 16, wh + 18, "#c4b4a5");
  p.rect(wx - 6, wy - 6, ww + 12, wh + 14, "#e6dacd");
  p.rect(wx - 8, wy + wh + 8, ww + 16, 2, "#3a3638"); // Fensterbank

  // Dunkle Nische mit Holzfronten und Abzugshaube
  p.rect(cx - 2, 0, p.w, c, "#4a4648");
  p.rect(cx - 2, 0, 1, c, "#8f8278");
  p.rect(cx, c - 56, 112, 56, "#56524f");
  p.rect(cx + 40, c - 48, 72, 30, "#625e5a"); // Licht der Haube
  p.rect(cx + 52, c - 48, 56, 20, "#716c66");
  const woodTop = Math.min(c - 88, 18);
  for (const [x, w] of [[cx, 12], [cx + 13, 32], [cx + 46, 34], [cx + 81, 31]] as const) {
    p.rect(x, woodTop, w, c - 56 - woodTop, "#8f6449");
    p.rect(x, woodTop, w, 1, "#a87a5c");
    p.rect(x + w, woodTop, 1, c - 56 - woodTop, INK);
    for (let g = 2; g < w - 1; g += 4) p.rect(x + g, woodTop + ((g * 7) % 9), 1, c - 60 - woodTop - ((g * 5) % 11), "#835a41");
  }
  p.rect(cx, c - 57, 112, 1, "#5a3d2e");
  p.rect(cx + 48, c - 56, 60, 3, "#1c1c22"); // Haube
  p.rect(cx + 44, c - 53, 68, 3, "#2c2c34");
  p.rect(cx + 44, c - 50, 68, 1, "#a8b0b4");
  p.rect(cx + 74, c - 55, 1, 1, "#ff4a4a");
  p.rect(cx + 77, c - 55, 1, 1, "#ff4a4a");
  p.rect(cx + 82, c - 55, 1, 1, "#ff4a4a");

  // Hoher schwarzer Kuehlschrank am Rand
  p.rect(cx + 113, 0, 40, c, "#1e1d22");
  p.rect(cx + 113, 0, 1, c, "#3c3a42");
  p.rect(cx + 114, c - 34, 39, 1, "#36343c");
  p.rect(cx + 117, c - 72, 1, 30, "#4a4852");

  drawCuckoo(p, cx - 20, c - 92);
  drawKitchenThings(p, cx, c);

  // Breite Bildschirme: links der Baum, rechts die Tuer zur Garage
  if (p.w > 320) {
    drawTree(p, cx - 168, c);
    p.rect(cx + 153, 0, p.w, c, "#d9cabb");
    p.rect(cx + 158, c - 86, 44, 86, "#f2eee6");
    p.rect(cx + 161, c - 83, 38, 83, "#2f2b30");
    p.rect(cx + 164, c - 62, 32, 2, "#6a5a48");
    for (const [dx, h] of [[167, 9], [172, 6], [186, 8], [190, 11]] as const) p.rect(cx + dx, c - 60, 2, h, "#8c96a4");
    p.rect(cx + 176, c - 83, 8, 2, "#ffe6a0");
  }
}

/** Die gruene Kuckucksuhr zwischen Fenster und Schraenken. */
function drawCuckoo(p: PixelCanvas, x: number, y: number): void {
  p.rect(x - 7, y + 9, 16, 20, "#b8a898"); // Schatten
  for (let i = 0; i < 8; i++) p.rect(x - i - 1, y + i, i * 2 + 2, 1, i < 2 ? "#6f8462" : "#5c7152");
  p.rect(x - 9, y + 8, 18, 2, "#47593f");
  p.rect(x - 7, y + 10, 14, 15, "#5c7152");
  p.rect(x - 7, y + 10, 1, 15, "#6f8462");
  p.rect(x - 2, y + 5, 4, 4, INK);
  p.rect(x - 1, y + 6, 1, 1, "#f2eee6");
  p.rect(x, y + 13, 1, 5, INK);
  p.rect(x, y + 17, 4, 1, INK);
  p.rect(x, y + 25, 1, 5, "#47593f");
  p.rect(x - 1, y + 30, 3, 3, "#5c7152");
}

/** Was auf der Arbeitsplatte hinter den Figuren herumsteht. */
function drawKitchenThings(p: PixelCanvas, cx: number, c: number): void {
  const r = (x: number, y: number, w: number, h: number, col: string): void => p.rect(cx + x, c - y, w, h, col);
  // Tischlampe
  r(-137, 34, 10, 8, "#a8877a");
  r(-136, 34, 8, 1, "#c4a496");
  r(-133, 26, 2, 24, "#8f7066");
  r(-136, 2, 8, 2, "#8f7066");
  // Kerzen auf Treibholz
  for (const [x, h] of [[-123, 9], [-117, 7], [-111, 8]] as const) {
    r(x, h + 3, 4, h, "#f6efe2");
    r(x + 1, h + 5, 1, 2, "#ffb84a");
  }
  r(-125, 3, 20, 3, "#c4b8a8");
  // Tellerstapel
  for (let i = 0; i < 5; i++) r(-102, 3 + i * 2, 20, 1, i % 2 ? "#d8d2c8" : "#fffaf0");
  r(-100, 12, 16, 1, "#fffaf0");
  // Blaue Schuessel
  r(-78, 12, 20, 3, "#a4bce8");
  r(-76, 9, 16, 9, "#86a2d8");
  // Isolierkanne mit gruenem Deckel
  r(-54, 24, 8, 24, "#8f9298");
  r(-53, 24, 2, 24, "#c4c8cc");
  r(-54, 28, 8, 5, "#a8a83a");
  r(-46, 25, 2, 12, "#a8a83a");
  // Thermomix
  r(-34, 22, 20, 22, "#f2f0ea");
  r(-32, 27, 16, 14, INK);
  r(-31, 26, 14, 12, "#9aa0a6");
  r(-29, 26, 2, 12, "#d4dade");
  r(-31, 29, 14, 3, "#2c2c34");
  r(-28, 9, 9, 6, "#2c2c34");
  // Messerblock, Wein, Kuechenrolle
  for (let i = 0; i < 4; i++) r(15 + i * 4, 28 - (i % 2) * 3, 2, 9, "#1c1c22");
  r(13, 20, 18, 20, "#8a5a3a");
  r(13, 20, 18, 1, "#a87450");
  r(34, 24, 5, 24, "#3a1a24");
  r(35, 29, 3, 6, "#3a1a24");
  r(35, 30, 3, 3, "#a82c3c");
  r(42, 22, 8, 22, "#f6f2ea");
  r(48, 22, 2, 22, "#d4ccc0");
  // Ruehrbecher, Lebkuchenpackung
  r(104, 16, 7, 16, "#dcd8d0");
  r(105, 6, 5, 5, "#7a4a2a");
  r(130, 26, 12, 26, "#a82c2c");
  r(131, 18, 10, 14, "#e2c088");
  r(133, 14, 6, 5, "#8a4b2a");
}

export function drawTree(p: PixelCanvas, x: number, base: number): void {
  for (let i = 0; i < 24; i++) {
    const tier = i % 8;
    const w = 4 + Math.floor(i / 8) * 9 + tier * 3;
    p.rect(x - w / 2, base - 88 + i * 3, w, 3, i % 2 ? "#23573c" : "#2b6a48");
  }
  p.rect(x - 3, base - 16, 6, 16, "#5a3a28");
  p.rect(x - 1, base - 94, 3, 7, "#ffd25a");
  p.rect(x - 3, base - 92, 7, 3, "#ffd25a");
  const balls: readonly (readonly [number, number, string])[] = [
    [-2, -76, "#ff6a5a"], [4, -64, "#ffd25a"], [-7, -54, "#6aa8ff"], [6, -46, "#ff6a5a"], [-4, -36, "#ffd25a"], [11, -28, "#6aa8ff"], [-13, -26, "#ff6a5a"],
  ];
  for (const [dx, dy, col] of balls) p.rect(x + dx, base + dy, 3, 3, col);
}

/** Schwarze Arbeitsplatte, graubeige Fronten mit dunkler Griffleiste. */
export function drawCounter(p: PixelCanvas): void {
  const cx = Math.floor(p.w / 2);
  const c = p.h - COUNTER_H;
  p.rect(0, c - 1, p.w, 1, INK);
  p.rect(0, c, p.w, 8, "#3a383c");
  p.rect(0, c, p.w, 1, "#6a666a");
  p.rect(0, c + 8, p.w, 3, "#1c1a1e");
  p.rect(0, c + 11, p.w, COUNTER_H - 11, "#6f645d");
  p.rect(0, c + 11, p.w, 1, "#82766e");
  for (let x = (cx % 80) + 40 - 160; x < p.w; x += 80) p.rect(x, c + 11, 1, COUNTER_H, "#4a413c");
  // Geschirrtuch an der Griffleiste
  p.rect(cx - 47, c + 10, 14, 2, "#1c1a1e");
  p.rect(cx - 45, c + 11, 10, 26, "#e4dfd6");
  p.rect(cx - 42, c + 12, 1, 24, "#c4bdb2");
  p.rect(cx - 38, c + 12, 1, 22, "#c4bdb2");
  p.rect(cx - 45, c + 32, 10, 1, "#a8b0b8");
}

// ------------------------------------------------------------------- Figuren

export interface BustPose {
  time: number;
  talking?: boolean;
  happy?: boolean;
  angry?: boolean;
  /** Hand mit Kochloeffel hebt sich, 0..1. */
  stir?: number;
  eyesClosed?: boolean;
  seed?: number;
}

/** Ferdis Strubbelhaare: [x, Laenge]. */
const SPIKES = [[-8, 2], [-5, 4], [-1, 3], [3, 5], [6, 3]] as const;

/** Figur ab der Huefte, base = Kante, hinter der sie steht. */
export function drawBust(p: PixelCanvas, x: number, base: number, look: Look, pose: BustPose): void {
  const seed = pose.seed ?? 0;
  const bob = Math.floor(pose.time * (pose.talking ? 5 : 1.6) + seed) % 2;
  const tall = look.tall ?? 0;
  const wide = look.wide ?? 0;
  const y = base + bob - tall;
  const parts: [number, number, number, number, string][] = [];
  const r = (dx: number, dy: number, w: number, h: number, col: string): void => void parts.push([dx, dy, w, h, col]);

  const topDark = shade(look.top, 0.75);
  const hairLit = shade(look.hair, 1.35);
  const skinDark = shade(look.skin, 0.82);

  // Haare hinter dem Kopf
  if (look.style === "long") r(-9, -59, 18, 27, look.hair);
  if (look.style === "bob") r(-9, -59, 18, 17, look.hair);
  if (look.style === "mid") r(-9, -59, 18, 21, look.hair);
  if (look.style === "bun") r(-4, -68, 8, 7, look.hair);

  r(-10 - wide, -42, 20 + wide * 2, 3, look.top);
  r(-12 - wide, -39, 24 + wide * 2, 42 + tall, look.top);
  r(-3, -46, 6, 6, skinDark);
  r(-7, -60, 14, 14, look.skin);
  r(-8, -54, 16, 4, look.skin);
  r(look.style === "short" ? -7 : -8, look.style === "bun" || look.style === "short" ? -62 : -63, look.style === "short" ? 14 : 16, 5, look.hair);
  if (look.style === "spiky") for (const [sx, sh] of SPIKES) r(sx, -63 - sh, 2, sh, look.hair);

  // Silhouette zuerst in Tinte, einen Pixel groesser: ergibt die Kontur
  for (const [dx, dy, w, h] of parts) p.rect(x + dx - 1, y + dy - 1, w + 2, h + 2, INK);
  for (const [dx, dy, w, h, col] of parts) p.rect(x + dx, y + dy, w, h, col);

  const d = (dx: number, dy: number, w: number, h: number, col: string): void => p.rect(x + dx, y + dy, w, h, col);
  d(-9 - wide, -32, 1, 35 + tall, topDark);
  d(8 + wide, -32, 1, 35 + tall, topDark);
  d(-2, -42, 4, 2, skinDark);
  if (look.apron) {
    d(-6 - wide, -34, 12 + wide * 2, 37 + tall, look.apron);
    d(-6, -41, 2, 7, look.apron);
    d(4, -41, 2, 7, look.apron);
    d(-4, -20, 8, 1, shade(look.apron, 0.75));
  }

  // Frisur vorne
  switch (look.style) {
    case "spiky":
      d(-8, -63, 16, 6, look.hair);
      for (const [sx, sh] of SPIKES) d(sx, -63 - sh, 2, sh, look.hair);
      d(-8, -58, 2, 4, look.hair);
      d(6, -58, 2, 4, look.hair);
      d(-4, -62, 5, 1, hairLit);
      break;
    case "bob":
      d(-8, -63, 16, 6, look.hair);
      d(-9, -60, 3, 17, look.hair);
      d(6, -60, 3, 17, look.hair);
      d(-5, -62, 7, 1, hairLit);
      break;
    case "mid":
      d(-8, -63, 16, 5, look.hair);
      d(-9, -60, 3, 22, look.hair);
      d(6, -60, 3, 22, look.hair);
      d(-1, -62, 6, 1, hairLit);
      break;
    case "long":
      d(-8, -63, 16, 5, look.hair);
      d(-9, -60, 3, 26, look.hair);
      d(6, -60, 3, 26, look.hair);
      d(-1, -62, 6, 1, hairLit);
      break;
    case "bun":
      d(-8, -62, 16, 5, look.hair);
      d(-8, -58, 1, 7, look.hair);
      d(7, -58, 1, 7, look.hair);
      d(-2, -67, 3, 1, hairLit);
      break;
    case "short":
      d(-7, -62, 14, 4, look.hair);
      d(-8, -60, 2, 7, look.hair);
      d(6, -60, 2, 7, look.hair);
      break;
  }

  // Elterngeneration: nur zwei zarte Lachfaeltchen neben dem Mund
  if (look.mature) {
    d(-5, -49, 1, 1, shade(look.skin, 0.91));
    d(4, -49, 1, 1, shade(look.skin, 0.91));
  }

  // Gesicht
  const blink = pose.eyesClosed || (pose.time * 0.9 + seed * 0.37) % 3.2 < 0.12;
  if (blink || pose.happy) {
    d(-5, -53, 3, 1, INK);
    d(2, -53, 3, 1, INK);
  } else {
    d(-4, -54, 2, 3, INK);
    d(2, -54, 2, 3, INK);
  }
  if (pose.angry) {
    d(-5, -57, 2, 1, INK);
    d(-3, -56, 2, 1, INK);
    d(3, -57, 2, 1, INK);
    d(1, -56, 2, 1, INK);
  }
  if (look.glasses) {
    for (const gx of [-6, 1]) {
      d(gx, -55, 5, 1, look.glasses);
      d(gx, -51, 5, 1, look.glasses);
      d(gx, -54, 1, 3, look.glasses);
      d(gx + 4, -54, 1, 3, look.glasses);
    }
    d(-1, -54, 2, 1, look.glasses);
  }
  if (look.beard) d(-6, -50, 12, 4, look.beard);
  const cheek = look.glasses ? -50 : -51;
  d(-6, cheek, 2, 1, "#e08a7a");
  d(4, cheek, 2, 1, "#e08a7a");
  if (pose.talking && Math.floor(pose.time * 8) % 2 === 0) d(-2, -49, 4, 2, "#6a2430");
  else if (pose.happy) {
    d(-3, -50, 1, 1, INK);
    d(2, -50, 1, 1, INK);
    d(-2, -49, 4, 1, INK);
  } else d(-2, -49, 4, 1, "#7a3a3a");

  if (pose.stir !== undefined) {
    const hy = -24 - Math.round(pose.stir * 12);
    d(9 + wide, hy - 1, 8, 8, INK);
    d(10 + wide, hy, 6, 6, look.skin);
    d(12 + wide, hy - 14, 2, 15, "#a87848");
    d(11 + wide, hy - 18, 4, 5, "#c89868");
  }
}

// ------------------------------------------------------------------- Kochen

export function drawVessel(
  p: PixelCanvas,
  kind: Vessel,
  x: number,
  c: number,
  food: string,
  state: "idle" | "cooking" | "pause" | "burnt" | "done",
  hot: number,
  time: number,
): void {
  const full = state !== "idle";
  const col = state === "burnt" ? "#2a2024" : food;
  const y = c + 5;
  if (kind !== "oven") {
    p.rect(x - 17, y - 1, 34, 3, "#2a2a34");
    if (state === "cooking") {
      for (let i = 0; i < 7; i++) {
        const h = 1 + ((Math.floor(time * 9) + i * 3) % 3) + (hot > 1 ? 2 : 0);
        p.rect(x - 13 + i * 4, y - 1 - h, 2, h, hot > 1 ? "#ff7a3a" : hot < 0 ? "#6aa8ff" : "#ffb04a");
      }
    }
  }
  if (kind === "pot") {
    p.rect(x - 16, y - 23, 32, 20, INK);
    p.rect(x - 15, y - 22, 30, 18, "#a4a8ae");
    p.rect(x - 15, y - 22, 30, 4, "#5a5e66");
    p.rect(x - 12, y - 17, 3, 11, "#dfe4e8");
    p.rect(x + 9, y - 17, 4, 12, "#83878e");
    p.rect(x - 20, y - 18, 4, 4, INK);
    p.rect(x + 16, y - 18, 4, 4, INK);
    if (full) p.rect(x - 13, y - 22, 26, 3, col);
    if (state === "cooking") {
      const b = Math.floor(time * 5) % 4;
      p.rect(x - 10 + b * 5, y - 23, 3, 1, shade(food, 1.3));
      p.rect(x + 8 - b * 4, y - 22, 2, 1, shade(food, 1.3));
    }
  } else if (kind === "pan") {
    p.rect(x - 18, y - 11, 36, 9, INK);
    p.rect(x - 17, y - 10, 34, 7, "#4a4e5c");
    p.rect(x - 17, y - 10, 34, 2, "#6a7080");
    p.rect(x + 18, y - 9, 12, 3, INK);
    if (full) for (let i = 0; i < 5; i++) {
      const hop = state === "cooking" && Math.floor(time * 7 + i * 1.7) % 4 === 0 ? 1 : 0;
      p.rect(x - 13 + i * 6, y - 14 - hop, 5, 4, i % 2 ? col : shade(col === food ? food : "#2a2024", 0.85));
    }
  } else {
    p.rect(x - 22, y - 28, 44, 28, INK);
    p.rect(x - 21, y - 27, 42, 26, "#9aa2ac");
    p.rect(x - 21, y - 27, 42, 2, "#c4cad2");
    p.rect(x - 18, y - 23, 28, 18, INK);
    p.rect(x - 17, y - 22, 26, 16, state === "cooking" ? (hot > 1 ? "#d8481e" : hot < 0 ? "#4a5a8a" : "#a8481e") : "#3a2a30");
    p.rect(x - 17, y - 10, 26, 1, "#d8d0c0");
    if (full) {
      p.rect(x - 12, y - 16, 16, 6, col);
      p.rect(x - 10, y - 17, 12, 1, shade(col === food ? food : "#2a2024", 1.25));
    }
    p.rect(x + 13, y - 22, 5, 5, "#4a4e5c");
    p.rect(x + 13, y - 13, 5, 5, "#4a4e5c");
  }
  if (state === "cooking" || state === "burnt") drawSteam(p, x, y - 24, time, state === "burnt");
}

export function drawSteam(p: PixelCanvas, x: number, y: number, time: number, smoke = false): void {
  for (let i = 0; i < (smoke ? 9 : 4); i++) {
    const t = (time * (smoke ? 0.7 : 0.45) + i * 0.27) % 1;
    const s = smoke ? 3 + Math.floor(t * 5) : 2;
    const dx = Math.round(Math.sin((t + i) * 6) * (smoke ? 8 : 4)) + (i % 3) * 6 - 6;
    p.ctx.globalAlpha = (1 - t) * (smoke ? 0.75 : 0.45);
    p.rect(x + dx, y - t * 26, s, s, smoke ? "#4a4450" : "#ffffff");
  }
  p.ctx.globalAlpha = 1;
}

export function drawDirt(p: PixelCanvas, x: number, y: number, kind: number, urgent: boolean, time: number): void {
  const col = ["#8e3a78", "#c0683c", "#6c8f4e", "#7a4a30"][kind % 4] as string;
  if (urgent && Math.floor(time * 4) % 2 === 0) {
    p.rect(x - 13, y - 3, 26, 1, "#fff2c0");
    p.rect(x - 13, y + 6, 26, 1, "#fff2c0");
    p.rect(x - 14, y - 2, 1, 8, "#fff2c0");
    p.rect(x + 13, y - 2, 1, 8, "#fff2c0");
  }
  p.rect(x - 9, y + 1, 18, 3, col);
  p.rect(x - 6, y - 1, 11, 6, col);
  p.rect(x + 9, y - 2, 2, 2, col);
  p.rect(x - 12, y + 3, 2, 2, col);
  p.rect(x - 4, y, 4, 1, shade(col, 1.5));
}

export function drawHeatBar(p: PixelCanvas, x: number, y: number, w: number, heat: number, g0: number, g1: number, on: boolean): void {
  const l = Math.round(x - w / 2);
  p.rect(l - 1, y - 1, w + 2, 9, INK);
  p.rect(l, y, w, 7, "#5a4a58");
  if (!on) return;
  p.rect(l + g0 * w, y, (g1 - g0) * w, 7, "#3f9a5a");
  p.rect(l + g1 * w, y, w - g1 * w, 7, "#a83838");
  const green = heat >= g0 && heat <= g1;
  p.rect(l, y + 2, heat * w, 3, green ? "#b8ffb0" : heat > g1 ? "#ffb0a0" : "#ffd890");
  p.rect(l + heat * w - 1, y - 2, 3, 11, INK);
  p.rect(l + heat * w, y - 1, 1, 9, "#ffffff");
}

export function drawStar(p: PixelCanvas, x: number, y: number, on: boolean): void {
  const c = on ? "#ffd25a" : "#4a3a4c";
  p.rect(x - 1, y - 6, 3, 12, INK);
  for (const [dx, dy, w, h] of [[0, -5, 1, 2], [-1, -3, 3, 2], [-5, -1, 11, 1], [-4, 0, 9, 1], [-3, 1, 7, 2], [-4, 3, 3, 2], [2, 3, 3, 2]] as const) {
    p.rect(x + dx, y + dy, w, h, c);
  }
}

// ------------------------------------------------------------------- Sprache

/** Sprechblase, deren Spitze auf (x, tipY) zeigt. Bleibt immer im Bild. */
export function drawBubble(p: PixelCanvas, x: number, tipY: number, text: string, maxW = 66, minX = 2, maxX = p.w - 2): void {
  const lines = wrapText(text, maxW);
  const w = Math.max(...lines.map(textWidth)) + 8;
  const h = lines.length * 9 + 5;
  const l = Math.round(Math.max(minX, Math.min(maxX - w, x - w / 2)));
  const t = Math.round(Math.max(16, tipY - h - 3));
  p.rect(l, t - 1, w, h + 2, INK);
  p.rect(l - 1, t, w + 2, h, INK);
  p.rect(x - 3, t + h, 6, 2, INK);
  p.rect(l, t, w, h, "#fff8e8");
  p.rect(x - 2, t + h - 1, 4, 2, "#fff8e8");
  p.rect(x - 1, t + h + 1, 2, 1, "#fff8e8");
  lines.forEach((line, i) => p.text(line, l + 4, t + 3 + i * 9, INK));
}

/** Dunkle Karte mit Rahmen fuer Titel, Gaenge und Ende. */
export function drawPanel(p: PixelCanvas, x: number, y: number, w: number, h: number): void {
  p.rect(x - 2, y - 2, w + 4, h + 4, INK);
  p.rect(x - 1, y - 1, w + 2, h + 2, "#d9a441");
  p.rect(x, y, w, h, "#2a1c2c");
}

// --------------------------------------------------------------- Der Esstisch

/** Plaetze am Tisch, relativ zur Bildmitte. */
const SEATS = [-104, -52, 0, 52, 104] as const;

export function drawDiningBack(p: PixelCanvas, time: number): void {
  const cx = Math.floor(p.w / 2);
  const c = p.h - 50;
  p.rect(0, 0, p.w, p.h, "#d2ae8c");
  p.rect(0, 0, p.w, 6, "#e6cdb2");
  p.rect(0, c - 8, p.w, 8, "#c09a78");

  // Aussicht: Vorgarten mit der Magnolie, Wiese, Strasse
  const x = cx - 66;
  const w = 132;
  const y = c - 96;
  const h = 58;
  p.rect(x, y, w, h, "#dcebf2");
  p.rect(x, y + 20, w, 12, "#b8cfc0");
  const rng = mulberry32(19);
  for (let i = 0; i < 60; i++) p.rect(x + rng() * (w - 4), y + 18 + rng() * 18, 4, 2, ["#8fae7e", "#a8c094", "#7a9a78"][i % 3] as string);
  p.rect(x, y + 24, 14, 14, "#a85a48"); // Nachbarhaus
  p.rect(x, y + 21, 18, 3, "#5a4640");
  p.rect(x + 74, y + 36, w - 74, 5, "#d4dade"); // Strasse
  p.rect(x, y + 41, w, h - 41, "#84b060");
  for (let i = 0; i < 30; i++) p.rect(x + rng() * (w - 2), y + 42 + rng() * (h - 43), 2, 1, "#9cc474");
  p.rect(x + 4, y + 38, 14, 18, "#8a7a68"); // Holzkiste
  for (const dy of [41, 47, 53]) p.rect(x + 4, y + dy, 14, 1, "#5f5246");
  p.rect(x + 7, y + 31, 10, 7, "#e8f0f4");
  p.rect(x + 28, y + 35, 13, 18, "#a8583c"); // Tonne mit Anker
  p.rect(x + 34, y + 38, 1, 10, INK);
  p.rect(x + 32, y + 40, 5, 1, INK);
  p.rect(x + 31, y + 46, 7, 1, INK);
  p.rect(x + 31, y + 44, 1, 2, INK);
  p.rect(x + 37, y + 44, 1, 2, INK);
  drawMagnolia(p, x + 116, y + 46, x, y, w, h);
  drawWindowFrame(p, x, y, w, h, "#f0e8dc", "#c4b4a0", "#e6f4fa");

  // Herzchen-Kette am Mittelholm
  for (const [i, col] of ["#d8344a", "#d8344a", "#f08a9a", "#f4f0ea"].entries()) {
    const hy = y + 26 + i * 6;
    p.rect(cx - 1, hy - 3, 1, 3, "#c4b4a0");
    p.rect(cx - 2, hy, 1, 2, col);
    p.rect(cx, hy, 1, 2, col);
    p.rect(cx - 1, hy + 1, 1, 2, col);
  }

  // Fensterbank aus Schiefer mit allerlei
  p.rect(x - 8, y + h + 4, w + 16, 4, "#3c3c42");
  p.rect(x - 8, y + h + 4, w + 16, 1, "#5e5e66");
  const s = y + h + 4;
  p.rect(x + 2, s - 13, 11, 13, "#1c1a1e");
  p.rect(x + 9, s - 8, 5, 8, "#d8b890");
  p.rect(x + 20, s - 6, 8, 6, "#c02c3c");
  p.rect(x + 33, s - 7, 5, 7, "#f6f2ea"); // Schneemann
  p.rect(x + 34, s - 11, 3, 4, "#f6f2ea");
  p.rect(x + 33, s - 12, 5, 1, INK);
  p.rect(x + 36, s - 9, 2, 1, "#ff8a3a");
  p.rect(x + 86, s - 7, 18, 7, "#b89a5c"); // Vase mit Pampasgras
  p.rect(x + 89, s - 8, 12, 1, "#e2c88a");
  for (let i = 0; i < 14; i++) p.rect(x + 97 + i, s - 9 - Math.round(Math.sin(i / 5) * 5), 2, 2, "#e8dcc0");
  p.rect(x + 119, s - 22, 9, 8, "#1c1a1e"); // schwarze Lampe
  p.rect(x + 123, s - 14, 1, 13, "#1c1a1e");
  p.rect(x + 120, s - 1, 7, 1, "#1c1a1e");

  // Gardinenstange und helle Vorhaenge
  p.rect(0, 9, p.w, 1, "#5e5650");
  for (const [l, cw] of [[x - 46, 38], [x + w + 8, 38]] as const) {
    p.rect(l, 8, cw, c - 8, "#efe2d2");
    for (let i = 0; i < cw; i += 5) {
      p.rect(l + i, 8, 1, c - 8, "#d2bfa9");
      p.rect(l + i + 2, 8, 1, c - 8, "#fbf3e8");
    }
  }
  if (p.w > 340) drawTree(p, cx + 158, c + 6);

  // Glaeserne Haengelampe
  const lx = cx + 122;
  p.rect(lx, 0, 1, 12, "#5e5650");
  p.ctx.globalAlpha = 0.35;
  p.rect(lx - 7, 12, 15, 20, "#fff4d8");
  p.rect(lx - 5, 32, 11, 3, "#fff4d8");
  p.ctx.globalAlpha = 1;
  p.rect(lx - 7, 13, 1, 18, "#fff8e8");
  p.rect(lx - 1, 18, 3, 7, Math.sin(time * 3) > -0.9 ? "#ffd070" : "#ffc050");

  for (const dx of SEATS) drawChair(p, cx + dx, c);
}

/** Dunkler Polsterstuhl, halb verdeckt von der Person davor. */
function drawChair(p: PixelCanvas, x: number, c: number): void {
  p.rect(x - 17, c - 36, 34, 40, INK);
  p.rect(x - 15, c - 38, 30, 2, INK);
  p.rect(x - 16, c - 35, 32, 40, "#34343a");
  p.rect(x - 14, c - 37, 28, 2, "#42424a");
  p.rect(x - 16, c - 35, 1, 34, "#42424a");
  p.rect(x - 21, c - 14, 42, 14, INK);
  p.rect(x - 20, c - 13, 40, 14, "#2c2c32");
}

/** Die kahle Magnolie, nur innerhalb der Scheibe. */
function drawMagnolia(p: PixelCanvas, bx: number, by: number, x: number, y: number, w: number, h: number): void {
  p.ctx.save();
  p.ctx.beginPath();
  p.ctx.rect(x, y, w, h);
  p.ctx.clip();
  const rng = mulberry32(5);
  const grow = (x0: number, y0: number, a: number, len: number, depth: number): void => {
    for (let i = 0; i < len; i++) {
      const s = depth > 3 ? 3 : depth > 2 ? 2 : 1;
      p.rect(x0 + Math.cos(a) * i, y0 - Math.sin(a) * i, s, s, depth > 2 ? "#6f6a4c" : "#8a7f70");
    }
    if (depth === 0) return;
    for (const d of [-0.45, 0.4]) grow(x0 + Math.cos(a) * len, y0 - Math.sin(a) * len, a + d + (rng() - 0.5) * 0.4, len * 0.8, depth - 1);
  };
  grow(bx, by, 2.1, 13, 5);
  p.ctx.restore();
}

export function drawDiningTable(p: PixelCanvas, time: number): void {
  const cx = Math.floor(p.w / 2);
  const c = p.h - 50;
  const l = cx - 136;
  const w = 272;
  // Akazientisch: Bohlen in wechselnden Toenen
  p.rect(l - 1, c - 1, w + 2, 60, INK);
  const tones = ["#c07c42", "#a9652f", "#cf9254", "#b57038", "#98582a"];
  const rng = mulberry32(31);
  for (let y = 0, row = 0; y < 50; row++) {
    const ph = 4 + Math.floor(row * 1.2);
    for (let x = -Math.floor(rng() * 50); x < w; ) {
      const pw = 40 + Math.floor(rng() * 50);
      const a = Math.max(0, x);
      const b = Math.min(w, x + pw);
      if (b > a) {
        p.rect(l + a, c + y, b - a, ph, tones[Math.floor(rng() * tones.length)] as string);
        for (let i = 0; i < 3; i++) p.rect(l + a + rng() * Math.max(1, b - a - 14), c + y + 1 + rng() * (ph - 2), Math.min(12, b - a), 1, "#8a4f2640");
      }
      x += pw;
    }
    p.rect(l, c + y, w, 1, "#7a452240");
    y += ph;
  }
  p.rect(l, c, w, 1, "#e2ac70");

  for (const dx of SEATS) {
    const x = cx + dx;
    p.rect(x - 19, c + 3, 38, 11, "#4a4a50"); // Platzset
    p.rect(x - 19, c + 3, 38, 1, "#5e5e66");
    p.rect(x - 11, c + 8, 22, 5, "#c8c0b4");
    p.rect(x - 10, c + 7, 20, 4, "#fffaf0");
    // Sellerie auf Pueree, dazu Rotkohl, Moehren und Kuerbis-Shiitake
    p.rect(x - 5, c + 7, 11, 2, "#f4e2a4");
    p.rect(x - 3, c + 4, 6, 3, "#b87a3c");
    p.rect(x - 3, c + 4, 6, 1, "#dca868");
    p.rect(x - 9, c + 6, 4, 3, "#8e3a78");
    p.rect(x + 4, c + 5, 5, 1, "#f08030");
    p.rect(x + 5, c + 7, 4, 1, "#f08030");
    p.rect(x - 6, c + 5, 2, 2, "#6a4430");
    p.rect(x + 14, c + 1, 4, 5, "#a83848");
    p.rect(x + 15, c + 6, 2, 4, "#e4eef4");
  }

  // Schieferplatte mit Salz- und Pfeffermuehle
  p.rect(cx + 6, c + 22, 46, 15, "#1c1c22");
  p.rect(cx + 7, c + 22, 44, 13, "#34363c");
  for (const [dx, fill] of [[20, "#f4f0ea"], [32, "#4a3a34"]] as const) {
    p.rect(cx + dx, c + 11, 7, 10, "#1c1a1e");
    p.rect(cx + dx + 1, c + 13, 5, 1, "#42424a");
    p.rect(cx + dx, c + 21, 7, 9, "#cfd8dc");
    p.rect(cx + dx + 1, c + 24, 5, 5, fill);
  }
  // Teller mit Schoko-Lebkuchen
  p.rect(cx - 74, c + 27, 42, 8, "#4f5a52");
  p.rect(cx - 72, c + 26, 38, 7, "#7a8a7e");
  for (let i = 0; i < 8; i++) {
    const x = cx - 69 + (i % 4) * 8 + (i > 3 ? 3 : 0);
    const y = c + 24 - (i > 3 ? 4 : 0);
    p.rect(x, y, 8, 5, "#2e1a14");
    p.rect(x + 1, y, 5, 1, "#6a4434");
  }
  // Orange, goldene Sternschale mit Croissant
  p.rect(cx - 20, c + 20, 9, 8, "#c8501e");
  p.rect(cx - 19, c + 19, 7, 10, "#e0702c");
  p.rect(cx - 17, c + 20, 2, 2, "#ffb070");
  p.rect(cx + 74, c + 26, 36, 5, "#8a6a2c");
  p.rect(cx + 80, c + 22, 24, 13, "#c49a44");
  p.rect(cx + 88, c + 18, 8, 5, "#c49a44");
  p.rect(cx + 82, c + 23, 20, 2, "#f2d68a");
  p.rect(cx + 86, c + 21, 13, 6, "#d8a050");
  p.rect(cx + 89, c + 20, 2, 7, "#b87a34");
  p.rect(cx + 94, c + 20, 2, 7, "#b87a34");
  // Trinkflasche
  p.rect(cx + 60, c + 15, 8, 16, "#dce8ee");
  p.rect(cx + 61, c + 16, 2, 14, "#ffffff");
  p.rect(cx + 60, c + 8, 8, 7, "#26303c");

  for (const dx of [-78, -26, 26, 78]) {
    p.rect(cx + dx - 1, c - 5, 3, 12, "#c0483c");
    const f = Math.floor(time * 6 + dx) % 2;
    p.rect(cx + dx, c - 9 - f, 1, 4 + f, "#ffd25a");
  }
  for (const dx of [-52, 0, 52]) drawSteam(p, cx + dx, c + 2, time + dx, false);
}
