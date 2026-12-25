# The phone and the FM-1 as one front

The FM-1 keeps the state of the whole front (`app/panel.h`): what is selected, every lamp, the two halves of the display, the words
under it. Its own keys and the phone's drawn ones press the same buttons there; the phone draws what comes back. Both also hold
the pattern, `pat_t` in `app/seq.h`, 4096 bytes, the same in memory, in the flash and in a file on the phone, and send each other only
what changes. Messages are SysEx over USB-MIDI: `F0 7D 4E 38 cmd data F7`. A number of two bytes has its high seven bits first.
Pattern bytes go in sevens, each seven after a byte with their top bits (bit 0 the first one's).

| From the phone | |
|---|---|
| 10 | hello: status, words, sets and the whole pattern come back |
| 12 hi lo | a pattern, at the end of the one that plays |
| 16 / 17 hi lo n (top b*7)* | pattern bytes from this offset: for a pattern that is coming / for the one that plays |
| 18 hi lo n | names of up to eight patterns |
| 1B / 1C pad part | the one that came plays next / a part of it goes under a pad as a phrase |
| 1E | the whole pattern again |
| 20 p n v / 21 p n | a note on part p / its end |
| 29 n pat* / 2A n | a song / asks for it |
| 30 b d | button b (`BT_*`) down or up |
| 31 k v | knob k (`KN_*`) at 0..127 |
| 32 e | the VALUE dial, e - 64 steps |
| 33 i d v | pad i down or up, how hard |
| 34 0 p / 1 lo hi / 2 s | the part in hand / its tone / what the dial turns |

| From the FM-1 | |
|---|---|
| 01 .. | status, at most every 16 ms: flags (1 playing, 2 recording, 4 unwritten, 8 outside clock, 16 the phone has everything, 32 speaker resting, 64 counting in), six letters of the display, lamps (28 bits, then 16 pads and 8 parts), nine knobs, select, part keys' use, sets and second functions, part, recording, edit, drum, pattern, next, octave, scale, step, a sum of the pattern, version, counts, sets, song; tick, turns, CPU %, voices |
| 02 hi lo n (used name)* | names, eight letters each |
| 03 n | frames taken, modulo 128: the phone keeps no more than twelve on the way |
| 04 hi lo n (top b*7)* | pattern bytes |
| 05 n pat* | a song |
| 06 text | the words under the display |
| 07 k set (pat part)*16 | what lies under the pads: 0 the pattern set, 1 the phrases; 127 nothing |

The sum settles what crosses on the cable: when it does not match with nothing on the way, the phone asks for the pattern again.
