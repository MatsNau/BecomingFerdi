import type { GameAudio } from "../core/audio.ts";
import type { Input } from "../core/input.ts";
import { mosaic, MOSAIC_MAX } from "../core/pixel.ts";
import type { Screen } from "../core/screen.ts";
import { clamp, damp, lerp, makeNoise1D, smoothstep } from "../core/math.ts";
import { drawFarLayers, drawForeground, drawGround, drawMist, drawSky, type View } from "../render/backdrop.ts";
import { drawFerdi, type FerdiPose } from "../render/ferdi.ts";
import { drawFerdiSprite, spritesReady } from "../render/ferdiSprite.ts";
import {
  drawAlertEdge,
  drawCaption,
  drawDrunkMeter,
  drawOrderRing,
  drawPrompt,
  drawTitle,
} from "../render/hud.ts";
import type { PostFX } from "../render/postfx.ts";
import {
  drawBagger,
  drawBale,
  drawBoat,
  drawBush,
  drawBusstop,
  drawCow,
  drawDoner,
  drawFence,
  drawGarageGate,
  drawGarageInside,
  drawHome,
  drawLamp,
  drawPole,
  drawSign,
  drawTent,
  drawTrough,
} from "../render/props.ts";
import { Herd } from "./cows.ts";
import { BOAT, BOAT_END, BOAT_START, groundY, inLake, LEVEL, PROPS, tentIntensity, warmthAt } from "./level.ts";
import { HALF_W, HEIGHT, Player, RUN_SPEED } from "./player.ts";
import { BEATS, END, HINTS } from "./story.ts";

type Mode = "title" | "play" | "stampede" | "sinking" | "arriving" | "dissolve";

const BOAT_SPEED = 95;

/** Garage, in Sekunden: hineingehen, Tor zu, kurz stehen lassen. */
const ENTER = { walk: 0.8, close: 1, hold: 0.9 };
const DISSOLVE_SECONDS = 0.9;

const START_DRUNK = 0.85;
const DONER_DRUNK = 0.26;
const ORDER_SECONDS = 1.4;

const camNoise = makeNoise1D(1234);

export class Act1 {
  /** Ab der Garage laeuft Ferdi von allein. */
  get usesPad(): boolean {
    return this.mode !== "arriving" && this.mode !== "dissolve";
  }

  private readonly player = new Player();
  private readonly herd = new Herd();

  private mode: Mode = "title";
  private modeT = 0;
  private time = 0;

  private camX = 0;
  private camY = 0;

  private airT = 0;
  private gait = 0;

  private caption = "";
  private captionT = 0;
  private captionDur = 0;
  private firedBeats = new Set<number>();

  private orderProgress = 0;
  private donerTaken = false;
  private donerMissed = false;
  private eatFrom = START_DRUNK;

  private fade = 1;
  private flash = 0;
  private shake = 0;
  private frightHinted = false;

  private boatState: "wait" | "go" | "moored" = "wait";
  private boatV = 0;
  private lakeFails = 0;

  /** Garagentor 0..1 und Sekunden, seit Ferdi davor steht. */
  private gate = 0;
  private enterT = 0;
  private inGarage = false;
  private finished = false;

  constructor(
    private readonly audio: GameAudio,
    /** Heimweg geschafft - weiter mit Akt 2. */
    private readonly onDone: () => void,
  ) {
    this.reset();
  }

  reset(): void {
    this.player.reset(LEVEL.startX);
    this.player.drunk = START_DRUNK;
    this.herd.reset();
    this.herd.scares = 0;
    this.mode = "title";
    this.modeT = 0;
    this.camX = LEVEL.startX - 420;
    this.camY = groundY(LEVEL.startX) - 340;
    this.caption = "";
    this.captionT = 0;
    this.firedBeats.clear();
    this.orderProgress = 0;
    this.donerTaken = false;
    this.donerMissed = false;
    this.fade = 1;
    this.flash = 0;
    this.shake = 0;
    this.frightHinted = false;
    this.lakeFails = 0;
    this.gate = 0;
    this.enterT = 0;
    this.inGarage = false;
    this.resetBoat();

    // Testhilfe: ?x=2300 startet direkt im Spiel an dieser Stelle (fuer Screenshots/Tests)
    const dbgX = Number(new URLSearchParams(location.search).get("x"));
    if (dbgX) {
      this.player.reset(dbgX);
      this.mode = "play";
      this.camX = dbgX - 420;
      this.camY = groundY(dbgX) - 340;
      this.fade = 0;
    }
  }

  private say(text: string, seconds = 3.5): void {
    this.caption = text;
    this.captionDur = seconds;
    this.captionT = 0;
  }

  /** Untergrenze fuer den Restrausch - der Döner und der Schreck senken sie. */
  private get drunkFloor(): number {
    if (this.donerTaken) return 0.06;
    if (this.herd.scares >= 4) return 0.2;
    if (this.herd.scares >= 2) return 0.3;
    return 0.42;
  }

  update(dt: number, input: Input, view: View): void {
    this.time += dt;
    this.modeT += dt;
    input.setTime(this.time);

    this.captionT += dt;
    this.flash = Math.max(0, this.flash - dt * 2.6);
    this.shake = Math.max(0, this.shake - dt * 3.2);

    switch (this.mode) {
      case "title":
        this.fade = damp(this.fade, 0.0, 2.2, dt);
        if (this.modeT > 0.6 && input.consumeAnyPress()) {
          this.audio.unlock(this.time);
          this.mode = "play";
          this.modeT = 0;
          const first = BEATS[0];
          if (first) this.say(first.text, first.seconds ?? 3.5);
          this.firedBeats.add(0);
        }
        break;

      case "play":
        this.updatePlay(dt, input);
        break;

      case "stampede":
        this.updateStampede(dt);
        break;

      case "sinking":
        this.updateSinking(dt);
        break;

      case "arriving":
        this.updateArriving(dt, input);
        break;

      case "dissolve":
        input.consumeAnyPress();
        if (this.modeT > DISSOLVE_SECONDS && !this.finished) {
          this.finished = true;
          this.onDone();
        }
        break;
    }

    this.updateCamera(dt, view);
    this.audio.update(dt, this.time, tentIntensity(this.player.x) * 0.9, this.fieldWind());
  }

  private fieldWind(): number {
    return clamp((this.player.x - 1900) / 900, 0, 1);
  }

  // ------------------------------------------------------------------ Spielen

  private updatePlay(dt: number, input: Input): void {
    const p = this.player;
    this.fade = damp(this.fade, 0, 2.4, dt);

    // Frische Luft ernuechtert langsam.
    p.drunk = Math.max(this.drunkFloor, p.drunk - dt * 0.006);

    if (p.state === "eating") {
      const t = clamp(p.stateT / 1.9, 0, 1);
      p.drunk = lerp(this.eatFrom, DONER_DRUNK, t * t * (3 - 2 * t));
      if (p.stateT >= 1.9) {
        p.state = "normal";
        p.stateT = 0;
        this.audio.chime();
        this.say(HINTS.donerDone, 3.2);
      }
    }

    this.updateBoat(dt);
    p.update(dt, this.time, input);

    if (inLake(p.x) && p.y > LEVEL.lake.waterY + 10) {
      this.startSinking();
      return;
    }

    if (p.stepped) this.audio.step(p.speedRatio);
    if (p.justLanded > 0) {
      this.audio.land(p.justLanded);
      this.shake = Math.max(this.shake, p.justLanded * 2.4);
    }
    if (p.justSplashed) {
      this.audio.splash();
      this.say(HINTS.ditch, 2.6);
    }

    this.updateDoner(dt);
    this.updateBeats();

    // Die Kuehe hoeren erst zu, wenn er in ihre Naehe kommt.
    if (p.x > LEVEL.pastureIn - 500 && p.x < LEVEL.pastureOut + 300) {
      const result = this.herd.update(dt, this.time, p.x, p.noiseLevel, this.audio);
      if (result === "startled") this.startStampede();
    }

    if (p.x >= LEVEL.doorX - 120) {
      this.mode = "arriving";
      this.modeT = 0;
      p.state = "auto";
      p.autoDir = 1;
      this.gate = 0.23; // so weit steht das gemalte Tor schon offen
      this.audio.door();
      this.say(END.home, 4);
    }
  }

  private updateDoner(dt: number): void {
    const p = this.player;
    if (this.donerTaken || this.donerMissed || p.state === "eating") return;

    const zone = LEVEL.donerZone;
    const inZone = p.x > zone.x0 && p.x < zone.x1;

    if (inZone && p.grounded && Math.abs(p.vx) < 28) {
      this.orderProgress += dt / ORDER_SECONDS;
      if (this.orderProgress >= 1) {
        this.donerTaken = true;
        this.orderProgress = 0; // sonst bleibt der volle Ring ueber Ferdi stehen
        this.eatFrom = p.drunk;
        p.state = "eating";
        p.stateT = 0;
        p.vx = 0;
        this.audio.chomp();
      }
    } else if (inZone) {
      this.orderProgress = Math.max(0, this.orderProgress - dt * 1.1);
    } else {
      this.orderProgress = 0;
      if (p.x > zone.x1 + 110) {
        this.donerMissed = true;
        this.say(HINTS.donerMissed, 2.8);
      }
    }
  }

  private updateBeats(): void {
    const x = this.player.x;
    for (let i = 0; i < BEATS.length; i++) {
      if (this.firedBeats.has(i)) continue;
      const b = BEATS[i];
      if (!b || x < b.x) continue;
      this.firedBeats.add(i);
      this.say(b.text, b.seconds ?? 3.5);
    }
    // Der Kuh-Hinweis kommt direkt hinter dem Ortsschild der Weide.
    if (x > LEVEL.pastureIn + 40 && !this.firedBeats.has(-1)) {
      this.firedBeats.add(-1);
      this.say(HINTS.cows, 5);
    }
    // Oben auf dem Huegel sieht man den See - jetzt erklaeren, wie man rueberkommt.
    if (x > LEVEL.hill.top0 - 30 && !this.firedBeats.has(-2)) {
      this.firedBeats.add(-2);
      this.say(HINTS.lake, 5);
    }
  }

  // ------------------------------------------------------------------ Baggersee

  private resetBoat(): void {
    BOAT.x = BOAT_START;
    this.boatState = "wait";
    this.boatV = 0;
  }

  /** Das Boot faehrt los, sobald Ferdi drauf steht, und nimmt ihn mit ans andere Ufer. */
  private updateBoat(dt: number): void {
    const p = this.player;
    const onBoat =
      p.grounded && Math.abs(p.y - BOAT.y) < 1.5 && p.x + HALF_W > BOAT.x && p.x - HALF_W < BOAT.x + BOAT.w;
    if (this.boatState === "wait" && onBoat) {
      this.boatState = "go";
      this.say(HINTS.boat, 2);
    }
    if (this.boatState !== "go") return;
    this.boatV = Math.min(BOAT_SPEED, this.boatV + 70 * dt);
    let dx = this.boatV * dt;
    if (BOAT.x + dx >= BOAT_END) {
      dx = BOAT_END - BOAT.x;
      this.boatState = "moored";
      this.boatV = 0;
    }
    BOAT.x += dx;
    if (onBoat) p.x += dx;
  }

  private startSinking(): void {
    this.mode = "sinking";
    this.modeT = 0;
    this.lakeFails++;
    this.player.state = "down";
    this.player.stateT = 0;
    this.player.vx *= 0.3;
    this.audio.splash();
    this.shake = 4;
  }

  private updateSinking(dt: number): void {
    const p = this.player;
    p.update(dt, this.time, IDLE_INPUT);
    p.vy = Math.min(p.vy, 140); // Wasser bremst
    if (this.modeT > 0.8) this.fade = damp(this.fade, 1, 4.5, dt);
    if (this.modeT > 1.7) {
      p.reset(LEVEL.lakeRespawnX);
      this.resetBoat();
      this.mode = "play";
      this.modeT = 0;
      this.say(this.lakeFails >= 2 ? HINTS.lakeFailAgain : HINTS.lakeFail, 3.2);
    }
  }

  private startStampede(): void {
    this.mode = "stampede";
    this.modeT = 0;
    this.player.state = "down";
    this.player.stateT = 0;
    this.player.vx = 0;
    this.flash = 1;
    this.shake = 9;
    this.say(this.herd.scares > 1 ? HINTS.stampedeAgain : HINTS.stampede, 2.4);
  }

  private updateStampede(dt: number): void {
    const p = this.player;
    p.update(dt, this.time, IDLE_INPUT);
    this.herd.update(dt, this.time, p.x, 0, this.audio);
    this.shake = Math.max(this.shake, (1 - clamp(this.modeT / 0.9, 0, 1)) * 6);

    if (this.modeT > 1.15) this.fade = damp(this.fade, 1, 4.5, dt);
    if (this.modeT > 2.0) {
      const scares = this.herd.scares;
      this.herd.reset();
      this.herd.scares = scares;
      p.reset(LEVEL.checkpointX);
      p.drunk = Math.max(this.drunkFloor, p.drunk);
      this.mode = "play";
      this.modeT = 0;
      if (scares >= 2 && !this.frightHinted) {
        this.frightHinted = true;
        this.say(HINTS.soberedByFright, 3.6);
      } else {
        this.say(HINTS.cows, 3.4);
      }
    }
  }

  private updateArriving(dt: number, input: Input): void {
    const p = this.player;
    p.drunk = Math.max(0.05, p.drunk - dt * 0.05);

    if (this.enterT === 0) this.gate = Math.min(1, this.gate + dt / 0.9);
    if (p.x >= LEVEL.doorX) this.inGarage = true;
    if (this.inGarage) {
      p.autoDir = 0;
      if (this.enterT > 0 || this.gate >= 1) {
        const before = this.enterT;
        this.enterT += dt;
        if (before < ENTER.walk && this.enterT >= ENTER.walk) this.audio.door();
        this.gate = Math.max(0.001, 1 - smoothstep(ENTER.walk, ENTER.walk + ENTER.close, this.enterT));
      }
    }
    if (this.enterT > ENTER.walk + ENTER.close + ENTER.hold) {
      this.mode = "dissolve";
      this.modeT = 0;
    }
    p.update(dt, this.time, IDLE_INPUT);
    if (this.inGarage) {
      // Der Restrausch wuerde ihn sonst wieder hinaustreiben
      p.x = LEVEL.doorX;
      p.vx = 0;
    }
    if (p.stepped) this.audio.step(0.3);
    input.consumeAnyPress();
  }

  // ------------------------------------------------------------------ Kamera

  private updateCamera(dt: number, view: View): void {
    const p = this.player;
    const lookahead = p.facing * 40 * clamp(Math.abs(p.vx) / RUN_SPEED + 0.35, 0, 1);
    const tx = p.x - view.w * 0.42 + lookahead;
    // Am Ziel weiter nach oben schauen, damit das ganze Haus ins Bild passt
    const footY = this.mode === "sinking" ? LEVEL.lake.waterY : p.y; // beim Untergehen nicht hinterher tauchen
    const ty = footY - view.h * (0.68 + 0.13 * smoothstep(LEVEL.doorX - 600, LEVEL.doorX - 220, p.x));

    this.camX = damp(this.camX, tx, 4.2, dt);
    this.camY = damp(this.camY, ty, 3.0, dt);
    this.camX = clamp(this.camX, -300, LEVEL.endX + 260 - view.w);

    this.airT = damp(this.airT, p.grounded ? 0 : 1, 13, dt);
    this.gait = damp(this.gait, clamp(Math.abs(p.vx) / RUN_SPEED / 0.62, 0, 1), 8, dt);
  }

  // ---------------------------------------------------------------- Zeichnen

  render(screen: Screen, post: PostFX, input: Input): void {
    const sctx = screen.sceneCtx;
    const view: View = { w: screen.viewW, h: screen.viewH };
    const p = this.player;
    const camX = this.camX;
    const camY = this.camY;

    drawSky(sctx, view, camX, this.time);
    drawFarLayers(sctx, view, camX, camY, this.time);

    sctx.save();
    sctx.translate(-camX, -camY);

    const x0 = camX - 60;
    const x1 = camX + view.w + 60;
    // Der Bagger steht weit hinten ueberm See: zieht langsamer vorbei als der Boden (Parallax)
    drawBagger(sctx, LEVEL.baggerX + (camX - (LEVEL.baggerX - view.w * 0.5)) * 0.35, LEVEL.lake.waterY, x0, x1, this.time);
    drawGround(sctx, x0, x1, camY + view.h + 200, this.time);

    for (const prop of PROPS) {
      const margin = prop.kind === "tent" || prop.kind === "home" ? 560 : prop.kind === "doner" ? 360 : 260;
      if (prop.x < x0 - margin || prop.x > x1 + margin) continue;
      switch (prop.kind) {
        case "tent":
          drawTent(sctx, prop.x, this.time);
          break;
        case "lamp":
          drawLamp(sctx, prop.x);
          break;
        case "sign":
          drawSign(sctx, prop.x);
          break;
        case "busstop":
          drawBusstop(sctx, prop.x);
          break;
        case "doner":
          drawDoner(sctx, prop.x, this.time, !this.donerTaken && !this.donerMissed);
          break;
        case "pole":
          drawPole(sctx, prop.x);
          break;
        case "bale":
          drawBale(sctx, prop.x);
          break;
        case "fence":
          drawFence(sctx, prop.x);
          break;
        case "trough":
          drawTrough(sctx, prop.x);
          break;
        case "bush":
          drawBush(sctx, prop.x, prop.seed);
          break;
        case "home":
          drawHome(sctx, prop.x, this.time);
          if (this.gate > 0) drawGarageInside(sctx, prop.x);
          break;
      }
    }

    if (BOAT.x + BOAT.w > x0 - 40 && BOAT.x < x1 + 40) drawBoat(sctx, BOAT, LEVEL.lake.waterY, this.time);

    for (const cow of this.herd.cows) {
      if (cow.depth <= 0.3 && cow.x > x0 - 200 && cow.x < x1 + 200) drawCow(sctx, cow, this.time);
    }

    const pose: FerdiPose = {
      x: p.x,
      y: p.y,
      facing: p.facing,
      phase: p.walkPhase,
      gait: this.gait,
      air: this.airT,
      vy: p.vy,
      lean: p.lean,
      drunk: p.drunk,
      state: p.state,
      stateT: p.stateT,
      warm: warmthAt(p.x),
      time: this.time,
      inWater: p.inWater,
      grounded: p.grounded,
      landImpact: p.landImpact,
    };
    const sinking = this.mode === "sinking";
    if (sinking) {
      // unter der Wasserlinie verschwindet er
      sctx.save();
      sctx.beginPath();
      sctx.rect(p.x - 200, p.y - 400, 400, LEVEL.lake.waterY + 3 - (p.y - 400));
      sctx.clip();
    }
    // Drinnen geht er ein Stueck nach hinten und wird dabei kleiner
    const deep = smoothstep(0, ENTER.walk, this.enterT);
    if (deep > 0) {
      sctx.save();
      sctx.translate(p.x, p.y - 5 * deep);
      sctx.scale(1 - 0.14 * deep, 1 - 0.14 * deep);
      sctx.translate(-p.x, -p.y);
      // gehen statt stehen, solange er sich nach hinten bewegt
      if (this.enterT < ENTER.walk) Object.assign(pose, { gait: 0.6, phase: p.walkPhase + this.enterT * 9 });
    }
    if (this.enterT < ENTER.walk + ENTER.close) {
      if (spritesReady()) drawFerdiSprite(sctx, pose);
      else drawFerdi(sctx, pose);
    }
    if (deep > 0) sctx.restore();
    if (this.gate > 0) drawGarageGate(sctx, LEVEL.homeX, this.gate);
    if (sinking) sctx.restore();

    for (const cow of this.herd.cows) {
      if (cow.depth > 0.3 && cow.x > x0 - 200 && cow.x < x1 + 200) drawCow(sctx, cow, this.time);
    }

    if (this.orderProgress > 0.01) {
      drawOrderRing(sctx, p.x, p.y - HEIGHT - 26, this.orderProgress);
    }

    sctx.restore();

    drawMist(sctx, view, camX, this.time, this.fieldWind() * 0.85);
    drawForeground(sctx, view, camX, this.time);

    // ------------------------------------------------------------ Nachbearbeitung
    const beat = this.audio.beatPulse * tentIntensity(p.x);
    post.composite(screen, {
      drunk: p.drunk,
      rotation: camNoise(this.time * 0.4) * p.drunk * 0.035,
      shakeX: (Math.random() - 0.5) * this.shake,
      shakeY: (Math.random() - 0.5) * this.shake - beat * 1.6,
      time: this.time,
      fade: this.fade,
      flash: this.flash,
    });

    // ------------------------------------------------------------------- HUD
    const ctx = screen.ctx;
    const k = screen.dpr * screen.scale;
    if (this.mode === "title") {
      drawTitle(ctx, view, this.time, input.touchVisible);
      return;
    }
    if (this.mode === "dissolve") {
      // Das gemalte Bild zerfaellt in Pixel, Akt 2 setzt es als Pixelhaus wieder zusammen
      mosaic(ctx, 1 + (this.modeT / DISSOLVE_SECONDS) ** 2 * MOSAIC_MAX * k);
      return;
    }

    if (this.mode !== "arriving") drawDrunkMeter(ctx, p.drunk, this.time);
    drawAlertEdge(ctx, view, this.herd.maxAlert, this.time);

    if (!this.donerTaken && !this.donerMissed && this.orderProgress <= 0.01) {
      const zone = LEVEL.donerZone;
      const near = 1 - clamp(Math.abs(p.x - (zone.x0 + zone.x1) / 2) / 130, 0, 1);
      if (near > 0.05) {
        drawPrompt(ctx, p.x - camX, p.y - camY - HEIGHT - 30, HINTS.doner, near);
      }
    }

    const capAlpha =
      this.captionT < 0.35
        ? this.captionT / 0.35
        : clamp((this.captionDur - this.captionT) / 0.6, 0, 1);
    drawCaption(ctx, view, this.caption, capAlpha);
  }
}

/** Steuerung "aus" - fuer Zwischensequenzen. */
const IDLE_INPUT = {
  left: false,
  right: false,
  run: false,
  jumpHeld: false,
  consumeJump: () => false,
};
