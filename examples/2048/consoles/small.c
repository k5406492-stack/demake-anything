/* 2048 for the 8-bit consoles: Game Boy, Game Boy Color, NES, Master System and Game Gear.
   Each frame: read the keys, step the rules (rules.c), save if something changed, do one small piece of drawing, publish.

   The board is one background picture. No console here can redraw it all in one frame, so the picture is made in memory on one
   frame and shown on the next, on a second map that is then switched in. That gives a slide of three steps. The NES has too
   little time for even that: it repaints the squares that changed, one per frame, and has no slide. */
#include <gbdk/platform.h>
#include <string.h>
#include "rules.h"
#include "art.h"

#if defined(CONSOLE_GB) || defined(CONSOLE_GBC)
#define LINES() ((u8)(LY_REG >= 144 ? LY_REG - 144 : LY_REG + 10))      /* lines since the frame began, of 154 */
#define SAVE_AT 0xA000
#elif defined(CONSOLE_NES)
#define LINES() 0                                                         /* the NES cannot tell which line it is on */
#define SAVE_AT 0x6000
#else
static u8 line_now(void) { u8 v = VCOUNTER; return v < 192 ? v + 70 : v < 219 ? v - 192 : v - 186; }     /* of 262; the counter jumps back once */
#define LINES() line_now()
#define SAVE_AT 0x8000
#endif
#if defined(CONSOLE_SMS)
#define KEY_NEW J_B                                                      /* button 1; button 2 is J_A */
#define KEY_KEEP J_A
#elif defined(CONSOLE_GG)
#define KEY_NEW J_START
#define KEY_KEEP J_A
#else
#define KEY_NEW J_START
#define KEY_KEEP J_A
#endif
#if defined(CONSOLE_GBC) || defined(CONSOLE_NES)
#define COLOUR                                                            /* a square's colours are kept apart from its tile number */
#endif
#if defined(CONSOLE_SMS) || defined(CONSOLE_GG)
#define SEGA
typedef u16 entry;                                                        /* here they sit side by side */
#else
typedef u8 entry;
#endif

/* What the tests read (tools/play.py): two copies, and which one is whole. */
#define WORDS (sizeof(game_t) / 4)
struct { u8 magic[8]; u32 count, live; game_t copy[2]; } telemetry;
static void publish(void) {
    u8 n = !telemetry.live;
    memcpy(&telemetry.copy[n], &game, sizeof(game_t));
    telemetry.live = n;
}
static void open_telemetry(void) {
    static const u8 magic[8] = {'D', 'E', 'M', 'A', 'K', 'E', '0', '2'};
    u8 i;
    telemetry.count = WORDS; telemetry.live = 0;
    for (i = 0; i != 8; i++) telemetry.magic[i] = magic[i];
}

/* ---- the cartridge's memory */
typedef struct { u8 mark[4]; saved_t game; u8 sum; } card_t;
static card_t card;
static u8 sum_of(void) { const u8 *p = (const u8 *)&card.game; u8 i, s = 0x5A; for (i = sizeof(saved_t); i; i--) s += *p++; return s; }
static u8 load_card(void) {
    ENABLE_RAM; memcpy(&card, (const void *)SAVE_AT, sizeof card); DISABLE_RAM;
    return card.mark[0] == '2' && card.mark[1] == '0' && card.mark[2] == '4' && card.mark[3] == '8' && card.sum == sum_of();
}
static void save_card(void) {
    save(&card.game);
    card.mark[0] = '2'; card.mark[1] = '0'; card.mark[2] = '4'; card.mark[3] = '8'; card.sum = sum_of();
    ENABLE_RAM; memcpy((void *)SAVE_AT, &card, sizeof card); DISABLE_RAM;
}

/* ---- the screen: put(x, y, w, h, tiles, looks) */
#if defined(CONSOLE_GB) || defined(CONSOLE_GBC)
static u8 hidden = 1;                                                     /* which of the two maps is not on show */
#define MAP(n) ((u8 *)((n) ? 0x9C00 : 0x9800))
static void put_on(u8 map, u8 x, u8 y, u8 w, u8 h, const u8 *tiles, const u8 *looks) {
    set_tiles(x, y, w, h, MAP(map), tiles);
#ifdef COLOUR
    VBK_REG = 1; set_tiles(x, y, w, h, MAP(map), looks); VBK_REG = 0;
#else
    looks;
#endif
}
static u8 turn;                                                           /* the hidden map is ready: switch before the next frame is drawn */
static void flip(void) { turn = 0; if (hidden) LCDC_REG |= LCDCF_BG9C00; else LCDC_REG &= ~LCDCF_BG9C00; hidden ^= 1; }
#elif !defined(CONSOLE_NES)
static u8 hidden = 1;
/* Bytes to the screen chip, 26 clocks apart: while it draws, it cannot take them any faster. */
static void send(const entry *from, u16 bytes) __naked {
    from; bytes;                                                          /* they arrive in hl and de */
    __asm
        ld b, e
        ld c, #0xBE
    1$: outi
        jp nz, 1$
        ret
    __endasm;
}
static void put_on(u8 map, u8 x, u8 y, u8 w, u8 h, const entry *tiles, const entry *looks) {
    u16 at = (map ? 0x7000 : 0x7800) + ((u16)(y + DEVICE_SCREEN_Y_OFFSET) << 6) + ((x + DEVICE_SCREEN_X_OFFSET) << 1);
    looks;
    do {
        __critical { VDP_CMD = (u8)at; VDP_CMD = at >> 8; send(tiles, w + w); }     /* the frame interrupt also talks to the screen chip */
        tiles += w; at += 64;
    } while (--h);
}
static u8 turn;
static void flip(void) { turn = 0; if (hidden) { __WRITE_VDP_REG(VDP_R2, R2_MAP_0x3000); } else { __WRITE_VDP_REG(VDP_R2, R2_MAP_0x3800); } hidden ^= 1; }
#endif

#ifdef CONSOLE_NES
#define MESSAGE_ROW 4                                                     /* colours are chosen per 2 x 2 tiles, so it sits on an even row */
static void put_both(u8 x, u8 y, u8 w, u8 h, const entry *tiles, const entry *looks) { looks; set_bkg_tiles(x, y, w, h, tiles); }
#else
#define MESSAGE_ROW 5
static void put_both(u8 x, u8 y, u8 w, u8 h, const entry *tiles, const entry *looks) { put_on(0, x, y, w, h, tiles, looks); put_on(1, x, y, w, h, tiles, looks); }
#endif

/* ---- numbers in the two boxes */
static const u32 tens[2] = {1000000UL, 100000UL};
static u8 digit[7];
static u8 split(u32 v) {                                                  /* returns how many digits, first ones in digit[0..] */
    static const u16 small_tens[5] = {10000, 1000, 100, 10, 1};
    u8 i, d, n = 0;
    u16 w;
    if (v > 9999999UL) v = 9999999UL;
    for (i = 0; i != 2 && (v >> 16); i++) {                               /* 32-bit steps only for numbers that need them */
        d = 0;
        while (v >= tens[i]) { v -= tens[i]; d++; }
        if (d || n) digit[n++] = d;
    }
    if (n) while (i != 2) { digit[n++] = 0; i++; }
    d = 0;
    while (v >> 16) { v -= 10000; d++; }
    w = (u16)v;
    for (i = 0; i != 5; i++) {
        while (w >= small_tens[i]) { w -= small_tens[i]; d++; }
        if (d || n || i == 4) digit[n++] = d;
        d = 0;
    }
    return n;
}
static void number(u32 v, u8 x, u8 y) {
    static entry row[BOX];
    static u8 look[BOX];
    u8 n = split(v), i, k;
    for (i = 0; i != BOX; i++) {
        k = i - ((u8)(BOX + 1 - n) >> 1);
        if (k < n) {
            k = digit[k]; row[i] = art_figures[k];
#ifdef COLOUR
            look[i] = art_figures_look[k];
#endif
        } else {
            row[i] = PLAIN;
#ifdef COLOUR
            look[i] = PLAIN_LOOK;
#endif
        }
    }
    put_both(x, y, BOX, 1, row, (const entry *)look);
}

/* ---- the "+4" that floats up from the score: small sprites */
static const u8 rise[36] = {3, 3, 3, 3, 2, 2, 2, 1, 1, 0, 0, 255, 255, 254, 254, 253, 252, 252, 251, 250, 249, 249, 248, 247, 246, 245, 244, 243, 242, 240, 239, 238, 237, 236, 234, 233};
static u8 floating, float_t, float_x, float_next;
static void start_float(void) {
    u8 n = split(game.gain), i;
    for (i = 0; i != 8; i++) hide_sprite(i);
    floating = n + 1; float_t = 0;
    float_x = SCORE_X * 8 + ((BOX * 8 - floating * 6) >> 1) + DEVICE_SPRITE_PX_OFFSET_X;
#ifdef CONSOLE_NES
#define FIRST_SPRITE 0
#elif defined(CONSOLE_SMS) || defined(CONSOLE_GG)
#define FIRST_SPRITE (ART_TILES > 256 ? ART_TILES - 256 : 0)             /* sprites and background share the tiles from 256 on */
#else
#define FIRST_SPRITE 0
#endif
    set_sprite_tile(0, FIRST_SPRITE + 10);
    for (i = 0; i != n; i++) set_sprite_tile(i + 1, FIRST_SPRITE + digit[i]);
}
static void move_float(void) {
    u8 i, x = float_x, y = (u8)(SCORE_Y * 8 + (BOARD_Y == 2 ? 10 : 0) + DEVICE_SPRITE_PX_OFFSET_Y) + rise[float_t];
    float_t++;
    if (float_t == 36 || (float_t > 26 && (float_t & 1))) { for (i = 0; i != floating; i++) hide_sprite(i); if (float_t == 36) floating = 0; return; }
    for (i = 0; i != floating; i++) { move_sprite(i, x, y); x += 6; }      /* it cannot fade, so it flickers out */
}

/* ---- the board. A look is a square's picture: 0 empty, 1-17 a tile, 18-34 the same a little larger, 35-46 a small one */
static u8 since, slides, said;                                            /* frames since the last change; whether tiles move; the message on show */
#define SMALL(e) ((e) < 12 ? 34 + (e) : 46)
#ifdef CONSOLE_NES
static u8 want[16], have[16], after;
static void set_page_colours(void) {
    static u8 bytes[64];
    u8 x, y, *to = bytes;
    const u8 *row = art_page_look;
    for (y = 0; y != 32; y += 4) {
        for (x = 0; x != 32; x += 4) *to++ = row[x] | row[x + 2] << 2 | (y == 28 ? 0 : row[x + 64] << 4 | row[x + 66] << 6);
        row += 128;
    }
    set_bkg_attributes_nes16x16(0, 0, 16, 15, bytes);
    for (x = 0; x != 16; x++) have[x] = 255;
}
static void want_board(u8 phase) {
    u8 i, k, e;
    for (i = 0; i != 16; i++) want[i] = game.cells[i];
    if (phase == 2) return;
    for (i = 0; i != game.shown; i++) {
        k = game.shown_what[i]; e = k & 31;
        if (k & MERGED) want[game.shown_move[i] & 15] = e + 17;
        else if ((k & FRESH) && !phase) want[game.shown_move[i] & 15] = SMALL(e);
    }
}
static u8 paint(void) {                                                   /* one square per frame */
    static u8 next;
    u8 i, left = 1, w, x, y;
    for (i = 0; i != 16 && left; i++) {
        next = (next + 1) & 15; w = want[next];
        if (w == have[next]) continue;
        have[next] = w; left--;
        x = BOARD_X + (next & 12); y = BOARD_Y + ((next & 3) << 2);           /* the original counts down the columns: square = x * 4 + y */
        set_bkg_tiles(x, y, 4, 4, art_cells + ((u16)w << 4));
        { static u8 four; four = art_cells_look[(u16)w << 4] * 0x55; set_bkg_attributes_nes16x16(x >> 1, y >> 1, 2, 2, &four); }     /* four squares to a byte */
    }
    return !left;
}
#else
static entry picture[256];
#ifdef COLOUR
static u8 looks[256];
#endif
#ifdef SEGA
static void stamp4x4(const entry *from, entry *to) __naked {
    from; to;                                                             /* hl and de */
    __asm
        ld a, #4
    1$: ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        ldi
        ex de, hl
        ld bc, #24
        add hl, bc
        ex de, hl
        dec a
        jr nz, 1$
        ret
    __endasm;
}
#define stamp(look, at) stamp4x4(art_cells + ((u16)(look) << 4), picture + (u8)(at))
#else
static void stamp(u8 look, u8 at) {                                       /* at: row * 16 + column, in tiles */
    const u8 *from = art_cells + ((u16)look << 4);
    u8 *to = picture + at;
    u8 n = 4;
    do { *to++ = *from++; *to++ = *from++; *to++ = *from++; *to = *from++; to += 13; } while (--n);
#ifdef COLOUR
    from = art_cells_look + ((u16)look << 4); to = looks + at; n = 4;
    do { *to++ = *from++; *to++ = *from++; *to++ = *from++; *to = *from++; to += 13; } while (--n);
#endif
}
#endif
#define PLACE(square) ((u8)(((square) & 3) << 6 | ((square) & 12)))       /* the original counts down the columns: square = x * 4 + y */
static const u8 gone[2][4] = {{0, 1, 2, 3}, {0, 3, 6, 9}};                /* tiles of 8 pixels moved after a third and two thirds of the slide */
static void sketch(u8 step) {
    static u8 i, k, e, from, to, n;                                       /* static: on these processors the stack is slow */
    for (i = 0; i != 16; i++) stamp(0, PLACE(i));
    if (step == 4) { for (i = 0; i != 16; i++) if (game.cells[i]) stamp(game.cells[i], PLACE(i)); return; }
    for (i = 0; i != game.shown; i++) {
        k = game.shown_what[i]; e = k & 31; to = game.shown_move[i] >> 4; from = game.shown_move[i] & 15;
        if (step < 2) {
            if (k & (FRESH | MERGED)) break;                              /* they come last in the list */
            if (from == to) k = PLACE(to);
            else if (from > to) { n = from - to; k = n < 4 ? PLACE(from) - (gone[step][n] << 4) : PLACE(from) - gone[step][n >> 2]; }
            else { n = to - from; k = n < 4 ? PLACE(from) + (gone[step][n] << 4) : PLACE(from) + gone[step][n >> 2]; }
            stamp(e, k);
        } else stamp(k & MERGED ? e + 17 : (k & FRESH) && step == 2 ? SMALL(e) : e, PLACE(to));
    }
}
static void show(void) {
#ifdef COLOUR
    put_on(hidden, BOARD_X, BOARD_Y, 16, 16, picture, looks);
#else
    put_on(hidden, BOARD_X, BOARD_Y, 16, 16, picture, picture);
#endif
    turn = 1;
}
#endif

#if defined(CONSOLE_GB) || defined(CONSOLE_NES)
#define colours(veil)                                                     /* no fading: too few colours, or shared with the rest */
#else
static void colours(u8 veil) {                                            /* 0 plain, 1-4 under a loss's sheet, 5-8 under a win's */
#ifdef CONSOLE_GBC
    set_bkg_palette(0, 8, veil ? art_veils + ((u16)(veil - 1) << 5) : art_palettes);
#else
    set_bkg_palette(0, 2, (const palette_color_t *)(veil ? art_veils + ((u16)(veil - 1) << 5) : art_palettes));
#endif
}
#endif

static void message(u8 won, u8 row) {                                     /* two rows of it */
    const entry *t = art_messages + (row << 4) + (won ? 96 : 0);
#ifdef CONSOLE_NES
    static const u8 page[4] = {0, 0, 0, 0};
    set_bkg_tiles(BOARD_X, BOARD_Y + MESSAGE_ROW + row, 16, 2, t);
    set_bkg_attributes_nes16x16(BOARD_X >> 1, (u8)(BOARD_Y + MESSAGE_ROW + row) >> 1, 8, 1, page);
#elif defined(COLOUR)
    put_on(!hidden, BOARD_X, BOARD_Y + MESSAGE_ROW + row, 16, 2, t, art_messages_look + (row << 4) + (won ? 96 : 0));
#else
    put_on(!hidden, BOARD_X, BOARD_Y + MESSAGE_ROW + row, 16, 2, t, t);
#endif
}

static u32 shown_score, shown_best;
static void draw(void) {
    u8 ends = game.flags & (SAYS_OVER | SAYS_WON), won = ends & SAYS_WON;
    if (changed) {
        changed = 0;
        since = 0;
        slides = game.shown && !(game.shown_what[0] & (FRESH | MERGED));
        if (!slides) since = 4;
        if (said) { said = 0; colours(0);
#ifdef CONSOLE_NES
            { u8 i; for (i = 0; i != 16; i++) if ((i + 1) & 2) have[i] = 255; }          /* the two middle rows */
#endif
        }
        return;                                                           /* the rules have used this frame's time */
    }
    if (since != 255) since++;
    if (said && !ends) { said = 0; colours(0); since = 13;
#ifdef CONSOLE_NES
        { u8 i; for (i = 0; i != 16; i++) if ((i + 1) & 2) have[i] = 255; }          /* the two middle rows */
#endif
    }
    if (floating && !float_next) move_float();
#ifdef CONSOLE_NES
    if (since == 1 || since == 5) { want_board(0); return; }
    if (since == 9) { want_board(1); return; }
    if (since == 13) { want_board(2); return; }
    if (!said && paint()) return;
#else
    switch (since) {
        case 1: sketch(0); return;
        case 3: sketch(1); return;
        case 5: sketch(2); return;
        case 9: sketch(3); return;
        case 13: sketch(4); return;
        case 2: case 4: case 6: case 10: case 14: show(); return;
    }
#endif
    if (shown_score != game.score) { shown_score = game.score; number(shown_score, SCORE_X, SCORE_Y); float_next = game.gain != 0; return; }
    if (float_next) { float_next = 0; start_float(); return; }
    if (shown_best != game.best) { shown_best = game.best; number(shown_best, BEST_X, BEST_Y); return; }
    /* 1200 ms after the last move the original starts to fade a sheet in, over 800 ms. The words come when it is half way. */
    if (ends && since >= 72 && since < 120) {
#if !defined(CONSOLE_GB) && !defined(CONSOLE_NES)
        if (since == 72) colours(won ? 5 : 1);
        else if (since == 80) colours(won ? 6 : 2);
        else if (since == 96) colours(won ? 7 : 3);
        else if (since == 112) colours(won ? 8 : 4);
#endif
        if (since == 90 || since == 91 || since == 92) { said = 1; message(won != 0, (since - 90) << 1); }
    }
}

void main(void) {
    u8 keys, last = 0, pressed, actions, lines, unsaved = 0;
    DISPLAY_OFF;
#ifdef SEGA
    disable_interrupts();                                                 /* the frame interrupt would spoil the loading */
#endif
#ifdef CONSOLE_NES
    SWITCH_ROM(1);                                                        /* the pictures live there, for good */
#endif
#ifdef CONSOLE_GBC
    cpu_fast();
#endif
#if defined(CONSOLE_GB) || defined(CONSOLE_GBC)
    set_bkg_data(0, ART_TILES > 128 ? 128 : ART_TILES, art_tiles);
    set_bkg_data(128, (u8)(ART_TILES - 128), art_tiles + 2048);
    set_sprite_data(0, 11, art_floats);
    BGP_REG = OBP0_REG = DMG_PALETTE(DMG_WHITE, DMG_LITE_GRAY, DMG_DARK_GRAY, DMG_BLACK);
#ifdef CONSOLE_GBC
    { static const palette_color_t dark[4] = {0, 0, 0, RGB8(0x77, 0x6e, 0x65)}; set_sprite_palette(0, 1, dark); }
#endif
#elif defined(CONSOLE_NES)
    set_bkg_data(0, ART_TILES, art_tiles);
    set_sprite_data(0, 11, art_floats);
    set_bkg_palette(0, 4, art_palettes);
    { static const palette_color_t dark[4] = {0x00, 0x2d, 0x2d, 0x0f}; set_sprite_palette(0, 1, dark); }
#else
    set_bkg_4bpp_data(0, ART_TILES, art_tiles);
    set_bkg_4bpp_data(256 + FIRST_SPRITE, 11, art_floats);
#endif
    colours(0);
#ifdef CONSOLE_NES
    set_bkg_tiles(0, 0, ART_W, ART_H, art_page);
    set_page_colours();
#elif defined(COLOUR)
    put_both(0, 0, ART_W, ART_H, art_page, art_page_look);
#else
    put_both(0, 0, ART_W, ART_H, art_page, art_page);
#endif
    shown_score = shown_best = 0xffffffffUL;
    for (keys = 0; keys != MAX_HARDWARE_SPRITES; keys++) hide_sprite(keys);
    boot(load_card() ? &card.game : 0, 0x2048);
    save_card();
    open_telemetry();
    SHOW_BKG; SHOW_SPRITES;
    DISPLAY_ON;
#ifdef SEGA
    enable_interrupts();
#endif
    while (1) {
        vsync();
#ifndef CONSOLE_NES
        if (turn) flip();
#endif
        keys = joypad(); pressed = keys & ~last; last = keys;
        actions = 0;
        if (pressed & J_UP) actions |= UP;
        if (pressed & J_RIGHT) actions |= RIGHT;
        if (pressed & J_DOWN) actions |= DOWN;
        if (pressed & J_LEFT) actions |= LEFT;
        if (pressed & KEY_NEW) actions |= NEW;
        if (pressed & KEY_KEEP) actions |= KEEP;
        actions = one_key(actions);
        step(actions);
        if (changed) unsaved = game.tick != 1; else if (unsaved) { unsaved = 0; save_card(); }       /* a frame later: a move is work enough for one */
        if (changed || !busy) draw();                                     /* a key that did nothing: the drawing waits a frame */
        lines = LINES();
        game.load = lines;
        publish();
    }
}
