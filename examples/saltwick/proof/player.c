/* A player that goes places, to bring the runs to caves, chests, goblins, potions and deaths. It looks at the state and chooses buttons; it
   decides nothing about the rules. The game runs here too, with the buttons the console says it saw, so it always knows how things stand there.
       player SEED STYLE FRAMES live [CARD]    plays with tools/play.py: a line of the console's state in, buttons out. CARD: what the cartridge kept
       player SEED STYLE FRAMES 0 [OFF]        on its own: lines "part tick buttons". The power goes off about every OFF ticks: then a line "part tick -1"
   STYLE: 0 a bit of everything, 1 looks for fights, 2 looks for things, 3 wanders and presses buttons for no reason.
*/
#include "../rules/rules.c"
#include <stdio.h>
#include <stdlib.h>
static unsigned luck = 1; static int roll(int n) { luck = luck * 1103515245u + 12345u; return (int)(luck >> 16) % n; }
static int style, goal_x, goal_y, patience, idle_for, noise_for, noise, goal_who = NOBODY, act_soon;
static u16 far_[CELLS]; static u16 line[CELLS]; static s16 cell_x[CELLS], cell_y[CELLS];
static void spread(int x, int y) {                      /* how far every cell is from the goal, through doors too */
    int head = 0, tail = 0, i, d; memset(far_, 255, sizeof far_); if (wall(x, y)) return;
    line[tail++] = cell(x, y); far_[cell(x, y)] = 0;
    while (head < tail) {
        int c = line[head++], cx = cell_x[c], cy = cell_y[c];
        for (d = 0; d < 4; d++) { int nx = cx + step_x[d], ny = cy + step_y[d]; if (wall(nx, ny) || (cells[cell(nx, ny)] & DOOR && far_[c])) continue; if (far_[cell(nx, ny)] == 65535) { far_[cell(nx, ny)] = far_[c] + 1; line[tail++] = cell(nx, ny); } }
        for (i = 0; i < DOORS; i++) if (doors[i].tx == cx && doors[i].ty == cy) { int e = cell(doors[i].x, doors[i].y); if (far_[e] == 65535) { far_[e] = far_[c] + 1; line[tail++] = e; } }
    }
}
static int edge(int x, int y) { int d; for (d = 0; d < 4; d++) if (!wall(x + step_x[d], y + step_y[d]) && (cells[cell(x, y)] ^ cells[cell(x + step_x[d], y + step_y[d])]) & HIGH) return 1; return 0; }
static void choose_goal(void) {
    int i, d, t = roll(100); goal_who = NOBODY; patience = 1500 + roll(3000);
    if (style == 1 && t < 80) t = 60; if (style == 2 && t < 80) t = roll(2) ? 30 : 5;
    if (t < 25) { static int turn = -1; if (turn < 0) turn = roll(THINGS_KEPT); i = style == 2 ? turn = (turn + 5) % THINGS_KEPT : roll(THINGS_KEPT); goal_x = kept[i].x; goal_y = kept[i].y; }
    else if (t < 33) { for (i = 0; i < 20; i++) { int k = roll(items_many); if (items[k].in_world) { goal_x = items[k].x; goal_y = items[k].y; break; } } }
    else if (t < 58) { i = MOVERS_MOST + roll(PEOPLE - MOVERS_MOST); goal_who = i; goal_x = people[i].x; goal_y = people[i].y; }
    else if (t < 80) { static int camp; if (!roll(6)) camp = roll(GUARDED); for (i = 0; i < MOVERS_MOST && (!beings[i].in_world || guarded_by(i) != camp); i++) {}          /* sometimes a whole camp, for its chest */
        if (i == MOVERS_MOST || style != 1 || !roll(3)) do i = roll(MOVERS_MOST); while (i == PLAYER || (style == 1 && roll(3) && people[i].kind == RAT)); goal_who = i; goal_x = beings[i].x; goal_y = beings[i].y; }
    else if (t < 88) { i = roll(DOORS); goal_x = doors[i].x; goal_y = doors[i].y; }
    else { d = !roll(3); do { i = roll(CELLS); goal_x = cell_x[i]; goal_y = cell_y[i]; } while (cells[i] & CLOSED || (d && !edge(goal_x, goal_y))); }      /* d: where high and low ground meet */
    spread(goal_x, goal_y);
}
static u8 choose(void) {
    int d, best = -1, x = ME->moving ? ME->nx : ME->gx, y = ME->moving ? ME->ny : ME->gy, here; u8 b = 0;
    if (!game.playing) return game.tick > 9 && !roll(30) ? ACT : 0;
    if (game.over) return !roll(50) ? roll(2) ? ACT : START_ : 0;
    if (!ME->known || !game.there) return 0;
    if (noise_for) { noise_for--; if (!roll(9)) noise = roll(5) ? 1 << roll(4) : ACT; return noise; }
    if (idle_for) { idle_for--; return 0; }
    if (!roll(style == 3 ? 200 : 1500)) { noise_for = 20 + roll(200); noise = 0; }
    if (!roll(900)) { idle_for = roll(300); return 0; }
    if (goal_who < MOVERS_MOST) { if (walkers[goal_who].known) { if (walkers[goal_who].dying) goal_who = NOBODY, patience = roll(200); else if (!(game.tick & 15)) { goal_x = walkers[goal_who].gx; goal_y = walkers[goal_who].gy; spread(goal_x, goal_y); } } else if (!(game.tick & 63)) { goal_x = beings[goal_who].x; goal_y = beings[goal_who].y; spread(goal_x, goal_y); } }
    if (--patience < 0) choose_goal();
    here = far_[cell(x, y)];
    if (here == 65535) { choose_goal(); return 0; }
    if (here <= 6 && goal_who != NOBODY) { if (act_soon) { act_soon--; return act_soon ? 0 : ACT; } if (ME->attacking || ME->following) return roll(400) ? 0 : 1 << roll(4); act_soon = 2 + roll(40); return 0; }
    if (!here && !ME->moving) { patience = roll(60); if (roll(12)) return roll(30) ? 0 : ACT; return 1 << roll(4); }
    for (d = 0; d < 4; d++) if (!roll(40) && !wall(x + step_x[d], y + step_y[d]) && (cells[cell(x, y)] ^ cells[cell(x + step_x[d], y + step_y[d])]) & HIGH) return 1 << d;      /* up or down where there is no way */
    if (!roll(150)) return ACT;                         /* somebody who happens to be near */
    if (ME->attacking && roll(60)) return 0;
    for (d = 0; d < 4; d++) { int nx = x + step_x[d], ny = y + step_y[d]; if (wall(nx, ny) || far_[cell(nx, ny)] >= here) continue; if (taken[cell(nx, ny)] & 1 && roll(3)) continue; if (best < 0 || (pad_dir & 1 << d)) best = d; }
    if (best >= 0) b = 1 << best; else if (!roll(20)) b = 1 << roll(4);
    return b;
}
static void live(int frames, const char *card) {        /* the game on the console takes one step for a picture, or more when one was late: then the buttons are the same in all of them */
    static char l[2048]; unsigned f, tick, w[64]; int held = 0, keys = 0, i; saved_t kept; FILE *c = card ? fopen(card, "rb") : 0; const char *names[] = {"UP", "RIGHT", "DOWN", "LEFT", "A", "START"};
    if (c && fread(&kept, sizeof kept, 1, c) == 1) boot(&kept, SEED);
    if (c) fclose(c);
    while (fgets(l, sizeof l, stdin)) {
        char *p = l; int many = 0, at; f = (unsigned)strtoul(p, &p, 10); while (many < 64 && sscanf(p, "%u%n", &w[many], &at) == 1) { p += at; many++; }
        tick = w[0]; while (game.tick < tick) { unsigned b = w[many - 1], h = game.tick + (b >> 24) < tick ? b >> 8 & 255 : w[many - 2] >> 24; step((u8)h, (u8)(h & ~(unsigned)held)); held = (int)h; }
        keys = tick && (int)f < frames - 40 ? choose() : 0; if ((int)f > frames - 30 && (int)f < frames - 22 && !game.over) keys = START_;      /* at the end the game is stopped, so that everything is written down */
        for (i = at = 0; i < 6; i++) if (keys >> i & 1) printf("%s%s", at++ ? "+" : "", names[i]);
        puts(at ? "" : "NONE"); fflush(stdout);
    }
    if (card && (c = fopen(card, "wb"))) { save(&kept); fwrite(&kept, sizeof kept, 1, c); fclose(c); }
}
int main(int n, char **a) {
    int seed = atoi(a[1]), frames = atoi(a[3]), f, keys, old, x, y, part, off, next_off;
    for (y = NORTH; y < 314; y++) for (x = 0; x < 172; x++) if (on_map(x, y)) { cell_x[cell(x, y)] = x; cell_y[cell(x, y)] = y; }
    for (y = ROW_TOP; y < NORTH; y++) for (x = 112; x < 172; x++) if (on_map(x, y)) { cell_x[cell(x, y)] = x; cell_y[cell(x, y)] = y; }
    for (f = 0; f < CELLS; f++) if (!cell_y[f]) cell_y[f] = NORTH - 1;
    style = atoi(a[2]); luck = seed * 7919 + 1; roll(2); boot(0, SEED); spread(0, 0);
    if (a[4][0] == 'l') { live(frames, n > 5 ? a[5] : 0); return 0; }
    part = 0; next_off = n > 5 ? atoi(a[5]) : 0; off = next_off - (next_off ? roll(next_off / 2) : 0);
    for (f = old = 0; f < frames; f++) {
        if (next_off && f == off) { saved_t kept; save(&kept); boot(&kept, SEED); part++; off += next_off - roll(next_off / 2); patience = 0; old = 0; printf("%d %d -1\n", part, f); }
        keys = choose(); if (keys != old) printf("%d %d %d\n", part, f, keys);
        step((u8)keys, (u8)(keys & ~old)); old = keys;
    }
    fprintf(stderr, "won %x kills %u damage %u revives %u armor %u weapon %u items %u trouble %u\n", (unsigned)game.won, game.kills, game.damage, game.revives, game.armor, game.weapon, items_many, game.trouble);
    return 0;
}
