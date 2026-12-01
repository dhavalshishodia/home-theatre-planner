# HDR on projectors and TVs - what to tell people

This file is guidance, not a scoring method. HDR on a projector is a different
experience from HDR on a good TV. Set expectations before purchase.

## The key fact
- A good TV reaches roughly 800-2000+ nits in small highlights.
- A projector on a 100-120" screen typically gives 50-300 nits on the whole image
  (`av_calc.py nits`).
- So projectors **tone-map** HDR: they compress a signal mastered for 1000-4000 nits into
  whatever brightness they have.

## What decides projector HDR quality
1. **Real calibrated brightness on the screen** (not ANSI marketing lumens).
2. **Native contrast and black level.** HDR needs dark blacks as much as bright highlights.
   Laser dimming adds dynamic contrast, not native contrast.
3. **Tone mapping.** Dynamic, per-frame tone mapping beats static curves. Check whether
   the projector offers an HDR brightness / tone-mapping slider.
4. **Colour gamut coverage.** RGB laser reaches more of BT.2020 than lamp or
   single-laser phosphor projectors. Check for speckle on very bright, high-gain screens.
5. **Format support.** Dolby Vision is rare on projectors. HDR10 is universal. HDR10+
   is on some models. HLG matters for broadcasts.

## Practical advice
- In a light-controlled room, aim for roughly 100+ nits for SDR and as much as practical for
  HDR. A brighter projector on a smaller screen often looks better than a bigger image.
- In a room with ambient light, HDR on a projector is mostly lost. Recommend a TV
  or an ALR/CLR screen with enough lumens (`av_calc.py daylight`).
- Use the projector's dedicated HDR picture mode. Adjust the HDR slider by eye on bright
  daylight scenes and dark night scenes; there isn't one correct value.
- Don't judge HDR on streaming menus. Use a known disc or a reference scene.
- When comparing a TV with a projector, say plainly that the TV wins on HDR punch and
  the projector wins on size and immersion. Let the person weigh it.
