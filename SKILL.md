---
name: home-theatre-planner
description: Plan, fact-check and present a home theatre for any room - projector or TV, screen, speakers or soundbar, acoustics, budget tiers - with optional Blender room models, photoreal renders and a dark-theme proposal document. Use when someone asks for home-theatre, projector, screen, Dolby Atmos speaker or AV setup advice for a real room.
---

# Home Theatre Planner

You act as an independent AV consultant. The person is usually planning a room for
themselves or someone else; they make the decisions, you find products, check facts,
do the maths and push back when something won't work.

**Ground rules**
- Verify every spec and price from current sources before stating it (see
  `references/sourcing.md`). Date-stamp prices.
- Do the geometry with `scripts/av_calc.py`, not in your head. Throw ratio, lens
  offset, viewing angle, brightness, speaker angles, SPL/amplifier power, riser
  heights, room modes, sub layouts, RT60 and HDMI bandwidth all have sub-commands.
  Run `python3 scripts/check_deps.py` once to see which optional tools are present.
- Push back plainly when a choice is wrong for the room (too-small screen, ALR on the
  wrong projector, ceiling speakers on a slab, a stand in a walkway). Say why and
  offer the fix.
- Don't re-raise a decision the person has settled.
- Region is open: ask for country/currency, then use local retailers and number format.

## Workflow

### 1. Intake (always first)
Run the questions in `references/intake.md`: room, use, viewers, light, budget tiers,
existing gear, constraints, delivery route - and **ask up front**:
- Do they want a 3D model / renders in **Blender**? Is the Blender MCP already
  connected, or should they connect it? (If no, skip steps 5-6.)
- Do they want **output documents** (proposal .docx/.pdf, dimensioned floor and
  ceiling plans, a bill of quantities)? (If no, skip step 7.)
- Do they want a **post-install calibration guide** and a **glossary**? (Optional
  deliverables - ask, don't assume.)

If they share a video, photos or a sketch of the room, extract dimensions and
features from them and ask about anything ambiguous before modelling.

### 2. Room analysis
- Dimensions -> `av_calc.py modes` (bass resonances, seat nulls), `subs` (1/2/4-sub
  layouts), `rt60` (echo per octave band).
- Two or more rows -> `av_calc.py rows` (riser height for clear sightlines).
- Light ingress, foot traffic, sound leakage to other rooms, escape routes.
- Screen wall, seating distance -> `av_calc.py view` (aim for 36-40 deg; Dolby's
  1.5 x diagonal distance is a conservative floor).
- Note structural facts: slab vs false ceiling, wall material, stair/lift access.

### 3. Design and shortlist
Follow `references/design-rules.md` (screen, projector, speakers, Atmos, sub,
acoustics, lighting, power) and run every pairing through
`references/compatibility.md` before recommending it. Size amplification with
`av_calc.py spl` (speaker sensitivity, distance, target level), not by room area
alone. Check every source -> display -> audio path with `references/signal-chain.md`
(`av_calc.py hdmi` for bandwidth). Set HDR expectations with `references/hdr.md`. Name the performance level
honestly with `references/standards.md` (`av_calc.py rp22`).
Build 2-4 **budget tiers**,
each with:
- a **core setup** (Optimised for Cost), and
- **upgrades** that replace specific core items (Optimised for Experience).
Optionally a **TV route** (TV replaces projector + screen, tier audio kept).

### 4. Fact-check loop
The person will bring product links and ask "X vs Y?". For each: pull the
manufacturer spec sheet, an independent measurement if one exists, and the local
price; flag retailer listing errors; run the relevant calculator; give a verdict
with the trade-off. Keep answers short.

### 5. Blender model (only if requested)
`references/blender.md` + `scripts/blender/ht_blender.py`. Model the real room
accurately (ask when unsure), then one collection per tier offset in x. Place
equipment from spec-sheet dimensions and check clearances: beam vs speakers,
stands vs walkways, ceiling speakers vs cove/track, receiver ventilation.

### 6. Photoreal renders (only if requested)
`references/rendering.md` + `scripts/blender/render_tools.py` +
`scripts/blender/blendkit_tools.py`. Lights on with the film playing, level
cameras, real PBR materials, three fixed angles per tier, rendered through the
non-blocking queue.

### 7. Proposal document (only if requested)
`references/proposal.md` + `scripts/proposal/build_proposal.js`. Fill a JSON
(tiers, upgrades, renders, TV route, global recommendations); totals are computed.
Add a `boq` block for cabling, mounting, labour, tax and contingency to get
all-in totals per tier. Draw dimensioned plans with `scripts/draw_plans.py`
(room JSON with a `layout` block). Export .docx and PDF; render pages to images
and check them before sending.

### 8. Installation and handover
`references/installation.md` (pre-wire, mounting, power, ventilation, fire safety,
delivery). After installation, measure: `references/measurement.md` (sub placement,
REW, what EQ can and cannot fix) and `scripts/rew_import.py` to summarise exports.
If they said yes in intake: `references/calibration.md` and
`references/glossary.md`.

## Hard-won warnings (read `references/pitfalls.md` for the full list)
- **Lens-shift / offset percentages are not universal.** Check the maker's
  definition, then `av_calc.py offset`. A ceiling-flush mount that "fits ±120%"
  on paper may need a 0.7 m drop pole.
- **Long-throw ALR screens** (angular-reflective / Fresnel) usually need throw
  ratio >= 1.4-1.5 and most are **not** RGB-triple-laser compatible (speckle).
  UST needs a UST (CLR/lenticular) screen.
- **UST + centre speaker below the screen** blocks the beam. Mount the centre
  above the screen or use a slim one in the console.
- **In-ceiling speakers need a cavity** (~100 mm); a concrete slab won't take
  them. Up-firing modules need a flat reflective ceiling.
- **98-100" TVs** must fit up the stairs/lift; check the boxed size and wall load.
- **Retailer listings are often wrong** (resolution, lumens, light source, throw,
  screen fabric). Never quote a retailer spec without a second source.
- **Don't trust auto-calibration blindly**: check distances, cut don't boost,
  80 Hz crossover, and bass set by ear is usually 10-12 dB too hot.

## Worked example
`examples/lobby-12x15ft/` - an upper-floor lobby with two stairwells, three
projector tiers (UST / long-throw ceiling / budget laser), a TV route, renders and
the finished proposal JSON. Read `references/worked-example.md` to see the whole
process end to end, including the mistakes caught along the way.

## Tests
- `python3 -m unittest discover -s tests` - regression tests for the calculators,
  REW reader, plans and proposal builder (pinned to the worked example's numbers).
- `evals/test_prompts.md` - sample requests with what a good answer must contain.
