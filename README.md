# NEXT-8

**It comes in two halves. [1. The firmware, for the FM-1](https://fresh10160-png.github.io/next-8/install/) · [2. The app, for the Android phone](https://github.com/fresh10160-png/next-8/releases/download/v0.2.0/NEXT-8-0.2.0.apk)**

> **Version 0.2.0 is a test version.** It runs in a simulator and on an emulated FM-1. Nobody has tried it on a real one yet.
> New in 0.2.0: all drums made anew, sampled instruments worked out here, a limiter and a soft curve over the whole mix, 25 new patterns in place of the 16, and a tune to make yourself, Rooftop. The app: how hard a note is struck, PLAY beside the notes, and drums and sounds by their right names. Your own patterns and songs stay. Where a song of yours plays a factory pattern, it plays the one that has that number now.
> It takes the place of the firmware on your FM-1 and of what that one has saved there, so back that up first.
> Please report what goes wrong in the [issues](https://github.com/fresh10160-png/next-8/issues).

A mid-nineties groovebox for the M-VAVE FM-1 and an Android phone, played as one instrument. Third in the HALFBOX series, after
[APM-5](https://github.com/fresh10160-png/apm5) and [TRIODE](https://github.com/fresh10160-png/triode).
The FM-1 makes the sound and plays on its own; the phone is the whole front panel.

[![NEXT-8: the front, close. Watch: one bar from nothing, under three minutes](site/img/film-play.jpg)](https://fresh10160-png.github.io/next-8/#watch)

**[Install](https://fresh10160-png.github.io/next-8/install/)** · **[Listen, watch, read](https://fresh10160-png.github.io/next-8/)** ·
**[Try it in the browser](https://fresh10160-png.github.io/next-8/emu/)** · **[Manual](https://fresh10160-png.github.io/next-8/manual/)** · **[All of the playground](https://ungiftedkids.github.io/)**

- A rhythm part and seven more, 36 voices, 75 tones in seven kinds, twelve rhythm sets, two effects.
- Patterns of 1 to 32 measures: 25 and an empty one to start with, 21 places of your own on the FM-1, as many as you like on the phone.
- Sixteen pads: notes, steps, patterns, or phrases that play along with the pattern (RPS), eight at once.
- Play Quantize that never touches the notes: a grid, 71 grooves, shuffle. An arpeggiator with 34 styles.
- Realtime Modify: LFO, cutoff, resonance, envelope; what you turn while recording is recorded.
- A guide on the phone: eight things to try, one touch at a time; what every key does; what the FM-1's own keys are.
- On the phone also: the notes to tap in, soft or hard, while it plays; patterns as files, the FM-1's sound over the cable and as a WAV, the installer.

It is a big firmware: it takes the place of the one on the FM-1 and of the patterns and sounds that one keeps there. Save those first.
Going back is installing the other firmware again.

No sample, pattern or logo of Roland's is in it. The drums and the waves are made here on a computer ([how](docs/ENGINE.md)). The
piano's overtones and how they die away were measured on Alexander Holm's Salamander Grand Piano
([CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)); its recordings are not in here.

## Tested

In fm1-base's simulator, on an emulation of the FM-1's chip, and the app against the same firmware. Version 0.2.0 has not been confirmed on a real FM-1 yet, and none beside an MC-303. [docs/FACTS.md](docs/FACTS.md) says what the original
is and what is different.

## What is where

- `app/seq.c` the sequencer, `app/dsp/` the sound, `app/panel.h` the front, `app/screen.h` the FM-1's screen, `app/app.c` the rest
- `app/tools/` makes the waves, drums, tones, rhythm sets, grooves and patterns, and measures the mix
- `design/` the first design of the front and the screen; `measure/` the scripts and logs of the sound test the engine came from
- `android/` the app; `android/render/` its knobs, modelled and rendered here
- [PROTOCOL.md](PROTOCOL.md) the link, [docs/ENGINE.md](docs/ENGINE.md) the sound, [docs/FACTS.md](docs/FACTS.md) what the original is and what is different

## Build

    git clone --recursive https://github.com/fresh10160-png/next-8
    base/tools/setup_toolchain.sh          # JieLi's compiler and SDK
    ./build.sh --release 0.2.0             # app/build/next-8-0.2.0.fwsc
    cd android && gradle :app:assembleDebug

`tests/run_tests.sh` tests the sequencer and the firmware on this computer; in `android/`, `gradle :app:testDebugUnitTest` tests the app
against that firmware.

## Licence

Built on [fm1-base](https://github.com/charlesvestal/fm1-base) by Charles Vestal and
[felucca-bsp](https://github.com/hugelton/felucca-bsp) by Leo Kuroshita. MPL-2.0 ([LICENSE](LICENSE)).
Roland, MC-303, M-VAVE and FM-1 are names of their owners; NEXT-8 is not affiliated with any of them. You install it at your own risk.
