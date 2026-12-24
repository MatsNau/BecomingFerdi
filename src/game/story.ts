/**
 * Alle Texte an einer Stelle - hier kann man das Spiel persoenlich machen,
 * ohne im Code zu suchen. Insider gehoeren genau hierhin.
 */

/** Ortsausgangsschild kurz hinter dem Festplatz: oben das Ziel, unten der Ort, durchgestrichen. */
export const SIGN = { to: "Pattensen", km: "3 km", from: "Scharmbeck" };

export const TITLE = {
  game: "BECOMING FERDI",
  act: "AKT 1",
  subtitle: "Der Heimweg",
  hintTouch: "Tippen zum Starten",
  hintKeys: "Leertaste oder Tippen zum Starten",
  controlsTouch: "◀ ▶ laufen   ·   ▲ springen   ·   RENN halten zum Rennen",
  controlsKeys: "A / D laufen   ·   Leertaste springen   ·   Shift rennen",
};

export const END = {
  act: "AKT 1",
  line: "Heimweg geschafft.",
  next: "Akt 2 — Drei Gänge",
  nextNote: "am nächsten Abend",
  retryTouch: "Tippen zum Weiterspielen",
  retryKeys: "Leertaste zum Weiterspielen",
};

/** Einblendungen am unteren Bildrand, ausgeloest bei einer Welt-X-Position. */
export const BEATS: readonly { x: number; text: string; seconds?: number }[] = [
  { x: 0, text: "03:41 Uhr. Die Zeltdisco macht dicht.", seconds: 4.5 },
  { x: 520, text: "Nach Hause sind es zwanzig Minuten. Nüchtern.", seconds: 4.5 },
  { x: 1560, text: "Bei Diyaro brennt noch Licht.", seconds: 4 },
  { x: 2050, text: "Ab hier ist nur noch Feld.", seconds: 3.5 },
  { x: 3160, text: "Kühe. Natürlich Kühe.", seconds: 3.5 },
  { x: 4460, text: "Kein Muh. Sauber.", seconds: 3.5 },
  { x: 5860, text: "Trockenen Fußes. Fast.", seconds: 3.2 },
  { x: 6060, text: "Da hinten. Küchenlicht ist noch an.", seconds: 4 },
];

export const HINTS = {
  doner: "Stehenbleiben zum Bestellen",
  donerDone: "Sofort ein anderer Mensch.",
  donerMissed: "Vorbei. Auch gut.",
  cows: "Hebt eine Kuh den Kopf: stehenbleiben.",
  stampede: "Zu laut.",
  stampedeAgain: "Nicht rennen. Warten.",
  soberedByFright: "Der Schreck macht erstaunlich nüchtern.",
  ditch: "Nasse Schuhe.",
  lake: "Der Baggersee. Rennend den Hügel runter, dann rauf aufs Boot.",
  lakeFail: "Platsch. Mehr Anlauf!",
  lakeFailAgain: "Ganz oben loslaufen und RENNEN halten.",
  boat: "Ahoi.",
};

export const HUD = {
  drunk: "TORKELN",
};
