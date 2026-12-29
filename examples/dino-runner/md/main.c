/* The dinosaur on the Mega Drive: what the rules say, drawn at half the original's size. Its field of 600 x 150 is 300 x 75 here,
   with its left edge at LEFT_X and its top at TOP_Y. Background B holds the ground, background A covers what lies outside the field,
   and everything else is sprites. */
#include "rules.h"
#include <string.h>
#include "art.h"
#include "sound.h"
#include "telemetry.h"
#include "save.h"

#define LEFT_X 10
#define TOP_Y 73
#define GROUND_ROW 17                                    /* the ground's 7 rows of pixels begin at 73 + 63 */
#define BACK_AT TILE_USER_INDEX
#define SPRITES_AT (TILE_USER_INDEX + sizeof(art_tiles) / 32)
#define FIRST_ROW 9                                      /* tile rows the field touches */
#define ROWS 10
#define WORDS_X 12
#define WORDS_Y 6

/* ---- sprites, front to back */
static u8 sprites;
static void put(u16 pic, s16 x, s16 y, u16 pal) {
    for (;; pic++, x += 32) {
        VDP_setSpriteFull(sprites, x, y, art_size[pic], TILE_ATTR_FULL(pal, FALSE, FALSE, FALSE, SPRITES_AT + art_at[pic]), sprites + 1); sprites++;
        if (!art_more[pic]) return;
    }
}

/* A number of at least five figures. They are worked out only when it changes. */
typedef struct { u32 is; u8 figure[6], many; } number_t;
static void number(number_t *n, u32 v, s16 x) {
    static const u32 tens[6] = {100000, 10000, 1000, 100, 10, 1}; u8 i, d;
    if (n->is != v) {
        n->is = v;
        for (i = 0; i < 6; i++) { for (d = 0; v >= tens[i]; d++) v -= tens[i]; n->figure[i] = d; }
        n->many = n->figure[0] ? 6 : 5;
    }
    for (i = 6 - n->many; i < 6; i++, x += 6) put(P_FIGURE_0 + n->figure[i], x, TOP_Y + 5, PAL0);
}

static void things(void) {
    static number_t now = {0xffffffff, {0}, 0}, best = {0xffffffff, {0}, 0}; static const u8 cactus[3] = {P_SMALL_1, P_LARGE_1, 0}; u8 i, k, kind, a = game.line[0] <= 0 ? 0 : 1; s16 odd = game.line[a] & 1, x;
    sprites = 0;
    if (game.crashed) { put(P_GAME_OVER, LEFT_X + 104, TOP_Y + 21, PAL0); put(P_RESTART, LEFT_X + 141, TOP_Y + 37, PAL0); }
    k = game.pose == 44 ? P_DINO_44 : game.pose == 88 ? P_DINO_88 : game.pose == 132 ? P_DINO_132 : game.pose == 220 ? P_DINO_220 : game.pose == 264 ? P_DINO_264 : game.pose == 323 ? P_DINO_323 : P_DINO_0;
    put(k, LEFT_X + ((game.x + (game.pose >= 264)) >> 1), TOP_Y + ((game.y + 1) >> 1), PAL0);
    if (game.painted) number(&now, game.shown, LEFT_X + 265);
    if (game.hi) { put(P_FIGURE_10, LEFT_X + 205, TOP_Y + 5, PAL2); put(P_FIGURE_11, LEFT_X + 211, TOP_Y + 5, PAL2); i = sprites; number(&best, game.hi, LEFT_X + 223); for (; i < sprites; i++) vdpSpriteCache[i].attribut |= TILE_ATTR(PAL2, 0, 0, 0); }
    for (i = game.many; i--;) {
        kind = game.kind[i]; x = game.ox[i];
        if ((kind & 3) == BIRD) put(P_BIRD_0 + (kind >> 4 & 1), LEFT_X + (x >> 1), TOP_Y + (game.oy[i] >> 1), PAL0);
        else put(cactus[kind & 3] + (kind >> 2 & 3) - 1, LEFT_X + ((x + odd) >> 1), TOP_Y + ((game.oy[i] + 1) >> 1), PAL0);       /* + odd: a cactus must not tremble against the ground */
    }
    for (i = game.clouds; i--;) put(P_CLOUD, LEFT_X + (game.cx[i] >> 1), TOP_Y + (game.cy[i] >> 1), PAL0);
    if (game.fade > 0) {
        put(P_MOON_0 + game.phase, LEFT_X + (((game.moon + 2) >> 2) >> 1), TOP_Y + 15, PAL1);
        /* The original's sums of 0.3 end up on either side of a half. More often under it, so a half goes down here. */
        for (i = 2; i--;) put(P_STAR_0 + i, LEFT_X + (((game.star_x[i] + 1004) / 10 - 100) >> 1), TOP_Y + (game.star_y[i] >> 1), PAL1);
    }
    vdpSpriteCache[sprites - 1].link = 0;
    VDP_updateSprites(sprites, DMA_QUEUE);
}

/* ---- the ground. It runs on without end; the map is 64 tiles round. Each frame adds the tiles that come in on the right. */
static void ground(void) {
    static u16 pairs, drawn, row[64]; static u8 was, crashed = 1; u8 a = game.line[0] <= 0 ? 0 : 1, fresh; u16 at, right, q; 
    if (was && !a) pairs++;                             /* two pieces have gone by */
    was = a;
    at = (a ? 300 : 0) + ((u16)-game.line[a] >> 1); right = (at + 299) >> 3;                   /* counted from where this pair begins */
    q = pairs * 75;                                     /* the same in tiles since the start; it may wrap round, 65536 is a multiple of 64 */
    fresh = crashed && !game.crashed; if (fresh) drawn = q + (at >> 3);
    crashed = game.crashed;
    while ((s16)(q + right - drawn) >= 0) {
        u16 c = drawn - q, tile;
        if (c >= 75) c -= 75;
        tile = c < 37 ? art_even[game.bumpy[0] * 37 + c] : c == 37 ? art_joint[game.bumpy[0] * 2 + game.bumpy[1]] : art_odd[game.bumpy[1] * 37 + c - 38];
        row[drawn & 63] = BACK_AT + tile; if (!fresh) VDP_setTileMapXY(BG_B, BACK_AT + tile, drawn & 63, GROUND_ROW);       /* still under the cover */
        drawn++;
    }
    if (fresh) VDP_setTileMapDataRectEx(BG_B, row, 0, 0, GROUND_ROW, 64, 1, 64, DMA_QUEUE);         /* a new game: all of it at once, with the scroll */
    VDP_setHorizontalScrollVSync(BG_B, LEFT_X - (s16)((pairs * 600 + at) & 511));
}

/* ---- the cover: all to the right of `edge` */
static void cover(u16 edge) {
    static u16 was = 320; u16 c, last = (was + 7) >> 3;
    if (edge == was) return;
    if (last > 40) last = 40;
    if (was < edge) { for (c = was >> 3; c < edge >> 3; c++) VDP_fillTileMapRect(BG_A, 0, c, FIRST_ROW, 1, ROWS); }
    else for (c = (edge >> 3) + 1; c < last; c++) VDP_fillTileMapRect(BG_A, BACK_AT + art_cover[0], c, FIRST_ROW, 1, ROWS);
    VDP_fillTileMapRect(BG_A, BACK_AT + art_cover[edge & 7], edge >> 3, FIRST_ROW, 1, ROWS); was = edge;
}

/* ---- words above the field */
static void words(u8 which) {
    static u8 was = 0; u8 i;
    if (which == was) return;
    was = which;
    for (i = 0; i < 16; i++) VDP_setTileMapXY(BG_A, which ? BACK_AT + (which == 1 ? art_press[i] : art_paused[i]) : 0, WORDS_X + i, WORDS_Y);
}

/* ---- day and night */
static void colours(void) {
    static u16 page[4], best[1], sky[2]; static u8 shade, wait, was = 255, was_fade = 255; u8 fade = game.fade <= 0 ? 0 : game.fade >= 1000 ? 7 : (game.fade + 72) / 145, i;
    if (wait) wait--; else if (shade != (game.night ? 7 : 0)) { shade += game.night ? 1 : -1; wait = 3; }
    if (shade != was) { for (i = 0; i < 4; i++) page[i] = art_page[shade * 4 + i]; best[0] = page[3]; PAL_setColors(PAPER, page, 4, DMA_QUEUE); PAL_setColors(32 + INK, best, 1, DMA_QUEUE); }
    if (shade != was || fade != was_fade) { for (i = 0; i < 2; i++) sky[i] = art_sky[(shade * 8 + fade) * 2 + i]; PAL_setColors(16 + PALE, sky, 2, DMA_QUEUE); }
    was = shade; was_fade = fade;
}

int main(bool hard) {
    u8 held, last = 0, unsaved = 0, opened = 0; u16 keys; (void)hard;
    VDP_setScreenWidth320(); VDP_setPlaneSize(64, 32, TRUE); VDP_setBackgroundColor(PAPER); Z80_loadDriver(Z80_DRIVER_XGM2, TRUE);
    VDP_loadTileData(art_tiles, BACK_AT, sizeof(art_tiles) / 32, DMA); VDP_loadTileData(art_sprites, SPRITES_AT, sizeof(art_sprites) / 32, DMA);
    VDP_fillTileMapRect(BG_A, BACK_AT + art_cover[0], 0, FIRST_ROW, 1, ROWS); VDP_fillTileMapRect(BG_A, BACK_AT + art_cover[8], 1, FIRST_ROW, 1, ROWS);
    boot(load_card(), SEED); save_card(); open_telemetry();
    while (TRUE) {
        SYS_doVBlankProcess();
        cover(art_ease[opened]); words(game.waiting ? 1 : game.paused ? 2 : 0);          /* what the last tick asked for: it goes with the sprites sent just now */
        keys = JOY_readJoypad(JOY_1); held = 0;
        if (keys & BUTTON_UP) held |= UP;
        if (keys & BUTTON_RIGHT) held |= RIGHT;
        if (keys & BUTTON_DOWN) held |= DOWN;
        if (keys & BUTTON_LEFT) held |= LEFT;
        if (keys & (BUTTON_A | BUTTON_B | BUTTON_C)) held |= ACT;
        if (keys & BUTTON_START) held |= START_;
        step(held, held & ~last); last = held;
        things(); ground(); colours();
        if (game.intro && opened < 25) opened++;
        if (!game.intro && opened) opened = 25;
        if (game.sound & SOUND_PRESS) XGM2_playPCM(sound_press, sizeof sound_press, SOUND_PCM_CH1);
        if (game.sound & SOUND_HIT) XGM2_playPCM(sound_hit, sizeof sound_hit, SOUND_PCM_CH2);
        if (game.sound & SOUND_SCORE) XGM2_playPCM(sound_reached, sizeof sound_reached, SOUND_PCM_CH3);
        if (unsaved) { unsaved = 0; save_card(); }
        if (changed) { changed = 0; unsaved = 1; }
        publish();
    }
    return 0;
}
