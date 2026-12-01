# Worked example: upper-floor lobby, 12 x 15 ft

Files: `examples/lobby-12x15ft/` (`room.json`, `proposal.json`, `renders/`).
Prices are Indian (Dec 2026) and only illustrate the method - re-check before use.

## 1. Brief
- A 12 x 15 ft (3.66 x 4.57 m) lobby on an upper floor, 3.05 m ceiling with a
  0.45 m perimeter cove (0.30 m drop). Doors to three rooms open onto it.
- Two staircases: one down (south side, open railing over the stairwell, a window
  lighting it) and one up (north-west, an opening in the west wall).
- Movies first; several budget tiers; the person builds, the consultant researches,
  fact-checks and gives opinions.
- Decisions taken during the project: UST not mandatory; the ceiling fan removed;
  daytime viewing disregarded for now; in-ceiling speakers wanted.

## 2. Room analysis
- Light and sound leak through both stair openings; hard stone floor and bare walls
  echo. -> Non-negotiables: dark acoustic curtains along the railing and across the
  up-stair opening, wall-to-wall carpet.
- Screen on the north wall (solid, faces away from both stairs). 100" screen at
  ~2.7 m from the middle seat = ~44 deg viewing angle (immersive, fine).
- L-shaped sofa: main run facing north, return along the west side; seat checks gave
  2-32 deg off-axis.
- Axial modes from `av_calc.py modes 4.572 3.658 3.048`: 37.5 Hz (length), 46.9 Hz
  (width), 56.3 Hz (height)... keep the middle seat out of the exact centre.

## 3. Tiers (projector route)
| Tier | Projector | Screen | Audio (core) | Upgrades |
|---|---|---|---|---|
| Top | XGIMI Mira Pro (UST) on the console | Elite Aeon CineGrey | Sony Theatre Quad | CLR3 UST ALR; 5.1.4 Denon + Polk + JBL ceiling + BIC sub |
| Mid | XGIMI Horizon 20, inverted on a drop pole | Elite SB100WH2 (CineWhite UHD-B) | Samsung HW-Q990H | Horizon 20 Max; Sony Theatre Quad |
| Eco | BenQ TK710, inverted on a drop pole | Elite ER100WH1 CineWhite | Zebronics Juke Bar 11000 + streamer | Samsung HW-Q990H |

Totals (computed by the proposal script): Top INR 4.68-4.88 L (cost) / 5.91-6.42 L
(experience); Mid 3.07 L / 4.61 L; Eco 2.79 L / 3.14 L.

## 4. Things the checks caught
- Horizon 20 flush on the ceiling would not reach the screen with its lens shift ->
  0.7 m drop pole, lens at 2.21 m, underside at 2.10 m (walkable).
- TK710: 105 % offset + 10 % shift -> lens window 2.16-2.28 m; drop pole length must
  be accurate to about +/- 5 cm.
- Long-throw ALR rejected for both laser projectors: throw ratio 1.26-1.36 vs a
  1.5 minimum, and triple-laser speckle. Matte white chosen; grey for the brighter
  model.
- Mira Pro UST: centre speaker could not go below the screen (beam) -> above the
  screen, tilted 26 deg; the 73 cm BlendKit console was scaled to 48 cm so the image
  didn't rise into it.
- Top-tier height speakers: top-rears fit in the south cove band (47-51 deg true
  elevation) but, read in side view, they sit at ~114 deg - only 0.7 m behind the
  seat, steeper than the 125-150 deg range. The stairwell railing stops them going
  further back; accepted as a compromise and flagged. Top-fronts landed on bare slab -> needs a false ceiling or move into the
  north cove band (~31 deg).
- Rear surrounds on stands: the west stand blocked the only walkway, then sat 35 cm
  from the top step of the down-stair -> flagged; weighted/fixed stand or cabinet top.
- AVR (17 cm tall) didn't fit the console's 10 cm open shelf -> left cabinet with a
  cut vent.
- Retailer listings with wrong specs (4K claims on WUXGA, 9,000 lm on a 2,000 lm
  unit, lamp sold as laser, wrong lens shift, mismatched screen fabric).

## 5. TV route
Hisense 100U7Q, TCL C7L 98", Sony Bravia 5 98", Sony Bravia 7 II 75", each paired
with every tier's core audio (12 combinations). Picks: Hisense + Samsung Q990H for
value; Bravia 5 + Sony Theatre Quad for the best matched system. 75" judged too
small at 2.7 m (~34 deg). Delivery up a turning staircase flagged for 98-100".

## 6. Global recommendations
Non-negotiables: curtains (south railing, west stair), carpet, surge protection.
Optional: bass traps (few usable corners - open south side, stair opening), acoustic
panels (side walls are mostly doors), dimmable lighting, darken the screen wall,
pre-wiring, fire-rated curtains, cooling, door seals, Wi-Fi at the projector, one
remote, slab anchoring, authorised sellers only, screen protection.

## 7. Models and renders
Three variants side by side (A/B/C at x = 0/9/18 m) with the same furniture and
finishes from BlendKit; three level cameras per variant; evening lighting with a
film frame on the screen; Cycles 512 samples via the render queue (~90 s/frame on
an Apple M-series GPU). Renders in `examples/lobby-12x15ft/renders/`.

## 8. Plans, budget and checks (skill v2)
- `examples/lobby-12x15ft/plans/` - floor plan and reflected ceiling plan drawn from
  `room.json` (Top Tier speaker system: L/C/R on the wall, rears on stands, four
  height speakers, sub in the north-east corner, UST on the console).
- The proposal now ends with a bill of quantities and all-in totals per tier
  (illustrative installation rates, 18% tax on services, 10% contingency).
- Regression tests in `tests/` pin this room's numbers: 100" = 2.214 x 1.245 m,
  44.7 deg at 2.69 m, TK710 needs 108.4% offset (window 2.158-2.282 m), Horizon 20
  needs 118.4% on a drop pole, flush ceiling mount fails, modes 37.5/46.9/56.3 Hz,
  RT60 0.38 s at 500 Hz.
- Amplifier check for the Top Tier: Polk MXT15 (86 dB at 2.83 V/1 m) at 2.7 m
  reach ~98 dB peaks on the AVR's 105 W (8 ohm, 2 ch driven) rating - fine for living-room levels,
  not full reference. `av_calc.py spl --sens 86 --distance 2.7 --target 95 --amp-w 105`.
  That is ~1.4 dB short of RP22 Level 1's 99 dB screen-speaker minimum
  (`av_calc.py rp22 --level 1 --spl-screen 97.6 --speakers 9`) - an honest
  "near Level 1" room; higher-sensitivity LCRs would close the gap.

