/* Starting point for the Mega Drive. Everything marked DMA_QUEUE is sent by the kit when the next picture has ended. */
#include "rules.h"
#include <string.h>
#include "art.h"
#include "telemetry.h"
#include "save.h"
#include "music.h"

#define SPRITES_AT (TILE_USER_INDEX + sizeof(art_tiles) / 32)
static u32 shown = 0xffffffff;
static void number(u32 v, u16 x, u16 y) {
    static u16 row[5]; u16 i, w = v > 65535 ? 65535 : v;
    for (i = 5; i; i--) { row[i - 1] = art_figures[w % 10]; w /= 10; }
    VDP_setTileMapDataRectEx(BG_B, row, TILE_USER_INDEX, x, y, 5, 1, 5, DMA_QUEUE);
}

int main(bool hard) {
    u8 held, last = 0, unsaved = 0; u16 keys; (void)hard;
    VDP_setScreenWidth320(); VDP_setBackgroundColor(1);
    VDP_loadTileData(art_tiles, TILE_USER_INDEX, sizeof(art_tiles) / 32, DMA); VDP_loadTileData(art_sprites, SPRITES_AT, sizeof(art_sprites) / 32, DMA);
    VDP_setTileMapDataRectEx(BG_B, art_map, TILE_USER_INDEX, 0, 0, PAGE_W, PAGE_H, PAGE_W, DMA);
    PAL_setColors(0, art_palettes, sizeof(art_palettes) / 2, DMA); PAL_setColors(48, art_hero_colours, 16, DMA);
    music_open(); boot(load_card(), SEED); save_card(); open_telemetry(); music_play(TUNE_EXAMPLE);
    while (TRUE) {
        SYS_doVBlankProcess();
        keys = JOY_readJoypad(JOY_1); held = 0;
        if (keys & BUTTON_UP) held |= UP;
        if (keys & BUTTON_RIGHT) held |= RIGHT;
        if (keys & BUTTON_DOWN) held |= DOWN;
        if (keys & BUTTON_LEFT) held |= LEFT;
        if (keys & (BUTTON_A | BUTTON_B)) held |= ACT;
        if (keys & BUTTON_START) held |= START_;
        step(held, held & ~last); last = held;
        if (shown != game.score) { shown = game.score; number(shown, SCORE_X, SCORE_Y); }
        VDP_setSpriteFull(0, FIELD_X + game.x, FIELD_Y + game.y, SPRITE_SIZE(2, 2), TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, SPRITES_AT), 0);      /* the last number is the next sprite, 0 ends the list */
        VDP_updateSprites(1, DMA_QUEUE);
        if (game.sound) beep(TONE(880), 12);
        beep_tick(); music_tick();
        if (unsaved) { unsaved = 0; save_card(); }
        if (changed) { changed = 0; unsaved = 1; }
        publish();
    }
    return 0;
}
