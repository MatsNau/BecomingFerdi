import type { GameAudio } from "../core/audio.ts";
import type { Input } from "../core/input.ts";
import { clamp, damp, lerp, smoothstep } from "../core/math.ts";
import { mosaic, MOSAIC_MAX, PixelCanvas, wrapText } from "../core/pixel.ts";
import type { Screen } from "../core/screen.ts";
import type { View } from "../render/backdrop.ts";
import {
  COUNTER_H,
  DIRT_X,
  drawBubble,
  drawBust,
  drawCounter,
  drawDiningBack,
  drawDiningTable,
  drawDirt,
  drawHeatBar,
  drawKitchenBack,
  drawPanel,
  drawStar,
  drawVessel,
  drawWindowLife,
  GUEST_X,
  STATION_X,
} from "../render/kitchen.ts";
import { drawSunrise, kitchenWindow, type HouseView } from "../render/pixelHouse.ts";
import type { PostFX } from "../render/postfx.ts";
import { LEVEL } from "./level.ts";
import { Kitchen, type Guest, type GuestKind, type KitchenEvent } from "./kitchen.ts";
import { END } from "./story.ts";
import { COURSES, FINALE, KITCHEN_HINTS, KITCHEN_TITLE, LOOKS, TABLE_LINES } from "./storyKitchen.ts";

type Mode = "intro" | "title" | "card" | "cook" | "served" | "table" | "end";

interface Floater {
  x: number;
  y: number;
  t: number;
  text: string;
  color: string;
}

const LINE_SECONDS = 3;

/** Der Weihnachtsmorgen, in Sekunden ab Aktbeginn. */
const INTRO = { sharp: 1.1, pan0: 0.6, pan1: 4, sun0: 1.6, sun1: 7.6, morning: 5.2, dinner: 7, zoom: 11, end: 12.6 };
const NIGHT = "#05070c";
const MORNING_LIGHT = "#ffeec4";
const TABLE_X = { claudi: -104, kira: -52, ferdi: 0, nina: 52, claus: 104 } as const;
const VOICE: Record<GuestKind, number> = { claudi: 520, kira: 620, nina: 700, claus: 180 };

// Melodien als [Halbtoene ueber C5, Achtel]; -99 = Pause. Beide gemeinfrei.
type Tune = readonly (readonly [number, number])[];
const JINGLE: Tune = [
  [4, 2], [4, 2], [4, 4], [4, 2], [4, 2], [4, 4], [4, 2], [7, 2], [0, 3], [2, 1], [4, 8],
  [5, 2], [5, 2], [5, 3], [5, 1], [5, 2], [4, 2], [4, 2], [4, 1], [4, 1], [4, 2], [2, 2], [2, 2], [4, 2], [2, 4], [7, 4],
  [4, 2], [4, 2], [4, 4], [4, 2], [4, 2], [4, 4], [4, 2], [7, 2], [0, 3], [2, 1], [4, 8],
  [5, 2], [5, 2], [5, 3], [5, 1], [5, 2], [4, 2], [4, 2], [4, 1], [4, 1], [7, 2], [7, 2], [5, 2], [2, 2], [0, 6], [-99, 10],
];
const SILENT_NIGHT: Tune = [
  [7, 3], [9, 1], [7, 2], [4, 6], [7, 3], [9, 1], [7, 2], [4, 6], [14, 4], [14, 2], [11, 6], [12, 4], [12, 2], [7, 6],
  [9, 4], [9, 2], [12, 3], [11, 1], [9, 2], [7, 3], [9, 1], [7, 2], [4, 6], [9, 4], [9, 2], [12, 3], [11, 1], [9, 2], [7, 3], [9, 1], [7, 2], [4, 6],
  [14, 4], [14, 2], [17, 3], [14, 1], [11, 2], [12, 6], [16, 6], [12, 2], [7, 2], [4, 2], [7, 3], [5, 1], [2, 2], [0, 10], [-99, 6],
];
// Grieg, "Morgenstimmung"
const MORNING: Tune = [
  [7, 2], [4, 2], [2, 2], [0, 2], [2, 2], [4, 2], [7, 2], [4, 2], [2, 2], [0, 2], [2, 1], [4, 1], [2, 1], [4, 1],
  [7, 2], [4, 2], [7, 2], [9, 2], [4, 2], [9, 2], [7, 2], [4, 2], [2, 2], [0, 6], [-99, 60],
];

export class Act2 {
  readonly usesPad = false;

  private readonly audio: GameAudio;
  private readonly onBack: () => void;
  private readonly px = new PixelCanvas();
  private readonly back = new PixelCanvas();
  private readonly kitchen = new Kitchen();

  private mode: Mode = "title";
  private modeT = 0;
  private time = 0;
  private course = 0;
  private stars: number[] = [];
  private floaters: Floater[] = [];
  private caption = "";
  private captionT = 0;
  private fade = 1;
  private fadeColor = NIGHT;
  private shake = 0;

  private ferdiX = 0;
  private ferdiTarget = 0;
  private stir = 0;
  /** Finger, der gerade Claus hilft. */
  private helpPointer: number | null = null;

  private tableAt = 0;

  private tune: Tune = JINGLE;
  private tuneAt = 0;
  private tuneWait = 0;

  /** @param lastFrame letztes Bild von Akt 1: dann beginnt der Akt mit dem Sonnenaufgang. */
  constructor(audio: GameAudio, onBack: () => void, private readonly lastFrame?: HTMLCanvasElement) {
    this.audio = audio;
    this.onBack = onBack;
    audio.quiet();

    // Testhilfe: ?akt=2&gang=3 springt direkt in einen Gang, gang=4 an den Tisch,
    // gang=0 zum Sonnenaufgang
    const param = new URLSearchParams(location.search).get("gang");
    const g = Number(param);
    if (lastFrame || param === "0") {
      this.fade = 0;
      this.playTune(MORNING);
      this.setMode("intro");
    }
    if (g >= 1 && g <= 3) this.beginCourse(g - 1);
    else if (g === 4) {
      this.stars = [3, 2, 3];
      this.setMode("table");
    }
  }

  private setMode(m: Mode): void {
    this.fadeColor = NIGHT;
    this.mode = m;
    this.modeT = 0;
    if (m === "table") {
      this.tableAt = 0;
      this.fade = 1;
      this.playTune(SILENT_NIGHT);
    }
  }

  private playTune(t: Tune): void {
    this.tune = t;
    this.tuneAt = 0;
    this.tuneWait = 0.4;
  }

  private beginCourse(i: number): void {
    this.course = i;
    this.kitchen.start(i);
    this.floaters = [];
    this.caption = "";
    this.helpPointer = null;
    this.ferdiX = this.ferdiTarget = 0;
    this.playTune(JINGLE);
    this.setMode("cook");
  }

  // -------------------------------------------------------------------- Ablauf

  update(dt: number, input: Input, _view: View): void {
    this.time += dt;
    this.modeT += dt;
    this.fade = damp(this.fade, 0, 3, dt);
    this.shake = Math.max(0, this.shake - dt * 8);
    this.captionT -= dt;
    for (const f of this.floaters) f.t += dt;
    this.floaters = this.floaters.filter((f) => f.t < 1);

    const taps = input.takeTaps().map((t) => ({ ...this.px.toPixel(t.x, t.y), id: t.id }));
    const pressed = input.consumeAnyPress();
    if (pressed) this.audio.unlock(this.time);

    switch (this.mode) {
      case "intro":
        // Tippen spult vor zum Heranzoomen
        if (pressed && this.modeT > INTRO.sharp && this.modeT < INTRO.zoom) this.modeT = INTRO.zoom;
        if (this.modeT > INTRO.end) {
          this.setMode("title");
          this.fade = 1;
          this.fadeColor = MORNING_LIGHT;
        }
        break;
      case "title":
        if (this.modeT < 0.5 || !pressed) break;
        if (taps.some((t) => t.y > this.px.h - 26)) {
          this.onBack();
          break;
        }
        this.course = 0;
        this.stars = [];
        this.audio.chime();
        this.setMode("card");
        break;
      case "card":
        if (this.modeT > 0.6 && pressed) this.beginCourse(this.course);
        break;
      case "cook":
        this.updateCook(dt, input, taps);
        break;
      case "served":
        if (this.modeT < 1.6 || !pressed) break;
        if (this.course < 2) {
          this.course++;
          this.setMode("card");
        } else this.setMode("table");
        break;
      case "table":
        if (this.modeT > LINE_SECONDS || (pressed && this.modeT > 0.5)) {
          this.tableAt++;
          this.modeT = 0;
          if (this.tableAt >= TABLE_LINES.length) this.setMode("end");
        }
        break;
      case "end":
        if (this.modeT > 3 && pressed) this.setMode("title");
        break;
    }

    this.updateMusic(dt);
  }

  private updateMusic(dt: number): void {
    if (this.mode !== "intro" && this.mode !== "cook" && this.mode !== "table" && this.mode !== "end") return;
    if (this.mode === "cook" && (this.kitchen.breather > 0 || this.kitchen.dark > 0)) return;
    this.tuneWait -= dt;
    if (this.tuneWait > 0) return;
    const [semi, len] = this.tune[this.tuneAt] ?? [-99, 1];
    this.tuneAt = (this.tuneAt + 1) % this.tune.length;
    const quick = this.tune === JINGLE;
    // Je mehr Stress, desto hektischer das Glockengeklimper.
    const eighth = quick ? 0.15 - this.kitchen.stress * 0.0006 : this.tune === MORNING ? 0.17 : 0.3;
    const dur = len * eighth;
    if (semi > -50) this.audio.note(523.25 * 2 ** (semi / 12), Math.min(dur * 0.9, quick ? 0.22 : 1.2), quick ? 0.022 : 0.03);
    this.tuneWait += dur;
  }

  private updateCook(dt: number, input: Input, taps: { x: number; y: number; id: number }[]): void {
    const k = this.kitchen;
    if (this.helpPointer !== null && (!input.isPointerDown(this.helpPointer) || !k.active("claus"))) this.helpPointer = null;

    const cx = Math.floor(this.px.w / 2);
    const c = this.px.h - COUNTER_H;
    for (const t of taps) this.tapCook(t.x - cx, t.y - c, t.id);

    k.update(dt, this.helpPointer !== null);
    for (const e of k.takeEvents()) this.onEvent(e);

    if (this.helpPointer !== null) this.ferdiTarget = 96;
    this.ferdiX = damp(this.ferdiX, this.ferdiTarget, 14, dt);
    this.stir = Math.max(0, this.stir - dt * 2.5);
  }

  /** x relativ zur Bildmitte, y relativ zur Arbeitsplatte. */
  private tapCook(x: number, y: number, id: number): void {
    const k = this.kitchen;
    // Eine Hand haelt schon bei Claus fest - kochen geht dann nicht.
    if (this.helpPointer !== null) return;

    if (y > -13 && y < 15) {
      const d = DIRT_X.findIndex((dx, i) => k.dirt[i] && Math.abs(x - dx) < 17);
      if (d >= 0 && k.tapDirt(d)) return;
    }
    if (y > -70 && y <= -6) {
      if (x > 100 && k.tapGuest("claus")) {
        this.helpPointer = id;
        return;
      }
      for (const kind of ["kira", "nina"] as const) {
        if (Math.abs(x - GUEST_X[kind]) < 17 && k.tapGuest(kind)) return;
      }
    }
    if (y > -32) {
      const s = STATION_X.findIndex((sx) => Math.abs(x - sx) < 38);
      if (s >= 0) {
        this.ferdiTarget = STATION_X[s] as number;
        k.tapStation(s);
      }
    }
  }

  private float(x: number, y: number, text: string, color: string): void {
    this.floaters.push({ x, y, t: 0, text, color });
  }

  private say(text: string, seconds: number): void {
    this.caption = text;
    this.captionT = seconds;
  }

  private onEvent(e: KitchenEvent): void {
    const a = this.audio;
    switch (e.type) {
      case "start":
      case "scrape":
        a.sizzle();
        this.stir = 1;
        break;
      case "early":
        a.knock(150);
        this.float(STATION_X[e.station] as number, -30, KITCHEN_HINTS.early, "#ffd890");
        break;
      case "hit":
        a.slurp();
        this.stir = 1;
        this.float(STATION_X[e.station] as number, -30, KITCHEN_HINTS.hit, "#b8ffb0");
        break;
      case "done":
        a.chime();
        this.stir = 1;
        this.float(STATION_X[e.station] as number, -30, KITCHEN_HINTS.done, "#ffd25a");
        break;
      case "burn":
        a.burn();
        this.shake = 2;
        this.float(STATION_X[e.station] as number, -30, KITCHEN_HINTS.burn, "#ff8a7a");
        break;
      case "arrive":
        a.knock(VOICE[e.kind]);
        break;
      case "happy":
        a.jump();
        break;
      case "annoyed":
        a.knock(VOICE[e.kind] * 0.7);
        break;
      case "wipe":
        a.wipe();
        break;
      case "dark":
        a.powerDown();
        this.say(KITCHEN_HINTS.dark, 2.5);
        break;
      case "breakdown":
        this.helpPointer = null;
        this.ferdiTarget = 0;
        this.say(KITCHEN_HINTS.breakdown, 3);
        break;
      case "served":
        a.chime();
        this.helpPointer = null;
        this.stars[this.course] = this.kitchen.stars;
        this.setMode("served");
        break;
    }
  }

  // ------------------------------------------------------------------ Zeichnen

  render(screen: Screen, _post: PostFX, _input: Input): void {
    const p = this.px;
    p.fit(screen.canvas, screen.dpr);
    if (this.back.fit(screen.canvas, screen.dpr)) drawKitchenBack(this.back);

    if (this.mode === "intro") this.renderIntro(screen);
    else if (this.mode === "table" || this.mode === "end") this.renderTable();
    else this.renderKitchen();

    if (this.fade > 0.02) {
      p.ctx.globalAlpha = this.fade;
      p.rect(0, 0, p.w, p.h, this.fadeColor);
      p.ctx.globalAlpha = 1;
    }
    p.present(screen.ctx);
    if (this.mode === "intro") this.renderHandover(screen);
  }

  /** Pixelhaus, Sonnenaufgang, dann durchs Kuechenfenster hinein. */
  private renderIntro(screen: Screen): void {
    const p = this.px;
    const t = this.modeT;
    // Gleicher Ausschnitt wie am Ende von Akt 1 (rechter Rand, Bodenhoehe), dann zum ganzen Haus schwenken
    const f = p.w / screen.viewW;
    const from = p.w - (LEVEL.endX + 260 - LEVEL.homeX) * f;
    const view: HouseView = {
      x: lerp(from, p.w / 2 + 28 * f, smoothstep(INTRO.pan0, INTRO.pan1, t)),
      y: Math.round(p.h * 0.81),
      k: f / 2,
    };
    const zoom = clamp((t - INTRO.zoom) / (INTRO.end - INTRO.zoom), 0, 1) ** 2;
    const win = kitchenWindow(view);
    const s = 1 + zoom * 13;
    p.ctx.save();
    p.ctx.translate(lerp(win.x, p.w / 2, zoom), lerp(win.y, p.h / 2, zoom));
    p.ctx.scale(s, s);
    p.ctx.translate(-win.x, -win.y);
    drawSunrise(p, view, clamp((t - INTRO.sun0) / (INTRO.sun1 - INTRO.sun0), 0, 1), this.time);
    p.ctx.restore();

    const cx = p.w / 2;
    const out = 1 - clamp((t - INTRO.zoom) / 0.4, 0, 1);
    const show = (at: number): number => clamp((t - at) / 0.7, 0, 1) * out;
    const y = p.h - 27;
    p.ctx.globalAlpha = show(INTRO.morning);
    p.textOutlined(END.morning, cx, y, "#ffd25a", "center", 1.3);
    p.ctx.globalAlpha = show(INTRO.dinner);
    p.textOutlined(END.dinner, cx, y + 14, "#ffffff", "center");
    p.ctx.globalAlpha = smoothstep(0.55, 1, zoom);
    p.rect(0, 0, p.w, p.h, MORNING_LIGHT);
    p.ctx.globalAlpha = 1;
  }

  /** Blendet das verpixelte Schlussbild von Akt 1 ins Pixelhaus ueber. */
  private renderHandover(screen: Screen): void {
    const t = this.modeT / INTRO.sharp;
    if (t >= 1) return;
    const ctx = screen.ctx;
    if (this.lastFrame) {
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.globalAlpha = 1 - smoothstep(0, 0.5, t);
      ctx.drawImage(this.lastFrame, 0, 0, ctx.canvas.width, ctx.canvas.height);
      ctx.restore();
    }
    mosaic(ctx, (1 - smoothstep(0.35, 1, t)) * MOSAIC_MAX * screen.dpr * screen.scale);
  }

  private renderKitchen(): void {
    const p = this.px;
    const k = this.kitchen;
    const cx = Math.floor(p.w / 2);
    const c = p.h - COUNTER_H;
    const cooking = this.mode === "cook" || this.mode === "served";

    p.ctx.save();
    if (this.shake > 0.3) p.ctx.translate(Math.round((Math.random() - 0.5) * this.shake * 2), 0);
    p.ctx.drawImage(this.back.canvas, 0, 0, p.w, p.h);
    drawWindowLife(p, cx, c, this.time, 0.2 + this.course * 0.35); // mit jedem Gang wird es heller

    if (cooking) for (const g of k.guests) this.drawGuest(g, cx, c);
    // Auf dem Titel steht er neben dem Text
    drawBust(p, cx + (this.mode === "title" ? 92 : this.ferdiX), c, LOOKS.ferdi, {
      time: this.time,
      stir: k.breather > 0 ? undefined : this.stir > 0 ? 0.5 + Math.sin(this.time * 22) * 0.5 : 0,
      eyesClosed: k.breather > 0,
      happy: this.mode === "served",
      angry: cooking && k.stress > 70 && k.breather <= 0,
      seed: 3,
    });

    drawCounter(p);
    if (cooking) this.drawStations(cx, c);
    p.ctx.restore();

    if (cooking && k.dark > 0) {
      p.ctx.globalAlpha = 0.62;
      p.rect(0, 0, p.w, p.h, "#070a1c");
      p.ctx.globalAlpha = 1;
    }
    // Sprechblasen, Anzeigen und schwebender Text bleiben auch im Dunkeln lesbar
    if (this.mode === "cook") {
      for (const g of k.guests) this.drawGuestUi(g, cx, c);
      this.drawHud(cx);
    }
    for (const f of this.floaters) p.textOutlined(f.text, cx + f.x, c + f.y - f.t * 14, f.color, "center");

    if (this.mode === "title") this.drawTitleCard(cx);
    if (this.mode === "card") this.drawCourseCard(cx);
    if (this.mode === "served") this.drawServedCard(cx);
  }

  private drawGuest(g: Guest, cx: number, c: number): void {
    const inT = g.phase === "active" ? clamp(g.t / 0.25, 0, 1) : clamp((1.3 - g.t) / 0.3, 0, 1);
    drawBust(this.px, cx + GUEST_X[g.kind], c + Math.round((1 - inT) * 66), LOOKS[g.kind], {
      time: this.time,
      talking: g.phase === "active" && g.t < 2.2,
      angry: g.phase === "active" && g.t > 6,
      happy: g.phase === "leaving" && g.line !== "",
      seed: g.kind.length + GUEST_X[g.kind],
    });
  }

  private drawGuestUi(g: Guest, cx: number, c: number): void {
    const p = this.px;
    const x = cx + GUEST_X[g.kind];
    // Jede Person hat ihren Streifen, damit sich die Blasen nicht verdecken
    const half = g.kind === "claudi" || g.kind === "claus" ? 42 : 39;
    const mid = g.kind === "claudi" ? cx - 121 : g.kind === "claus" ? cx + 121 : x;
    if (g.t > 0.15) drawBubble(p, x, c - 68, g.line, 68, g.kind === "claus" ? 0 : Math.max(2, mid - half), Math.min(p.w - 2, mid + half));
    if (g.kind === "claus" && g.phase === "active") {
      p.rect(x - 16, c - 14, 32, 7, "#1a1220");
      p.rect(x - 15, c - 13, 30, 5, "#5a4a58");
      p.rect(x - 15, c - 13, 30 * g.help, 5, "#ffd25a");
      if (Math.floor(this.time * 3) % 2 === 0 || g.help > 0) p.textOutlined(KITCHEN_HINTS.hold, x, c - 26, "#ffd25a", "center");
    }
  }

  private drawStations(cx: number, c: number): void {
    const p = this.px;
    const k = this.kitchen;
    const parts = COURSES[this.course]?.parts ?? [];

    k.stations.forEach((s, i) => {
      const part = parts[i];
      if (!part) return;
      const x = cx + (STATION_X[i] as number);
      const hot = k.active("kira")?.station === i ? 2 : k.active("nina")?.station === i ? -1 : 1;
      drawVessel(p, part.vessel, x, c, part.color, s.state, hot, this.time + i * 3);

      p.text(part.name, x, c + 13, "#f0dcc8", "center");
      drawHeatBar(p, x, c + 24, 66, s.heat, k.level.g0, k.level.g1, s.state === "cooking");
      if (s.state === "cooking" && hot !== 1) {
        // Pfeil zeigt, in welche Richtung die Schwestern drehen
        const dir = hot > 0 ? 1 : -1;
        const o = (Math.floor(this.time * 8) % 3) * dir;
        for (let n = 0; n < 3; n++) p.rect(x + 37 * dir + n * dir + o, c + 24 + n, 1, 7 - n * 2, hot > 0 ? "#ff8a5a" : "#8ac0ff");
      }

      const blink = Math.floor(this.time * 5) % 2 === 0;
      const y = c + 36;
      if (s.state === "idle") p.text(KITCHEN_HINTS.putIn, x, y, blink ? "#ffd25a" : "#a8904a", "center");
      else if (s.state === "burnt") p.text(KITCHEN_HINTS.scrape, x, y, blink ? "#ff8a7a" : "#a85a50", "center");
      else if (s.state === "done") p.text(KITCHEN_HINTS.done, x, y, "#b8ffb0", "center");
      else if (k.isGreen(s)) p.text(k.stepsOf(i)[s.step] ?? "", x, y, blink ? "#ffffff" : "#b8ffb0", "center");
      else {
        const n = k.stepsOf(i).length;
        for (let j = 0; j < n; j++) p.rect(x - n * 4 + j * 8 + 1, y + 2, 5, 4, j < s.step ? "#ffd25a" : "#6a5468");
      }
    });

    const claudi = k.active("claudi") !== undefined;
    k.dirt.forEach((d, i) => {
      if (d) drawDirt(p, cx + (DIRT_X[i] as number), c + 2, i, claudi, this.time);
    });
  }

  private drawHud(cx: number): void {
    const p = this.px;
    const k = this.kitchen;
    p.rect(0, 0, p.w, 14, "#1a1220");
    p.text(KITCHEN_HINTS.stress, cx - 136, 4, "#c8b0b8");
    const w = 60;
    p.rect(cx - 96, 4, w, 6, "#4a3a4c");
    const col = k.stress > 70 ? "#ff5f52" : k.stress > 40 ? "#ffb454" : "#69d18a";
    p.rect(cx - 96, 4, (w * k.stress) / 100, 6, col);
    p.text(COURSES[this.course]?.kind ?? "", cx + 136, 4, "#ffd25a", "right");
    if (this.captionT > 0) p.text(this.caption, cx + 22, 4, "#ffffff", "center");
  }

  // -------------------------------------------------------------------- Karten

  private dim(a: number): void {
    this.px.ctx.globalAlpha = a;
    this.px.rect(0, 0, this.px.w, this.px.h, "#0c0814");
    this.px.ctx.globalAlpha = 1;
  }

  private tapHint(text: string, y: number, after = 0.6, color = "#ffffff"): void {
    if (this.modeT > after && Math.floor(this.time * 2) % 3 !== 0) this.px.text(text, Math.floor(this.px.w / 2), y, color, "center");
  }

  private drawTitleCard(cx: number): void {
    const p = this.px;
    this.dim(0.62);
    const y = Math.floor(p.h * 0.2);
    p.textOutlined(KITCHEN_TITLE.act, cx, y, "#ffb454", "center");
    p.textOutlined(KITCHEN_TITLE.name, cx, y + 16, "#fff4dc", "center", 3);
    p.textOutlined(KITCHEN_TITLE.line, cx, y + 52, "#e0d0c8", "center");
    this.tapHint(KITCHEN_TITLE.start, y + 76, 0.5);
    p.text(KITCHEN_TITLE.back, cx, p.h - 16, "#a898a4", "center");
  }

  private drawCourseCard(cx: number): void {
    const p = this.px;
    const course = COURSES[this.course];
    if (!course) return;
    this.dim(0.55);
    const w = 236;
    const tips = course.tips.map((t) => wrapText(t, w - 30));
    const h = 52 + tips.reduce((a, l) => a + l.length * 10 + 3, 0) + 14;
    const y = Math.floor((p.h - h) / 2);
    drawPanel(p, cx - w / 2, y, w, h);
    p.text(`GANG ${this.course + 1}: ${course.kind}`, cx, y + 9, "#ffb454", "center");
    p.text(course.name, cx, y + 23, "#fff4dc", "center");
    p.rect(cx - 40, y + 37, 80, 1, "#d9a441");
    let ty = y + 45;
    for (const lines of tips) {
      p.rect(cx - w / 2 + 11, ty + 3, 3, 3, "#d9a441");
      lines.forEach((l, i) => p.text(l, cx - w / 2 + 20, ty + i * 10, "#d8c8c8"));
      ty += lines.length * 10 + 3;
    }
    this.tapHint(KITCHEN_TITLE.start, y + h - 13);
  }

  private drawServedCard(cx: number): void {
    const p = this.px;
    if (this.modeT < 0.7) return;
    this.dim(0.4);
    const y = Math.floor(p.h / 2) - 36;
    drawPanel(p, cx - 105, y, 210, 72);
    p.text(KITCHEN_HINTS.served, cx, y + 9, "#ffb454", "center");
    p.text(COURSES[this.course]?.name ?? "", cx, y + 22, "#fff4dc", "center");
    const got = this.stars[this.course] ?? 1;
    for (let i = 0; i < 3; i++) if (this.modeT > 0.9 + i * 0.2) drawStar(p, cx - 18 + i * 18, y + 43, i < got);
    this.tapHint(KITCHEN_HINTS.next, y + 57, 1.6);
  }

  private renderTable(): void {
    const p = this.px;
    const cx = Math.floor(p.w / 2);
    const c = p.h - 50;
    const total = this.stars.reduce((a, b) => a + b, 0);
    const line = this.mode === "table" ? TABLE_LINES[this.tableAt] : undefined;

    drawDiningBack(p, this.time);
    for (const who of ["claudi", "kira", "ferdi", "nina", "claus"] as const) {
      const look = who === "ferdi" ? { ...LOOKS.ferdi, apron: undefined } : LOOKS[who];
      drawBust(p, cx + TABLE_X[who], c, look, {
        time: this.time,
        talking: line?.who === who && this.modeT < 1.8,
        happy: line?.who !== who,
        seed: TABLE_X[who],
      });
    }
    drawDiningTable(p, this.time, total <= 5);

    if (line && this.modeT > 0.2) drawBubble(p, cx + TABLE_X[line.who], c - 68 - (LOOKS[line.who].tall ?? 0), line.text, 104);
    if (this.mode !== "end") return;

    const show = clamp(this.modeT / 0.8, 0, 1);
    p.ctx.globalAlpha = show;
    drawPanel(p, cx - 126, 8, 252, 50);
    p.text(FINALE.small, cx, 13, "#ffb454", "center");
    p.text(FINALE.line, cx, 24, "#fff4dc", "center");
    p.text(FINALE.verdicts[total >= 8 ? 2 : total >= 6 ? 1 : 0] ?? "", cx - 116, 41, "#d8c8c8");
    for (let i = 0; i < 9; i++) drawStar(p, cx + 20 + i * 12, 45, i < total);
    p.ctx.globalAlpha = 1;
    this.tapHint(FINALE.again, p.h - 14, 3, "#5a3a40");
  }
}
