/* The Mega Drive's part: reads the pad, lets the rules take their steps, and draws what they say. It decides nothing about the game.
   Usually one step a picture. When a step was too much for one picture, the next picture takes two, so the game's clock never falls behind. */
#include "rules.h"
#include <string.h>
#include "art.h"
#include "telemetry.h"
#include "save.h"
#include "ground.h"
#include "figures.h"
#include "screens.h"
#include "sound.h"

static s16 view_x, view_y, from_x, from_y, cam_from; static u8 was_sliding, slide_across, region; static s16 slide_way;

static s16 within(s16 v, s16 low, s16 high) { return v < low ? low : v > high ? high : v; }
/* The original's screen is 30 x 14 cells and jumps from one to the next. This one is 20 x 13, so it follows the player inside of that, and slides along when it slides. */
static void look_at(s16 cam_x, s16 cam_y, s16 *x, s16 *y) { *x = within(game.x + 8 - VIEW_W / 2, cam_x, cam_x + 480 - VIEW_W); *y = within(game.y + 8 - VIEW_H / 2, cam_y, cam_y + 224 - VIEW_H); }
static void view_follows(void) {
    s16 to_x, to_y, gone, all;
    if (!game.sliding) { was_sliding = 0; region = region_at(game.cam_x, game.cam_y); look_at(game.cam_x, game.cam_y, &view_x, &view_y); return; }
    if (!was_sliding) { was_sliding = 1; from_x = view_x; from_y = view_y; slide_across = game.turn == TURN_LEFT || game.turn == TURN_RIGHT; slide_way = 0; cam_from = 0; }
    if (!slide_way) {                                   /* which way: seen from where it first moves to */
        static s16 old_x, old_y; if (was_sliding == 1) { old_x = game.cam_x; old_y = game.cam_y; was_sliding = 2; look_at(old_x, old_y, &view_x, &view_y); from_x = view_x; from_y = view_y; cam_from = NONE; }
        if (game.cam_x != old_x) { slide_across = 1; slide_way = game.cam_x > old_x ? 448 : -448; cam_from = old_x; } else if (game.cam_y != old_y) { slide_across = 0; slide_way = game.cam_y > old_y ? 192 : -192; cam_from = old_y; } else return;
    }
    if (slide_across) look_at(cam_from + slide_way, game.cam_y, &to_x, &to_y); else look_at(game.cam_x, cam_from + slide_way, &to_x, &to_y);
    if (region != region_at(slide_across ? cam_from + slide_way : game.cam_x, slide_across ? game.cam_y : cam_from + slide_way)) { region = region_at(slide_across ? cam_from + slide_way : game.cam_x, slide_across ? game.cam_y : cam_from + slide_way); from_x = to_x; from_y = to_y; }      /* other colours: it is there at once */
    gone = (slide_across ? game.cam_x : game.cam_y) - cam_from; all = slide_way; if (all < 0) { gone = -gone; all = -all; }
    view_x = from_x + (s16)((s32)(to_x - from_x) * gone / all); view_y = from_y + (s16)((s32)(to_y - from_y) * gone / all);
}

static u8 screen;                       /* 0 the title, 1 the game, 2 the player is dead */
static u16 single_at[5];
static void singles_send(u16 tile, u8 from, u8 to) { for (; from <= to; from++) { single_at[from] = tile; words_send(single_tiles, &singles[from], tile); tile += singles[from].w * singles[from].h; } }
static void single(u8 n, s16 y) { words(&singles[n], single_at[n], 160 - (singles[n].w << 2), y, PAL2 + (n == ONE_NAME ? PAL_NAME : PAL_WRITING)); }

static void game_is_too_big(void) { VDP_setBackgroundColor(47); VDP_setEnable(TRUE); while (TRUE) {} }       /* never on a finished cartridge: the kit says nothing when its memory runs out */
static u8 pad_now(void) {
    u16 k = JOY_readJoypad(JOY_1); u8 h = 0;
    if (k & BUTTON_UP) h |= UP;
    if (k & BUTTON_RIGHT) h |= RIGHT;
    if (k & BUTTON_DOWN) h |= DOWN;
    if (k & BUTTON_LEFT) h |= LEFT;
    if (k & (BUTTON_A | BUTTON_B | BUTTON_C)) h |= ACT;
    if (k & BUTTON_START) h |= START_;
    return h;
}

#if defined(TIMING)                     /* for measuring: when each part of a frame's work was done, in lines, instead of three of the numbers */
static u16 done_at[4];
#define DONE(n) done_at[n] = (u16)(vtimer - seen) * 262 + lines();
#else
#define DONE(n)
#endif
static u32 seen;
static void draw(void) {
    many = 0; fig_clock++;
    if (!game.playing) {                                /* the title: a look over the village */
        s16 t = (s16)((u16)(game.tick >> 1) % 2176); if (screen != 0 || !ground_there) { screen = 0; bar_shut(); figures_forget(); singles_send(T_FIG, ONE_NAME, ONE_CREDIT); }
        piece = 4; ground_show(t < 1088 ? t : 2176 - t, 3260, 0); single(ONE_NAME, 56); if (game.tick & 32) single(ONE_START, 128); single(ONE_CREDIT, 200);
    } else if (!game.there && screen == 0) { if (ground_there) { go_dark(); ground_there = 0; figures_forget(); } }
    else {
        piece = PIECE_; if (screen == 0) { screen = 1; bar_open(); }
        if (screen == 2 && !game.over) { screen = 1; said_who = 0; }
        view_follows(); ground_show(view_x, view_y, region); DONE(1) bar_icons();
        if (game.over) { if (screen == 1) { screen = 2; singles_send(T_SAID, ONE_DEAD, ONE_AGAIN); } single(ONE_DEAD, 72); single(ONE_AGAIN, 104); } else speech(view_x, view_y);
        numbers(view_x, view_y); everybody(view_x, view_y); DONE(2)
    }
    ground_live(); ground_send();
    if (!many) VDP_setSpriteFull(many++, -64, -64, 0, 0, 0); 
    VDP_setSpriteLink(many - 1, 0); VDP_updateSprites(many, DMA_QUEUE);
}

int main(bool hard) {
    u8 held, last = 0, unsaved = 0, steps, i, won_now, late, left_out = 0, was_playing = 0, was_there = 0; u16 sounds; (void)hard;
    VDP_setEnable(FALSE); VDP_setScreenWidth320(); VDP_setPlaneSize(64, 32, TRUE); VDP_setBackgroundColor(0); PAL_setColors(32, figure_colours, 32, CPU);
    DMA_setBufferSize(6144); DMA_setMaxQueueSize(100); if (MEM_getFree() < 200) game_is_too_big(); sound_open(); ground_forget(); boot(load_card(), SEED); save_card(); open_telemetry(); seen = vtimer;
    while (TRUE) {
        do SYS_doVBlankProcess(); while (vtimer == seen);      /* called late in a picture's end it does not wait for the next one */
        if (ground_there) VDP_setEnable(TRUE);
        steps = vtimer - seen > 6 ? 6 : (u8)(vtimer - seen); seen = vtimer; late = steps - 1;
        held = pad_now();
        if (held & ~last & START_ && game.playing && screen == 1 && !game.over && game.there) {                  /* the list of achievements. No time goes by */
            if (unsaved || changed) { unsaved = changed = 0; save_card(); }
            sound_hush(); i = 0; page_open(i); do { last = held; SYS_doVBlankProcess(); held = pad_now(); if (held & ~last & (i ? LEFT : RIGHT)) page_open(i ^= 1); } while (!(held & ~last & START_)); last = held; page_shut(); seen = vtimer; steps = 1; late = 0;
        }
        game.steps_before = game.steps; game.held_before = last; game.steps = steps;
        for (i = sounds = won_now = 0; i < steps; i++) { step(held, held & ~last); last = held; sounds |= game.sound; if (game.new_won) won_now = game.new_won; }
        DONE(0) sound_plays(sounds);
        /* Two steps and a picture can be too much again, and so on for ever. Better leave one picture out, and load some of the map in that time */
        if (late && !left_out && (u16)(vtimer - seen) * 262 + lines() > 90 && ground_there && screen == 1) { left_out = 1; ground_ahead(); ground_send(); }
        else { left_out = 0; draw(); }
        DONE(3) if (screen) bar_tick(won_now);
        if (unsaved && !late) { unsaved = 0; save_card(); }
        if (changed) { changed = 0; unsaved = 1; }
        sound_tick(); if (was_dark || game.playing != was_playing || game.there != was_there || sounds & S_REVIVE) { was_dark = 0; was_playing = game.playing; was_there = game.there; game.dark++; seen = vtimer; }     /* the game waits until there is something to see */
        publish();
#if defined(TIMING)
        { game_t *g = &telemetry.copy[telemetry.live]; g->notes = done_at[0]; g->kills = done_at[1]; g->damage = done_at[2]; g->sound = done_at[3]; g->hp_most = steps; }
#endif
    }
    return 0;
}
