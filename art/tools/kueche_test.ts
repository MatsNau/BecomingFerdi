/**
 * Spielt Akt 2 automatisch durch, um die Balance zu pruefen:  node art/tools/kueche_test.ts
 * Der Bot tippt hoechstens alle `react` Sekunden einmal, wie ein Mensch mit einem Daumen.
 */
import { Kitchen } from "../../src/game/kitchen.ts";

const DT = 1 / 60;
const RUNS = 300;

function play(course: number, react: number, ignoreFamily: boolean) {
  const k = new Kitchen();
  k.start(course);
  let wait = 0;
  let help = false;
  while (!k.served && k.time < 400) {
    if (help && !k.active("claus")) {
      help = false;
      wait = react;
    }
    wait -= DT;
    if (!help && wait <= 0) {
      const claus = k.active("claus");
      const sister = k.active("kira") ?? k.active("nina");
      const act = (): boolean => {
        const green = k.stations.findIndex((s) => k.isGreen(s));
        const start = k.stations.findIndex((s) => s.state === "idle" || s.state === "burnt");
        if (green >= 0) return k.tapStation(green), true;
        if (!ignoreFamily && sister) return k.tapGuest(sister.kind);
        if (start >= 0) return k.tapStation(start), true;
        if (ignoreFamily) return false;
        if (claus) return (help = true);
        const d = k.dirt.indexOf(true);
        return k.active("claudi") !== undefined && d >= 0 && k.tapDirt(d);
      };
      if (act()) wait = react * (0.7 + Math.random() * 0.6);
    }
    k.update(DT, help);
    k.takeEvents();
  }
  return k;
}

for (const [name, react, ignore] of [["flink", 0.45, false], ["normal", 0.9, false], ["langsam", 1.6, false], ["ignoriert Familie", 0.9, true]] as const) {
  for (let c = 0; c < 3; c++) {
    const r = Array.from({ length: RUNS }, () => play(c, react, ignore));
    const avg = (f: (k: Kitchen) => number) => (r.reduce((a, k) => a + f(k), 0) / RUNS).toFixed(1);
    console.log(
      `${name.padEnd(18)} Gang ${c + 1}: ${avg((k) => k.time)} s, Sterne ${avg((k) => k.stars)}, verbrannt ${avg((k) => k.burns)}, ` +
        `verpasst ${avg((k) => k.missed)}, Zusammenbruch ${avg((k) => k.breakdowns)}, nicht fertig ${r.filter((k) => !k.served).length}`,
    );
  }
}
