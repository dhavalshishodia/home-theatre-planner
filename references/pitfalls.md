# Pitfalls - mistakes made or caught while building the worked example

Each one is a check to run on every project.

## Geometry and optics
1. **Lens-shift convention.** A long-throw projector was first modelled flush on the
   ceiling because "+/-120 % vertical shift" looked generous. Read as offset in
   half-image-heights, it only allows the image edge ~0.1 image-heights from the
   lens axis -> the lens had to come down to 2.21 m on a 0.7 m drop pole. Always run
   `av_calc.py offset` with the maker's convention and say which you assumed.
2. **Long-throw ALR minimum throw.** A screen needing 1.5 x image width (3.3 m for
   100") was paired with a projector that could only sit 2.8 m back. Check throw
   against the screen's minimum, not just the projector's zoom.
3. **Triple-laser speckle.** Angular-reflective long-throw ALRs (e.g. CineGrey 3D/
   4D/5D) are listed as not triple-laser compatible. Matte white or plain grey
   instead.
4. **UST beam vs centre speaker.** A centre speaker below the screen would sit in
   the UST beam. It went above the screen, tilted down ~26 deg - and that moves the
   dialogue up; say so.
5. **Console height vs UST offset.** A taller console raises a UST image by the same
   amount; a 73 cm console would have pushed a 100" screen into the centre speaker.
   Scale or swap furniture before moving the screen.
6. **Cove and slab.** In-ceiling speakers were placed in a central area that was
   bare slab; only the 30 cm cove band had a cavity. Ask about ceiling construction.
7. **Up-firing under a cove.** Soundbar height drivers under a cove reflect off the
   cove underside, not the flat ceiling - weaker effect; don't add ceiling
   absorption above them.

## Layout and safety
8. **Stands in walkways.** A surround stand landed in the only path from a staircase,
   another 35 cm from the top step. Check walkways, stair heads and door swings.
9. **Receiver in a cabinet.** A 17 cm-tall AVR didn't fit the chosen console's 10 cm
   open shelf; behind a door it overheats. Check internal heights and venting.
10. **Delivery.** 98-100" TVs on an upper floor reached by a turning staircase may not
    fit; ask for boxed dimensions.
11. **Fire and escape.** Curtains across stair openings must be flame-retardant and
    easy to open.

## Products and sources
12. **Retailer listing errors** were frequent: wrong resolution, impossible lumens,
    lamp sold as laser, wrong lens shift, mismatched screen fabric. Second source
    always.
13. **Regional variants** differ (panel, brightness, OS). Confirm the local model.
14. **Smart OS gaps**: some projectors have no certified streaming apps - budget a
    streamer.
15. **Overkill brightness**: a 5,700-lumen projector on 100" in a curtained room is
    wasted money; recommend the cheaper sibling unless daytime use is required.
16. **Grey imports** have no local warranty.

## Modelling and rendering
17. **Focus by object** blurred a render because the focus object's origin was at the
    world origin. Focus by distance.
18. **Blank pages** in documents came from a page-break paragraph that fell at the
    bottom of a page. Use page-break-before on the next heading.
19. **Duplicated collections share materials.** Changing a material in one variant
    changes all - copy it first when a variant needs its own (e.g. screen content).
20. **Downloaded models' orientation.** One speaker model's front faced +Y; check
    before aiming.
21. **Remote tool timeouts.** Long renders called directly can time out; use the
    timer queue and poll.
22. **Sandbox network.** BlendKit API calls may fail from the agent's sandbox; run
    them inside Blender on the person's machine.
23. **Symmetric shift assumption.** Lens shift is often asymmetric (e.g. +10% up,
    0% down on a fixed-offset projector). Give `av_calc.py offset` the real range
    (`--range MIN MAX` or `--shift-up/--shift-down`), not +/- one number.
24. **Elevation past overhead.** Height speakers behind the listener have elevations
    above 90 deg in Dolby's convention (0 = front, 90 = overhead, 180 = behind).
    A "45 deg" top-rear means 135 deg. Read height angles in side view: an
    in-line speaker 1.2 m to the side looks "low" along the diagonal but is at
    the right side-view angle. `av_calc.py speakers` reports both.
25. **Amplifier sized by room area only.** An 86 dB speaker at 2.7 m needs over
    1 kW for 105 dB reference peaks (with 3 dB headroom); at 95 dB it needs ~115 W. Run
    `av_calc.py spl` with the real sensitivity and listening level.
26. **EQ boosting a null.** A deep, narrow bass dip at one seat is a cancellation;
    boosting it wastes power. Move the sub or seat, or add a second sub.
27. **HDMI port mismatch.** Many TVs have only two full-bandwidth HDMI 2.1 ports,
    and one may be the eARC port. Plan which source goes where before buying an AVR.
28. **Shared mesh data on duplicates.** `duplicate_tree` shares mesh data, so
    swapping a material on a copy also changes the original. `remap_materials`
    now copies the mesh first; do the same in any hand-written swap.
