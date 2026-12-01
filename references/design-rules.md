# Design rules

Numbers here are starting points; confirm with `scripts/av_calc.py` for the actual
room. Sources are listed at the end.

## 1. Buying order and budget balance
- Choose the **screen size** first, then **speakers** matched to the room and budget,
  then the **AVR/amp** matched to the speakers [4].
- Don't pair a large display with a cheap soundbar; Atmos makes audio matter more [1].
  Spend on speakers before electronics [4]. Reject "AVR should cost 1.5x the
  speakers" - it inverts the priority.
- Don't copy a published system; design for this room [4].

## 2. Screen size and seating
- Horizontal viewing angle = 2 * atan(width / 2d).
  - < 30 deg: small (below SMPTE minimum).
  - 30-36 deg: TV-room feel.
  - **36-40 deg: cinema target (THX).**
  - 40-50 deg: very immersive / front-row; check comfort with fast motion [1].
  - Width close to seating distance (1:1) is too close; half the picture ends up in
    peripheral vision [4].
- Dolby's "distance = 1.5 x diagonal" (e.g. 75" -> 2.9 m) is a conservative TV-room
  rule [3]; treat it as the minimum size, not the target. Projectors commonly run
  100-150" [3]. Note: one widely-copied blog states "screen = 1.5-2.5 x distance" -
  that is backwards; it is distance = 1.5-2.5 x diagonal.
- Screen centre near seated eye level (~1.0-1.2 m) for TVs; projection screens
  usually sit with the bottom edge ~0.6-0.9 m. Never mount above a fireplace [4].
- Seat on the screen centreline where possible [3]; check every seat's off-axis
  angle (`av_calc.py seats`).
- Multiple rows: calculate riser height and screen height so every seat sees the
  whole image [1].

## 3. Projectors
- **Throw ratio** = throw distance / image width. Check the zoom range against the
  real mounting position (`av_calc.py throw`). Leave room for the body depth and any
  cables behind it.
- **Offset and lens shift**: makers define these differently (full-height vs
  half-height percentages). Read the definition, then `av_calc.py offset`. Lens
  shift beats keystone (keystone throws away resolution).
- **Ceiling mounts**: inverted image goes *down* from the lens. If the lens must sit
  close to the image top (small offset), a drop pole is needed; anchor it into
  the slab, not gypsum. Leave >= 2.0 m walking clearance.
- **UST**: sits 0.1-0.5 m from the wall; needs a perfectly flat, tensioned screen;
  nothing may sit in the beam between lens and screen bottom (e.g. a centre speaker).
- **Brightness** (`av_calc.py nits`): dark room SDR target ~48-100 nits; HDR in a
  dark room benefits from ~150-300. Very bright projectors in dark rooms: use Eco
  mode or a grey screen. Daytime: `av_calc.py daylight`.
- **Light source**: RGB triple laser (wide colour, can show speckle on textured or
  high-gain screens), laser-phosphor, LED, hybrid. Speckle matters for screen choice.
- "ISO", "ANSI" and "LED/light-source lumens" are not comparable; never compare a
  marketing "LED lumens" figure with ANSI.
- Smart OS: check whether the projector has certified Netflix etc.; otherwise budget
  a streaming box.

## 4. Screens
- **Matte white (gain ~1.0-1.3)**: works with every projector type, best uniformity;
  needs light control. Lowest speckle.
- **Plain grey (gain ~0.8-1.0)**: deepens blacks in dark rooms with bright
  projectors; works with all throws.
- **Long-throw ALR (angular-reflective, Fresnel)**: rejects light from above/sides;
  usually needs throw ratio >= 1.4-1.5 to avoid hot-spotting, a projector roughly
  in line with the screen top, and most are NOT RGB-triple-laser compatible.
- **UST ALR (CLR / lenticular)**: only for UST projectors below the screen; useless
  for ceiling-mounted long-throw.
- **Fixed tensioned frames** for UST and for any screen in a walkway; acoustically
  transparent (woven/perforated) only if speakers go behind it.
- 16:9 suits most content; 2.35:1 only for film enthusiasts with masking [2].
- Matte, dark surroundings near the screen; avoid polished stone, gloss paint and
  glossy furniture finishes that reflect the image [1][4].

## 5. TVs instead of projectors
- Better for daytime and mixed use; ~ the same cost per inch only at <= 85-100".
- Check: local-dimming zones (independent reviews, not brochures), peak HDR
  brightness, OS/app support, Dolby Vision support (not all brands), HDMI 2.1/eARC.
- 98-100" sets: 60-80 kg, boxes ~2.4 x 1.5 m - check stairs/lift and wall strength.
- Glossy panels reflect lamps and windows; plan lighting accordingly.

## 6. Speakers and layout
Notation X.Y.Z = ear-level . subwoofers . height speakers [3].

| Channel | Typical placement (from main seat) |
|---|---|
| L / R | 22-30 deg either side of centre, tweeters at seated ear height, toed in |
| Centre | 0 deg, as close to screen centre as possible, tilted to ear |
| 5.1 surrounds | 110-120 deg, ~0.5-1 m above ear |
| 7.1 side surrounds | 90-110 deg |
| 7.1 rear surrounds | 135-150 deg |
| Top front / top rear | 30-55 deg elevation, in front of / behind the seat |
| Top middle (x.x.2) | 65-100 deg elevation (near overhead) |

- LCR and surrounds roughly equidistant from the listener ("triangles") [3]; the
  AVR's distance settings correct small differences.
- Fronts: tweeters at seated ear height, aimed at the main seat [2][4]. Surrounds
  slightly above ear [2].
- **Never** use round down-firing ceiling speakers as L/C/R - dialogue detaches from
  the screen [4].
- Bookshelf speakers stay upright (vertical driver alignment) [4]. In a cabinet,
  pull speakers flush with the front edge and damp the cavity [4].
- **Centre channel matters most** for dialogue [4]. Horizontal
  woofer-tweeter-woofer centres lobe off-axis; for wide sofas prefer a 3-way centre
  or audition from the end seat.
- Keep a clear path between fronts and seats - low tables in between smear
  clarity [4].
- In-ceiling Atmos speakers need ~100 mm cavity depth (false ceiling or cove); a
  concrete slab needs surface-mount or up-firing modules instead. Up-firing modules
  need a flat, reflective ceiling at ~2.2-3.6 m; don't put absorption above them.
- Wireless rears and soundbar systems: place rears at ear height or slightly above,
  slightly behind the seat.

## 7. Subwoofers and bass
- At least one sub; larger rooms or uneven bass -> two subs, ideally on opposite
  mid-walls [3][4]. Corner placement gives more output but excites more modes.
- Avoid putting the main seat at the room's exact centre (length or width) - it is
  a bass null with one sub. Seats against a wall get ~+6 dB of bass [4].
  `av_calc.py modes` gives the modes and nulls.
- Set LCR and surrounds to "small" and high-pass at ~80 Hz (lower only for genuinely
  full-range speakers) [4].

## 8. Electronics
- AVR rated into **6-ohm** loads or lower; check real power with 2 channels driven
  where possible. Big rooms or demanding speakers -> external amp for LCR via
  pre-outs [4].
- Power class by room area (Dolby): < 19 m2 50-100 W/ch; 19-46.5 m2 80-150 W/ch;
  > 46.5 m2 100-150 W/ch minimum [3].
- HDMI 2.1 throughout; eARC for TV/projector-to-AVR/soundbar audio return [3].
  Lossless Dolby TrueHD / DTS-HD MA needs HDMI, not optical [4].
- Enough HDMI inputs for future sources; pre-wire for future speakers [2].
- Ventilation: AVRs run hot - open-backed cabinet and >= 100 mm above.
- Sources: set to Bitstream (not LPCM); set stereo inputs to upmix (Dolby Surround)
  per input on the AVR [1].

## 9. Acoustics
- Hard rooms blur dialogue; soft furnishings, carpet with underlay, heavy pleated
  curtains and panels absorb [1][2].
- Tests: **clap test** (long decay, slap or flutter echo = treat it) and **speech
  test** (someone talks from the centre-speaker position while you walk the
  room) [4].
- Panels for first reflections: >= 75 mm fibreglass or solid foam; thin foam only
  dulls the treble [4].
- Bass traps go in corners and wall-ceiling junctions; check they're physically
  possible (open sides, doors, stair openings remove corners).
- Target RT60 ~0.2-0.4 s for a home theatre (`av_calc.py rt60`).
- Acoustic curtains absorb echo and block light; they do **not** isolate sound
  from neighbours - door seals and mass do that.

## 10. Light and finishes
- Dark, matte walls and ceiling near the screen (at least the screen wall and the
  first metre of ceiling) [1][4].
- Dimmable, scene-based lighting (cove LEDs, sconces) - "movie / pause / normal";
  no glare sources in the screen's reflection path [2].
- Blackout for windows; heavy curtains for stair openings [3].
- Hide or dim bright LEDs and displays (AVR front panel, power strips) [4].

## 11. Power and safety
- Total the system's draw and check the circuit; keep all AV gear on one circuit
  and earth to avoid hum [1].
- Surge protection at minimum; online UPS or stabiliser where mains is unstable.
- Fire-rated (inherently FR) curtain fabric, especially near stairs/escape routes
  and LED coves; curtains across stairs must open easily and not trail.

## Sources
1. Audio Advice, "Top home theater mistakes".
2. SH Digimedia, "7 mistakes to avoid when setting up a home theatre".
3. Dolby (India), "Home theater setup guide".
4. Audioholics, "Common home theater setup mistakes".
Plus Dolby's speaker-placement guidelines for the angle table and manufacturer
spec sheets for product specifics.
