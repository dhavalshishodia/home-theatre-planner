# Photoreal renders (only if the person asked for them)

Tools: `scripts/blender/render_tools.py`, `scripts/blender/blendkit_tools.py`
(BlendKit add-on installed and logged in for downloads).

## What made renders stop looking like CGI (in order of impact)
1. **Lighting scene**: lights on (warm ~2700 K cove + sconce) with a film playing.
   A dark "movie mode" room with the screen as the only light reads as CGI. Ask the
   person which scene they want; recommend this one.
2. **Level cameras** (two-point perspective): pitch exactly 90 deg, roll 0, frame
   with lens shift. Vertical lines stay vertical, like interior photography.
3. **Real assets**: BlendKit models for sofa, console, speakers, doors, rug, coffee
   table; real PBR materials for walls, carpet, curtains, wood, stone.
4. **Detail**: bevels on every hard edge, skirting boards, closed doors (open
   doorways render as black voids), slight curtain irregularity (displace
   modifier), a rug and a coffee table.
5. **Camera finish**: AgX, exposure 0, f/4 depth of field focused by **distance**.

Still CGI-looking after all that: simple box speakers, a drawn image on the screen
(use a real still the person supplies), and perfectly clean surfaces. Further
steps if wanted: a floor lamp and downlights left on, small imperfections (switches,
sockets, fabric creases), and in-camera glow, vignette and grain.

## Materials (BlendKit)
- Search from Blender's Python (`search("grey carpet", "material")`) - the sandbox
  may block the API. Download onto a target object; then `box_uv()` it.
- Check the colour against the brief: textures are often darker or tinted.
  Lift a grey plaster to off-white with RGB->BW -> Map Range (0.03-0.12 ->
  0.96-1.02) -> Multiply by the paint colour; lower the normal strength if walls
  look blotchy.
- Tile textures (e.g. "granite tile") show grid lines on stair treads - use slab
  textures instead.
- Velvet: hue/saturation node to hit the requested colour; remove alpha links.
- Share materials across variants deliberately (changing one changes all).

## Cameras (per variant, same positions offset in x)
1. Behind the seating, looking at the screen wall (lens ~20 mm, focus ~3 m).
2. From a front corner looking back at the seating and rear speakers (16 mm, ~2 m).
3. From the opposite rear corner at eye height, showing the whole layout (15 mm).
Use `level_camera()`; nudge positions so no curtain or column fills the foreground.

## Screen content
`film_frame_on_screen(surface, image)` with 0-1 UVs (`planar_uv_xz`). Emission
strength ~3. Prefer a real still the person provides (they must have the right to
use it); `make_placeholder_frame()` draws a copyright-free sunset otherwise.

## Rendering
- `setup_cycles(512)`; preview first at 40 % and 48 samples, look at every angle,
  fix, then render finals at 100 %.
- Use `queue_renders()` - one frame per timer tick, writes `_done.txt`, restores
  collection visibility. Poll for the marker (sleep 60-120 s per frame).
- Hide helper objects (beam pyramids, labels, boolean cutters) with `hide_render`.
- Show only the variant being rendered (others `hide_render = True`).
- Write outputs next to the .blend in a `Renders/` folder; send them to the person
  from there (stage the files if you work in a separate sandbox).
