/* The dinosaur's rules in whole numbers. Function by function the same order as the original's index.js, because its random numbers
   are drawn in that order. Its time step is fixed at 1/60 second, so its millisecond timers are counts of ticks here:
   1000/60 -> 1, 1000/12 -> 5, 1000/8 -> 8, 1000/6 -> 10, 250 -> 15, 1000/3 -> 20, 750 -> 45, 3000 -> 180, 12000 -> 720. */
#include "rules.h"

#define GROUND 93                       /* the dinosaur's y when it stands: 150 - 47 - 10 */
#define TOP_SPEED 7001                  /* 0.001 added until 13 is passed: the doubles sum to a hair under 13 after 7000 */
#define HALF_UP 3200                    /* the doubles are a hair over up to about here, and a hair under from here on: that decides halves */
#define NEVER 1000

enum { WAITING, RUNNING, CRASHED, JUMPING, DUCKING, SAME };
static const s16 pose_of[5][2] = {{44, 0}, {88, 132}, {220, 220}, {0, 0}, {264, 323}};
static const u8 poses[5] = {2, 2, 1, 1, 2}, ticks_of[5] = {20, 5, 1, 1, 8};
static const u8 width_of[3] = {17, 25, 46}, height_of[3] = {35, 50, 40};

typedef struct { u8 x, y, w, h; } box_t;
static const box_t dino_boxes[6] = {{22, 0, 17, 16}, {1, 18, 30, 9}, {10, 35, 14, 8}, {1, 24, 29, 5}, {5, 30, 21, 4}, {9, 34, 15, 4}}, duck_box = {1, 18, 55, 25};
static const box_t boxes[3][5] = {{{0, 7, 5, 27}, {4, 0, 6, 34}, {10, 4, 7, 14}}, {{0, 12, 7, 38}, {8, 0, 7, 49}, {13, 10, 10, 38}},
                                  {{15, 15, 16, 5}, {18, 21, 24, 6}, {2, 14, 4, 3}, {6, 10, 4, 7}, {10, 8, 6, 9}}};

game_t game;
u8 changed;

static u8 status, frame, timer, blinks, reached, drop, jumps, playing, activated, sounds_ready, pending, trigger, history[2], star_early[2], flap[MOST_OBSTACLES], gone[MOST_OBSTACLES];
static u8 achieved, flashes, flash, digits, ready_next, jump_held, starts, last_key, repeat_in, intro_ticks, stirred;
static u16 running, inverting, blink_after;
static u32 last, blink_from, keep_rng, hi_next, limit;
static s32 jump_from;

/* ---- numbers */
static u16 draw(void) { u32 r = game.rng; r ^= r << 13; r ^= r >> 17; r ^= r << 5; game.rng = r; return (u16)(r >> 16); }
static s16 between(s16 low, s16 high) { return (s16)(low + (s16)(((u32)draw() * (u16)(high - low + 1)) >> 16)); }
static u32 run(void) { return game.dist || game.milli ? game.dist + 1 : 0; }                 /* rounded up; a whole number is a hair over, too */
static u32 score_of(u32 px) { return (px + 20) / 40; }

/* ---- the dinosaur */
static void duck(u8 down);
static void dino_draw(s16 pose) {
    game.pose = pose; game.wide = game.ducking && status != CRASHED ? 59 : 44;
    if (game.ducking && status == CRASHED) game.x++;
}
static void blink_delay(void) { blink_after = (u16)(((u32)draw() * 7000 + 65535) >> 16); }
static void dino_update(u8 ticks, u8 to) {
    timer += ticks;
    if (to != SAME) {
        status = to; frame = 0;
        if (to == WAITING) { blink_from = game.tick; blink_delay(); }
    }
    if (game.intro && game.x < 50) game.x += ticks;
    if (status == WAITING) {
        if ((game.tick - blink_from) * 50 >= (u32)blink_after * 3) {
            dino_draw(pose_of[WAITING][frame]);
            if (frame == 1) { blink_delay(); blink_from = game.tick; blinks++; }
        }
    } else dino_draw(pose_of[status][frame]);
    if (timer >= ticks_of[status]) { frame = frame == poses[status] - 1 ? 0 : frame + 1; timer = 0; }
    if (drop && game.y == GROUND) { drop = 0; duck(1); }
}
static void duck(u8 down) {
    if (down && status != DUCKING) { dino_update(0, DUCKING); game.ducking = 1; }
    else if (status == DUCKING) { dino_update(0, RUNNING); game.ducking = 0; }
}
static void dino_reset(void) {
    game.y = GROUND; game.vel = 0; game.jumping = game.ducking = 0;
    dino_update(0, RUNNING); drop = 0; jumps = 0;
}
static void jump_start(void) {
    if (game.jumping) return;
    dino_update(0, JUMPING); jump_from = game.vel = -106000L - game.speed; game.jumping = 1; reached = drop = 0;
}
static void jump_end(void) { if (reached && game.vel < -50000L) game.vel = -50000L; }
static s16 rounded(s32 v) {             /* to the nearest whole pixel. Which way a half goes: see jump_from */
    u32 up = (u32)(v + 205000L); s16 n = (s16)(up / 10000) - 20;
    if (up % 10000 == 0 && 2 * v < jump_from) n--;
    return n;
}
static void jump_update(u8 ticks) {
    /* A drop that ends on the very line of the ground becomes a duck with the jump still going on. The original then goes on
       falling by the length of the other pictures: 2/15 of a tick's fall while ducked, 1/5 while running. */
    if (ticks) {
        s32 v = drop ? game.vel * 3 : game.vel;
        if (status == DUCKING) { game.y += (s16)((v * 2 + 75000L) / 150000L); game.vel += 800; }
        else if (status == RUNNING) { game.y += (s16)((v + 25000L) / 50000L); game.vel += 1200; }
        else { game.y += rounded(v); game.vel += 6000; }
    }
    if (game.y < GROUND - 30 || drop) reached = 1;
    if (game.y < 30 || drop) jump_end();
    if (game.y > GROUND) { dino_reset(); jumps++; }
    dino_update(ticks, SAME);
}

/* ---- the horizon */
static void line_update(u8 ticks) {
    u8 a = game.line[0] <= 0 ? 0 : 1, b = 1 - a;
    if (ticks) game.line[a] -= (6000 + game.speed) / 1000;
    game.line[b] = game.line[a] + 600;
    if (game.line[a] <= -600) { game.line[a] += 1200; game.line[b] = game.line[a] - 600; game.bumpy[a] = draw() > 0x8000; }
}
static void stars_place(void) {
    u8 i; s16 x;
    for (i = 0; i < 2; i++) {
        x = between(i ? 300 : 0, i ? 600 : 300); game.star_x[i] = x * 10; game.star_y[i] = (u8)between(0, 70);
        star_early[i] = x % 3 == 1 && (x < 43 || x > 148);         /* where sums of 0.3 pass -20 a hair too soon */
    }
}
static void night_update(u8 on) {
    u8 i;
    if (on && game.fade == 0) { game.phase++; if (game.phase >= 7) game.phase = 0; }
    if (on && game.fade < 1000) game.fade += 35; else if (game.fade > 0) game.fade -= 35;
    if (game.fade > 0) {
        if (game.moon < -80) game.moon = 2400; else game.moon--;
        for (i = 0; i < 2; i++) if (game.star_x[i] < -200 || (game.star_x[i] == -200 && star_early[i])) { game.star_x[i] = 6000; star_early[i] = 0; } else game.star_x[i] -= 3;
    } else stars_place();
}
static void cloud_add(void) { u8 n = game.clouds++; game.cx[n] = 600; game.cgap[n] = between(100, 400); game.cy[n] = (u8)between(30, 71); }
static void clouds_update(u8 ticks) {
    u8 i, k, n = game.clouds;
    if (!n) { cloud_add(); return; }
    for (i = 0; i < n; i++) game.cx[i] -= ticks;
    if (n < MOST_CLOUDS && 600 - game.cx[n - 1] > game.cgap[n - 1] && draw() < 0x8000) cloud_add();
    for (i = k = 0; i < game.clouds; i++) if (game.cx[i] > -46) { game.cx[k] = game.cx[i]; game.cgap[k] = game.cgap[i]; game.cy[k++] = game.cy[i]; }
    for (i = k; i < game.clouds; i++) game.cx[i] = game.cgap[i] = game.cy[i] = 0;
    game.clouds = k;
}
static void obstacle_add(void) {
    static const u8 heights[3] = {100, 75, 50};
    u8 type, size, n = game.many, quick = 0; u16 w; u32 t; s16 low;
    do type = (u8)between(0, 2); while ((history[0] == type && history[1] == type) || (type == BIRD && game.speed < 2500));
    size = (u8)between(1, 3);
    if (type == BIRD || (type == LARGE && game.speed < 1000)) size = 1;
    game.oy[n] = type == BIRD ? heights[between(0, 2)] : type == LARGE ? 90 : 105;
    if (type == BIRD) quick = draw() > 0x8000;
    w = width_of[type] * size; t = (u32)w * (u16)(6000 + game.speed) + (type == BIRD ? 90000L : 72000L) + 500;
    low = (s16)(t / 1000); if (t % 1000 == 0 && game.speed > HALF_UP) low--;
    game.ogap[n] = between(low, (3 * low + 1) >> 1);
    game.ox[n] = 600 + width_of[type]; game.kind[n] = type | size << 2 | quick << 5; flap[n] = gone[n] = 0;
    history[1] = history[0]; history[0] = type; game.many++;
}
static void obstacles_update(u8 ticks) {
    u8 i, k, lost = 0, type; s16 v;
    for (i = 0; i < game.many; i++) {
        type = game.kind[i] & 3;
        if (!gone[i]) {
            if (ticks) {
                v = 6000 + game.speed; if (type == BIRD) v += game.kind[i] & 32 ? 800 : -800;
                game.ox[i] -= v / 1000;
                if (type == BIRD && ++flap[i] >= 10) { game.kind[i] ^= 16; flap[i] = 0; }
            }
            if (game.ox[i] + width_of[type] * (game.kind[i] >> 2 & 3) <= 0) gone[i] = 1;
        }
        lost += gone[i];
    }
    if (lost) {                         /* as many as are gone leave from the front, whichever they are */
        for (i = lost, k = 0; i < game.many; i++, k++) { game.ox[k] = game.ox[i]; game.oy[k] = game.oy[i]; game.ogap[k] = game.ogap[i]; game.kind[k] = game.kind[i]; flap[k] = flap[i]; gone[k] = gone[i]; }
        for (i = k; i < game.many; i++) game.ox[i] = game.ogap[i] = game.oy[i] = game.kind[i] = 0;
        game.many = k;
    }
    if (!game.many) { obstacle_add(); return; }
    i = game.many - 1; k = width_of[game.kind[i] & 3] * (game.kind[i] >> 2 & 3);
    if (!(game.kind[i] & 64) && game.ox[i] + k > 0 && game.ox[i] + k + game.ogap[i] < 600) { game.kind[i] |= 64; obstacle_add(); }
}
static void horizon_update(u8 ticks, u8 obstacles, u8 night) {
    line_update(ticks); night_update(night); clouds_update(ticks);
    if (obstacles) obstacles_update(ticks);
}

/* ---- a crash */
static u8 meet(s16 ax, s16 ay, s16 aw, s16 ah, s16 bx, s16 by, s16 bw, s16 bh) { return ax < bx + bw && ax + aw > bx && ay < by + bh && ah + ay > by; }
static u8 crash(void) {
    u8 type = game.kind[0] & 3, size = game.kind[0] >> 2 & 3, i, k, n = type == BIRD ? 5 : 3, whole = width_of[type] * size, w; s16 dx = game.x + 1, dy = game.y + 1, ox = game.ox[0] + 1, oy = game.oy[0] + 1, bx; const box_t *d, *b;
    if (!meet(dx, dy, 42, 45, ox, oy, whole - 2, height_of[type] - 2)) return 0;
    for (i = 0; i < (game.ducking ? 1 : 6); i++) {
        d = game.ducking ? &duck_box : &dino_boxes[i];
        for (k = 0; k < n; k++) {
            b = &boxes[type][k]; bx = b->x; w = b->w;
            if (size > 1 && k == 1) w = whole - boxes[type][0].w - boxes[type][2].w;
            if (size > 1 && k == 2) bx = whole - w;
            if (meet(dx + d->x, dy + d->y, d->w, d->h, ox + bx, oy + b->y, w, b->h)) return 1;
        }
    }
    return 0;
}

/* ---- the score */
static u8 meter_update(u8 ticks, u32 px) {
    u8 sound = 0; u32 n; u16 rest;
    game.painted = 1; game.hi = hi_next;
    if (!achieved) {
        n = score_of(px); if (!px) n = 0;
        if (n > limit && digits == 5) { digits = 6; limit = 999999; }
        rest = (u16)(n % 100);
        if (n && !rest) { achieved = 1; flash = 0; sound = 1; }
        game.shown = n > limit ? n % (limit + 1) : n;
    } else if (flashes <= 3) {
        flash += ticks;
        if (flash < 15) game.painted = 0; else if (flash >= 30) { flash = 0; flashes++; }
    } else achieved = flashes = flash = 0;
    return sound;
}
static void best_set(u32 px) { game.best = px; hi_next = score_of(px); if (hi_next > limit) hi_next %= limit + 1; }

/* ---- the whole */
static void game_over(void) {
    game.sound |= SOUND_HIT; playing = 0; pending = 0; game.crashed = 1; achieved = 0;
    dino_update(6, CRASHED);
    if (game.dist >= game.best && run()) best_set(run());
    last = game.tick; keep_rng = game.rng; changed = 1;
}
static void night_check(u8 ticks) {
    u32 n;
    if (inverting >= 720) { inverting = 0; trigger = 0; game.night = 0; }
    else if (inverting) inverting += ticks;
    else if ((n = score_of(run())) != 0 && run()) { trigger = n % 700 == 0; if (trigger) { inverting += ticks; game.night = 1; } }
}
static void update(void) {
    u32 since = game.tick - last; u8 ticks = since ? 1 : 0, obstacles;           /* more than 1 only before the first game, where it is set to 0 below */
    last = game.tick;
    if (playing) {
        if (game.jumping) jump_update(ticks);
        running = since > NEVER || running + since > NEVER ? NEVER : running + (u16)since; obstacles = running >= 180;
        if (jumps == 1 && !game.intro && !activated) { game.intro = activated = 1; intro_ticks = 0; }
        if (game.intro) horizon_update(0, obstacles, 0);
        else { if (!activated) ticks = 0; horizon_update(ticks, obstacles, game.night); }
        if (!(obstacles && crash())) {
            if (ticks) { u16 m = game.milli + 6000 + game.speed; game.dist += m / 1000; game.milli = m % 1000; }
            if (game.speed < TOP_SPEED) game.speed++;
        } else game_over();
        if (meter_update(ticks, run())) game.sound |= SOUND_SCORE;
        night_check(ticks);
    }
    if (playing || (!activated && blinks < 3)) { dino_update(ticks, SAME); pending++; }
}
static void restart(void) {
    playing = 1; running = 0; game.crashed = 0; game.dist = 0; game.milli = 0; game.speed = 0; last = game.tick;
    meter_update(0, 0); achieved = 0;
    { u8 i; for (i = 0; i < MOST_OBSTACLES; i++) game.ox[i] = game.ogap[i] = game.oy[i] = game.kind[i] = 0; } game.many = 0;
    game.line[0] = 0; game.line[1] = 600; game.phase = 0; game.fade = 0; night_update(0);
    dino_reset(); game.sound |= SOUND_PRESS; game.night = 0; inverting = 0;
    update();
}
static void jump_down(void) {
    if (game.crashed) return;
    if (!playing) { ready_next = 1; playing = 1; update(); }
    if (!game.jumping && !game.ducking) { if (sounds_ready) game.sound |= SOUND_PRESS; jump_start(); }
}
static void duck_down(void) {
    if (!playing || game.crashed) return;
    if (game.jumping) { drop = 1; game.vel = 10000; } else if (!game.ducking) duck(1);
}

enum { NO_KEY, JUMP_KEY, DUCK_KEY };
void step(u8 held, u8 pressed) {
    static u8 before; u8 jump, down = held & ~game.held, up = game.held & ~held, waiting = status == WAITING, n;
    game.tick++; game.held = held; game.pressed = pressed; game.sound = 0;
    if (ready_next) { sounds_ready = 1; ready_next = 0; }           /* a browser is still decoding them at the first key: that jump is silent */
    if (game.paused) {
        repeat_in = 0;
        if (down & START_) { game.paused = 0; dino_reset(); playing = 1; dino_update(0, RUNNING); last = game.tick; update(); }
    } else {
        if (waiting && (down & START_)) starts = 1;                  /* START begins the first game, too */
        before = jump_held; jump = (held & (UP | ACT)) || (starts && (held & START_)); jump_held = jump;
        if (!(held & START_) || !waiting) starts = 0;
        if (jump && waiting && !stirred) { stirred = 1; game.rng ^= game.tick * 0x9E3779B1UL; if (!game.rng) game.rng = 1; }
        if (before && !jump) {
            if (!game.crashed) jump_end(); else if (game.tick - last >= 45) restart();
            if (last_key == JUMP_KEY) repeat_in = 0;
        }
        if (up & DOWN) { drop = 0; duck(0); if (last_key == DUCK_KEY) repeat_in = 0; }
        if ((up & START_) && game.crashed) restart();
        if (jump && !before) { last_key = JUMP_KEY; repeat_in = 30; jump_down(); }
        else if (down & DOWN) { last_key = DUCK_KEY; repeat_in = 30; duck_down(); }
        else if (repeat_in && !--repeat_in) { repeat_in = 2; if (last_key == JUMP_KEY) jump_down(); else duck_down(); }
        if ((down & START_) && playing && activated && !game.intro) { playing = 0; pending = 0; game.paused = 1; repeat_in = 0; }
    }
    if (game.intro && ++intro_ticks > 24) { game.intro = 0; running = 0; }
    n = pending; pending = 0;
    while (n) { n--; update(); if (game.crashed) { pending = 0; break; } }
    game.waiting = status == WAITING;
}

void boot(const saved_t *saved, u32 seed) {
    u8 *p = (u8 *)&game; u16 i;
    for (i = sizeof game; i; i--) *p++ = 0;
    frame = timer = blinks = reached = drop = jumps = playing = activated = sounds_ready = pending = trigger = achieved = flashes = flash = ready_next = jump_held = starts = last_key = repeat_in = intro_ticks = stirred = 0;
    running = inverting = 0; last = 0; jump_from = 0; history[0] = history[1] = 255; digits = 5; limit = 99999; hi_next = 0; changed = 0;
    for (i = 0; i < MOST_OBSTACLES; i++) flap[i] = gone[i] = 0;
    keep_rng = game.rng = saved && saved->rng ? saved->rng : seed;
    if (saved && saved->best) best_set(saved->best);
    cloud_add(); game.line[1] = 600; game.bumpy[1] = 1; game.moon = 2200; stars_place();
    game.y = GROUND; dino_draw(0); dino_update(0, WAITING); game.painted = game.waiting = 1;
    update();
}
void save(saved_t *to) { to->best = game.best; to->rng = keep_rng; }
