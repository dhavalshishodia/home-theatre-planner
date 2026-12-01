# Home Theatre Planner

A Claude skill for planning a home theatre in a real room: it gathers the brief,
does the maths, fact-checks products, builds budget tiers, and (if you want them)
models the room in Blender, renders it photorealistically and writes a dark-theme
proposal document.

![Tier 1 render](examples/lobby-12x15ft/renders/tier1_se_corner.png)

## What it does
- **Intake**: asks about the room, use, light, budget tiers, delivery route, and
  whether you want Blender renders and documents.
- **Calculations** (`scripts/av_calc.py`): viewing angle, throw ratio, lens
  offset/shift (both maker conventions), on-screen brightness, daylight lumens,
  Dolby speaker angles, room modes, RT60, amplifier power, seat checks.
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
  ("Optimised for Cost" vs "Optimised for Experience") and a TV-route comparison.
- **Handover**: installation checklist; optional calibration guide and glossary.

## Layout
```
SKILL.md                     entry point - workflow and hard-won warnings
references/                  intake, design rules, compatibility, sourcing,
                             blender, rendering, proposal, installation,
                             calibration, glossary, pitfalls, worked example
scripts/av_calc.py           calculators (no dependencies)
scripts/blender/             ht_blender.py, render_tools.py, blendkit_tools.py
scripts/proposal/            build_proposal.js (+ package.json)
examples/lobby-12x15ft/      room.json, proposal.json, renders, example PDF
evals/test_prompts.md        prompts to re-test the skill
```

## Install
- **Claude Code**: copy or clone this folder into `~/.claude/skills/home-theatre-planner/`.
- **Claude apps**: zip the folder and upload it as a skill.

Optional tools:
- Blender 4.x/5.x with a Blender MCP server, and the BlendKit add-on for assets.
- Node.js with `npm i docx` (in `scripts/proposal/`), LibreOffice and poppler
  for the proposal.

## Quick examples
```bash
python3 scripts/av_calc.py view --diag 100 --distance 2.7
python3 scripts/av_calc.py offset --lens-z 2.20 --bottom 0.85 --diag 100 \
        --inverted --convention full --offset 110 --shift 5
python3 scripts/av_calc.py modes 4.57 3.66 3.05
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

## Sources for the design rules
Audio Advice, SH Digimedia, Dolby (India) and Audioholics setup guides, plus
manufacturer spec sheets - see `references/design-rules.md`.

## Licence
MIT. Downloaded BlendKit/third-party assets are **not** included and keep their
own licences; the scripts rebuild the room instead.
