/* File and line references are to the original's js/ folder. */
#include "rules.h"

game_t game;
u8 changed;
static u32 ra, rb, rc, rn, shown_score;
static u8 stirred, drawn_now;

/* The sfc32 generator, where the original asks Math.random(). Its shifts (9, 3 and a turn of 21) are written as whole bytes
   and doublings: an 8-bit processor moves a 32-bit number one bit at a time, and three plain shifts cost it most of a frame. */
static u32 next(void) {
    u32 t = ra + rb + rn, x = rc;
    rn++;
    ra = rb ^ ((rb >> 8) >> 1);
    x += x; x += x; x += x;
    rb = rc + x;
    x |= (u8)((u8)(rc >> 24) >> 5);                     /* turned by 3 */
    rc = x;
    x += x; x += x;
    x |= (u8)((u8)(rc >> 24) >> 6);                     /* by 5 */
    rc = ((x << 16) | (x >> 16)) + t;                   /* by 21 */
    game.draws++;
    return t;
}

static void start_random(u32 seed) {
    u8 i, draws = game.draws;                                             /* these twelve do not count */
    ra = 0x9e3779b9UL; rb = 0x243f6a88UL; rc = seed; rn = 1;
    for (i = 0; i != 12; i++) next();
    game.draws = draws;
}

/* js/html_actuator.js:27-33 */
static void set_message(void) {
    u8 f = game.flags & (OVER | WON | KEEPING);
    if (f & OVER) f |= SAYS_OVER;
    else if ((f & WON) && !(f & KEEPING)) f |= SAYS_WON;
    game.flags = f;
}

static void show(u8 what, u8 move) {
    game.shown_what[game.shown] = what;
    game.shown_move[game.shown] = move;
    game.shown++;
}

static void show_all(u8 kind) {
    u8 i, e;
    game.shown = 0;
    for (i = 0; i != 16; i++) { e = game.cells[i]; if (e) show(e | kind, i | (i << 4)); }
}

static void actuate(void) {
    if (game.score > game.best) game.best = game.score;
    game.gain = game.score > shown_score ? game.score - shown_score : 0;
    shown_score = game.score;
    changed = 1;
    drawn_now = 1;
    set_message();
}

/* js/game_manager.js:69-76 and js/grid.js:37-55. Returns the square, or 16 for none. */
static u8 add_random_tile(void) {
    static u8 i, n, e;
    static u16 part;
    u8 *p;
    static u32 r;
    n = 0;
    p = game.cells;
    for (i = 16; i; i--) if (!*p++) n++;
    if (!n) return 16;
    e = next() <= 3865470566UL ? 1 : 2;                 /* Math.random() < 0.9 */
    r = next();
    /* The top half of r * n, a byte at a time: 8-bit processors have no 32-bit multiply, and no compiler here has 64-bit numbers. */
    part = (u16)((u8)r) * n;
    part = (u16)((u8)(r >> 8)) * n + (part >> 8);
    part = (u16)((u8)(r >> 16)) * n + (part >> 8);
    part = (u16)((u8)(r >> 24)) * n + (part >> 8);
    n = (u8)(part >> 8);
    p = game.cells; i = 0;
    while (*p || n) { if (!*p) n--; p++; i++; }
    *p = e;
    return i;
}

/* js/game_manager.js:35-66 */
static void setup(void) {
    u8 i;
    for (i = 0; i != 16; i++) game.cells[i] = 0;
    game.score = 0;
    game.flags = 0;
    add_random_tile();
    add_random_tile();
    show_all(FRESH);
    actuate();
}

/* js/game_manager.js:238-268 */
static u8 stuck(void) {
    static u8 i, e;
    const u8 *c = game.cells;
    for (i = 0; i != 16; i++) if (!*c++) return 0;
    c = game.cells;
    for (i = 0; i != 16; i++, c++) {
        e = *c;
        if ((i & 3) != 3 && e == c[1]) return 0;
        if (i < 12 && e == c[4]) return 0;
    }
    return 1;
}

/* js/game_manager.js:130-190. A line is walked from the side the tiles move towards. */
static const u8 first[4] = {0, 12, 3, 0}, along[4] = {1, 252, 255, 4}, across[4] = {4, 1, 4, 1};
static const s16 hops[4] = {1, -4, -1, 4};              /* the same as along, for pointers */
static const u16 worth[13] = {1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096};
static const u32 worth_more[5] = {8192, 16384, 32768, 65536UL, 131072UL};
static u8 went_what[16], went_move[16], made_what[8], made_move[8];     /* kept aside until something is known to have moved */
static void shift(u8 d) {
    /* Static, because on 8-bit processors the stack is slow. This is the busiest part of the game. */
    static u8 line, k, at, to, last, e, moved, begin, stride, n, made;
    static s16 hop;
    static u16 sum;
    static u8 *from, *into, *what, *move;
    if (game.flags & (SAYS_OVER | SAYS_WON)) return;
    sum = moved = made = n = 0; begin = first[d]; stride = along[d]; hop = hops[d];
    what = went_what; move = went_move;
    for (line = 4; line; line--) {
        at = to = begin;
        from = into = game.cells + begin;
        last = 0;
        for (k = 4; k; k--) {
            e = *from;
            if (e) {
                *from = 0;
                if (e == last) {
                    to -= stride; into -= hop;          /* back to the tile it meets */
                    *into = ++last;
                    made_what[made] = last | MERGED; made_move[made] = to | (u8)(to << 4); made++;
                    if (last < 13) sum += worth[last]; else game.score += worth_more[last - 13];     /* 8 x 4096 still fits 16 bits */
                    if (last == 11) game.flags |= WON;
                    last = 0;
                    moved = 1;
                } else {
                    *into = last = e;
                    if (to != at) moved = 1;
                }
                *what++ = e; *move++ = at | (u8)(to << 4); n++;
                to += stride; into += hop;
            }
            at += stride; from += hop;
        }
        begin += across[d];
    }
    /* A key that moves nothing changes nothing. Except after another key in the same tick: the original then forgets the
       first key's animation before it draws (js/game_manager.js:113-120), and shows every tile standing still. */
    if (!moved && !drawn_now) return;
    game.score += sum;
    what = game.shown_what; move = game.shown_move;
    for (k = 0; k != n; k++) { *what++ = went_what[k]; *move++ = went_move[k]; }
    for (k = 0; k != made; k++) { *what++ = made_what[k]; *move++ = made_move[k]; }     /* none if nothing moved */
    game.shown = n + made;
    if (!moved) return;
    k = add_random_tile();
    if (k != 16) show(game.cells[k] | FRESH, k | (k << 4));
    if (stuck()) game.flags |= OVER;
    actuate();
}

void boot(const saved_t *saved, u32 seed) {
    u8 i;
    game.tick = 0; game.score = 0; game.best = 0; game.gain = 0; game.actions = 0; game.flags = 0; game.shown = 0;
    shown_score = 0;
    stirred = 0; game.draws = 0;
    game.seed = saved ? saved->seed : seed;
    start_random(game.seed);
    if (saved) game.best = saved->best;
    if (!saved || (saved->flags & OVER)) { setup(); return; }
    game.flags = saved->flags;
    game.score = saved->score;
    for (i = 0; i != 16; i++) game.cells[i] = saved->cells[i];
    show_all(FRESH);
    actuate();
}

void save(saved_t *to) {
    u8 i;
    u32 x, y;
    to->best = game.best;
    to->flags = game.flags & (OVER | WON | KEEPING);
    to->score = game.score;
    for (i = 0; i != 16; i++) to->cells[i] = game.cells[i];
    /* a ^ (b turned by 11) ^ (c turned by 22), in whole bytes and doublings again */
    x = (rb << 8) | (u8)(rb >> 24); i = (u8)(x >> 24) >> 5;
    x += x; x += x; x += x; x |= i;
    y = (rc << 16) | (rc >> 16); i = (u8)(y >> 24) >> 2;
    y += y; y += y; y += y; y += y; y += y; y += y; y |= i;
    to->seed = ra ^ x ^ y;
}

static u8 ready;
static u32 stirring(u32 tick) { return game.seed ^ tick * 0x9e3779b9UL; }
void step(u8 actions) {
    u8 d, bit;
    game.tick++;
    game.actions = actions;
    drawn_now = 0;
    if (!actions) return;
    /* A console has no clock to seed from. How long the player waited before the first press does the job. */
    if (!stirred) {
        if (!ready) start_random(stirring(game.tick));
        game.seed = stirring(game.tick); game.draws = 0;
        stirred = 1; ready = 0;
    }
    if (actions & NEW) setup();
    if ((actions & KEEP) && (game.flags & SAYS_WON)) { game.flags |= KEEPING; set_message(); }
    for (d = 0, bit = 1; d != 4; d++, bit <<= 1) if (actions & bit) shift(d);
}

/* A browser hands over keys one after another, even if they go down together. So one is used per frame and the rest wait. */
u8 busy;
u8 one_key(u8 pressed) {
    static u8 waiting[32], put, take;
    static u8 bit;
    for (bit = 1; pressed; bit += bit) if (pressed & bit) { pressed ^= bit; waiting[put] = bit; put = (u8)(put + 1) & 31; }
    busy = take != put;
    if (!busy) return 0;
    if (!stirred && !ready) { start_random(stirring(game.tick + 2)); ready = 1; return 0; }       /* the first key also starts the random numbers: a frame of work by itself */
    bit = waiting[take]; take = (u8)(take + 1) & 31;
    return bit;
}
