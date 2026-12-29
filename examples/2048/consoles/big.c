/* 2048 for the 16-bit consoles: Mega Drive and Super Nintendo.
   Each frame: read the keys, step the rules (rules.c), save if something changed, draw, publish. Tiles are sprites of 32 x 32,
   so they slide at the original's speed and curve. New tiles grow and merged ones pop through pictures drawn at other sizes. */
#include "rules.h"
#include "art.h"

#include <string.h>

#ifdef CONSOLE_MD
#define MAIN_ARGUMENT bool hard
#define WAIT() SYS_doVBlankProcess()
static u16 line_now(void) { u16 v = GET_VCOUNTER; return v >= 224 && v < 235 ? v - 224 : v >= 235 ? v - 218 : v + 38; }     /* since the picture ended */
#else
#define MAIN_ARGUMENT void
#define WAIT() WaitForVBlank()
#define REG_SLHV (*(vuint8 *)0x2137)
#define REG_OPVCT (*(vuint8 *)0x213D)
#define REG_STAT78 (*(vuint8 *)0x213F)
static u16 line_now(void) {
    static u16 v;
    v = REG_STAT78; v = REG_SLHV; v = REG_OPVCT; v |= (REG_OPVCT & 1) << 8;
    return v >= 225 ? v - 225 : v + 37;
}
#endif

/* What the tests read (tools/play.py): two copies, and which one is whole. */
#define WORDS (sizeof(game_t) / 4)
struct { u8 magic[8]; u32 count, live; game_t copy[2]; } telemetry;
static void publish(void) {
    static u16 n;
    n = telemetry.live ? 0 : 1;
    memcpy(&telemetry.copy[n], &game, sizeof(game_t));
    telemetry.live = n;
}
static const u8 marks[8] = {'D', 'E', 'M', 'A', 'K', 'E', '0', '2'};
static void open_telemetry(void) {
    static u16 i;
    telemetry.count = WORDS; telemetry.live = 0;
    for (i = 0; i < 8; i++) telemetry.magic[i] = marks[i];
}

/* ---- the cartridge's memory */
typedef struct { saved_t game; u8 mark[4]; u16 sum; } card_t;
static card_t card;
static u16 sum_of(void) { static u16 i, s; const u16 *p = (const u16 *)&card.game; s = 0x5A5A; for (i = sizeof(saved_t) / 2; i; i--) s += *p++; return s; }
static u8 load_card(void) {
#ifdef CONSOLE_MD
    static u16 i; u8 *p = (u8 *)&card;
    SRAM_enableRO(); for (i = 0; i < sizeof card; i++) *p++ = SRAM_readByte(i); SRAM_disable();
#else
    consoleLoadSram((u8 *)&card, sizeof(card_t));
#endif
    if (card.mark[0] != '2' || card.mark[1] != '0' || card.mark[2] != '4' || card.mark[3] != '8') return 0;
    return card.sum == sum_of();
}
static void save_card(void) {
    save(&card.game); card.mark[0] = '2'; card.mark[1] = '0'; card.mark[2] = '4'; card.mark[3] = '8'; card.sum = sum_of();
#ifdef CONSOLE_MD
    { static u16 i; u8 *p = (u8 *)&card; SRAM_enable(); for (i = 0; i < sizeof card; i++) SRAM_writeByte(i, *p++); SRAM_disable(); }
#else
    consoleCopySram((u8 *)&card, sizeof(card_t));
#endif
}

/* ---- sprites */
static u16 used;                                                          /* sprites placed this frame */
#ifdef CONSOLE_MD
#define FIRST TILE_USER_INDEX
#define NORMAL(e) (FIRST + ART_TILES + ((e) - 1) * 16)
#define SMALL(e) (FIRST + ART_TILES + 17 * 16 + ((e) - 1) * 16)
#define FLOATS (FIRST + ART_TILES + 19 * 16)
#define LARGE(e) (FLOATS + 11 + ((e) - 1) * 25)
static void place(u16 x, u16 y, u16 size, u16 tile, u16 pal) { VDP_setSpriteFull(used, x, y, size, TILE_ATTR_FULL(pal, 0, 0, 0, tile), used + 1); used++; }
static void sprite(u16 x, u16 y, u16 e) { place(x, y, SPRITE_SIZE(4, 4), NORMAL(e), art_owner[e]); }
static void small_sprite(u16 x, u16 y, u16 e) { place(x, y, SPRITE_SIZE(4, 4), SMALL(e), art_owner[e]); }
static u16 large_sprite(u16 x, u16 y, u16 e) {
    u16 t = LARGE(e), p = art_owner[e];
    x -= 4; y -= 4;
    place(x, y, SPRITE_SIZE(4, 4), t, p); place(x + 32, y, SPRITE_SIZE(1, 4), t + 16, p);
    place(x, y + 32, SPRITE_SIZE(4, 1), t + 20, p); place(x + 32, y + 32, SPRITE_SIZE(1, 1), t + 24, p);
    return 1;
}
static void figure(u16 x, u16 y, u16 d) { place(x, y, SPRITE_SIZE(1, 1), FLOATS + d, 0); }
#else
/* The sprite sheet is 16 tiles wide and holds 32 squares of 4 x 4 tiles: 17 tiles, 2 small ones, the figures (3 squares),
   the corners of the large ones (1), and from square 24 on, room for four large ones of two squares each. Those are sent
   from the cartridge while the tiles slide. */
static u8 room[4];                                                        /* which tile each of the four places holds */
static void place(u16 x, u16 y, u16 big, u16 tile, u16 pal) {
    static u16 id;
    id = used << 2;
    oamSet(id, x, y, 2, 0, 0, tile, pal);
    oamSetEx(id, big ? OBJ_LARGE : OBJ_SMALL, OBJ_SHOW);
    used++;
}
#define SQUARE(n) ((((n) & 0xfffc) << 4) + (((n) & 3) << 2))
static void sprite(u16 x, u16 y, u16 e) { place(x, y, 1, SQUARE(e - 1), art_owner[e] - 1); }
static void small_sprite(u16 x, u16 y, u16 e) { place(x, y, 1, SQUARE(e + 16), art_owner[e] - 1); }
static u16 large_sprite(u16 x, u16 y, u16 e) {
    static u16 i, t, p;
    for (i = 0; i < 4; i++) if (room[i] == e) break;
    if (i == 4) return 0;                                                 /* more than four kinds merged at once: this one does not pop */
    t = SQUARE(24 + (i << 1)); p = art_owner[e] - 1;
    x -= 4; y -= 4;
    place(x, y, 1, t, p);
    place(x + 24, y, 0, t + 4, p); place(x + 24, y + 16, 0, t + 6, p);
    place(x, y + 24, 0, t + 36, p); place(x + 16, y + 24, 0, t + 38, p);
    place(x + 24, y + 24, 0, SQUARE(22) + ((i & 1) << 1) + ((i & 2) << 4), p);
    return 1;
}
static void figure(u16 x, u16 y, u16 d) { place(x, y, 0, SQUARE(19 + (d >> 2)) + ((d & 1) << 1) + ((d & 2) << 4), 7); }
#endif
static void finish_sprites(void) {
#ifdef CONSOLE_MD
    if (used) VDP_setSpriteLink(used - 1, 0); else { VDP_setSpriteFull(0, -128, -128, 0, 0, 0); used = 1; }
    VDP_updateSprites(used, DMA_QUEUE);
#else
    static u16 last, n;
    n = used;
    while (n < last) { oamSetVisible(n << 2, OBJ_HIDE); n++; }
    last = used;
#endif
}

/* ---- background */
#define MAP_MESSAGE 0x6800
#define MAP_PAGE 0x6000
#define SPRITES_AT 0x2000
static u16 row[20];
#ifdef CONSOLE_SNES
/* The screen chip only listens between two pictures. So a frame prepares its job, and the next one starts by sending it. */
enum { NOTHING, ROW, COLOURS, LARGE };
static u16 job, job_at, job_size, job_to; static const u8 *job_from;
static void send(void) {
    static u16 i;
    if (job == ROW) dmaCopyVram((u8 *)row, job_at, job_size);
    if (job == COLOURS) {
        dmaCopyCGram((u8 *)job_from, 16, 32);                             /* the board, then the sprites */
        dmaCopyCGram((u8 *)job_from, 128, FADING * 32);
    }
    if (job == LARGE) {
        for (i = 0; i < 4; i++) { dmaCopyVram((u8 *)job_from, job_at, 256); job_from += 256; job_at += 256; }      /* a row of the sheet is 256 words */
        job_from = art_corner + job_size;
        dmaCopyVram((u8 *)job_from, job_to, 64); job_from += 64; dmaCopyVram((u8 *)job_from, job_to + 256, 64);
    }
    job = NOTHING;
}
#endif
static void put_row(u16 plane, u16 x, u16 y, u16 w) {                    /* tiles from row[] */
#ifdef CONSOLE_MD
    VDP_setTileMapDataRectEx(plane ? BG_A : BG_B, row, FIRST, x, y, w, 1, w, DMA_QUEUE);
#else
    job_at = plane ? MAP_MESSAGE : MAP_PAGE; job_at += (y << 5) + x; job_size = w << 1; job = ROW;
#endif
}

static const u32 tens[7] = {1000000UL, 100000UL, 10000UL, 1000, 100, 10, 1};
static u8 digit[7];
static u16 split(u32 value) {
    static u16 i, d, n; static u32 v;
    v = value; n = 0;
    if (v > 9999999UL) v = 9999999UL;
    for (i = 0; i < 7; i++) {
        d = 0;
        while (v >= tens[i]) { v -= tens[i]; d++; }
        if (d || n || i == 6) { digit[n] = d; n++; }
    }
    return n;
}
static void number(u32 v, u16 y) {
    static u16 n, i, left;
    n = split(v); left = (BOX - n + 1) >> 1;
    for (i = 0; i < BOX; i++) row[i] = PLAIN;
    for (i = 0; i < n; i++) row[left + i] = art_figures[digit[i]];
    put_row(0, BOX_X, y, BOX);
}
static void message_row(u16 won, u16 n, u16 show) {
    static u16 i, at;
    at = n * 20; if (won) at += 160;
    for (i = 0; i < 20; i++) { if (show) row[i] = art_messages[at]; else row[i] = CLEAR; at++; }
    put_row(1, MESSAGE_X, MESSAGE_Y + n, 20);
}

/* Palette 0 is the page. The others belong to the board and its tiles, and fade under the sheet at the end. */
static void colours(u16 veil) {                                           /* 0 plain, 1-8 under a loss's sheet, 9-16 under a win's */
    const u16 *p;
    if (veil) { veil = (veil - 1) * (FADING * 16); p = art_veils + veil; } else p = art_palettes + 16;
#ifdef CONSOLE_MD
    PAL_setColors(16, p, FADING * 16, DMA_QUEUE);
#else
    job_from = (const u8 *)p; job = COLOURS;
#endif
}

/* ---- each frame */
static u16 since, slides, said, floating, float_n, float_x, wipe, gain_digits[8];     /* since: frames after the last change */
static u32 shown_score, shown_best;
#define SQUARE_X(s) (BOARD_X + ((s) >> 2) * STEP)
#define SQUARE_Y(s) (BOARD_Y + ((s) & 3) * STEP)
static void draw_moving(void) {
    static u16 i, k, e, from, to, x, y, n;
    for (i = 0; i < game.shown; i++) {
        k = game.shown_what[i]; if (k & (FRESH | MERGED)) return;
        e = k & 31; from = game.shown_move[i] & 15; to = game.shown_move[i] >> 4;
        x = SQUARE_X(from); y = SQUARE_Y(from);
        if (to > from) { n = to - from; if (n > 3) x += art_slide[((n >> 2) - 1) * 7 + since]; else y += art_slide[(n - 1) * 7 + since]; }
        else if (from > to) { n = from - to; if (n > 3) x -= art_slide[((n >> 2) - 1) * 7 + since]; else y -= art_slide[(n - 1) * 7 + since]; }
        sprite(x, y, e);
    }
}
static void draw_landed(void) {                                          /* what grew or pops first, so that it lies on top */
    static u16 i, k, e, s, t; static u8 skip[16];
    t = since - 6;
    for (i = 0; i < 16; i++) skip[i] = 0;
    for (i = 0; i < game.shown; i++) {
        k = game.shown_what[i]; if (!(k & (FRESH | MERGED))) continue;
        e = k & 31; s = game.shown_move[i] & 15;
        if (k & MERGED) { if (t > 3 && t < 10 && large_sprite(SQUARE_X(s), SQUARE_Y(s), e)) skip[s] = 1; }
        else if (t < 5) { skip[s] = 1; if (t > 1 && e < 3) small_sprite(SQUARE_X(s), SQUARE_Y(s), e); }
    }
    for (i = 0; i < 16; i++) if (!skip[i] && game.cells[i]) sprite(SQUARE_X(i), SQUARE_Y(i), game.cells[i]);
}
static void draw_float(void) {
    static u16 i, x, y;
    y = ((SCORE_Y << 3) + 3) - art_rise[float_n]; x = float_x;
    float_n++;
    if (float_n >= 36) { floating = 0; return; }
    if (float_n > 26 && (float_n & 1)) return;                            /* it cannot fade, so it flickers out */
    for (i = 0; i < floating; i++) { figure(x, y, gain_digits[i]); x += 6; }
}
static void start_float(void) {
    static u16 n, i;
    n = split(game.gain); gain_digits[0] = 10;
    for (i = 0; i < n; i++) gain_digits[i + 1] = digit[i];
    floating = n + 1; float_n = 0; float_x = (BOX_X << 3) + (((BOX << 3) - floating * 6) >> 1);
}
#ifdef CONSOLE_SNES
static u8 due[4], due_n;
static void order_large(void) {                                          /* which large pictures this move needs */
    static u16 i, j, k, e;
    due_n = 0;
    for (i = 0; i < game.shown; i++) {
        k = game.shown_what[i]; if (!(k & MERGED)) continue;
        e = k & 31;
        for (j = 0; j < due_n; j++) if (due[j] == e) break;
        if (j == due_n && due_n < 4) { due[due_n] = e; due_n++; }
    }
}
static void send_large(void) {                                           /* one per frame while the tiles slide: about 1 KB */
    static u16 n, e;
    n = since - 1;
    if (n >= due_n) return;
    e = due[n];
    if (room[n] == e) return;
    room[n] = e;
    e--;
    job_from = art_large + (e << 10); job_at = SPRITES_AT + (SQUARE(24 + (n << 1)) << 4);
    job_size = e << 7; job_to = SPRITES_AT + ((SQUARE(22) + ((n & 1) << 1) + ((n & 2) << 4)) << 4);
    job = LARGE;
}
#endif

static void board_changed(void) {
    changed = 0;
    since = 0;
    slides = game.shown && !(game.shown_what[0] & (FRESH | MERGED));
    if (!slides) since = 6;
#ifdef CONSOLE_SNES
    order_large();
#endif
    floating = 0;
    if (game.gain) start_float();
}

/* What changes the screen chip's memory: one job per frame, sent when the picture has ended. */
static void upload(void) {
    static u16 ends, win, n;
    ends = game.flags & (SAYS_OVER | SAYS_WON); win = ends & SAYS_WON;
#ifdef CONSOLE_SNES
    if (slides && since && since < 5) { send_large(); return; }              /* while they slide, what pops is on its way */
#endif
    if (shown_score != game.score) { shown_score = game.score; number(shown_score, SCORE_Y); return; }
    if (shown_best != game.best) { shown_best = game.best; number(shown_best, BEST_Y); return; }
    if (said && (!ends || since < 72)) { said = 0; wipe = 8; colours(0); return; }
    if (wipe) { wipe--; message_row(0, wipe, 0); return; }
    if (!ends || since < 80 || since > 144) return;
    n = since - 80;                                                      /* 1200 ms after the move the original fades a sheet in, over 800 ms */
    if (!(n & 7)) { if (n < 64) { said = 1; colours((n >> 3) + (win ? 9 : 1)); } return; }
    if (n > 32 && n < 48) { n -= n > 40 ? 34 : 33; if (n < 8) message_row(win, n, 1); }     /* the words come when it is half way */
}

static u16 draw(void) {                                                  /* 1 if there is time left to prepare an upload */
    if (changed) { board_changed(); return 0; }                           /* the rules have used this frame's time: the sprites stay as they were */
    if (since < 255) since++;
    used = 0;
    if (floating) draw_float();
    if (slides && since < 6) draw_moving(); else draw_landed();
    finish_sprites();
    return 1;
}

static u16 read_keys(void) {
    static u16 last, keys, pressed, actions;
#ifdef CONSOLE_MD
    keys = JOY_readJoypad(JOY_1);
#define K_UP BUTTON_UP
#define K_RIGHT BUTTON_RIGHT
#define K_DOWN BUTTON_DOWN
#define K_LEFT BUTTON_LEFT
#define K_NEW BUTTON_START
#define K_KEEP BUTTON_A
#else
    keys = padsCurrent(0);
#define K_UP KEY_UP
#define K_RIGHT KEY_RIGHT
#define K_DOWN KEY_DOWN
#define K_LEFT KEY_LEFT
#define K_NEW KEY_START
#define K_KEEP KEY_A
#endif
    pressed = keys & ~last; last = keys; actions = 0;
    if (pressed & K_UP) actions |= UP;
    if (pressed & K_RIGHT) actions |= RIGHT;
    if (pressed & K_DOWN) actions |= DOWN;
    if (pressed & K_LEFT) actions |= LEFT;
    if (pressed & K_NEW) actions |= NEW;
    if (pressed & K_KEEP) actions |= KEEP;
    return actions;
}

static void open_screen(void) {
#ifdef CONSOLE_MD
    VDP_setScreenWidth320();
    VDP_setBackgroundColor(1);
    VDP_loadTileData(art_tiles, FIRST, ART_TILES, DMA);
    VDP_loadTileData(art_sprites, NORMAL(1), 17 * 16, DMA); VDP_loadTileData(art_small, SMALL(1), 2 * 16, DMA);
    VDP_loadTileData(art_floats, FLOATS, 11, DMA); VDP_loadTileData(art_large, LARGE(1), 17 * 25, DMA);
    VDP_setTileMapDataRectEx(BG_B, art_page, FIRST, 0, 0, ART_W, 28, ART_W, DMA);
    PAL_setColors(0, art_palettes, 64, DMA);
#else
    static u16 dark[2];
    setScreenOff();
    dmaCopyVram((u8 *)art_tiles, 0, ART_TILES * 32);
    dmaCopyVram((u8 *)art_page, MAP_PAGE, 32 * 28 * 2);
    dmaCopyVram((u8 *)art_sprites, SPRITES_AT, 384 * 32);
    dmaCopyCGram((u8 *)art_palettes, 0, 64); dmaCopyCGram((u8 *)art_palettes + 32, 128, FADING * 32);
    dark[0] = 0; dark[1] = FLOAT_COLOUR; dmaCopyCGram((u8 *)dark, 240, 4);
    { static u16 i; for (i = 0; i < 20; i++) row[i] = CLEAR; for (i = 0; i < 28; i++) { put_row(1, 0, i, 20); send(); put_row(1, 12, i, 20); send(); } }
    oamInit(); oamInitGfxAttr(SPRITES_AT, OBJ_SIZE16_L32); oamClear(0, 0);
    setMode(BG_MODE1, 0); bgSetGfxPtr(0, 0); bgSetGfxPtr(1, 0); bgSetMapPtr(0, MAP_PAGE, SC_32x32); bgSetMapPtr(1, MAP_MESSAGE, SC_32x32); bgSetDisable(2);
    bgSetScroll(0, 0, 0xffff); bgSetScroll(1, 0, 0xffff);                 /* sprites sit one line lower than backgrounds */
#endif
}

int main(MAIN_ARGUMENT) {
    static u16 actions, unsaved;
    open_screen();
    shown_score = 0xffffffffUL; shown_best = 0xffffffffUL;
    if (load_card()) boot(&card.game, 0x2048); else boot(0, 0x2048);
    save_card(); unsaved = 0;
    open_telemetry();
#ifdef CONSOLE_SNES
    setScreenOn();
#endif
    while (1) {
        WAIT();
#ifdef CONSOLE_SNES
        send();
#endif
        actions = read_keys();
        step(one_key(actions));
        if (changed) unsaved = game.tick != 1; else if (unsaved) { unsaved = 0; save_card(); }       /* a frame later: a move is work enough for one */
        if ((changed || !busy) && draw()) upload();                       /* a key that did nothing: the drawing waits a frame */
        actions = line_now(); game.load = actions > 255 ? 255 : actions;
        publish();
    }
    return 0;
}
