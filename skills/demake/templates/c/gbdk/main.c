/* Starting point for Game Boy, Game Boy Color, NES, Master System and Game Gear. Keep the shape:
   wait -> send what the last frame made ready -> read keys -> step the rules -> draw one small thing -> publish. */
#include <gbdk/platform.h>
#include <string.h>
#include "rules.h"
#include "art.h"
#include "telemetry.h"
#include "save.h"
#include "music.h"

#if defined(CONSOLE_SMS) || defined(CONSOLE_GG)
#define SEGA
typedef u16 entry;
#else
typedef u8 entry;
#endif

static u32 shown = 0xFFFFFFFFUL;
static void number(u32 v, u8 x, u8 y) {                                    /* five figures, right-aligned. Slow: draw it only when it changed */
    static entry row[5];
    static u8 i;
    static u16 w;
    w = v > 65535UL ? 65535U : (u16)v;                                      /* 16-bit numbers divide far faster than 32-bit ones */
    for (i = 5; i; i--) { row[i - 1] = art_figures[w % 10]; w /= 10; }
#ifdef SEGA
    set_tile_map(x, y, 5, 1, (const u8 *)row);
#else
    set_bkg_tiles(x, y, 5, 1, row);
#endif
}

void main(void) {
    static u8 keys, last, held, i, unsaved;
    DISPLAY_OFF;
#ifdef SEGA
    disable_interrupts();                                                   /* the frame interrupt also talks to the screen chip, and would spoil the loading */
    set_bkg_4bpp_data(0, sizeof(art_tiles) / 32, art_tiles); set_sprite_4bpp_data(0, sizeof(art_sprites) / 32, art_sprites);
    set_bkg_palette(0, 1, art_palettes); set_sprite_palette(0, 1, (const palette_color_t *)art_hero_colours);
    set_tile_map(0, 0, PAGE_W, PAGE_H, (const u8 *)art_map);
#else
    set_bkg_data(0, sizeof(art_tiles) / 16, art_tiles); set_sprite_data(0, sizeof(art_sprites) / 16, art_sprites);
#if defined(CONSOLE_GBC)
    set_bkg_palette(0, sizeof(art_palettes) / 8, art_palettes); set_sprite_palette(0, 1, art_hero_colours);
    VBK_REG = 1; set_bkg_tiles(0, 0, PAGE_W, PAGE_H, art_looks); VBK_REG = 0;
#elif defined(CONSOLE_NES)
    set_bkg_palette(0, sizeof(art_palettes) / 4, art_palettes); set_sprite_palette(0, 1, art_hero_colours);
    set_bkg_attributes_nes16x16(0, 0, 16, 15, art_looks);
#endif
    set_bkg_tiles(0, 0, PAGE_W, PAGE_H, art_map);
#endif
    for (i = 0; i != MAX_HARDWARE_SPRITES; i++) hide_sprite(i);
    for (i = 0; i != 4; i++) { set_sprite_tile(i, i); set_sprite_prop(i, 0); }
    music_open(); boot(load_card(), SEED); save_card(); open_telemetry(); music_play(TUNE_EXAMPLE);
    SHOW_BKG; SHOW_SPRITES; DISPLAY_ON;
#ifdef SEGA
    enable_interrupts();
#endif
    while (1) {
        vsync();
        /* 1. The screen, first of all: on the Sega machines and the NES this is the only quiet time. */
        if (shown != game.score) { shown = game.score; number(shown, SCORE_X, SCORE_Y); }
        /* 2. The rules. */
        keys = joypad(); held = 0;
        if (keys & J_UP) held |= UP;
        if (keys & J_RIGHT) held |= RIGHT;
        if (keys & J_DOWN) held |= DOWN;
        if (keys & J_LEFT) held |= LEFT;
#ifdef CONSOLE_SMS
        if (keys & J_B) held |= ACT;                                        /* the kit calls button 1 B, and START as well; button 2 is A. There is no START */
#else
        if (keys & J_A) held |= ACT;
        if (keys & J_START) held |= START_;
#endif
        step(held, held & ~last); last = held;
        /* 3. Sprites and sound. */
        for (i = 0; i != 4; i++) move_sprite(i, (u8)(game.x + FIELD_X + (i & 1 ? 8 : 0)) + DEVICE_SPRITE_PX_OFFSET_X, (u8)(game.y + FIELD_Y + (i & 2 ? 8 : 0)) + DEVICE_SPRITE_PX_OFFSET_Y);
        if (game.sound) beep(TONE(880), 12);
        beep_tick(); music_tick();
        if (unsaved) { unsaved = 0; save_card(); }
        if (changed) { changed = 0; unsaved = 1; }
        publish();
    }
}
