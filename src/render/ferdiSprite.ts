import { clamp, lerp, mixHex, rgba } from "../core/math.ts";
import type { FerdiPose } from "./ferdi.ts";
import SHEETS from "./ferdi_sprites.json";

/**
 * Ferdi aus den gezeichneten Sprites (Blender Grease Pencil -> art/tools/sprites_export.py).
 * Limited Animation: es wird immer eine ganze Zeichnung gezeigt, nie interpoliert.
 * Die Zeichnungen sind in Tagesfarben angelegt; das Nachtlicht toent sie hier je nach Lichtzone.
 */

interface Sheet {
  datei: string;
  n: number;
  fw: number;
  fh: number;
  dichte: number;
  ax: number;
  ay: number;
  halten: number[];
  loop: boolean;
  phasen: Record<string, number[]>;
}

type AnimName = "idle" | "run" | "jump" | "fall" | "walk";
const DATA = SHEETS as Record<string, Sheet>;

const imgs: Partial<Record<string, HTMLImageElement>> = {};
for (const [name, s] of Object.entries(DATA)) {
  const img = new Image();
  img.decoding = "async";
  img.src = s.datei;
  imgs[name] = img;
}

const loaded = (name: string): boolean => {
  const i = imgs[name];
  return !!i && i.complete && i.naturalWidth > 0;
};

/** Sprites sind da (mindestens Stand + Rennen) - sonst zeichnet act1 den prozeduralen Ferdi. */
export function spritesReady(): boolean {
  return loaded("idle") && loaded("run");
}

/** Bildnummer (0-basiert) nach Zeit, mit den gezeichneten Haltezeiten (30 fps). */
function frameAt(s: Sheet, t: number, loop: boolean): number {
  const total = s.halten.reduce((a, b) => a + b, 0);
  let f = t * 30;
  if (loop) f %= total;
  else if (f >= total) return s.n - 1;
  for (let i = 0; i < s.n; i++) {
    f -= s.halten[i];
    if (f < 0) return i;
  }
  return s.n - 1;
}

// Kleiner Zustand fuer Absprung, Landung und Animationswechsel (es gibt nur einen Ferdi)
let wasGround = true;
let airT = 0;
let offT = 0;
let landT = 99;
let landHard = 0;
let lastTime = 0;
let current: AnimName = "idle";
let enteredAt = 0;

let tintCanvas: HTMLCanvasElement | null = null;
let tintCtx: CanvasRenderingContext2D | null = null;

const jf = (key: string, k: number, fallback: number): number => (DATA.jump?.phasen[key]?.[k] ?? fallback) - 1;

function choose(p: FerdiPose): { name: AnimName; i: number } {
  const dt = clamp(p.time - lastTime, 0, 0.1);
  lastTime = p.time;
  // Bergab verliert Ferdi fuer ein paar Frames den Boden - das ist noch kein Sprung
  const raw = p.grounded ?? p.air < 0.5;
  offT = raw ? 0 : offT + dt;
  const ground = raw || (p.vy >= 0 && offT < 0.09 && wasGround);
  if (ground && !wasGround) {
    landT = 0;
    landHard = p.landImpact ?? 0.5;
  }
  if (!ground && wasGround) airT = 0;
  wasGround = ground;
  landT += dt;
  airT += dt;

  if (p.state === "down" && DATA.fall) return { name: "fall", i: frameAt(DATA.fall, p.stateT, false) };

  const jumpOk = !!DATA.jump && loaded("jump");
  if (!ground && jumpOk) {
    // Absprung nur ganz kurz, danach entscheidet die Steiggeschwindigkeit (Sprungkraft 492 px/s)
    if (p.vy < 0 && airT < 0.07) return { name: "jump", i: jf("absprung", 0, 1) };
    if (p.vy < -200) return { name: "jump", i: jf("steigen", 0, 2) };
    if (p.vy < -40) return { name: "jump", i: jf("steigen", 1, 3) };
    if (p.vy < 160) return { name: "jump", i: jf("fallen", 0, 4) };
    return { name: "jump", i: jf("fallen", 1, 5) };
  }

  // Landung: harte Landung federt tief ein (7) und kommt ueber 6 wieder hoch.
  // Wer weiterrennt, bekommt nur den Aufsetzer.
  if (jumpOk && landHard > 0.15) {
    const running = p.gait > 0.3;
    const deep = running ? 0 : 0.07 + 0.12 * landHard;
    const total = running ? 0.07 : deep + 0.09;
    if (landT < total) {
      const l = DATA.jump.phasen.landen ?? [6, 7];
      return { name: "jump", i: (landT < deep ? l[1] : l[0]) - 1 };
    }
  }

  // Torkel-Drift ohne Eingabe ist langsam: ohne gezeichnetes Gehen lieber stehen als Zeitlupen-Rennen.
  // Hysterese, damit es an der Schwelle nicht flackert.
  const moving = current === "run" || current === "walk";
  const minGait = (loaded("walk") ? 0.12 : 0.4) - (moving ? 0.08 : 0);
  if (p.gait > minGait && p.state !== "eating") {
    // walkPhase: ein Schritt = pi, ein gezeichneter Zyklus = zwei Schritte
    // gait: Gehen (~116 px/s) ~ 0.73, Rennen saettigt bei 1
    const name: AnimName = p.gait < 0.9 && loaded("walk") ? "walk" : "run";
    const s = DATA[name];
    const u = (((p.phase / (Math.PI * 2)) % 1) + 1) % 1;
    return { name, i: Math.min(s.n - 1, Math.floor(u * s.n)) };
  }
  // Idle faengt beim Stehenbleiben vorne an, statt mitten im Atemzug
  return { name: "idle", i: frameAt(DATA.idle, p.time - (current === "idle" ? enteredAt : p.time), true) };
}

function pick(p: FerdiPose): { name: AnimName; i: number } {
  const r = choose(p);
  if (r.name !== current) {
    current = r.name;
    enteredAt = p.time;
  }
  return r;
}

export function drawFerdiSprite(ctx: CanvasRenderingContext2D, p: FerdiPose): void {
  const { name, i } = pick(p);
  const s = DATA[name];
  const img = imgs[name];
  if (!s || !img) return;
  const k = 1 / s.dichte;
  const w = s.fw * k;
  const h = s.fh * k;

  // Bodenschatten
  const shadowW = lerp(26, 12, p.air);
  ctx.fillStyle = rgba("#000000", 0.34 * (1 - p.air * 0.7));
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 1, shadowW, 4.2, 0, 0, Math.PI * 2);
  ctx.fill();

  // Nachtlicht: kuehles Mondlicht, warm in der Naehe von Zelt, Lampen, Doener, Haus
  if (!tintCanvas) {
    tintCanvas = document.createElement("canvas");
    tintCtx = tintCanvas.getContext("2d");
  }
  const tc = tintCanvas;
  const tx = tintCtx;
  if (!tx) return;
  if (tc.width !== s.fw || tc.height !== s.fh) {
    tc.width = s.fw;
    tc.height = s.fh;
  }
  tx.globalCompositeOperation = "copy";
  tx.drawImage(img, i * s.fw, 0, s.fw, s.fh, 0, 0, s.fw, s.fh);
  tx.globalCompositeOperation = "multiply";
  tx.fillStyle = mixHex("#8496c2", "#ecd2b4", clamp(p.warm, 0, 1));
  tx.fillRect(0, 0, s.fw, s.fh);
  tx.globalCompositeOperation = "destination-in";
  tx.drawImage(img, i * s.fw, 0, s.fw, s.fh, 0, 0, s.fw, s.fh);

  ctx.save();
  ctx.translate(p.x, p.y);
  if (p.state !== "down") ctx.rotate(p.lean * 0.18);
  ctx.scale(p.facing, 1);
  if (p.inWater) {
    ctx.beginPath();
    ctx.rect(-w, -h - 10, w * 2, h + 10 - 14); // bis zu den Knien im Wasser
    ctx.clip();
  }
  ctx.drawImage(tc, -s.ax * k, -s.ay * k, w, h);
  ctx.restore();
}
