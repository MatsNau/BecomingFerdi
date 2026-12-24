import { approach, clamp } from "../core/math.ts";
import { COURSES, FAMILY_LINES } from "./storyKitchen.ts";

/**
 * Die reine Spiellogik der Kueche - ohne Zeichnen, ohne Browser. So laesst sich
 * die Balance automatisch durchspielen (art/tools/kueche_test.ts).
 */

export type GuestKind = "claudi" | "kira" | "nina" | "claus";
export type StationState = "idle" | "cooking" | "pause" | "burnt" | "done";

export interface Station {
  state: StationState;
  step: number;
  heat: number;
  t: number;
}

export interface Guest {
  kind: GuestKind;
  phase: "active" | "leaving";
  t: number;
  /** Station, an der Kira oder Nina herumdreht. */
  station: number;
  line: string;
  /** Claus: wie lange Ferdi schon mit anfasst, 0..1. */
  help: number;
}

export type KitchenEvent =
  | { type: "start" | "early" | "hit" | "done" | "burn" | "scrape"; station: number }
  | { type: "arrive" | "happy" | "annoyed"; kind: GuestKind }
  | { type: "wipe"; spot: number }
  | { type: "dark" | "breakdown" | "served" };

interface Level {
  /** Sekunden von roh bis verbrannt. */
  dur: number;
  g0: number;
  g1: number;
  maxGuests: number;
  gap: number;
  order: readonly GuestKind[];
}

export const LEVELS: readonly Level[] = [
  { dur: 8.5, g0: 0.55, g1: 0.82, maxGuests: 1, gap: 2.6, order: ["claudi", "kira", "nina"] },
  { dur: 8, g0: 0.56, g1: 0.81, maxGuests: 2, gap: 2.6, order: ["claus", "kira", "claudi", "nina"] },
  { dur: 7.2, g0: 0.58, g1: 0.81, maxGuests: 3, gap: 1.8, order: ["nina", "claus", "kira", "claudi"] },
];

export const DIRT_SPOTS = 4;
const HELP_SECONDS = 1.3;
const LEAVE_SECONDS = 1.3;
const PATIENCE: Record<GuestKind, number> = { claudi: 12, kira: 10, nina: 10, claus: 9 };
const BREATHER_SECONDS = 3;
const DARK_SECONDS = 4;

export class Kitchen {
  course = 0;
  stations: Station[] = [];
  dirt: boolean[] = [];
  guests: Guest[] = [];
  stress = 0;
  breather = 0;
  dark = 0;
  served = false;
  time = 0;

  burns = 0;
  breakdowns = 0;
  missed = 0;

  private events: KitchenEvent[] = [];
  private nextGuestIn = 0;
  private orderAt = 0;
  private lineAt = 0;

  constructor() {
    this.start(0);
  }

  get level(): Level {
    return LEVELS[this.course] as Level;
  }

  /** 1 bis 3 Sterne. Null gibt es nicht - es ist Weihnachten. */
  get stars(): number {
    const p = this.burns + this.breakdowns * 1.5 + this.missed * 0.75;
    return p <= 2 ? 3 : p <= 5 ? 2 : 1;
  }

  start(course: number): void {
    this.course = course;
    this.stations = [0, 1, 2].map(() => ({ state: "idle", step: 0, heat: 0, t: 0 }));
    this.dirt = new Array<boolean>(DIRT_SPOTS).fill(false);
    this.guests = [];
    this.stress = 0;
    this.breather = 0;
    this.dark = 0;
    this.served = false;
    this.time = 0;
    this.burns = this.breakdowns = this.missed = 0;
    this.events = [];
    this.nextGuestIn = 4.5;
    this.orderAt = 0;
  }

  takeEvents(): KitchenEvent[] {
    const e = this.events;
    this.events = [];
    return e;
  }

  stepsOf(i: number): readonly string[] {
    return COURSES[this.course]?.parts[i]?.steps ?? [];
  }

  isGreen(s: Station): boolean {
    return s.state === "cooking" && s.heat >= this.level.g0 && s.heat <= this.level.g1;
  }

  guest(kind: GuestKind): Guest | undefined {
    return this.guests.find((g) => g.kind === kind);
  }

  active(kind: GuestKind): Guest | undefined {
    return this.guests.find((g) => g.kind === kind && g.phase === "active");
  }

  // ------------------------------------------------------------------ Eingaben

  tapStation(i: number): void {
    const s = this.stations[i];
    if (!s || this.breather > 0 || this.served) return;
    if (s.state === "idle") {
      s.state = "cooking";
      s.heat = 0;
      this.events.push({ type: "start", station: i });
    } else if (s.state === "burnt") {
      s.state = "cooking";
      s.heat = 0;
      this.events.push({ type: "scrape", station: i });
    } else if (s.state === "cooking") {
      if (s.heat < this.level.g0) {
        this.stress += 1.5;
        this.events.push({ type: "early", station: i });
        return;
      }
      s.step++;
      s.heat = 0;
      s.t = 0;
      this.stress -= 5;
      const last = s.step >= this.stepsOf(i).length;
      s.state = last ? "done" : "pause";
      this.events.push({ type: last ? "done" : "hit", station: i });
      if (Math.random() < 0.45) this.addDirt();
      if (this.stations.every((x) => x.state === "done")) {
        this.served = true;
        this.guests = [];
        this.dark = 0;
        this.events.push({ type: "served" });
      }
    }
  }

  tapDirt(i: number): boolean {
    if (!this.dirt[i] || this.breather > 0) return false;
    this.dirt[i] = false;
    this.events.push({ type: "wipe", spot: i });
    const c = this.active("claudi");
    if (c && !this.dirt.some(Boolean)) this.leave(c, true);
    return true;
  }

  /** Kira und Nina lassen sich mit einem Tipp hinauskomplimentieren. */
  tapGuest(kind: GuestKind): boolean {
    const g = this.active(kind);
    if (!g || this.breather > 0) return false;
    if (kind === "kira" || kind === "nina") this.leave(g, true);
    return true;
  }

  // -------------------------------------------------------------------- Ablauf

  update(dt: number, helpingClaus: boolean): void {
    if (this.served) return;
    this.time += dt;
    this.dark = Math.max(0, this.dark - dt);

    for (const g of this.guests) g.t += dt;
    this.guests = this.guests.filter((g) => g.phase === "active" || g.t < LEAVE_SECONDS);

    if (this.breather > 0) {
      this.breather = Math.max(0, this.breather - dt);
      this.stress = approach(this.stress, 30, dt * 30);
      return;
    }

    this.updateStations(dt);
    this.updateGuests(dt, helpingClaus);

    const nagging = this.guests.filter((g) => g.phase === "active").length;
    this.stress = clamp(this.stress + (nagging > 0 ? nagging * 1.5 : -2) * dt, 0, 100);
    if (this.stress >= 100) this.breakdown();
  }

  private updateStations(dt: number): void {
    const kira = this.active("kira");
    const nina = this.active("nina");
    this.stations.forEach((s, i) => {
      s.t += dt;
      if (s.state === "pause" && s.t > 0.5) s.state = "cooking";
      if (s.state !== "cooking") return;
      let rate = 1;
      if (this.dark > 0) rate = 0.5;
      if (kira?.station === i) rate = 1.8;
      if (nina?.station === i) rate = -0.5;
      s.heat = clamp(s.heat + (rate * dt) / this.level.dur, 0, 1);
      if (s.heat >= 1) {
        s.state = "burnt";
        s.t = 0;
        this.burns++;
        this.stress += 14;
        this.addDirt();
        this.events.push({ type: "burn", station: i });
      }
    });
  }

  private updateGuests(dt: number, helpingClaus: boolean): void {
    for (const g of this.guests) {
      if (g.phase !== "active") continue;
      if (g.kind === "claus") {
        g.help = clamp(g.help + (helpingClaus ? dt / HELP_SECONDS : -dt * 0.4), 0, 1);
        if (g.help >= 1) {
          this.leave(g, true);
          continue;
        }
      }
      // Wer gerade mit anfasst, verliert nicht in letzter Sekunde die Geduld.
      if (g.t > PATIENCE[g.kind] && !(g.kind === "claus" && helpingClaus)) this.leave(g, false);
    }

    this.nextGuestIn -= dt;
    const active = this.guests.filter((g) => g.phase === "active").length;
    if (this.nextGuestIn <= 0 && active < this.level.maxGuests) this.arrive();
  }

  private arrive(): void {
    const order = this.level.order;
    for (let n = 0; n < order.length; n++) {
      const kind = order[this.orderAt % order.length] as GuestKind;
      this.orderAt++;
      if (this.guest(kind)) continue;

      let station = -1;
      if (kind === "kira" || kind === "nina") {
        // Kira steht zwischen Station 0 und 1, Nina zwischen 1 und 2.
        const other = this.active(kind === "kira" ? "nina" : "kira")?.station;
        const reach = (kind === "kira" ? [0, 1] : [1, 2]).filter(
          (i) => i !== other && this.stations[i]?.state === "cooking",
        );
        if (reach.length === 0) continue;
        station = reach[Math.floor(Math.random() * reach.length)] as number;
      }
      if (kind === "claudi") while (this.dirt.filter(Boolean).length < 3) this.addDirt();

      const lines = FAMILY_LINES[kind].ask;
      this.guests.push({
        kind,
        phase: "active",
        t: 0,
        station,
        line: lines[this.lineAt++ % lines.length] ?? "",
        help: 0,
      });
      this.nextGuestIn = this.level.gap;
      this.events.push({ type: "arrive", kind });
      return;
    }
    this.nextGuestIn = 0.8;
  }

  private leave(g: Guest, happy: boolean): void {
    const lines = FAMILY_LINES[g.kind][happy ? "happy" : "annoyed"];
    g.phase = "leaving";
    g.t = 0;
    g.line = lines[this.lineAt++ % lines.length] ?? "";
    this.nextGuestIn = Math.max(this.nextGuestIn, this.level.gap);
    this.events.push({ type: happy ? "happy" : "annoyed", kind: g.kind });
    if (happy) {
      this.stress -= 6;
      return;
    }
    this.missed++;
    this.stress += 10;
    if (g.kind === "claus") {
      this.dark = DARK_SECONDS;
      this.events.push({ type: "dark" });
    }
  }

  private breakdown(): void {
    this.breakdowns++;
    this.breather = BREATHER_SECONDS;
    this.guests = [];
    this.nextGuestIn = 4;
    this.events.push({ type: "breakdown" });
  }

  private addDirt(): void {
    const free = this.dirt.flatMap((d, i) => (d ? [] : [i]));
    if (free.length) this.dirt[free[Math.floor(Math.random() * free.length)] as number] = true;
  }
}
