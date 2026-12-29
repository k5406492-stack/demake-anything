"""The original's own rules, answering the same commands as rules/trace.c. REPLACE THIS: what is below only stands in for one.

Import the original's code (Python), or write the same thing in the language it is in and set ORIGINAL in prove.py: for a web
game, a Node script that loads its files. Do not retype its rules: a copy would share your misreadings of them.

    B               power on            P    power off and on: what the original would have stored is kept
    K held pressed  one tick of 1/60 second. The bits are UP 1, RIGHT 2, DOWN 4, LEFT 8, ACT 16, START 32

Answer every line with name=value pairs, lists as 1,2,3, - named as in game_t. What you print is what gets compared."""
import sys

best = 0
for line in sys.stdin:
    n = [int(v) for v in line[1:].split()]
    if line[0] in "BP":
        if line[0] == "B": best = 0
        x, y, score, tick = 64, 44, 0, 0
    else:
        held, pressed = n; tick += 1
        x = min(max(x + (held & 2) // 2 - (held & 8) // 8, 0), 128); y = min(max(y + (held & 4) // 4 - (held & 1), 0), 88)
        if pressed & 16: score += 1; best = max(best, score)
    print(f"tick={tick} score={score} best={best} x={x} y={y}")
