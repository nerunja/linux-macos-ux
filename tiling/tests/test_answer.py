"""Sums and conversions: python3 tiling/tests/test_answer.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../../lib")
from answer import answer, timer
RIGHT = {"18% of 2450": "441", "200 + 10%": "220", "20% off 500": "400", "10 % 3": "1", "2^10": "1024", "2^3^2": "512", "-2^2": "-4", "(1+2": "3", "5 -3": "2",
         "0.1+0.2": "0.3", "1,234*2": "2468", "12,34,567+1": "1234568", "5 lakh * 3": "1500000", "3 x 4": "12", "5!": "120", "sqrt(16)+1": "5", "what is 7*6?": "42",
         "5 miles in km": "8.04672", "5 in to cm": "12.7", "72 f to c": "22.222222", "0 k in c": "-273.15", "255 in hex": "0xff", "0xff to decimal": "255",
         "2 gb in mb": "2000", "1.5 hours in minutes": "90", "100 square feet in sqm": "9.290304", "3/4 inch in mm": "19.05"}
NONE = ["", "2450", "7zip", "firefox", "e", "1/0", "9**9**9", "(-8)^0.5", "10 m to kg", "2 +", "999!", "1e999*2", "((((" * 40, "__import__('os')", "5 in"]
bad = [(q, v, answer(q)) for q, v in RIGHT.items() if (answer(q) or [None])[0] != v] + [(q, answer(q)) for q in NONE if answer(q)]
import time
NOON = time.mktime((2026, 12, 28, 12, 0, 0, 0, 0, -1))
TIMERS = {"10 min tea": ("+600", "tea"), "1h 30m": ("+5400", ""), "1h30m Call Mum": ("+5400", "Call Mum"), "timer 90s": ("+90", ""), "1.5 hours": ("+5400", ""),
          "remind me in 5 min to eat": ("+300", "eat"), "at 15:30 call": (f"@{int(NOON) + 12600}", "call"), "at 3pm": (f"@{int(NOON) + 10800}", ""),
          "at 9:15 call": (f"@{int(NOON) + 21 * 3600 + 900}", "call")}
NO_TIMER = ["10 m to kg", "5 min + 3", "7zip", "at 25:00 x", "at 15", "3 months", "5 mi", "10 m/s in kmh", "2 hours in", "", "0 s", "900 hours", "at home"]
bad += [(q, v, timer(q, NOON)) for q, v in TIMERS.items() if (timer(q, NOON) or ())[:2] != v] + [(q, timer(q, NOON)) for q in NO_TIMER if timer(q, NOON)]
bad += [(q, "both") for q in RIGHT if timer(q, NOON)]
print("\n".join(map(str, bad)) or f"ok   answers ({len(RIGHT) + len(NONE) + len(TIMERS) + len(NO_TIMER)})")
sys.exit(bool(bad))
