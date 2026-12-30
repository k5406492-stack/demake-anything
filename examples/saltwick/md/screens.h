/* The bar at the bottom, the list of achievements (START), and the words of the title */
#ifndef SCREENS_H
#define SCREENS_H
#define BAR_ATTR(t) TILE_ATTR_FULL(PAL2 + PAL_BAR, TRUE, FALSE, FALSE, t)
#define ROW_AT(y) (VDP_WINDOW + ((y) << 7))
static u16 bar_hp = NONE, note_for, note_seen; static u8 won_next;
static void window_line(u16 x, u16 y, u16 tile, u16 n, u8 step) { u16 *b = DMA_allocateTemp(n), i; if (!b) return; for (i = 0; i < n; i++, tile += step) b[i] = BAR_ATTR(tile); DMA_queueDma(DMA_VRAM, b, ROW_AT(y) + (x << 1), n, 2); }
static void bar_piece(u16 x, u16 piece) { u16 *b = DMA_allocateTemp(2); if (!b) return; b[0] = BAR_ATTR(T_BAR + piece); b[1] = BAR_ATTR(T_BAR + piece + 1); DMA_queueDma(DMA_VRAM, b, ROW_AT(26) + (x << 1), 2, 128); }
/* pieces: 0 wood, 2 and 3 heart (upper left, upper right, lower left, lower right), 6 + 2 n filled up to n, 24 the end */
static void bar_open(void) {
    u16 i; VDP_loadTileData(bar_tiles, T_BAR, 26, DMA_QUEUE); VDP_loadTileData(sign_tiles, T_SIGNS, 36, DMA_QUEUE); window_line(0, 26, T_BAR, 40, 0); window_line(0, 27, T_BAR + 1, 40, 0);
    window_line(1, 26, T_BAR + 2, 2, 1); window_line(1, 27, T_BAR + 4, 2, 1); bar_piece(13, 24); for (i = 3; i < 13; i++) bar_piece(i, 6);
    bar_hp = NONE; note_seen = 0; note_for = 0; VDP_setWindowOnBottom(2);
}
static void bar_shut(void) { VDP_setWindowOff(); bar_hp = NONE; }
static void note_show(const u32 *a, const u32 *b) { VDP_loadTileData(a, T_NOTE, 20, DMA_QUEUE); if (b) VDP_loadTileData(b, T_NOTE + 20, 20, DMA_QUEUE); window_line(20, 26, b ? T_NOTE : T_BAR, 20, b ? 1 : 0); window_line(20, 27, b ? T_NOTE + 20 : T_NOTE, 20, 1); note_for = 240; }
static void bar_tick(u8 won_now) {
    u16 full, i; if (won_now) won_next = won_now;
    if (won_next && !(note_for > 120)) { for (i = 0; i < WON_MANY; i++) if (won_ids[i] == won_next) note_show(won_tiles, won_tiles + 160 * (i + 1)); won_next = 0; note_seen = game.notes; }
    else if (note_seen != game.notes && game.note && !won_next) { note_seen = game.notes; note_show(note_tiles + 160 * (game.note - 1), 0); }
    else if (note_for && !--note_for) { window_line(20, 26, T_BAR, 20, 0); window_line(20, 27, T_BAR + 1, 20, 0); }
    full = game.hp <= 0 || !game.hp_most ? 0 : (u16)((u16)game.hp * 80) / (u16)game.hp_most; if (!full && game.hp > 0) full = 1;
    if (bar_hp != full) { for (i = 0; i < 10; i++) { u16 a = full > i * 8 ? full - i * 8 : 0, b = bar_hp == NONE ? 99 : bar_hp > i * 8 ? bar_hp - i * 8 : 0; if (a > 8) a = 8; if (b > 8 && b != 99) b = 8; if (a != b) bar_piece(3 + i, 6 + (a << 1)); } bar_hp = full; }
}
static void bar_icons(void) {                           /* what the player holds and wears */
    picture(game.weapon ? F_ITEM_SWORD1 + game.weapon - 1 : F_ITEM_SWORD1, IDLE, 0, 0, 114, 208, 1); picture(F_ITEM_CLOTHARMOR + game.armor - 1, IDLE, 0, 0, 136, 208, 1);
}
/* The whole screen in the window layer. Its letters take the figures' place, which are sent again afterwards. */
static void page_line(u16 n, u16 *tile, u16 x, u16 y) { const words_t *w = &page_lines[n]; VDP_loadTileData(page_tiles + (w->at << 3), *tile, w->w, DMA); VDP_fillTileMapRectInc(WINDOW, BAR_ATTR(*tile), x, y, w->w, 1); *tile += w->w; }
#define ON_A_PAGE 10
static void page_open(u8 page) {                        /* page: 0 or 1 */
    static const u32 dark[8] = {0x11111111UL * INK_COLOUR, 0x11111111UL * INK_COLOUR, 0x11111111UL * INK_COLOUR, 0x11111111UL * INK_COLOUR, 0x11111111UL * INK_COLOUR, 0x11111111UL * INK_COLOUR, 0x11111111UL * INK_COLOUR, 0x11111111UL * INK_COLOUR};
    u16 t = T_FIG, i; go_dark(); VDP_clearSprites(); VDP_updateSprites(1, DMA); VDP_loadTileData(dark, t, 1, DMA); VDP_fillTileMapRect(WINDOW, BAR_ATTR(t), 0, 0, 40, 28); t++;
    page_line(0, &t, 2, 1); page_line(1, &t, 17, 1); page_line(2, &t, 2, 25);
    for (i = page * ON_A_PAGE; i < WON_MANY && i < (page + 1) * ON_A_PAGE; i++) { u8 yes = game.won >> won_ids[i] & 1; u16 y = 4 + ((i - page * ON_A_PAGE) << 1); page_line(3 + i * 2 + !yes, &t, 2, y); page_line(3 + WON_MANY * 2 + i * 2 + !yes, &t, 17, y); }
    if (t > T_BAR) game.trouble |= 2;
    VDP_setWindowOnBottom(28); VDP_setEnable(TRUE);
}
static void page_shut(void) { go_dark(); figures_forget(); said_who = 0; bar_open(); note_seen = game.notes; }
#endif
