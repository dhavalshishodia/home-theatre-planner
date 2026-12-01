# Measurement, subwoofer placement and bass

Bass in small rooms is controlled by room modes, not by the subwoofer's spec sheet.
Measure, move things, then equalise - in that order.

## Kit
- A calibrated USB measurement microphone (UMIK-style) with its calibration file.
- REW (Room EQ Wizard), free, on a laptop connected to the AVR by HDMI (or analogue).
- A mic stand at seated ear height, pointing at the ceiling (90-degree calibration file).
- Optional: an SPL meter (C-weighting, slow response) for level checks.

## Before measuring
1. Run `av_calc.py modes L W H` and `av_calc.py subs L W --seat x y -n 1|2|4`.
   Write down the expected problem frequencies and the candidate sub positions.
2. Keep the main seat off the room's length and width centre lines (null positions).
3. Start with the AVR's room correction **off** for diagnosis, then on to compare.

## Subwoofer placement
- **One sub:** try front corner, front wall at 1/4 width, and the "sub crawl": put the
  sub at the seat, play bass, crawl the floor, and place it where the bass sounds even.
- **Two subs:** opposite side-wall mid-points or front and rear wall mid-points.
  This cancels the first width or length mode and smooths seat-to-seat variation.
- **Four subs:** mid-point of each wall (or the four corners). Most even, most
  expensive.
- A sub in a cabinet or corner gains output but excites more modes. Check by measurement.
- Seats against the back wall get a large bass lift. Allow for it or move them forward.

## Measuring with REW
1. Measure the main seat with sub only (LFE), then sub + mains, 20-200 Hz.
2. Measure every other seat the same way, without moving the gear.
3. Export each one (File > Export > Export measurement as text, no smoothing).
4. Summarise:
   ```
   python3 scripts/rew_import.py fr seat1.txt seat2.txt seat3.txt --room L W H
   ```
   This lists peaks and dips, likely matching modes, and seat-to-seat spread per
   1/3-octave band.
5. Move the sub, measure again, and keep the position with the smallest spread and fewest
   deep dips.

## What EQ can and cannot do
- **Cut peaks.** These are modal build-ups. Room correction or a parametric EQ handles them well.
- **Don't fill dips.** A deep, narrow dip is a cancellation. Boosting it wastes amplifier
  power and the dip stays. Fix it by moving the seat or the sub, or by adding a sub.
- Set the crossover to 80 Hz unless the speakers are small (then 100-120 Hz).
- Set the sub's own EQ and phase controls before running AVR room correction.
- After room correction, check the sub level with an SPL meter. Don't leave bass
  set by ear 10-12 dB too high.

## Decay time (RT60)
- Use REW's RT60 tab (T20 or T30 per octave), export it as text, then:
  ```
  python3 scripts/rew_import.py rt60 rt60.txt
  ```
- Aim for 0.2-0.4 s at 500 Hz-1 kHz in a small room. Below about 200 Hz, judge bass from
  the response and waterfall plots, not RT60.
- Compare with the prediction from `av_calc.py rt60`. A large gap usually means the
  furnishings were estimated wrongly.

## Sources
1. REW (Room EQ Wizard) - https://www.roomeqwizard.com
2. REW help, File menu (text export) - https://www.roomeqwizard.com/help/help/html/file.html
3. CEDIA/CTA-RP22 v1.2 - seat-to-seat and bass-extension targets (see `standards.md`).
