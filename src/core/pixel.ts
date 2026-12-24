/**
 * Pixel-Leinwand fuer Akt 2: klein gezeichnet, ganzzahlig hochskaliert, damit
 * jeder Pixel gleich gross ist. Mindestens 284 x 160 Pixel sind immer sichtbar,
 * breite Handys sehen links und rechts einfach mehr Kueche.
 */
export const MIN_PW = 284;
export const MIN_PH = 160;

/**
 * Pixelschrift. Jeder Block sind Zeilen, Zeichen durch Leerzeichen getrennt,
 * '#' = Pixel. Zeile 7 und 8 sind die Unterlaengen.
 */
const FONT_BLOCKS: readonly [string, string][] = [
  [
    "ABCDEFGHIJKLM",
    `.###. ####. .###. ####. ##### ##### .###. #...# ### ..### #...# #.... #...#
#...# #...# #...# #...# #.... #.... #...# #...# .#. ...#. #..#. #.... ##.##
#...# #...# #.... #...# #.... #.... #.... #...# .#. ...#. #.#.. #.... #.#.#
##### ####. #.... #...# ####. ####. #.### ##### .#. ...#. ##... #.... #.#.#
#...# #...# #.... #...# #.... #.... #...# #...# .#. ...#. #.#.. #.... #...#
#...# #...# #...# #...# #.... #.... #...# #...# .#. #..#. #..#. #.... #...#
#...# ####. .###. ####. ##### #.... .###. #...# ### .##.. #...# ##### #...#`,
  ],
  [
    "NOPQRSTUVWXYZ",
    `#...# .###. ####. .###. ####. .#### ##### #...# #...# #...# #...# #...# #####
##..# #...# #...# #...# #...# #.... ..#.. #...# #...# #...# #...# #...# ....#
##..# #...# #...# #...# #...# #.... ..#.. #...# #...# #...# .#.#. .#.#. ...#.
#.#.# #...# ####. #...# ####. .###. ..#.. #...# #...# #.#.# ..#.. ..#.. ..#..
#..## #...# #.... #.#.# #.#.. ....# ..#.. #...# #...# #.#.# .#.#. ..#.. .#...
#..## #...# #.... #..#. #..#. ....# ..#.. #...# .#.#. ##.## #...# ..#.. #....
#...# .###. #.... .##.# #...# ####. ..#.. .###. ..#.. #...# #...# ..#.. #####`,
  ],
  [
    "abcdefghijklm",
    `.... #... .... ...# .... .## .... #... # ..# #... # .....
.... #... .... ...# .... #.. .... #... . ... #... # .....
.##. ###. .### .### .##. ### .### ###. # ..# #..# # ####.
...# #..# #... #..# #..# #.. #..# #..# # ..# #.#. # #.#.#
.### #..# #... #..# #### #.. #..# #..# # ..# ##.. # #.#.#
#..# #..# #... #..# #... #.. #..# #..# # ..# #.#. # #.#.#
.### ###. .### .### .### #.. .### #..# # ..# #..# # #.#.#
.... .... .... .... .... ... ...# .... . #.# .... . .....
.... .... .... .... .... ... .##. .... . .#. .... . .....`,
  ],
  [
    "nopqrstuvwxyz",
    `.... .... .... .... ... .... .#. .... ..... ..... ..... .... ....
.... .... .... .... ... .... .#. .... ..... ..... ..... .... ....
###. .##. ###. .### #.# .### ### #..# #...# #...# #...# #..# ####
#..# #..# #..# #..# ##. #... .#. #..# #...# #.#.# .#.#. #..# ...#
#..# #..# #..# #..# #.. .##. .#. #..# #...# #.#.# ..#.. #..# .##.
#..# #..# #..# #..# #.. ...# .#. #..# .#.#. #.#.# .#.#. #..# #...
#..# .##. ###. .### #.. ###. .## .### ..#.. .#.#. #...# .### ####
.... .... #... ...# ... .... ... .... ..... ..... ..... ...# ....
.... .... #... ...# ... .... ... .... ..... ..... ..... .##. ....`,
  ],
  [
    "0123456789",
    `.##. .#. .##. ###. ..#. #### .##. #### .##. .##.
#..# ##. #..# ...# .##. #... #... ...# #..# #..#
#..# .#. ...# ...# #.#. ###. ###. ..#. #..# #..#
#..# .#. ..#. .##. #### ...# #..# ..#. .##. .###
#..# .#. .#.. ...# ..#. ...# #..# .#.. #..# ...#
#..# .#. #... ...# ..#. ...# #..# .#.. #..# ...#
.##. ### #### ###. ..#. ###. .##. .#.. .##. .##.`,
  ],
  [
    "ÄÖÜäöüß",
    `#...# #...# #...# #..# #..# #..# .##.
..... ..... ..... .... .... .... #..#
.###. .###. #...# .##. .##. #..# #..#
#...# #...# #...# ...# #..# #..# #.#.
##### #...# #...# .### #..# #..# #..#
#...# #...# #...# #..# #..# #..# #..#
#...# .###. .###. .### .##. .### #.#.`,
  ],
  [
    ".,!?:-/'\"+*()%",
    `. .. # .##. . ... ..# # #.# ... ... .# #. #..#
. .. # #..# . ... ..# # #.# ... #.# #. .# ...#
. .. # ...# # ... .#. . ... .#. .#. #. .# ..#.
. .. # ..#. . ### .#. . ... ### #.# #. .# ..#.
. .. # .#.. . ... .#. . ... .#. ... #. .# .#..
. .# . .... # ... #.. . ... ... ... #. .# #...
# .# # .#.. . ... #.. . ... ... ... .# #. #..#
. #. . .... . ... ... . ... ... ... .. .. ....`,
  ],
];

interface Glyph {
  w: number;
  rows: string[];
}

const GLYPHS = new Map<string, Glyph>();
for (const [chars, art] of FONT_BLOCKS) {
  const lines = art.split("\n").map((l) => l.trim().split(/\s+/));
  Array.from(chars).forEach((ch, i) => {
    const rows = lines.map((l) => l[i] ?? "");
    GLYPHS.set(ch, { w: (rows[0] ?? "").length, rows });
  });
}

const SPACE_W = 3;

export function textWidth(text: string): number {
  let w = 0;
  for (const ch of text) w += (GLYPHS.get(ch)?.w ?? SPACE_W) + 1;
  return Math.max(0, w - 1);
}

/** Bricht an Leerzeichen um, sobald eine Zeile breiter als maxW wuerde. */
export function wrapText(text: string, maxW: number): string[] {
  const out: string[] = [];
  let line = "";
  for (const word of text.split(" ")) {
    const next = line ? `${line} ${word}` : word;
    if (line && textWidth(next) > maxW) {
      out.push(line);
      line = word;
    } else line = next;
  }
  if (line) out.push(line);
  return out;
}

export type Align = "left" | "center" | "right";

export class PixelCanvas {
  readonly canvas: HTMLCanvasElement;
  readonly ctx: CanvasRenderingContext2D;
  w = MIN_PW;
  h = MIN_PH;
  /** Geraetepixel je Spielpixel. */
  scale = 1;
  private dpr = 1;
  private readonly cache = new Map<string, HTMLCanvasElement>();

  constructor() {
    this.canvas = document.createElement("canvas");
    const ctx = this.canvas.getContext("2d");
    if (!ctx) throw new Error("Pixel-Canvas nicht verfuegbar.");
    this.ctx = ctx;
  }

  /** @returns true, wenn sich die Groesse geaendert hat. */
  fit(target: HTMLCanvasElement, dpr: number): boolean {
    this.dpr = dpr;
    const s = Math.max(1, Math.floor(Math.min(target.width / MIN_PW, target.height / MIN_PH)));
    const w = Math.ceil(target.width / s);
    const h = Math.ceil(target.height / s);
    if (s === this.scale && w === this.canvas.width && h === this.canvas.height) return false;
    this.scale = s;
    this.w = this.canvas.width = w;
    this.h = this.canvas.height = h;
    return true;
  }

  /** Bildschirmposition (CSS-Pixel) in Spielpixel. */
  toPixel(clientX: number, clientY: number): { x: number; y: number } {
    const k = this.dpr / this.scale;
    return { x: clientX * k, y: clientY * k };
  }

  present(ctx: CanvasRenderingContext2D): void {
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(this.canvas, 0, 0, this.w * this.scale, this.h * this.scale);
    ctx.restore();
  }

  rect(x: number, y: number, w: number, h: number, color: string): void {
    this.ctx.fillStyle = color;
    this.ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
  }

  text(text: string, x: number, y: number, color: string, align: Align = "left", scale = 1): void {
    const w = textWidth(text);
    if (w <= 0) return;
    const key = `${color}|${text}`;
    let img = this.cache.get(key);
    if (!img) {
      if (this.cache.size > 300) this.cache.clear();
      img = document.createElement("canvas");
      img.width = w;
      img.height = 9;
      const c = img.getContext("2d");
      if (!c) return;
      c.fillStyle = color;
      let cx = 0;
      for (const ch of text) {
        const g = GLYPHS.get(ch);
        if (g) {
          g.rows.forEach((row, ry) => {
            for (let i = 0; i < row.length; i++) if (row[i] === "#") c.fillRect(cx + i, ry, 1, 1);
          });
        }
        cx += (g?.w ?? SPACE_W) + 1;
      }
      this.cache.set(key, img);
    }
    const off = align === "center" ? (w * scale) / 2 : align === "right" ? w * scale : 0;
    this.ctx.imageSmoothingEnabled = false;
    this.ctx.drawImage(img, Math.round(x - off), Math.round(y), w * scale, 9 * scale);
  }

  /** Text mit dunklem Rand, lesbar auf jedem Hintergrund. */
  textOutlined(text: string, x: number, y: number, color: string, align: Align = "left", scale = 1): void {
    for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]] as const) {
      this.text(text, x + dx * scale, y + dy * scale, "#1a1220", align, scale);
    }
    this.text(text, x, y, color, align, scale);
  }
}
