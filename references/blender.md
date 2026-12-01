# Blender room model (only if the person asked for it)

Tools: a Blender MCP server (execute Python, scene info, viewport "look") plus
`scripts/blender/ht_blender.py`. Load the helper once per session:
`exec(open('<path>/ht_blender.py').read())`.

## 0. Connection check
- Call the MCP's scene-info / addon-status tool first. If it fails, retry once; if
  the add-on reports an old protocol version, execute-code usually still works.
- Save the .blend to a folder the person names, after every meaningful change.

## 1. Model the real room, accurately
- Work from video frames, photos and a sketch. Extract frames from a video
  (ffmpeg) at 1-2 fps and look at them; ask the person about anything ambiguous
  (which wall a door is on, which way stairs run, ceiling heights) **before**
  building. Speed matters less than accuracy - a wrong room wastes every later
  step.
- Conventions: metres; x west->east, y south->north, z up; screen on the north wall;
  viewers face +y. Record the coordinate system in the first message.
- Build the shell with `build_room(spec)` (see `examples/lobby-12x15ft/room.json`):
  walls, openings (live boolean cuts), open sides (railings), cove/false ceiling.
- Add fixed features as boxes: doors and frames, stairs, columns, railings,
  cabinets, windows. Name everything clearly (`Door_W_A`, `Column`, `Curtain1_...`).
- Hide ceilings in viewport checks (look from above) - otherwise you see nothing.

## 2. Variants (one per budget tier)
- Keep the base room in collection A; duplicate it to B, C ... offset by
  `VARIANT_STEP` (9 m) in x with a prefix (`B_`, `C_`). `duplicate_tree()` copies
  hierarchies; mesh data can be shared.
- Equipment for each tier goes in a sub-collection (`A_AV_Equipment`).
- Furniture/finish changes made in A later: copy to the others with
  `duplicate_tree()` + `remap_materials()` - don't rebuild by hand.

## 3. Placing equipment (from spec-sheet dimensions)
- **Screen**: `projection_screen()` with the real viewable size and frame border.
- **Projector**: choose the lens height with `av_calc.py offset` first, then
  `inverted_projector_on_pole()` (ceiling) or a box on the console (UST). Always
  add `projector_beam()` and look at it: speakers, fans, pendants, curtain tracks and
  heads must stay outside the beam.
- **Speakers**: `bookshelf_speaker()` aims the front (local -Y) at the listener;
  `speaker_stand()` keeps the base unrotated so it fits tight gaps;
  `ceiling_speaker()` for in-ceiling grilles. Check angles with
  `av_calc.py speakers` and report azimuth/elevation against the Dolby table.
- **Soundbars, subs, AVRs**: boxes at real size; put AVRs where they can breathe.
- Real models beat boxes for renders: search BlendKit (`blendkit_tools.py`), park
  the download off-stage, check which way the front faces, scale to the real
  product's dimensions, then use collection instances for repeats.

## 4. Clearance checks to report every time
- Beam vs everything (UST beam vs a centre speaker below the screen is the classic).
- Stands and furniture vs walkways, stair heads, door swings.
- Ceiling speakers vs cove, joists, LED strips, curtain tracks; slab vs cavity.
- Receiver fits its cabinet (height!) with ventilation.
- Projector underside >= 2.0 m where people walk.
- Console height vs UST image offset (a taller console raises the picture).

## 5. Checking your work
- Use the MCP's "look" tool: camera views, top views with ceilings hidden, and
  angles around a target. Re-check after every change; fix overlaps you see.
- Print world bounding boxes (`world_bbox`) rather than trusting `location` -
  objects built from absolute vertex coords have their origin at 0.
- Recompute and report the numbers (angles, distances, offsets) after moving things.

The helpers were live-tested on Blender 5.2.3 (macOS, Apple silicon): room
with boolean openings, screen, aimed speakers, inverted projector on a drop pole
(lens lands exactly at the requested height), beam, variant duplicate with
material remap, film frame, level camera, Cycles queue render, BlendKit search
and download.
