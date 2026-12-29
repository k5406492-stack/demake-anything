/* Starting point for the Super Nintendo. The screen's memory takes data only between two pictures, and silently ignores it at
   any other time. So a frame prepares one job, and the next frame starts by sending it. */
#include "rules.h"
#include <string.h>
#include "art.h"
#include "telemetry.h"
#include "save.h"

#define MAP_AT 0x6000
#define SPRITES_AT 0x4000
static u32 shown;
static u16 row[5], job;
static void number(u32 v) {
    static u16 i, w;
    w = v;
    for (i = 5; i; i--) { row[i - 1] = art_figures[w % 10]; w /= 10; }
    job = 1;
}
static void send(void) { if (job) dmaCopyVram((u8 *)row, MAP_AT + (SCORE_Y << 5) + SCORE_X, 10); job = 0; }

static brrsamples blip;
int main(void) {
    static u16 keys;
    static u8 held, last, unsaved;
    spcBoot();                                                              /* the sound chip: takes a moment, so first */
    setScreenOff();
    dmaCopyVram((u8 *)art_tiles, 0, sizeof(art_tiles)); dmaCopyVram((u8 *)art_map, MAP_AT, sizeof(art_map)); dmaCopyVram((u8 *)art_sprites, SPRITES_AT, sizeof(art_sprites));
    dmaCopyCGram((u8 *)art_palettes, 0, sizeof(art_palettes)); dmaCopyCGram((u8 *)art_hero_colours, 128, 32);
    oamInit(); oamInitGfxAttr(SPRITES_AT, OBJ_SIZE16_L32); oamClear(0, 0);
    setMode(BG_MODE1, 0); bgSetGfxPtr(0, 0); bgSetMapPtr(0, MAP_AT, SC_32x32); bgSetDisable(1); bgSetDisable(2);
    bgSetScroll(0, 0, 0xffff);                                              /* sprites sit one line lower than backgrounds */
    spcAllocateSoundRegion((sizeof(art_blip) >> 8) + 1); spcSetSoundEntry(15, 8, 4, sizeof(art_blip), (u8 *)art_blip, &blip);     /* 4: 8,000 samples a second */
    boot(load_card(), SEED); save_card(); open_telemetry(); shown = 0xffffffffUL;
    setScreenOn();
    while (1) {
        WaitForVBlank();
        send();
        keys = padsCurrent(0); held = 0;
        if (keys & KEY_UP) held |= UP;
        if (keys & KEY_RIGHT) held |= RIGHT;
        if (keys & KEY_DOWN) held |= DOWN;
        if (keys & KEY_LEFT) held |= LEFT;
        if (keys & (KEY_A | KEY_B)) held |= ACT;
        if (keys & KEY_START) held |= START_;
        step(held, held & ~last); last = held;
        if (shown != game.score) { shown = game.score; number(shown); }
        oamSet(0, FIELD_X + game.x, FIELD_Y + game.y, 3, 0, 0, 0, 0); oamSetEx(0, OBJ_SMALL, OBJ_SHOW);      /* the first number goes up by 4 for each sprite */
        if (game.sound) spcPlaySound(0);
        spcProcess();
        if (unsaved) { unsaved = 0; save_card(); }
        if (changed) { changed = 0; unsaved = 1; }
        publish();
    }
    return 0;
}
