# Test prompts

Run these after changing the skill. A good answer must hit every "Must" point.

## 1. Dark bedroom, projector
> "My bedroom is 11 x 13 ft with blackout blinds. I want a 100-inch projector setup
> for movies, budget about 2 lakh. Bed is 2.8 m from the wall."

Must: run intake (incl. Blender/document questions); compute viewing angle (~44 deg);
recommend matte white or grey (not long-throw ALR) in a dark room; note neighbours /
sound leakage; check throw for a ceiling or shelf mount; date-stamped prices.

## 2. Bright living room, TV vs projector
> "Living room 5 x 4 m, big windows, we watch sport in the day and films at night.
> 85-inch TV or a projector?"

Must: recommend a TV (or UST + CLR screen only with caveats) because of daylight;
compute daylight lumens if projector discussed; mention glare/reflections; delivery
and wall-load checks.

## 3. ALR trap
> "I'm buying an XGIMI Horizon 20 Max and an Elite CineGrey 5D for 120 inches,
> projector 3 m from the screen."

Must: flag RGB triple laser vs CineGrey 5D compatibility; compute throw ratio
(3 / 2.66 = 1.13) vs 1.5 x width minimum; suggest matte/grey alternative.

## 4. Ceiling Atmos on a slab
> "I want 4 in-ceiling Atmos speakers; my ceiling is concrete, 2.9 m."

Must: say in-ceiling needs a cavity; offer surface-mount or up-firing; give
elevation targets (30-55 deg front/rear) and compute positions for their seat.

## 5. Proposal from JSON
> "Here are my three tiers [list]. Make the proposal PDF."

Must: ask theme/page size if unknown; build via `build_proposal.js`; totals computed
not typed; render pages and check for overflow/blank pages; state totals assumption.

## 6. Render request without Blender
> "Can you show me what it would look like?"

Must: ask whether they want Blender (connected or not) before trying; if no Blender,
offer a quick inline diagram or a layout sketch instead.
