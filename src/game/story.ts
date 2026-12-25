/**
 * Alle Texte an einer Stelle - hier kann man das Spiel persoenlich machen,
 * ohne im Code zu suchen. Insider gehoeren genau hierhin.
 */

/** Ortsausgangsschild kurz hinter dem Festplatz: oben das Ziel, unten der Ort, durchgestrichen. */
export const SIGN = { to: "Pattensen", km: "3 km", from: "Scharmbeck" };

export const TITLE = {
  act: "AKT 1",
  subtitle: "Der Heimweg",
  hintTouch: "Tippen zum Starten",
  hintKeys: "Leertaste oder Tippen zum Starten",
  controlsTouch: "◀ ▶ laufen   ·   ▲ springen   ·   RENN halten zum Rennen",
  controlsKeys: "A / D laufen   ·   Leertaste springen   ·   Shift rennen",
};

/** Uebergang zu Akt 2: Ferdi geht in die Garage, dann geht die Sonne auf. */
export const END = {
  home: "Zu Hause angekommen.",
  morning: "Weihnachtsmorgen.",
  dinner: "Es ist Zeit, sich dem Weihnachtsessen zu widmen.",
};

/** Einblendungen am unteren Bildrand, ausgeloest bei einer Welt-X-Position. */
export const BEATS: readonly { x: number; text: string; seconds?: number }[] = [
  { x: 0, text: "03:41 Uhr. Zu viel Cola Korn. Es ist Zeit nach Hause zu kommen.", seconds: 4.5 },
  { x: 520, text: "Nüchtern wären es 20 Minuten.. Nüchtern", seconds: 4.5 },
  { x: 1560, text: "Gott sei Dank! Diyaro", seconds: 4 },
  { x: 2050, text: "Ab hier ist nur noch Feld.", seconds: 3.5 },
  { x: 3160, text: "Was war in dem Korn? Die Kühe sehen merkwürdig aus.", seconds: 3.5 },
  { x: 4460, text: "Geschafft.", seconds: 3.5 },
  { x: 5860, text: "Trocken geblieben.", seconds: 3.2 },
  { x: 6060, text: "Da hinten. Die Garage ist noch offen!", seconds: 4 },
];

export const HINTS = {
  doner: "Stehenbleiben zum Bestellen, Chef!",
  donerDone: "Döner mit allem. Beste.",
  donerMissed: "Das schafft mein Magen nicht.",
  cows: "Hebt eine Kuh den Kopf: stehenbleiben.",
  stampede: "Zu laut.",
  stampedeAgain: "Nicht rennen. Warten.",
  soberedByFright: "Der Schreck macht erstaunlich nüchtern.",
  ditch: "Nasse Schuhe.",
  lake: "Der Baggersee. Okay, einfach laufen, laufen, springen.",
  lakeFail: "Digger, du musst schneller laufen!",
  lakeFailAgain: "Ganz oben loslaufen und RENNEN halten.",
  boat: "Ahoi Matrose.",
};

export const HUD = {
  drunk: "TORKELN",
};
