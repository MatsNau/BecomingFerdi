/**
 * Alle Texte und Figuren von Akt 2. Wie story.ts: hier wird personalisiert.
 * Sprechblasen moeglichst kurz halten (zwei bis drei Zeilen zu ~12 Zeichen).
 */

export const KITCHEN_TITLE = {
  act: "AKT 2",
  name: "Drei Gänge",
  line: "Heute kocht Ferdi. Vegan. Für alle.",
  start: "Tippen zum Kochen",
  back: "Akt 1 nochmal",
};

export type Vessel = "pot" | "oven" | "pan";

export interface Course {
  kind: string;
  name: string;
  /** Farbe dessen, was im Topf / Ofen / in der Pfanne liegt. */
  parts: readonly { vessel: Vessel; name: string; color: string; steps: readonly string[] }[];
  /** Erklaerung auf der Karte vor dem Gang. */
  tips: readonly string[];
}

export const COURSES: readonly Course[] = [
  {
    kind: "VORSPEISE",
    name: "Maronensuppe mit Trüffelöl",
    parts: [
      { vessel: "pot", name: "Suppe", color: "#d9a05b", steps: ["Rühren!", "Würzen!", "Pürieren!", "Trüffelöl!"] },
      { vessel: "oven", name: "Maronen", color: "#8a4b2a", steps: ["Wenden!", "Rütteln!", "Wenden!", "Raus!"] },
      { vessel: "pan", name: "Croutons", color: "#e2b45a", steps: ["Wenden!", "Salzen!", "Wenden!", "Raus!"] },
    ],
    tips: [
      "Topf, Ofen, Pfanne: antippen, wenn der Balken grün ist.",
      "Claudi will Ordnung: Flecken wegtippen.",
      "Kira heizt hoch, Nina dreht runter: antippen, dann gehen sie.",
    ],
  },
  {
    kind: "HAUPTGANG",
    name: "Pilz-Wellington, Rotkohl, Rotweinjus",
    parts: [
      { vessel: "pot", name: "Rotkohl", color: "#8e3a78", steps: ["Rühren!", "Apfel rein!", "Rühren!", "Würzen!", "Fertig!"] },
      { vessel: "oven", name: "Wellington", color: "#d99a45", steps: ["Einpinseln!", "Drehen!", "Einpinseln!", "Drehen!", "Raus!"] },
      { vessel: "pan", name: "Jus", color: "#7a2432", steps: ["Ablöschen!", "Rühren!", "Rotwein!", "Rühren!", "Raus!"] },
    ],
    tips: [
      "Claus braucht dich in der Garage: gedrückt halten.",
      "Lässt du ihn warten, geht er allein an die Sicherungen.",
    ],
  },
  {
    kind: "DESSERT",
    name: "Glühweinbirne, Schokomousse, Krokant",
    parts: [
      { vessel: "pot", name: "Birnen", color: "#b03a4a", steps: ["Wenden!", "Begießen!", "Zimt rein!", "Wenden!", "Raus!"] },
      { vessel: "oven", name: "Krokant", color: "#c9822e", steps: ["Drehen!", "Mandeln!", "Drehen!", "Drehen!", "Raus!"] },
      { vessel: "pan", name: "Mousse", color: "#5a3020", steps: ["Schmelzen!", "Rühren!", "Aufschlagen!", "Rühren!", "Kalt stellen!"] },
    ],
    tips: ["Letzter Gang. Alle haben Hunger.", "Und alle haben eine Meinung."],
  },
];

export const FAMILY_LINES = {
  claudi: {
    ask: ["Wie sieht's denn hier aus?", "Erst mal aufräumen!", "Kann das weg?", "Wisch doch mal kurz!"],
    happy: ["Geht doch!", "Schon besser.", "So mag ich das."],
    annoyed: ["Ich sag ja nichts.", "Dann mach ICH das."],
  },
  kira: {
    ask: ["Das braucht mehr Hitze!", "Dreh mal auf!", "So wird das nie gar."],
    happy: ["Ich mein ja nur.", "Schon gut, schon gut."],
    annoyed: ["Du hörst ja nie zu.", "Im Rezept steht das so."],
  },
  nina: {
    ask: ["Viel zu heiß!", "Da fehlt noch Salz!", "Das macht man anders."],
    happy: ["War nur ein Tipp.", "Na gut, Chef."],
    annoyed: ["Ich hab's gesagt.", "Wirst schon sehen."],
  },
  claus: {
    ask: ["Ferdi, halt mal kurz!", "Kommst du mal in die Garage?", "Zwei Minuten, ehrlich!"],
    happy: ["Hält! Danke dir.", "Siehste, ging fix."],
    annoyed: ["Mach ich's halt allein."],
  },
} as const;

export const KITCHEN_HINTS = {
  dark: "Falsche Sicherung.",
  breakdown: "Ferdi atmet durch.",
  stress: "STRESS",
  early: "Noch nicht!",
  hit: "Gut!",
  burn: "Verbrannt!",
  done: "Fertig!",
  putIn: "Antippen",
  scrape: "Neu ansetzen",
  hold: "Halten!",
  served: "Serviert!",
  next: "Weiter",
};

/** Schlussszene am Tisch, der Reihe nach. */
export const TABLE_LINES: readonly { who: "ferdi" | "claudi" | "kira" | "nina" | "claus"; text: string }[] = [
  { who: "ferdi", text: "So. Essen ist fertig." },
  { who: "kira", text: "Okay. Das ist richtig gut." },
  { who: "nina", text: "Perfekt gesalzen. Hab ich ja gesagt." },
  { who: "claudi", text: "Und die Küche ist auch sauber!" },
  { who: "claus", text: "Danach kurz in die Garage?" },
  { who: "ferdi", text: "Nach dem Nachtisch." },
];

export const FINALE = {
  small: "BECOMING FERDI",
  line: "Frohe Weihnachten, Ferdi!",
  /** Nach Gesamtsternen, von wenig nach viel. */
  verdicts: ["Etwas Rauch, volle Teller.", "Alle satt, alle glücklich.", "Besser kocht hier keiner."],
  again: "Tippen für nochmal",
};

/** Aussehen der Figuren. Frisuren: spiky, bob, mid, long, bun, short. */
export interface Look {
  hair: string;
  style: "spiky" | "bob" | "mid" | "long" | "bun" | "short";
  skin: string;
  top: string;
  /** Farbe des Brillengestells. */
  glasses?: string;
  /** Farbe der grauen Straehnen - macht die Figur aelter, samt Falten. */
  grey?: string;
  beard?: string;
  apron?: string;
  /** Breiter (+) oder schmaler (-), Pixel je Seite. */
  wide?: number;
  /** Groesser als die anderen, in Pixeln. */
  tall?: number;
}

export const LOOKS: Record<"ferdi" | "claudi" | "kira" | "nina" | "claus", Look> = {
  ferdi: { hair: "#3a2a26", style: "spiky", skin: "#e0b090", top: "#7d5630", apron: "#e8dcc0", wide: 3, tall: 4 },
  claudi: { hair: "#d9b45c", style: "bob", skin: "#e8bc9c", top: "#a83848", wide: 3, glasses: "#7a2438", grey: "#e6e0d2" },
  kira: { hair: "#ecd07c", style: "bob", skin: "#e4b494", top: "#3f7f6a", wide: -2, tall: 5 },
  nina: { hair: "#6e4428", style: "mid", skin: "#e8bc9c", top: "#c98a2c", glasses: "#1a1220" },
  claus: { hair: "#5c3d28", style: "spiky", skin: "#dca888", top: "#35558a", grey: "#a39a92" },
};
