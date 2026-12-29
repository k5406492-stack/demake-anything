/* A player that plays well, to bring the runs to nights, birds and high scores. It looks at the state and chooses keys; it decides
   nothing about the rules. It plays on the PC and prints the keys, because the same keys give the same game on the console.
       player SEED SLOPPY FRAMES FIRST_A FIRST_B    ->   lines "part frame keys", for two parts with the power switched off between
   FIRST: the frame whose keys tick 1 uses. SLOPPY: 0 to 100, how often it is late. With FIRST_A 0: "part tick keys", of one part only. */
#include "../rules/rules.c"
#include <stdio.h>
#include <stdlib.h>
static unsigned chance = 1; static int roll(int n) { chance = chance * 1103515245u + 12345u; return (int)(chance >> 16) % n; }
static int late, sloppy, duck_for;
static u8 choose(void) {
    int i, v = 6000 + game.speed, w, x, middle, up = 0, down = 0, speed;
    if (game.waiting) return game.tick > 20 && roll(40) == 0 ? ACT : 0;
    if (game.crashed) { static int wait; if (!wait) wait = 60 + roll(60); if (--wait == 1) { wait = 0; return 0; } return wait < 12 && wait > 2 ? (sloppy & 1 ? START_ : ACT) : 0; }
    if (game.paused) return roll(30) == 0 ? START_ : 0;
    if (roll(6000) == 0 && !game.jumping) return START_;
    if (game.speed % 2000 == 1000 && !game.jumping && !game.ducking) return ACT;     /* the only speeds at which a half pixel comes up in a jump */
    for (i = 0; i < game.many; i++) {
        w = width_of[game.kind[i] & 3] * (game.kind[i] >> 2 & 3); x = game.ox[i]; if (x + w <= game.x + 6) continue;
        speed = v; if ((game.kind[i] & 3) == BIRD) speed += game.kind[i] & 32 ? 800 : -800;
        middle = (x + w / 2 - game.x - 22) * 1000 / speed;                     /* ticks until it is right under the dinosaur */
        if ((game.kind[i] & 3) == BIRD && game.oy[i] == 50) continue;
        if ((game.kind[i] & 3) == BIRD && game.oy[i] == 75) { if (middle < 14) down = 1; break; }
        if (!game.jumping && middle <= 17 - late) { up = 1; late = roll(100) < sloppy ? roll(9) : 0; }
        if (game.jumping && middle > 0 && game.vel < 0) up = 1;                /* hold on for a full jump */
        if (game.jumping && middle > 12 && middle < 44 && game.vel > -60000L) down = 1;     /* the last one is behind: come down fast for the next */
        break;
    }
    if (duck_for) { duck_for--; if (!up) down = 1; } else if (roll(900) == 0) duck_for = roll(60);
    if (up && game.ducking) return 0;
    return up ? ACT : down ? DOWN : 0;
}
int main(int n, char **a) {
    int seed = atoi(a[1]), frames = atoi(a[3]), first[2] = {atoi(a[4]), n > 5 ? atoi(a[5]) : 0}, part, f, keys, old; saved_t kept;
    sloppy = atoi(a[2]); chance = seed * 7919 + 1; roll(2); boot(0, SEED);
    for (part = 0; part < (first[0] ? 2 : 1); part++) {
        if (part) { save(&kept); boot(&kept, SEED); }
        for (f = first[part], old = 0; f < frames; f++) {
            keys = f < frames - 20 ? choose() : 0;
            if (keys != old) printf("%d %d %d\n", part, f, keys);
            step((u8)keys, (u8)(keys & ~old)); old = keys;
        }
        if (n > 6) fprintf(stderr, "best %u shown %u speed %d\n", (unsigned)game.best / 40, (unsigned)game.shown, game.speed);
    }
    return 0;
}
