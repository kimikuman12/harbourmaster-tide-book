// The Harbourmaster's Tide Book — build entrypoint.
// Copies the playable game and its screenshots to the output directory and
// writes a plain-JSON dossier describing exactly what was built.
import { cpSync, existsSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { buildDossier } from "./vendor/makefun-game.ts";
import type { DossierCaps } from "./vendor/makefun-game.ts";

const here = dirname(fileURLToPath(import.meta.url));
const out = process.env.MAKEFUN_OUTPUT_DIR || "/output";

const TITLE =
  "The Harbourmaster's Tide Book, St. Cwyll's 1911 — same harbour at low tide vs high tide: 100 scenes, 7 quays, 6 modes, 12 ranks, 5-12 tide-changes each";

const DESCRIPTION = [
  "A spot-the-difference game with one twist: it is the same harbour corner",
  "painted twice, at low tide (06:10) and again at high tide (12:10), six",
  "hours later. Boats that sat tilted in the mud now float upright, the stone",
  "causeway to the lighthouse drowns to a row of posts, crates bob instead of",
  "stacking, gulls resettle, buoys drift, and the harbourmaster's cat moves",
  "from the fish crates to his shoulder. Log every change the tide made before",
  "the harbour bell rings.",
  "",
  "Systems, exactly as implemented: 100 seeded scenes across 7 quays",
  "(Customs Quay, Fishmarket Steps, Lighthouse Causeway, Coal Wharf,",
  "Ferry Landing, Net Lofts, and the Outer Mole), each scene generated from a",
  "seed so the twin panels share one scene model and differ only in the",
  "5-12 tide-changes chosen for that scene, drawn from 12 change types",
  "(floating boat, drowned causeway, relocated cat, resettled gulls, bobbing",
  "crates, harbour flag, lighthouse lamp, sail colour, drifting buoy, chimney",
  "smoke, lit window, and the rolling barrel). Six modes: Classic Log,",
  "Bell Timer, No Hints, Lantern Night, Precision (three misses end the log),",
  "and Marathon (three scenes back to back). Twelve harbour ranks from",
  "Mudlark to Harbourmaster of St. Cwyll's, earned from total changes logged.",
  "Click either panel to log a change; found changes are ringed in red on both",
  "panels with a running counter. Hint system (three hints per scene, fewer in",
  "harder modes), per-scene timer, scoring with time and accuracy bonuses,",
  "miss penalties, level-select map proving all 100 scenes, and progress",
  "saved in localStorage. Fully offline canvas game, no libraries, no network.",
].join("\n");

function main(): void {
  mkdirSync(out, { recursive: true });

  // Output first: the game itself, then the screenshots beside it.
  cpSync(join(here, "game"), join(out, "game"), { recursive: true });
  if (existsSync(join(here, "screenshots"))) {
    cpSync(join(here, "screenshots"), join(out, "screenshots"), {
      recursive: true,
    });
  }

  // The judge's dossier, built by the vendored make.fun library from the
  // game tree and screenshots just copied out (caps mirror the scorer's).
  const caps: DossierCaps = {
    text_max_bytes: 163840,
    screenshots: { max: 4, max_bytes: 262144 },
    game_max_files: 993,
    game_max_bytes: 50331648,
    game_path_max_bytes: 1000,
  };
  try {
    writeFileSync(join(out, "dossier.json"), buildDossier(out, caps));
  } catch (err) {
    console.error("dossier refusal:", err);
    process.exitCode = 1;
    return;
  }
  void DESCRIPTION;

  // Non-essential extras: never let these fail the build.
  try {
    writeFileSync(join(out, "title.txt"), TITLE + "\n");
  } catch {
    /* ignore */
  }
  try {
    if (existsSync(join(here, "README.md"))) {
      cpSync(join(here, "README.md"), join(out, "README.md"));
    }
    if (existsSync(join(here, "LICENSE"))) {
      cpSync(join(here, "LICENSE"), join(out, "LICENSE"));
    }
  } catch {
    /* ignore */
  }

  console.log("Tide Book built to", out);
}

main();
