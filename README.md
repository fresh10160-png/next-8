# NEXT-8

A groovebox for the M-VAVE FM-1 and an Android phone, after the layout and the way of working of the Roland MC-303 of 1996. The third HALFBOX,
after APM-5 and TRIODE. NEXT-8 is a working name. **State: a sound test.** The engine, the drums, eight tones and three patterns are there and run
on the chip's emulator; it has not been on a real FM-1 yet.

## What is here

| | |
| --- | --- |
| `app/dsp/` | the engine: `n8.h` (types), `voice.h` (a voice: waves, filter, envelopes, one-shots), `eng.c` (parts, events, mixing, both cores), `fx.c` (reverb, delays, chorus, flanger); `waves.c`, `drums.c`, `patterns.c` are generated |
| `app/app.c`, `app.h`, `fm1.toml` | the firmware around it. The screen is still fm1-base's template: PLAY starts, SEQ goes to the next pattern, and it shows load, the most voices and buffers missed |
| `app/tools/` | what makes the generated files; `render.py` builds the engine for the computer |
| `app/tools/shots/` | every recorded or worked-out sound as it goes in; `SOURCES.tsv` says what each is made from |
| `measure/` | the measuring scripts and what they printed (`logs/`) |
| `design/` | the front panel for the phone and the FM-1's screen: sources and pictures |
| `docs/NOTES.md` | what was measured, decided, and is left to do |

`app/docs/MANUAL.md`, `app/site/` and `app/web/` still are the template's.

## Build

    git submodule update --init --recursive
    base/tools/setup_toolchain.sh          # once
    ./build.sh                 # app/build/*.fwsc

The generated files, from `app/` (numpy, scipy, soundfile, numba):

    python3 tools/waves.py; python3 tools/drums.py; python3 tools/patterns.py
    python3 tools/levels.py                # every part set to its place in the mix, writes levels.json

Listening on the computer: `cd measure; mkdir -p out; python3 demo.py`.

MPL-2.0. The recordings used are CC0 or public domain. NEXT-8 is not connected with Roland.
