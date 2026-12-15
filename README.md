# The Harbourmaster's Tide Book, St. Cwyll's 1911

[![make.fun bounty](https://make.fun/badge/best-spot-the-difference-game-20261215-0400.svg)](https://make.fun/bounty/best-spot-the-difference-game-20261215-0400)
[![rank](https://make.fun/badge/best-spot-the-difference-game-20261215-0400/kimikuman12/harbourmaster-tide-book/rank.svg)](https://make.fun/bounty/best-spot-the-difference-game-20261215-0400)
[![reward](https://make.fun/badge/best-spot-the-difference-game-20261215-0400/kimikuman12/harbourmaster-tide-book/reward.svg)](https://make.fun/bounty/best-spot-the-difference-game-20261215-0400)

Built for the [make.fun](https://make.fun) spot-the-difference bounty.

## The twist

It is the **same harbour corner painted twice** — at low tide (06:10) and
again at high tide (12:10), six hours later. Boats that sat tilted in the mud
now float upright. The stone causeway to the lighthouse drowns to a row of
posts. Crates bob instead of stacking, gulls resettle on new perches, the
buoy drifts, the chimney stops smoking, and the harbourmaster's cat moves
from the fish crates to his shoulder. You are the harbourmaster's clerk:
**log every change the tide made before the harbour bell rings.**

## What's inside

- **100 seeded scenes** across **7 quays**: Customs Quay, Fishmarket Steps,
  Lighthouse Causeway, Coal Wharf, Ferry Landing, Net Lofts, and the Outer
  Mole. Each scene is generated from a seed, so both panels share one scene
  model and differ only in that scene's **5–12 tide-changes**, drawn from
  12 change types (floating boat, drowned causeway, relocated cat, resettled
  gulls, bobbing crates, harbour flag, lighthouse lamp, sail colour,
  drifting buoy, chimney smoke, lit window, rolling barrel).
- **6 modes**: Classic Log, Bell Timer, No Hints, Lantern Night,
  Precision (three misses end the log), and Marathon (three scenes back to
  back).
- **12 ranks**, from Mudlark to Harbourmaster of St. Cwyll's, earned from
  your total changes logged across all scenes.
- Click either panel to log a change — found changes are ringed in red on
  **both** panels, with a running counter ("4 / 9 tide-changes logged").
- Hint system, per-scene timer, scoring with time/accuracy bonuses and miss
  penalties, a level-select map of all 100 scenes, and progress saved in
  `localStorage`.

## How to play

Open `game/index.html` in any browser. It is a fully offline canvas game —
no libraries, no network. Pick a quay and scene (or press *Next scene*),
choose a mode, then click every spot where the high-tide panel differs from
the low-tide panel. Finish the log before the bell for the time bonus.

## Screenshots

- `screenshots/1-play.png` — mid-game: twin tide panels, four changes ringed.
- `screenshots/2-map.png` — the 7 quays and the 100-scene log book.
- `screenshots/3-rank.png` — ranks and progression on the Outer Mole.

Screenshots are rendered by `tools/shots.py` (Python standard library only),
which paints the same harbour scene model the game uses.

## Build

`node main.ts` copies `game/` and `screenshots/` to `MAKEFUN_OUTPUT_DIR`
(or `/output`) and writes `dossier.json`.

MIT licensed. See `LICENSE`.
