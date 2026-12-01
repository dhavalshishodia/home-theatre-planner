# Compatibility checks

Run every proposed pairing through these before recommending it. Report a failed
check as a plain warning with the fix.

## Projector <-> screen
| Check | Pass condition | If it fails |
|---|---|---|
| Throw type | UST -> UST/CLR/lenticular or matte; long/short throw -> matte, grey or long-throw ALR | Change screen type |
| Minimum throw | Throw ratio >= screen's minimum (many ALRs: 1.4-1.5 x image width) | Move projector back, smaller image, or matte/grey screen |
| Light source | RGB triple laser -> maker lists the screen as triple-laser compatible (low speckle) | Matte white / plain grey |
| Mount geometry | Angular-reflective ALR: projector near screen-top height; lenticular UST ALR: projector below | Other screen |
| Gain vs brightness | Resulting nits suit the room (`av_calc.py nits`) | Grey screen / Eco mode, or brighter projector |
| Frame | UST or walkway -> fixed tensioned frame | Change frame |

## Projector <-> room
| Check | Pass condition |
|---|---|
| Throw distance | Inside zoom range at an achievable mount point (`av_calc.py throw`) |
| Offset / shift | Lens height inside the window from `av_calc.py offset` (correct convention!) |
| Beam path | Nothing in the frustum: speakers, fans, pendant lights, heads of standing people, curtain tracks |
| Clearance | Ceiling projectors >= 2.0 m above floor where people walk |
| Fixing | Drop poles anchored into slab; check joists/false ceiling |
| Smart OS | Certified streaming apps, or budget a streamer |
| Noise | Fan noise near the seats (especially short throws behind the sofa) |

## Speakers <-> electronics
| Check | Pass condition |
|---|---|
| Impedance | AVR rated for the speaker's nominal (and minimum) impedance; >= 6-ohm rating for 8-ohm speakers |
| Channel count | AVR processes and amplifies X.Y.Z (e.g. 5.1.4 needs 9 amp channels or external amps) |
| Sensitivity vs room | Low-sensitivity (< 86 dB) speakers in big rooms need serious power |
| Timbre | Fronts, centre and surrounds from the same family where possible |
| Sub integration | Crossover set (~80 Hz); sub output count for multiple subs |
| Wireless systems | Rears/sub pair only with the same brand's bar; TV-sync features (Sony Acoustic Center Sync, Samsung Q-Symphony) need matching TV brands |

## Height channels <-> ceiling
| Ceiling | In-ceiling speakers | Up-firing modules / soundbar Atmos |
|---|---|---|
| False ceiling / cove (>= 100 mm void) | Yes - check joists, LED strips, curtain tracks | Yes |
| Concrete slab | No - use surface/on-ceiling speakers | Yes if flat and reflective |
| Very high (> 3.6 m) or sloped | Possible with aimable models | Weak effect |
| Acoustic panels overhead | Fine | No - absorbs the reflection |

## Display <-> sources
- HDMI 2.1 (4K120, VRR) for consoles; eARC for lossless audio return.
- Dolby Vision support on display *and* source if it matters (not every brand
  supports it).
- Enough inputs on AVR/display for all sources.

## Delivery and mounting
- Box dimensions fit stairs, turns, lift, doors.
- Wall can carry the TV/screen weight with the bracket's leverage.
- Speaker stands don't sit in walkways or stair landings (trip hazards).
