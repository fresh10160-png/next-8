# Notes

## Rules of the series

- The layout and the way of working as near to the original as possible; an own faceplate and an own name; no maker's logos.
- Nothing copied: no samples, patterns or code of the original. Its recordings are measured, and never kept here or shipped.
- Everything on the FM-1, on the phone and on the page is in English.
- **Sound goes before everything else**, also before the number of patterns (the owner's decision, 25 December 2026).
- The cymbals were the weakest part of every box so far. Listen to them first. The crash was too loud once: it is 5 dB down since.

## Where the flash goes

- App area 0x4000..0xE0000, the most an FM-1 allows: the image may be 896,956 bytes.
- Sound about 754 KB: drums 454, waves and pads 300. About 45 KB free for the sequencer, the screen and the link.
- On the FM-1: a few patterns to start with and 21 places of the user's own (0xE7000..0xFBFFF, 4 KB each; planned, not written yet). The preset
  patterns are to live in the phone app and be sent over.
- Calibration at 0xE5000, settings at 0xFC000.

## The engine

- 28 voices, 8 parts (R, 1..7), 32 samples a control tick, 44.1 kHz, both cores.
- A voice: a wave (cycles, three tables to the octave, or a pad's loop) through a resonant low-pass of two or four poles, an amplifier, two
  envelopes, an LFO. A drum is a one-shot.
- Tables are read by a four-point cubic: 8 to 13 dB cleaner than a straight line, which left overtones that do not belong at -45 dB.
- The tick clock is an integer (24 bits of fraction), so that the chip and the computer play the same. Difference between the two: -53 to -82 dB.
  For that comparison load the library fresh: the voices' ages go on counting from one call to the next.
- Emulated at 360 MHz: 28 voices, at most 38 % load, no buffer missed. Not run on a real FM-1.

## The sounds

- `ix` 255 in `drm_t`: eight logarithmic bits a sample (mu = 255), about 38 dB over its noise. Anything else: four-bit ADPCM, `ix` its first step.
- Four bits are good for kicks (50 dB) and bad for cymbals (4 to 17 dB, `measure/cymq.py`): that was the sand in them. So cymbals, claps, snares and
  rims have eight bits, the cymbals the full 44.1 kHz and their whole tail.
- A cymbal is chosen from about 600 CC0 recordings by two numbers (`measure/cym.py`): `dist`, how its third-octave bands move in time against the
  original's, in dB, and `grain`, how lumpy its spectrum is, a ringing metal or sand. Then its bands are led to die as the original's do, and
  everything under 240 Hz is cut.
- Result (`logs/cymcmp.log`): bands 4.7 to 4.5 dB, grain 2.7 to about 0.9 off. In that log 78oh, Roomoh and Roomch stand out: they are not in the kit.
- Kicks: circuits whose numbers were searched until their bands move as the original's (`measure/kicks.py`, `logs/kicks.log`). The weakest are
  Drybd3 (10.8) and Junglebd (9.9).
- The bass BASS_A: numbers searched against the house bass line at 55 Hz, overtone by overtone, within a few dB up to the twentieth
  (`logs/bass.log`; the numbers are `app/tools/bass.json`).
- The names of the drums in the tools are those of the MC-303's sound list that each was measured against. They are not to be shown in the product.

**Changed for this repository.** Hc2clap, 78cowbel and 78tamb came from public domain recordings of real Roland machines (a TR-808 and a CR-78).
They are replaced by the nearest that do not: a FreePats clap, a cowbell made by SAMPire's code, a VCSL tambourine. They are a little further from the
original (7.6 against 7.2; 8.6; 9.0 against 5.5). `tr909-shaker` in SOURCES.tsv is made by SAMPire's code, no recording of the machine. Everything else
is byte for byte what was in the sound test. The earlier commits are left out, because those three sounds are in them.

## The mix

Levels by octave, dB under the loudest, 25-60 60-120 120-250 250-500 500-1k 1-2k 2-4k 4-8k 8-16k Hz (`logs/cmp.log`, `logs/mix.log`):

| | | LUFS |
| --- | --- | --- |
| HOUSE | 0 -2 -7 -9 -13 -16 -20 -19 -20 | -11.4 |
| the original's house pattern 18 | 0 -1 -6 -9 -13 -11 -22 -14 -16 | -10.9 |
| TRANCE | 0 -1 -5 -8 -11 -13 -17 -17 -19 | -10.5 |
| the original's trance pattern 2 | -3 0 -7 -12 -15 -16 -21 -15 -13 | -9.9 |
| TRIP HOP | 0 -3 -4 -9 -13 -18 -22 -18 -16 | -12.3 |
| the original's trip hop pattern 3 | 0 -5 -13 -13 -14 -23 -22 -21 -21 | -12.2 |

Width: ours 0.14 to 0.18, the original's 0.14 to 0.41. So there is room for more in the stereo picture.

## What was measured against

Not in this repository, to be fetched again when needed: MC-303 recordings from synthmania.com (`measure/ref/mp3`), single hits of the MC-303 and the
TR-909 from the tidal-drum-machines collection (`measure/dl/tdm`), and clones of the CC0 collections that `measure/pool/pool.py` names (`measure/src`).
The scripts in `measure/` were written for one machine; their paths are relative now, and were not run again since.

## Left to do

1. Hear it on a real FM-1.
2. The sequencer: patterns, RPS phrases, mutes, recording knobs, arpeggiator, songs; the 21 places.
3. The FM-1's screen and the phone's panel after `design/`. On the panel, the red 1 to 4 show what the FM-1's four knobs hold.
4. More tones and drums, more patterns, all our own.
5. The link to the phone and the installer: APM-5 and TRIODE have both; take them from there.
6. The name: not checked on the Firmware Hub yet.
