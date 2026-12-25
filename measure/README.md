# Measuring

| Script | What it does |
| --- | --- |
| `drums.py` | for each drum the nearest CC0 one-shot or circuit, by how its bands move in time (uses `pool/`) |
| `kicks.py`, `kview.py` | circuits searched for the kicks; pitch, level and noise over time |
| `cym.py`, `cymcmp.py`, `cymq.py`, `lf.py` | cymbals: chosen by bands and grain; the engine against the original; what four bits do; rumble |
| `bass.py` | a tone searched against a recorded bass line |
| `mix.py`, `cmp.py` | loudness and octaves of whole patterns |
| `clean.py` | aliasing, clicks, chip against computer |
| `demo.py`, `ab.py` | files to listen to |
| `logq.py` | six and eight logarithmic bits with shaped noise, as in TRIODE 0.5 and APM-5 0.4 |
| `chip.sh` | runs the firmware in fm1-emu |
| `an.py`, `note.py` | spectrograms; a line's notes and their overtones |

The recordings go to `ref/` and `dl/`, which git ignores. Do not commit them.
