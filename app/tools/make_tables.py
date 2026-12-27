#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The app's Tables.kt: the names of the tones, the grooves, the drums and the edit pages, out of the firmware's own code."""
import json, re, subprocess, sys, tempfile
from pathlib import Path
import kits, tones
R = Path(__file__).resolve().parent.parent.parent; T = Path(tempfile.mkdtemp())
subprocess.run([sys.executable, R / "app/tools/make_grooves.py", T / "g.json"], check=True); grooves = json.load(open(T / "g.json")); ph = (R / "app/panel.h").read_text()
arr = lambda n: re.findall(r'"([^"]*)"', ph[ph.index(n):ph.index(";", ph.index(n))])
q = lambda l: ", ".join(json.dumps(x) for x in l)
KEY = {24: "BD3", 25: "BD4", 26: "BD5", 27: "BD6", 28: "BD7", 29: "SD3", 30: "SD4", 31: "SD5", 32: "SD6", 33: "SD7", 34: "SD8", 35: "BD2", 36: "BD", 37: "RIM", 38: "SD", 39: "CLP", 40: "SD2", 41: "LT2", 42: "CH", 43: "LT", 44: "CH2", 45: "MT2", 46: "OH", 47: "MT", 48: "HT2", 49: "CR", 50: "HT", 51: "RD", 52: "CHN", 53: "BEL", 54: "TMB", 55: "SPL", 56: "COW", 57: "CR2", 58: "TB2", 59: "RD2",
       60: "HBG", 61: "LBG", 62: "CGS", 63: "CGH", 64: "CGL", 65: "TMH", 66: "TML", 67: "AGH", 68: "AGL", 69: "CAB", 70: "MAR", 71: "SH2", 72: "SH3", 73: "GRS", 74: "GRL", 75: "CLV", 76: "WB1", 77: "WB2", 78: "WB3", 79: "WB4", 80: "TR1", 81: "TR2", 82: "SHK", 83: "TB3", 84: "SNP", 85: "CP2", 86: "TAP", 87: "NOI"}     # as tools/kits.py lays them
(R / "android/app/src/main/java/hr/juso/next8/Tables.kt").write_text(f'''// SPDX-License-Identifier: MPL-2.0
// made by app/tools/make_tables.py from the firmware's code
package hr.juso.next8

object Tables {{
    val TONES = arrayOf({q(n for _, n, _ in tones.T)})
    val TCAT = intArrayOf({", ".join(str(k) for k, _, _ in tones.T)})
    val ORDER = intArrayOf({", ".join(map(str, tones.ORDER))})      // as they are shown, kind by kind
    val CATS = arrayOf({q(tones.CAT)})
    val KITS = arrayOf({q(n for n, _ in kits.K)})
    val PAGES = arrayOf({q(arr("PG_NM"))})
    val CMDS = arrayOf({q(arr("CMD_NM"))})
    val GROOVES = arrayOf({q(grooves)})
    val STYLES = arrayOf({q(arr("STY_NM"))})
    val DRUMS = mapOf({", ".join(f'{k} to "{v}"' for k, v in KEY.items())})
}}
''')
print(len(tones.T), "tones,", len(grooves), "grooves")
