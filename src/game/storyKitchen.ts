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
    name: "Pilztatar auf Brioche",
    parts: [
      { vessel: "pot", name: "Marinade", color: "#a8743a", steps: ["Rühren!", "Kräuter rein!", "Würzen!", "Abschmecken!"] },
      { vessel: "oven", name: "Brioche", color: "#e0a04a", steps: ["Einpinseln!", "Drehen!", "Rösten!", "Raus!"] },
      { vessel: "pan", name: "Pilze", color: "#9a6a48", steps: ["Wenden!", "Salzen!", "Wenden!", "Fein hacken!"] },
    ],
    tips: [
      "Topf, Ofen, Pfanne: antippen, wenn der Balken grün ist.",
      "Claudi will Ordnung: Flecken wegtippen.",
      "Kira heizt hoch, Nina dreht runter: antippen, dann gehen sie.",
    ],
  },
  {
    kind: "ZWISCHENGANG",
    name: "Gebrannter Lauch mit Haselnuss-Beurre-blanc und Miso-Kürbis-Püree",
    parts: [
      { vessel: "pot", name: "Beurre blanc", color: "#ecd48a", steps: ["Einkochen!", "Aufschlagen!", "Haselnüsse!", "Rühren!", "Fertig!"] },
      { vessel: "oven", name: "Miso-Kürbis", color: "#e08a2e", steps: ["Miso drauf!", "Wenden!", "Einpinseln!", "Wenden!", "Pürieren!"] },
      { vessel: "pan", name: "Lauch", color: "#8fae5a", steps: ["Anbrennen!", "Wenden!", "Anbrennen!", "Salzen!", "Raus!"] },
    ],
    tips: [
      "Claus braucht dich in der Garage: gedrückt halten.",
      "Lässt du ihn warten, geht er allein an die Sicherungen.",
    ],
  },
  {
    kind: "HAUPTGANG",
    name: "Geschmorter Knollensellerie auf Kartoffelpüree, glasierte Möhren, Rotkohl und Kürbis-Shiitake",
    parts: [
      { vessel: "pot", name: "Püree", color: "#f0dc9a", steps: ["Salzen!", "Abgießen!", "Stampfen!", "Rühren!", "Fertig!"] },
      { vessel: "oven", name: "Sellerie", color: "#c48a4a", steps: ["Begießen!", "Drehen!", "Begießen!", "Drehen!", "Raus!"] },
      { vessel: "pan", name: "Beilagen", color: "#e0752c", steps: ["Möhren rein!", "Glasieren!", "Rotkohl!", "Kürbis-Shiitake!", "Raus!"] },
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

/** Schlussbild: alle sitzen gluecklich am Tisch. */
export const FINALE = {
  title: "Alles hat geklappt!",
  line: "Und das Beste: Alle sind beisammen.",
  wish: "Frohe Weihnachten, Ferdi!",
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
  /** Elterngeneration: nur angedeutete Lachfaeltchen. */
  mature?: boolean;
  beard?: string;
  apron?: string;
  /** Breiter (+) oder schmaler (-), Pixel je Seite. */
  wide?: number;
  /** Groesser als die anderen, in Pixeln. */
  tall?: number;
}

export const LOOKS: Record<"ferdi" | "claudi" | "kira" | "nina" | "claus", Look> = {
  ferdi: { hair: "#3a2a26", style: "spiky", skin: "#e0b090", top: "#7d5630", apron: "#e8dcc0", wide: 3, tall: 4 },
  claudi: { hair: "#d9b45c", style: "bob", skin: "#e8bc9c", top: "#a83848", wide: 3, glasses: "#7a2438", mature: true },
  kira: { hair: "#ecd07c", style: "bob", skin: "#e4b494", top: "#3f7f6a", wide: -2, tall: 5 },
  nina: { hair: "#6e4428", style: "mid", skin: "#e8bc9c", top: "#c98a2c", glasses: "#1a1220" },
  claus: { hair: "#5c3d28", style: "spiky", skin: "#dca888", top: "#35558a", mature: true },
};
