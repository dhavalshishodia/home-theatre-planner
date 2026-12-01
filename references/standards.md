# Performance standards (CEDIA/CTA recommended practices)

Use these as **targets to discuss**, not pass/fail rules. They come from the
CEDIA/CTA-RP22 Immersive Audio Design Recommended Practice v1.2 (September 2023),
which is free to download from CEDIA. RP23 (immersive video) is its companion; at
the time of writing it is still being developed - check CEDIA for its status
before quoting any video targets.

## RP22 levels
- Level 1: minimum to convey basic artistic intent.
- Level 2: conveys artistic intent more accurately.
- Level 3: meets or exceeds reference commercial cinema.
- Level 4: maximum achievable on every parameter.
A room's level is the highest level met at the reference seat **and** at least one
adjacent seat. Levels are not mandatory.

## Appendix A targets (min / recommended)
| Parameter | L1 | L2 | L3 | L4 |
|---|---|---|---|---|
| Screen speakers, SPL at seat, dB(C) | 99 / 102 | 102 / 105 | 105 / 108 | 108 / 111 |
| Other speakers, SPL at seat, dB(C) | 96 / 99 | 99 / 102 | 102 / 105 | 105 / 108 |
| LFE total, SPL at seat, dB(C) | 109 / 114 | 112 / 117 | 115 / 120 | 118 / 123 |
| In-room bass extension, -3 dB, Hz | 35 / 30 | 30 / 25 | 20 / 18 | 18 / 15 |
| Seat-to-seat variance, screen speakers, +/- dB max | 5 | 3 | 1.5 | 1.5 |
| Seat-to-seat variance, other speakers, +/- dB max | - | - | 3 | 1.5 |
| Seat-to-seat variance below transition, +/- dB max | - | 4 | 3 | 2 |
| Background noise, NCB max / rec | 35 / 26 | 26 / 22 | 22 / 18 | 18 / 15 |
| Early reflections vs direct, 0-15 ms, 1-8 kHz, dB | - | -8 | -10 | -12 |
| Discrete speakers (excl. subs), minimum | 5 | 11 | 15 (13 Auro-3D) | 15 (13 Auro-3D) |

Other RP22 points used in this skill:
- Seats at least 0.5 / 0.8 / 1.2 / 1.5 m from side and back walls (L1-L4).
- Avoid seating against the back wall; if unavoidable, drop back surrounds and use
  5.1 plus the upper layer.
- Screen speakers: three if the screen's visual angle is <= 40 deg, five if >= 70 deg.
- Decay time: RT60 broadly 0.2-0.5 s.

## How to use it
- Most living rooms and lobbies are Level 1 projects. Say so plainly - it is the
  honest target and still a large step up from a TV's speakers.
- `av_calc.py rp22` checks only the items you give it - it is a partial check,
  not a compliance assessment (noise floor, seat-to-seat variance, reflections
  and measurement are not covered).
- `av_calc.py rp22 --level 1 --spl-screen <dB> --spl-other <dB> --bass-hz <Hz>
  --speakers <n> --wall-gap <m>` checks a design against a level.
- SPL figures include amplifier headroom; get them from `av_calc.py spl` with the
  real sensitivity, distance and amplifier power.

## Sources
1. CEDIA/CTA-RP22 Immersive Audio Design Recommended Practice v1.2, September 2023 -
   https://cedia.org/site/assets/files/6057/cedia-cta_rp22_v1_2_sept_2023.pdf
2. RP23 status: HiddenWires, "Walt Zerbe explains RP23 for video design at ISE 2025" -
   https://www.hiddenwires.co.uk/news/article/walt-zerbe-explains-rp23-for-video-design-at-ise-2025
