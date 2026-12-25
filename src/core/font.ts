/** Schrift fuer alle Texte, gebaut mit art/tools/schrift.py. Eingebunden in style.css. */
export const GAME_FONT = "'Ferdi Block', 'Arial Black', Impact, sans-serif";

/** Canvas zeichnet sonst mit der Ersatzschrift und merkt sich falsche Textbreiten. */
export async function loadGameFont(): Promise<void> {
  const timeout = new Promise<void>((r) => window.setTimeout(r, 3000));
  try {
    await Promise.race([document.fonts.load("20px 'Ferdi Block'", "Aä1"), timeout]);
  } catch {
    /* dann eben mit der Ersatzschrift */
  }
}
