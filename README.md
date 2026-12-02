# Home Theatre Planner

A Claude skill for planning a home theatre in a real room: it gathers the brief,
does the maths, fact-checks products, builds budget tiers, and (if you want them)
models the room in Blender, renders it photorealistically and writes a dark-theme
proposal document.

![Tier 1 render](examples/lobby-12x15ft/renders/tier1_se_corner.png)

> **Want a layout drafted for you?** [Home Theatre Planner Pro](https://www.agensi.io/r/DHAVALSHISHODIA?to=/skills/home-theatre-planner-pro-room-layouts-and-client-kit)
> turns a short brief into a complete first-pass design, handles L-shaped and
> open-plan rooms, and ships eight worked rooms with plans and renders.
> One-off $19. [See what's included ↓](#pro-version)

## What it does
- **Intake**: asks about the room, use, light, budget tiers, delivery route, and
  whether you want Blender renders and documents.
- **Calculations** (`scripts/av_calc.py`): viewing angle, throw ratio, lens
  offset with asymmetric shift ranges (both maker conventions), on-screen
  brightness, daylight lumens, speaker azimuth and 0-180 deg side-view elevation with
  per-role checks, SPL-based amplifier sizing, multi-row riser heights, room
  modes, 1/2/4-sub layouts, octave-band RT60, HDMI bandwidth, CEDIA/CTA-RP22
  level check, seat checks.
- **Plans** (`scripts/draw_plans.py`): dimensioned floor plan and reflected
  ceiling plan (PDF + PNG) from the room JSON.
- **Measurement** (`scripts/rew_import.py`): reads REW text exports, lists
  peaks/dips against room modes and seat-to-seat bass variation.
- **Design rules and compatibility checks**: screens vs projector type and laser
  speckle, ALR minimum throw, UST beam clearance, in-ceiling vs slab, impedance,
  TV delivery and mounting.
- **Sourcing discipline**: manufacturer sheet > independent measurement >
  retailer; listing-error patterns; dated prices; grey-import warnings.
- **Blender** (optional): room shell from JSON, accurate placement of screens,
  projectors on drop poles, speakers aimed at the seat, beam pyramids for clearance,
  one collection per tier.
- **Renders** (optional): the lighting, camera and material recipe that stopped the
  images looking like CGI, plus a non-blocking render queue.
- **Proposal** (optional): JSON -> .docx/.pdf with computed totals
  ("Optimised for Cost" vs "Optimised for Experience"), a TV-route comparison and
  a bill of quantities with all-in totals (installation, tax, contingency).
- **Handover**: installation checklist; optional calibration guide and glossary.

## Layout
```
SKILL.md                     entry point - workflow and hard-won warnings
references/                  intake, design rules, compatibility, sourcing,
                             signal chain, HDR, measurement, standards (RP22),
                             blender, rendering,
                             proposal, installation, calibration, glossary,
                             pitfalls, worked example
scripts/av_calc.py           calculators (no dependencies)
scripts/draw_plans.py        floor + reflected ceiling plans (matplotlib)
scripts/rew_import.py        REW text-export reader
scripts/check_deps.py        reports which optional tools are installed
tests/                       regression tests (python3 -m unittest discover -s tests)
scripts/blender/             ht_blender.py, render_tools.py, blendkit_tools.py
scripts/proposal/            build_proposal.js (+ package.json)
examples/lobby-12x15ft/      room.json, proposal.json, plans, renders, example PDF
evals/test_prompts.md        prompts to re-test the skill
```

## Install
- **Download**: versioned zips are on the tags page -
  [v2.0.0](https://github.com/dhavalshishodia/home-theatre-planner/archive/refs/tags/v2.0.0.zip).
- **Claude Code**: copy or clone this folder into `~/.claude/skills/home-theatre-planner/`.
- **Claude apps**: zip the folder and upload it as a skill.

Optional tools (`python3 scripts/check_deps.py` reports what's missing):
- matplotlib for plans.
- Blender 4.x/5.x with a Blender MCP server, and the BlendKit add-on for assets.
- Node.js with `npm i docx` (in `scripts/proposal/`), LibreOffice and poppler
  for the proposal.

## Quick examples
```bash
python3 scripts/av_calc.py view --diag 100 --distance 2.7
python3 scripts/av_calc.py offset --lens-z 2.20 --bottom 0.85 --diag 100 \
        --inverted --convention full --offset 105 --shift-up 10
python3 scripts/av_calc.py spl --sens 86 --distance 2.7 --target 100 --amp-w 105
python3 scripts/av_calc.py modes 4.57 3.66 3.05
python3 scripts/draw_plans.py examples/lobby-12x15ft/room.json -o plans.pdf
node scripts/proposal/build_proposal.js examples/lobby-12x15ft/proposal.json out.docx
```

## Worked example
An upper-floor lobby (12 x 15 ft) with two open stairwells: three projector tiers
(UST, ceiling long-throw, budget laser), a TV route, renders and the full proposal.
See [`references/worked-example.md`](references/worked-example.md) and
[`examples/lobby-12x15ft/proposal_example.pdf`](examples/lobby-12x15ft/proposal_example.pdf).

| Top tier | Mid tier | Eco tier |
|---|---|---|
| ![](examples/lobby-12x15ft/renders/tier1_behind_sofa.png) | ![](examples/lobby-12x15ft/renders/tier2_front_left.png) | ![](examples/lobby-12x15ft/renders/tier3_se_corner.png) |

Prices in the example are Indian rupees as of December 2026 and are illustrative
only.

## Pro version
This free skill checks and documents a design. **Pro drafts the design for you**,
so you start from a sound layout instead of a blank room.

[![Eight Pro library rooms rendered in Blender](docs/pro-library-preview.jpg)](https://www.agensi.io/r/DHAVALSHISHODIA?to=/skills/home-theatre-planner-pro-room-layouts-and-client-kit)

- **Brief in, layout out.** Give the room size, seats, display and speaker
  format. One command returns the screen size for an immersive ~40° view, seat
  rows and riser height, every speaker placed at Dolby angles, sub positions,
  room modes, reverberation time, and dimensioned floor and ceiling plans.
- **Real rooms, not just boxes.** Describe L-shaped, angled, alcoved or
  open-plan rooms with an outline and mark the cinema area. Pro checks it fits,
  works out which sides are real walls, moves open-side speakers onto stands
  and flags the bass and sound-spill trade-offs.
- **Eight worked rooms to start from.** Bedroom den, daylight living room,
  apartment media room, two dedicated rooms, a low-ceiling basement, a long
  narrow room and an L-shaped open-plan space - each with its layout, plans,
  photoreal renders and the watch-outs to discuss. Copy the nearest one, enter
  your dimensions, regenerate.
- **Client-ready kit.** Intake form, proposal and bill-of-quantities templates,
  and a handover checklist.
- **Everything in the free skill**, plus a licence to use it on client projects.

**[Get Pro for $19 on Agensi →](https://www.agensi.io/r/DHAVALSHISHODIA?to=/skills/home-theatre-planner-pro-room-layouts-and-client-kit)**

## Sources for the design rules
Dolby's setup and Atmos speaker guides, the CEDIA/CTA-RP22 Immersive Audio
Design Recommended Practice, the HDMI 2.1b/2.2 specification overviews, REW
documentation and manufacturer spec sheets - see `references/design-rules.md`
and `references/standards.md`.

## Licence
MIT. Downloaded BlendKit/third-party assets are **not** included and keep their
own licences; the scripts rebuild the room instead.
