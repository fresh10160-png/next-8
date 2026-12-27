# The sound: notes and measurements

## Where the flash goes

- App area 0x4000..0xE0000, the most an FM-1 allows: the image may be 896,956 bytes. It is about 891 KB: drums, waves, 26 patterns
  (39 KB, packed: `pack` in `app/tools/make_patterns.py`), tones and rhythm sets, the platform and the program.
- The user's 21 patterns at 0xE7000..0xFBFFF, a sector each; calibration at 0xE5000; settings, pattern sets and songs together at 0xFC000.

## The engine

- 36 voices on sixteen channels (eight parts, eight phrases), 32 samples a control tick, 44.1 kHz, both cores. When the FM-1 is busier than
  91 % the quietest voices give way.
- A voice: a wave (cycles, three tables to the octave, or a sampled one: its beginning, then a loop) through a resonant low-pass of two or
  four poles, an amplifier, two envelopes, an LFO. A drum is a one-shot, or two that sound together.
- Tables are read by a four-point cubic: 8 to 13 dB cleaner than a straight line, which left overtones that do not belong at -45 dB.
- The loops of the voices and of the effects run from RAM, unrolled by four.
- Emulated at 240 MHz with the chip's own timing: no buffer missed, up to 82 % busy on the fullest patterns. Version 0.2.0 has not been run on a real FM-1 yet.

## The drums

147 for twelve sets, all made here on a computer (`app/tools/shots/drums`): metal (sums of partials that do not fit together), noise, sines and
gliding bodies, led band by band along the outline measured on the original's drums and on the machines it took after
(`app/tools/outline.py`). The numbers of the outline are all that comes from there.

- Most are kept in two parts (`drums.tsv`): what lies low at a low rate, the bright part at 32 to 44 kHz for as long as it is heard.
- Four bits a sample for what has a pitch, three or two for noise, where the coding's own noise is only a little more of the same, six on a
  logarithmic scale for metal. The coder leads its noise under the sound's own spectrum (`bitn.py`, `logq.py`).
- Metal and wide drums get a side voice of their own: added on the left, taken away on the right. A drum struck softly is darker, and no two
  strokes are quite the same in pitch and level.

## The waves

Worked out sine by sine (`app/tools/rom.py`): sections of players who each have a pitch and a vibrato of their own, singers with a throat, a
struck string, a tine before its pickup, brass, an oboe, an upright bass, a clavinet, plucked strings. Four bits a sample behind a predictor of
four taps for each wave, 18 to 44 dB over the coding's noise. What repeats turns a whole number of times in its loop, so no loop is heard.

The piano follows how the partials of three notes rise and die (`piano.json`): numbers measured on Alexander Holm's
[Salamander Grand Piano](https://archive.org/details/SalamanderGrandPianoV3), CC BY 3.0. None of its recordings is in here.

HOUSE BASS: numbers searched against the original's house bass line at 55 Hz, overtone by overtone, within a few dB up to the twentieth
(`app/tools/bass.json`).

## The last touch

A soft curve for all that lies below three and a half kilohertz, as on tape (`app/dsp/warm.h`), then a limiter that sees a peak 32 samples before it
comes and turns the level, never the wave (`out.h`); it holds for 35 ms, so a loud long bass stays clean. What does not move, an offset, is taken out before. SHIFT and pad 16, FINISH turns the curve off.

With nothing in the headphone jack the FM-1's own loudspeaker gets a voicing of its own (`spk.h`): under 165 Hz only the overtones, and a
limiter. The cable never has it.

## Levels

- `app/tools/levels.py` plays every tone alone and sets it so that LEVEL 100 stands where its kind belongs (bass -14.8 LUFS, the others about -25), and
  no short sound comes over 0.55 of full scale.
- `app/tools/mix.py --balance` sets each part's LEVEL in the patterns the same way: the drums at -13.5 LUFS, basses -14.8, chords about -25; `tuned.json` has what was turned after that. A pattern whose quiet parts are at the top already carries a loudness of its own (`loud` in `app/seq.h`).
- `app/tools/mix.py` prints what came out: loudness, octaves, voices, each part alone.

## The mix

Levels by octave, dB under the loudest, 25-60 60-120 120-250 250-500 500-1k 1-2k 2-4k 4-8k 8-16k Hz, the middle of each set:

| | |
| --- | --- |
| NEXT-8's patterns | 0 0 -6 -9 -11 -13 -14 -14 -17 |
| 39 recordings of the original's own | 0 0 -9 -13 -17 -19 -21 -19 -18 |

All whole patterns are between -17.0 and -17.9 LUFS at full MASTER, the bare sections of the song under that; the drums stand 1 to 5 dB below the whole, the original's 2 to 4.

## What it was measured against

Published recordings of an MC-303 and single hits of the machines it took after. They were measured, never copied: none is here or in the firmware.
The scripts and what they printed are in `measure/`; they were written round the sound test (commit 10982bf) and use its names.
