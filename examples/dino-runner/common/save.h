/* What the cartridge keeps, on every console: load_card() at power-on (0 if there is nothing good on it), save_card() when
   something worth keeping changed. Save on the frame after the change: the change was work enough for its own. */
typedef struct { saved_t game; u8 mark[4]; u16 sum; } card_t;
static card_t card;
static u16 sum_of(void) {
    static u16 i, s; static const u8 *p;
    p = (const u8 *)&card.game; s = 0x5A5A;
    for (i = sizeof(saved_t); i; i--) s += *p++;
    return s;
}
#if defined(CONSOLE_MD)
static void card_in(void) { u16 i; u8 *p = (u8 *)&card; SRAM_enableRO(); for (i = 0; i < sizeof card; i++) *p++ = SRAM_readByte(i); SRAM_disable(); }
static void card_out(void) { u16 i; u8 *p = (u8 *)&card; SRAM_enable(); for (i = 0; i < sizeof card; i++) SRAM_writeByte(i, *p++); SRAM_disable(); }
#elif defined(CONSOLE_SNES)
static void card_in(void) { consoleLoadSram((u8 *)&card, sizeof(card_t)); }
static void card_out(void) { consoleCopySram((u8 *)&card, sizeof(card_t)); }
#else
#if defined(CONSOLE_GB) || defined(CONSOLE_GBC)
#define SAVE_AT 0xA000
#elif defined(CONSOLE_NES)
#define SAVE_AT 0x6000
#else
#define SAVE_AT 0x8000
#endif
static void card_in(void) { ENABLE_RAM; memcpy(&card, (const void *)SAVE_AT, sizeof card); DISABLE_RAM; }
static void card_out(void) { ENABLE_RAM; memcpy((void *)SAVE_AT, &card, sizeof card); DISABLE_RAM; }
#endif
static const saved_t *load_card(void) {
    card_in();
    return card.mark[0] == 'D' && card.mark[1] == 'K' && card.mark[2] == '0' && card.mark[3] == '1' && card.sum == sum_of() ? &card.game : 0;
}
static void save_card(void) {
    save(&card.game); card.mark[0] = 'D'; card.mark[1] = 'K'; card.mark[2] = '0'; card.mark[3] = '1'; card.sum = sum_of();
    card_out();
}
