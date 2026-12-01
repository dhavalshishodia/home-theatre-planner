# Signal chain and connections

Check the signal chain before buying anything. Most "it doesn't do Atmos / 4K120 /
Dolby Vision" complaints come from one weak link in it.

## 1. Draw the chain
For every source, write the path to the display and the audio path to the speakers:

```
Source (streamer / console / disc / PC)
  -> [AVR or soundbar HDMI in]  -> display HDMI in      (video passes through the AVR)
  or
  -> display HDMI in -> display eARC port -> AVR/soundbar eARC   (audio returns over eARC)
```
Pick one topology per source and write it down. Mixing them leads to double
processing and lip-sync drift.

## 2. Check each link
| Check | What to confirm | Where |
|---|---|---|
| Video format | resolution, frame rate, bit depth, chroma per source | `av_calc.py hdmi` |
| HDR formats | HDR10 / HDR10+ / Dolby Vision / HLG supported by **every** device in the chain | spec sheets |
| HDMI ports | which ports are full-bandwidth (many TVs have only 2 x 48 Gbps); which one is eARC | manual |
| Pass-through | the AVR/soundbar passes the source's format (4K120, VRR, ALLM, DV) | spec sheet, firmware notes |
| eARC | display and AVR/soundbar both eARC (not plain ARC) for lossless TrueHD/Atmos | spec sheets |
| Audio formats | Dolby TrueHD/Atmos, DTS:X, DD+ Atmos supported at each hop | spec sheets |
| Cable | certified cable for the rate (Ultra High Speed for 48 Gbps; fibre beyond ~5 m) | label and QR certification |
| Projector input | many projectors are HDMI 2.0 only - 4K60 and 1080p120/240 but no 4K120 | spec sheet |

## 3. Bandwidth quick check
```
python3 scripts/av_calc.py hdmi --res 3840x2160 --fps 60 --bits 10 --chroma 444
```
- 4K60 8-bit 4:4:4 just fits HDMI 2.0 (18 Gbps).
- 4K60 10-bit HDR fits HDMI 2.0 only at 4:2:2 or 4:2:0 - normal for films.
- 4K120 10-bit 4:4:4 needs HDMI 2.1 at 40-48 Gbps.
- 8K60 10-bit needs DSC or HDMI 2.2.
Films are 4:2:0 at 24 fps, so bandwidth only matters for games and PCs.

## 4. Settings that break the chain
- Source set to PCM output, or AVR set to stereo, so surround sound arrives as two channels.
  Set sources to **bitstream**. On the AVR, pick a surround mode, not stereo, for stereo
  TV and sports.
- Port not switched to "enhanced" / "UHD colour" / "HDMI 2.1 mode" on the TV.
- CEC chaos: turn off CEC on devices that don't need it if inputs keep switching.
- Lip sync: set AVR / soundbar audio delay once, using a sync test clip.
- Dolby Vision via AVR: some AVRs need a firmware update to pass newer DV modes.

## 5. Power and earth
- Plug the AVR, sub and display into the same circuit and earth. Mixed circuits cause hum
  and hum bars.
- A sub on a different circuit is the usual source of ground-loop hum.
- Use surge protection as a minimum. Use a stabiliser or online UPS where the mains is unstable.

## Sources
1. HDMI 2.1b specification overview - https://www.hdmi.org/spec/hdmi2_1
2. HDMI 2.2 specification overview - https://www.hdmi.org/spec/hdmi2
