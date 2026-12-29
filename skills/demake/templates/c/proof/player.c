/* A player that plays well. Random keys seldom win, or get far, so the proof needs one. It looks at the state and chooses keys. It plays
   on the PC against the same rules, and prints its keys: the same keys on the same ticks give the same game on the console.

   YOURS TO WRITE: choose(). The rest can stay. prove.py builds and runs it:
       player SEED SLOPPY FRAMES FIRST_A FIRST_B    prints lines "part frame keys", for two parts with the power off in between
   FIRST: the frame whose keys the first tick uses. SLOPPY: 0 to 100, how often it should do badly, so that it also loses. */
#include "../rules/rules.c"
#include <stdio.h>
#include <stdlib.h>
static unsigned chance; static int sloppy;
static int roll(int n) { chance = chance * 1103515245u + 12345u; return (int)(chance >> 16) % n; }

/* The keys for the next tick. Hold each for two ticks or more, and never two opposite ones. */
static u8 choose(void) {
    static u8 keys; static int left, goal = FIELD_W - 16;
    if (left) { left--; return keys; }
    if (game.x == goal) goal = goal ? 0 : FIELD_W - 16;                      /* from wall to wall, and a point now and then */
    keys = game.x < goal ? RIGHT : LEFT; left = 3;
    if (roll(100) < 20) keys |= ACT;
    if (roll(100) < sloppy) keys = 0;
    return keys;
}

int main(int n, char **a) {
    int frames, first[2], part, f; u8 keys, old; saved_t kept;
    if (n < 6) return 1;
    chance = (unsigned)atoi(a[1]) * 7919u + 1; sloppy = atoi(a[2]); frames = atoi(a[3]); first[0] = atoi(a[4]); first[1] = atoi(a[5]); boot(0, SEED);
    for (part = 0; part < 2; part++) {
        if (part) { save(&kept); boot(&kept, SEED); }
        for (f = first[part], old = 0; f < frames; f++) {
            keys = f < frames - 60 && f > first[part] + 3 ? choose() : 0;       /* quiet at the end, so that what is to be saved is saved */
            if (keys != old) printf("%d %d %d\n", part, f, keys);
            step(keys, keys & ~old); old = keys;
        }
    }
    return 0;
}
