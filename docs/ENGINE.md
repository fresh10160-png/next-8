# The sound: notes and measurements

## Where the flash goes

- App area 0x4000..0xE0000, the most an FM-1 allows: the image may be 896,956 bytes. It is about 879 KB: drums 454, waves and pads 278, sixteen
  patterns 22, tones and rhythm sets 9, the rest is the platform and the program.
- The user's 21 patterns at 0xE7000..0xFBFFF, a sector each; calibration at 0xE5000; settings, pattern sets and songs together at 0xFC000.

## The engine

- 28 voices on sixteen channels (eight parts, eight phrases), 32 samples a control tick, 44.1 kHz, both cores.
- A voice: a wave (cycles, three tables to the octave, or a pad's loop) through a resonant low-pass of two or four poles, an amplifier, two
  envelopes, an LFO. A drum is a one-shot.
- Tables are read by a four-point cubic: 8 to 13 dB cleaner than a straight line, which left overtones that do not belong at -45 dB.
- Emulated: no buffer missed at 360 MHz, nor at half of that with the first pattern. Not run on a real FM-1.

## The sounds

- `ix` 255 in `drm_t`: eight logarithmic bits a sample (mu = 255), about 38 dB over its noise. Anything else: four-bit ADPCM, `ix` its first step.
- Four bits are good for kicks (50 dB) and bad for cymbals (4 to 17 dB): that was the sand in them. So cymbals, claps, snares and
  rims have eight bits, the cymbals the full 44.1 kHz and their whole tail.
- A cymbal is chosen from about 600 CC0 recordings by two numbers: `dist`, how its third-octave bands move in time against the
  original's, in dB, and `grain`, how lumpy its spectrum is, a ringing metal or sand. Then its bands are led to die as the original's do, and
  everything under 240 Hz is cut.
- Result: bands 4.7 to 4.5 dB, grain 2.7 to about 0.9 off.
- Then softened by ear (0.1.1): partials that ring out over their neighbours are drawn down to them (they stood 11 to 19 dB over, now 6 to 10; plain
  noise is about 5), a little noise of the same shape is laid between, the clang around 3 to 5 kHz is lowered, the crash is shorter, and all of them
  are 1 to 6 dB quieter. `SOFT` and `DOWN` in `app/tools/drums.py`.
- Kicks: circuits whose numbers were searched until their bands move as the original's . The weakest are
  k_wood (10.8) and k_break (9.9).
- HOUSE BASS: numbers searched against the house bass line at 55 Hz, overtone by overtone, within a few dB up to the twentieth
  (`app/tools/bass.json`).
- Toms, hits, the clave, the zap and the scratch are circuits and mixtures worked out in `app/tools/models.py` and `drums.py`.
- Every one-shot is CC0, public domain or made here: `app/tools/shots/SOURCES.tsv` says from where. As far as the sources say, none is a recording of a Roland machine.

## Levels

- `app/tools/levels.py` plays every tone alone and sets it so that LEVEL 100 stands where its kind belongs (bass -20 LUFS, pads -21 and so on), and
  no short sound comes over 0.55 of full scale.
- `app/tools/mix.py --balance` sets each part's LEVEL in the patterns the same way: the drums at -13.5 LUFS, basses -19.5, chords about -21.
- `app/tools/mix.py` prints what came out: loudness, octaves, voices, each part alone.

## The mix

Levels by octave, dB under the loudest, 25-60 60-120 120-250 250-500 500-1k 1-2k 2-4k 4-8k 8-16k Hz:

| | | LUFS |
| --- | --- | --- |
| House | 0 -1 -6 -8 -12 -16 -21 -23 -24 | -12.0 |
| the original's house pattern 18 | 0 -1 -6 -9 -13 -11 -22 -14 -16 | -10.9 |
| Trance | 0 0 -4 -7 -11 -13 -17 -23 -25 | -11.6 |
| the original's trance pattern 2 | -3 0 -7 -12 -15 -16 -21 -15 -13 | -9.9 |
| Trip Hop | 0 -2 -4 -8 -13 -18 -20 -20 -23 | -12.9 |
| the original's trip hop pattern 3 | 0 -5 -13 -13 -14 -23 -22 -21 -21 | -12.2 |

Width: ours 0.14 to 0.18, the original's 0.14 to 0.41. So there is room for more in the stereo picture.

## What it was measured against

Published recordings of an MC-303 and single hits of the machines it took after. They were measured, never copied: none is here or in the firmware.
The scripts and what they printed are in `measure/`; they were written round the sound test (commit 10982bf) and use its names.
