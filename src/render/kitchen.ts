import { mulberry32 } from "../core/math.ts";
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

function drawWindow(p: PixelCanvas, x: number, y: number, w: number, h: number): void {
  p.rect(x - 3, y - 3, w + 6, h + 6, "#5a3a28");
  p.rect(x - 2, y - 2, w + 4, h + 4, "#8a5c3c");
  p.rect(x, y, w, h, "#101a34");
  p.rect(x, y + h - 9, w, 9, "#26365c");
  p.rect(x, y + h - 5, w, 5, "#cfdcf0");
}

/** Schnee vor dem Fenster und die Lichterkette darueber - bewegt sich. */
export function drawWindowLife(p: PixelCanvas, x: number, y: number, w: number, h: number, time: number): void {
  const rng = mulberry32(77);
  for (let i = 0; i < 16; i++) {
    const sx = (rng() * w + time * (2 + rng() * 4)) % w;
    const sy = (rng() * h + time * (7 + rng() * 9)) % h;
    p.rect(x + Math.floor(sx), y + Math.floor(sy), 1, 1, "#e6eefc");
  }
  p.rect(x + w / 2 - 1, y, 2, h, "#8a5c3c");
  p.rect(x, y + h / 2 - 1, w, 2, "#8a5c3c");
  const lights = ["#ff6a5a", "#ffd25a", "#6ad08a", "#6aa8ff"];
  for (let i = 0; i * 7 < w + 6; i++) {
    const on = (Math.floor(time * 1.5) + i) % 4 !== 0;
    const c = lights[i % 4] as string;
    p.rect(x - 2 + i * 7, y - 2 + (i % 2), 2, 2, on ? c : shade(c, 0.45));
  }
}

export function windowRect(cx: number, top: number): [number, number, number, number] {
  return [cx - 30, top + 18, 60, 42];
}

/** Alles Unbewegte der Kueche. Wird einmal je Bildgroesse gezeichnet. */
export function drawKitchenBack(p: PixelCanvas): void {
  const cx = Math.floor(p.w / 2);
  const c = p.h - COUNTER_H;
  const top = c - 108;

  p.rect(0, 0, p.w, p.h, "#35505a");
  for (let x = cx % 24; x < p.w; x += 24) p.rect(x, 0, 12, c, "#385560");
  // Fliesenspiegel
  p.rect(0, c - 34, p.w, 34, "#c9c2ae");
  for (let y = c - 34; y < c; y += 9) p.rect(0, y, p.w, 1, "#a9a28f");
  for (let x = (cx % 13) - 13; x < p.w; x += 13) p.rect(x, c - 34, 1, 34, "#a9a28f");
  p.rect(0, c - 36, p.w, 2, "#5a3a28");

  drawWindow(p, ...windowRect(cx, top));

  // Regale mit Glaesern
  const rng = mulberry32(5);
  const jars = ["#b5533c", "#d9a441", "#6c8f4e", "#e8dcc0", "#8a4b6a", "#4a7f9a"];
  const shelf = (x: number, w: number): void => {
    for (const y of [top + 34, top + 58]) {
      p.rect(x, y, w, 3, "#7a4f34");
      p.rect(x, y + 3, w, 1, INK);
      for (let j = x + 3; j < x + w - 6; j += 8) {
        const h = 6 + Math.floor(rng() * 6);
        p.rect(j, y - h, 6, h, jars[Math.floor(rng() * jars.length)] as string);
        p.rect(j + 1, y - h - 2, 4, 2, "#d8d0c0");
        p.rect(j + 1, y - h + 1, 1, h - 2, "#ffffff55");
      }
    }
  };
  shelf(cx - 98, 52);
  shelf(cx + 46, 46);

  // Kuehlschrank links, Garagentuer rechts
  p.rect(cx - 143, c - 82, 40, 82, INK);
  p.rect(cx - 142, c - 81, 38, 81, "#dfe3e2");
  p.rect(cx - 142, c - 54, 38, 1, "#8d9594");
  p.rect(cx - 109, c - 74, 2, 14, "#8d9594");
  p.rect(cx - 109, c - 48, 2, 18, "#8d9594");
  p.rect(cx - 134, c - 74, 9, 8, "#ffd25a");
  p.rect(cx - 122, c - 70, 6, 6, "#ff8a7a");

  p.rect(cx + 102, c - 82, 42, 82, "#5a3a28");
  p.rect(cx + 105, c - 79, 36, 79, "#2a2c38");
  p.rect(cx + 105, c - 79, 36, 14, "#4a4438");
  p.rect(cx + 120, c - 79, 7, 3, "#ffe6a0");
  p.rect(cx + 108, c - 60, 30, 2, "#6a5a48");
  for (const [dx, h] of [[110, 9], [115, 6], [130, 8], [134, 11]] as const) p.rect(cx + dx, c - 58, 2, h, "#8c96a4");

  // Breite Bildschirme: links Vorratsschrank, rechts Tannenbaum
  if (p.w > 320) {
    for (let x = cx - 146; x > -40; x -= 40) {
      p.rect(x - 40, c - 90, 39, 90, "#6d4630");
      p.rect(x - 37, c - 87, 33, 40, "#7f5439");
      p.rect(x - 37, c - 43, 33, 43, "#7f5439");
      p.rect(x - 8, c - 66, 2, 6, "#d9a441");
    }
    drawTree(p, cx + 168, c);
  }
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

export function drawCounter(p: PixelCanvas): void {
  const cx = Math.floor(p.w / 2);
  const c = p.h - COUNTER_H;
  p.rect(0, c - 1, p.w, 1, INK);
  p.rect(0, c, p.w, 9, "#d8b98c");
  p.rect(0, c, p.w, 2, "#ecd2a8");
  p.rect(0, c + 9, p.w, 2, "#8a5f3c");
  p.rect(0, c + 11, p.w, COUNTER_H - 11, "#4a3040");
  for (let x = (cx % 80) + 40 - 160; x < p.w; x += 80) p.rect(x, c + 13, 2, COUNTER_H, "#382430");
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

  // Graue Schlaefen und Straehnen, Stirn- und Lachfalten
  if (look.grey) {
    if (look.style === "spiky") {
      d(-8, -58, 2, 5, look.grey);
      d(6, -58, 2, 5, look.grey);
      d(-5, -66, 1, 5, look.grey);
      d(4, -67, 1, 6, look.grey);
    } else {
      d(-8, -60, 1, 16, look.grey);
      d(7, -60, 1, 16, look.grey);
      d(3, -63, 1, 5, look.grey);
    }
    d(-3, -57, 6, 1, skinDark);
    d(-5, -49, 1, 2, skinDark);
    d(4, -49, 1, 2, skinDark);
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
    p.rect(x - 15, y - 22, 30, 18, "#c0483c");
    p.rect(x - 15, y - 22, 30, 4, "#8a2c28");
    p.rect(x - 12, y - 17, 2, 10, "#e88a78");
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

export function drawDiningBack(p: PixelCanvas, time: number): void {
  const cx = Math.floor(p.w / 2);
  const c = p.h - 50;
  p.rect(0, 0, p.w, p.h, "#6a3a3c");
  for (let x = cx % 16; x < p.w; x += 16) p.rect(x, 0, 8, c, "#703f41");
  p.rect(0, c - 24, p.w, p.h, "#4a2c30");
  p.rect(0, c - 26, p.w, 2, "#8a5c3c");
  for (const s of [-1, 1]) {
    const x = cx + s * 66 - 24;
    drawWindow(p, x, c - 92, 48, 38);
    drawWindowLife(p, x, c - 92, 48, 38, time + 10 + s * 9);
  }
  drawTree(p, cx + 138, c + 10);
}

export function drawDiningTable(p: PixelCanvas, time: number, smoky: boolean): void {
  const cx = Math.floor(p.w / 2);
  const c = p.h - 50;
  p.rect(cx - 134, c - 1, 268, 60, INK);
  p.rect(cx - 133, c, 266, 60, "#f0e8d8");
  p.rect(cx - 133, c + 15, 266, 2, "#cfc2ac");
  p.rect(cx - 133, c + 17, 266, 60, "#dfd4c0");
  for (let x = cx - 133; x < cx + 133; x += 14) p.rect(x, c + 21, 7, 2, "#b83c48");

  for (const dx of [-104, -52, 0, 52, 104]) {
    p.rect(cx + dx - 11, c + 7, 22, 5, "#b8ac98");
    p.rect(cx + dx - 10, c + 6, 20, 4, "#ffffff");
    p.rect(cx + dx - 5, c + 4, 10, 4, dx % 104 === 0 ? "#d99a45" : "#8e3a78");
    p.rect(cx + dx + 14, c + 1, 4, 5, "#a83848");
    p.rect(cx + dx + 15, c + 6, 2, 4, "#d8e4ec");
  }
  for (const dx of [-78, -26, 26, 78]) {
    p.rect(cx + dx - 1, c - 5, 3, 12, "#c0483c");
    const f = Math.floor(time * 6 + dx) % 2;
    p.rect(cx + dx, c - 9 - f, 1, 4 + f, "#ffd25a");
  }
  for (const dx of [-52, 0, 52]) drawSteam(p, cx + dx, c + 2, time + dx, false);
  if (smoky) drawSteam(p, cx + 100, 40, time, true);
}
