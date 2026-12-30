/* A player that goes places, to bring the runs to caves, chests, goblins, potions and deaths. It looks at the state and chooses buttons; it
   decides nothing about the rules. The game runs here too, with the buttons the console says it saw, so it always knows how things stand there.
       player SEED STYLE FRAMES live [CARD]    plays with tools/play.py: a line of the console's state in, buttons out. CARD: what the cartridge kept
       player SEED STYLE FRAMES 0 [OFF]        on its own: lines "part tick buttons". The power goes off about every OFF ticks: then a line "part tick -1"
       player SEED STYLE FRAMES from CARD      on its own, beginning with what a cartridge kept
       player SEED STYLE FRAMES until OFF CARD king|gold|skulls    plays the same way, but stops when it is dressed for the skeleton king, has the best there is, or has a magic sword and a few skeletons to go, and writes down what the cartridge keeps then
   STYLE: 0 a bit of everything, 1 looks for fights, 2 looks for things, 3 wanders and presses buttons for no reason,
   4 an adventurer: better things first, then the desert, the lava and the skeleton king.
*/
#include "../rules/rules.c"
#include <stdio.h>
#include <stdlib.h>
static unsigned luck = 1; static int roll(int n) { luck = luck * 1103515245u + 12345u; return (int)(luck >> 16) % n; }
static int style, goal_x, goal_y, patience, idle_for, noise_for, noise, goal_who = NOBODY, act_soon;
static u16 far_[CELLS], away[CELLS]; static int line[CELLS * 2]; static s16 cell_x[CELLS], cell_y[CELLS]; static u8 door_here[CELLS];        /* door_here: a door leads to it */
static void spread(int x, int y) {                      /* how far every cell is from the goal, through doors too. Who steps on a door is gone, but who arrives on one stands there: away[] is for them */
    int head = 0, tail = 0, i, d; memset(far_, 255, sizeof far_); memset(away, 255, sizeof away); if (wall(x, y)) return;
#define COME(list, at, code) do if (list[at] == 65535) { list[at] = (u16)(n + 1); line[tail++] = code; } while (0)
    line[tail++] = cell(x, y); far_[cell(x, y)] = 0;
    while (head < tail) {
        int c = line[head] % CELLS, stands = line[head] >= CELLS || !(cells[c] & DOOR), walks_ = line[head] < CELLS, cx = cell_x[c], cy = cell_y[c], n = walks_ ? far_[c] : away[c]; head++;
        if (walks_) for (d = 0; d < 4; d++) { int nx = cx + step_x[d], ny = cy + step_y[d], e = cell(nx, ny); if (wall(nx, ny)) continue; if (cells[e] & DOOR) COME(away, e, e + CELLS); else COME(far_, e, e); }
        if (stands && door_here[c]) for (i = 0; i < DOORS; i++) if (doors[i].tx == cx && doors[i].ty == cy) { int e = cell(doors[i].x, doors[i].y); COME(far_, e, e); }
    }
}
static u16 left(int x, int y) { int c = cell(x, y); return cells[c] & DOOR && far_[c] ? away[c] : far_[c]; }        /* how far it is for somebody who stands there */
static int edge(int x, int y) { int d; for (d = 0; d < 4; d++) if (!wall(x + step_x[d], y + step_y[d]) && (cells[cell(x, y)] ^ cells[cell(x + step_x[d], y + step_y[d])]) & HIGH) return 1; return 0; }
static int hunted; static int walked(int x, int y) { static u8 known[256]; int i; if (!known[0]) { known[0] = 1; for (i = 0; i < DOORS; i++) known[piece_of[cell(doors[i].x, doors[i].y)]] = 1; } i = piece_of[cell(x, y)]; return i && known[i]; }       /* ground that somebody can get to */
static int thing(int kind, int other) {                 /* one of the places where this lies, or a chest that may hold it. 0: there is none */
    int i, k, n = 0; for (k = 0; k < THINGS_KEPT; k++) if (walked(kept[k].x, kept[k].y)) if (kept[k].kind == kind || (kept[k].kind == CHEST && (kept[k].holds[0] == kind || kept[k].holds[1] == kind || kept[k].holds[0] == other)) || (other && kept[k].kind == other)) { n++; if (!roll(n)) i = k; }
    if (n) { goal_x = kept[i].x; goal_y = kept[i].y; } return n;
}
static void adventure(void) {
    int i, t = roll(100), king; goal_who = NOBODY; patience = 5000 + roll(5000); for (king = 0; people[king].kind != BOSS; king++) {}
    for (i = 0; i < items_many; i++) if (items[i].in_world && gap(items[i].x, ME->gx) + gap(items[i].y, ME->gy) < 20 && (weapon_rank(items[i].kind) + 1 > game.weapon ? is_weapon(items[i].kind) : is_armor(items[i].kind) && armor_rank(items[i].kind) + 1 > game.armor)) { goal_x = items[i].x; goal_y = items[i].y; patience = 900; if (roll(4)) return; }
    if (!(game.won >> WON_SINGER & 1) && game.armor > 2 && !roll(3)) for (i = MOVERS; i < PEOPLE; i++) if (people[i].kind == SINGER) { goal_who = i; goal_x = people[i].x; goal_y = people[i].y; patience = 9000; return; }          /* a song has many lines */
    if (t < 75 || game.weapon < 5 || game.armor < 4) {
        if ((game.weapon < 3 || game.armor < 3) && !roll(3)) {                /* one that is no match for it, and not far */
            int best = 9999; for (i = 0; i < MOVERS; i++) { int d = gap(beings[i].x, ME->gx) + gap(beings[i].y, ME->gy); if (i != PLAYER && beings[i].in_world && (people[i].kind == RAT || people[i].kind == CRAB) && beings[i].x < INDOORS && d < best) { best = d; goal_who = i; } }
            if (best < 9999) { goal_x = beings[goal_who].x; goal_y = beings[goal_who].y; patience = 1500; return; }
        }
        if (game.weapon < 3 || game.armor < 3) { if (!thing(game.armor < 3 ? MAIL : AXE, game.weapon < 3 ? STAR : 0)) thing(LEATHER, 0); return; }
        if (game.armor < 4) { thing(PLATE, 0); return; }
        if (game.weapon < 5) { thing(BLUESWORD, 0); return; }
        if (game.weapon < 6 || game.armor < 5) { thing(REDSWORD, 0); return; }
        if (beings[king].in_world && !hunted) { hunted = 1; for (i = 0; i < items_many; i++) if (items[i].kind == POTION && items[i].x > 140 && items[i].y < 60 && items[i].in_world) { goal_x = items[i].x; goal_y = items[i].y; patience = 6000; return; } }
        if (beings[king].in_world) { hunted = 0; goal_who = king; goal_x = beings[king].x; goal_y = beings[king].y; return; }
    }
    if (t & 1) { do i = roll(MOVERS); while (i == PLAYER || !beings[i].in_world || people[i].y > 190); goal_who = i; goal_x = beings[i].x; goal_y = beings[i].y; return; }
    i = roll(MUSICS); do { t = (roll(32768) * 32768 + roll(32768)) % CELLS; goal_x = cell_x[t]; goal_y = cell_y[t]; } while (!walked(goal_x, goal_y) || (goal_x < musics[i].x || goal_x >= musics[i].x + musics[i].w || goal_y < musics[i].y || goal_y >= musics[i].y + musics[i].h));
}
static void choose_goal(void) {
    int i, d, t = roll(100); goal_who = NOBODY; patience = 1500 + roll(3000);
    if (style == 4) { adventure(); spread(goal_x, goal_y); return; }
    if (style == 1 && t < 80) t = 60; if (style == 2 && t < 80) t = roll(2) ? 30 : 5;
    if (t < 25) { static int turn = -1; if (turn < 0) turn = roll(THINGS_KEPT); i = style == 2 ? turn = (turn + 5) % THINGS_KEPT : roll(THINGS_KEPT); goal_x = kept[i].x; goal_y = kept[i].y; }
    else if (t < 33) { for (i = 0; i < 20; i++) { int k = roll(items_many); if (items[k].in_world) { goal_x = items[k].x; goal_y = items[k].y; break; } } }
    else if (t < 58) { i = MOVERS + roll(PEOPLE - MOVERS); goal_who = i; goal_x = people[i].x; goal_y = people[i].y; }
    else if (t < 80) { static int camp; if (!roll(6)) camp = roll(GUARDED); for (i = 0; i < MOVERS && (!beings[i].in_world || guarded_by(i) != camp); i++) {}          /* sometimes a whole camp, for its chest */
        if (i == MOVERS || style != 1 || !roll(3)) do i = roll(MOVERS); while (i == PLAYER || (style == 1 && roll(3) && people[i].kind == RAT)); goal_who = i; goal_x = beings[i].x; goal_y = beings[i].y; }
    else if (t < 88) { i = roll(DOORS); goal_x = doors[i].x; goal_y = doors[i].y; }
    else { d = !roll(3); do { i = (roll(32768) * 32768 + roll(32768)) % CELLS; goal_x = cell_x[i]; goal_y = cell_y[i]; } while (!walked(goal_x, goal_y) || (d && !edge(goal_x, goal_y))); }      /* d: where high and low ground meet */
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
    if (goal_who < MOVERS) { if (W(goal_who)->known) { if (W(goal_who)->dying) goal_who = NOBODY, patience = roll(200); else if (!(game.tick & 15)) { goal_x = W(goal_who)->gx; goal_y = W(goal_who)->gy; spread(goal_x, goal_y); } } else if (!(game.tick & 63)) { goal_x = beings[goal_who].x; goal_y = beings[goal_who].y; spread(goal_x, goal_y); } }
    if (style == 4 && goal_who < MOVERS && people[goal_who].kind == BOSS && !game.power && game.hp < 130) for (d = 0; d < items_many; d++) if (items[d].in_world && (items[d].kind == POTION || items[d].kind == FLASK) && gap(items[d].x, ME->gx) + gap(items[d].y, ME->gy) < 24) { goal_who = NOBODY; goal_x = items[d].x; goal_y = items[d].y; patience = 400; spread(goal_x, goal_y); if (items[d].kind == POTION) break; }      /* the king is strong */
    if (--patience < 0) choose_goal();
    here = left(x, y);
    if (here == 65535) { choose_goal(); return 0; }
    if (here <= (style == 4 ? 2 : 6) && goal_who != NOBODY) { if (act_soon) { act_soon--; return act_soon ? 0 : ACT; } if (ME->attacking || ME->following) return roll(400) ? 0 : 1 << roll(4); act_soon = 2 + roll(40); return 0; }
    if (!here && !ME->moving) { patience = roll(60); if (roll(12)) return roll(30) ? 0 : ACT; return 1 << roll(4); }
    for (d = 0; d < 4; d++) if (!roll(40) && !wall(x + step_x[d], y + step_y[d]) && (cells[cell(x, y)] ^ cells[cell(x + step_x[d], y + step_y[d])]) & HIGH) return 1 << d;      /* up or down where there is no way */
    if (style == 4 && !ME->attacking && !roll(12)) for (d = 2; d <= KNOWN_MOST; d++) if (known_[d].known && !known_[d].dying && known_[d].target == PLAYER && beside(known_[d].who, PLAYER)) return ACT;
    if (style == 4 && !ME->attacking && game.hp * 5 < game.hp_most * 4) { for (d = 2; d <= KNOWN_MOST && !(known_[d].known && known_[d].target == PLAYER); d++) {} if (d > KNOWN_MOST) return 0; }          /* rests until it is well again */
    if (!roll(150)) return ACT;                         /* somebody who happens to be near */
    if (ME->attacking && roll(60)) return 0;
    for (d = 0; d < 4; d++) { int nx = x + step_x[d], ny = y + step_y[d]; if (wall(nx, ny) || far_[cell(nx, ny)] >= here) continue; if (blocked(nx, ny) && roll(3)) continue; if (best < 0 || (pad_dir & 1 << d)) best = d; }
    if (best >= 0) b = 1 << best; else if (!roll(20)) b = 1 << roll(4);
    return b;
}
static void live(int frames, const char *card) {        /* the game on the console takes one step for a picture, or more when one was late: then the buttons are the same in all of them */
    static char l[2048]; unsigned f, tick, w[64]; int held = 0, keys = 0, i; saved_t kept; FILE *c = card ? fopen(card, "rb") : 0; const char *names[] = {"UP", "RIGHT", "DOWN", "LEFT", "A", "START"};
    if (c && fread(&kept, sizeof kept, 1, c) == 1) boot(&kept, SEED);
    if (c) fclose(c);
    while (fgets(l, sizeof l, stdin)) {
        char *p = l; int many = 0, at; f = (unsigned)strtoul(p, &p, 10); while (many < 64 && sscanf(p, "%u%n", &w[many], &at) == 1) { p += at; many++; }
        tick = w[0]; while (game.tick < tick) { unsigned b = w[many - 1], h = game.tick + (b >> 24) < tick ? b >> 8 & 255 : w[many - 3] >> 24; step((u8)h, (u8)(h & ~(unsigned)held)); held = (int)h; }
        keys = tick && (int)f < frames - 40 ? choose() : 0; if ((int)f > frames - 30 && (int)f < frames - 22 && !game.over) keys = START_;      /* at the end the game is stopped, so that everything is written down */
        for (i = at = 0; i < 6; i++) if (keys >> i & 1) printf("%s%s", at++ ? "+" : "", names[i]);
        puts(at ? "" : "NONE"); fflush(stdout);
    }
    if (card && (c = fopen(card, "wb"))) { save(&kept); fwrite(&kept, sizeof kept, 1, c); fclose(c); }
}
int main(int n, char **a) {
    int seed = atoi(a[1]), frames = atoi(a[3]), f, keys, old, x, y, part, off, next_off;
    for (y = 0; y < MAP_H; y++) for (x = 0; x < MAP_W; x++) { cell_x[cell(x, y)] = x; cell_y[cell(x, y)] = y; }
    for (f = 0; f < DOORS; f++) door_here[cell(doors[f].tx, doors[f].ty)] = 1;
    style = atoi(a[2]); luck = seed * 7919 + 1; roll(2); boot(0, SEED); spread(0, 0);
    if (a[4][0] == 'l') { live(frames, n > 5 ? a[5] : 0); return 0; }
    if (a[4][0] == 'f') { saved_t kept; FILE *c = fopen(a[5], "rb"); if (c && fread(&kept, sizeof kept, 1, c) == 1) boot(&kept, SEED); if (c) fclose(c); n = 5; }
    part = 0; next_off = n > 5 ? atoi(a[5]) : 0; off = next_off - (next_off ? roll(next_off / 2) : 0);
    for (f = old = 0; f < frames; f++) {
        if (a[4][0] == 'u' && f > 9 && (a[7][0] == 'k' ? saved_weapon > 5 && saved_armor > 4 && !(game.won >> WON_HERO & 1) : a[7][0] == 's' ? saved_weapon == 5 && saved_armor > 3 && game.skulls > 6 && game.skulls < 10 && !(game.won >> WON_SINGER & 1) : saved_weapon > 6 && saved_armor > 5)) { saved_t kept; FILE *c = fopen(a[6], "wb"); save(&kept); fwrite(&kept, sizeof kept, 1, c); fclose(c); printf("%d %d -1\n", part, f); break; }
        if (next_off && f == off) { saved_t kept; save(&kept); boot(&kept, SEED); part++; off += next_off - roll(next_off / 2); patience = 0; old = 0; printf("%d %d -1\n", part, f); }
        keys = choose(); if (keys != old) printf("%d %d %d\n", part, f, keys);
        step((u8)keys, (u8)(keys & ~old)); old = keys;
    }
    fprintf(stderr, "won %x kills %u damage %u revives %u armor %u weapon %u items %u trouble %u missed %u at %d %d\n", (unsigned)game.won, game.kills, game.damage, game.revives, game.armor, game.weapon, items_many, game.trouble, (unsigned)rows_missed, ME->gx, ME->gy);
    return 0;
}
