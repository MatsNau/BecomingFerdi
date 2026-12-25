import "./style.css";
import { GameAudio } from "./core/audio.ts";
import { loadGameFont } from "./core/font.ts";
import { Input } from "./core/input.ts";
import { Screen } from "./core/screen.ts";
import { Act1 } from "./game/act1.ts";
import { Act2 } from "./game/act2.ts";
import { PostFX } from "./render/postfx.ts";

function need<T extends HTMLElement>(selector: string): T {
  const el = document.querySelector<T>(selector);
  if (!el) throw new Error(`HTML-Grundgeruest fehlt: ${selector}`);
  return el;
}

const canvas = need<HTMLCanvasElement>("#game");
const touchRoot = need<HTMLElement>("#touch");
const rotateHint = need<HTMLElement>("#rotate");

const screen = new Screen(canvas);
const input = new Input(touchRoot);
const audio = new GameAudio();
const post = new PostFX();

/** Merkt sich, dass Akt 1 geschafft ist. Privatmodus darf den Speicher verweigern. */
const SAVE_KEY = "becoming-ferdi-akt";
function saveAct(n: number): void {
  try {
    localStorage.setItem(SAVE_KEY, String(n));
  } catch {
    /* dann eben ohne Speicherstand */
  }
}
function loadAct(): number {
  // Testhilfe: ?akt=2 springt direkt in die Kueche, ?x=... gehoert zu Akt 1
  const params = new URLSearchParams(location.search);
  if (params.has("x")) return 1;
  if (params.has("akt")) return Number(params.get("akt"));
  try {
    return Number(localStorage.getItem(SAVE_KEY)) || 1;
  } catch {
    return 1;
  }
}

let act: Act1 | Act2 = loadAct() === 2 ? makeAct2() : new Act1(audio, startAct2);

function makeAct2(lastFrame?: HTMLCanvasElement): Act2 {
  return new Act2(audio, () => {
    saveAct(1);
    location.href = location.pathname; // sauberer Neustart, auch fuer den Ton
  }, lastFrame);
}

function startAct2(): void {
  saveAct(2);
  input.takeTaps();
  // Das letzte Bild von Akt 1 mitgeben, damit der Uebergang ohne Schnitt laeuft
  const frame = document.createElement("canvas");
  frame.width = canvas.width;
  frame.height = canvas.height;
  frame.getContext("2d")?.drawImage(canvas, 0, 0);
  act = makeAct2(frame);
}

const FIXED = 1 / 60;
const MAX_STEPS = 5;
let accumulator = 0;
let last = performance.now();

function updateRotateHint(): void {
  const portrait = screen.isPortrait && input.touchVisible;
  rotateHint.hidden = !portrait;
  touchRoot.hidden = !input.touchVisible || portrait || !act.usesPad;
}

function onResize(): void {
  screen.resize();
  updateRotateHint();
}

window.addEventListener("resize", onResize);
window.addEventListener("orientationchange", () => window.setTimeout(onResize, 120));
document.addEventListener("visibilitychange", () => {
  last = performance.now();
  accumulator = 0;
});

function frame(now: number): void {
  requestAnimationFrame(frame);

  const dt = Math.min((now - last) / 1000, 0.25);
  last = now;

  if (document.hidden) return;
  updateRotateHint();
  screen.resize();
  screen.beginFrame();

  const view = { w: screen.viewW, h: screen.viewH };
  accumulator += dt;
  let steps = 0;
  while (accumulator >= FIXED && steps < MAX_STEPS) {
    act.update(FIXED, input, view);
    accumulator -= FIXED;
    steps++;
  }
  if (steps === MAX_STEPS) accumulator = 0;

  act.render(screen, post, input);
}

void loadGameFont().then(() => {
  last = performance.now();
  onResize();
  requestAnimationFrame(frame);
});

// Nur im Dev-Server: Zugriff auf den Spielzustand fuer automatische Tests.
if ((import.meta as ImportMeta & { env?: { DEV?: boolean } }).env?.DEV) {
  Object.defineProperty(window, "__act", { get: () => act });
}
