/* Short tones that fade, on the console's own sound chip:  beep(TONE(880), 12);  and beep_tick() once a frame.
   One voice: the one music.h uses for `second`, so that a sound takes that voice for a moment and the music carries on. The
   Mega Drive has voices enough for both. The Super Nintendo plays samples instead (snes/main.c). */
static u8 beep_left;
#if defined(CONSOLE_GBA)                                                    /* it has the Game Boy's sound chip inside, at other addresses */
#define R8(at) (*(volatile u8 *)(0x04000000 + (at)))
#define NR10_REG R8(0x60)
#define NR11_REG R8(0x62)
#define NR12_REG R8(0x63)
#define NR13_REG R8(0x64)
#define NR14_REG R8(0x65)
#define NR21_REG R8(0x68)
#define NR22_REG R8(0x69)
#define NR23_REG R8(0x6C)
#define NR24_REG R8(0x6D)
#define NR30_REG R8(0x70)
#define NR31_REG R8(0x72)
#define NR32_REG R8(0x73)
#define NR33_REG R8(0x74)
#define NR34_REG R8(0x75)
#define NR41_REG R8(0x78)
#define NR42_REG R8(0x79)
#define NR43_REG R8(0x7C)
#define NR44_REG R8(0x7D)
#define NR50_REG R8(0x80)
#define NR51_REG R8(0x81)
#define NR52_REG R8(0x84)
#endif
#if defined(CONSOLE_GB) || defined(CONSOLE_GBC) || defined(CONSOLE_GBA)
#define TONE(hz) ((u16)(2048 - 131072UL / (hz)))
static void beep_open(void) {
    NR52_REG = 0x80; NR50_REG = 0x77; NR51_REG = 0xFF;
#ifdef CONSOLE_GBA
    R8(0x82) |= 2;                                                          /* the old chip at full loudness beside recorded sounds */
#endif
}
static void beep(u16 tone, u8 frames) { NR21_REG = 0x80; NR22_REG = 0xF2; NR23_REG = (u8)tone; NR24_REG = 0x80 | (u8)(tone >> 8); beep_left = frames; }   /* the chip fades by itself */
static void beep_tick(void) { if (beep_left && !--beep_left) NR22_REG = 0; }
#elif defined(CONSOLE_NES)
#define TONE(hz) ((u16)(1789773UL / 16 / (hz) - 1))
#define APU(n) (*(volatile u8 *)(0x4000 + (n)))
static void beep_open(void) { APU(0x15) = 15; APU(1) = APU(5) = 0x0F; }                    /* 0x0F: no sweep, and none of the low notes cut off by it */
static void beep(u16 tone, u8 frames) { APU(4) = 0xBA; APU(6) = (u8)tone; APU(7) = (u8)(tone >> 8); beep_left = frames; }
static void beep_tick(void) { if (beep_left) { beep_left--; APU(4) = 0xB0 | (beep_left > 10 ? 10 : beep_left); } }
#elif defined(CONSOLE_SMS) || defined(CONSOLE_GG)
#define TONE(hz) ((u16)(3579545UL / 32 / (hz)))
static void beep_open(void) { PSG = 0x9F; PSG = 0xBF; PSG = 0xDF; PSG = 0xFF; }
static void beep(u16 tone, u8 frames) { PSG = 0xA0 | (u8)(tone & 15); PSG = (u8)(tone >> 4) & 63; PSG = 0xB2; beep_left = frames; }
static void beep_tick(void) { if (beep_left) { beep_left--; PSG = 0xB0 | (beep_left > 12 ? 2 : 15 - beep_left); } }
#elif defined(CONSOLE_MD)
#define TONE(hz) (hz)
static void beep_open(void) { PSG_reset(); }
static void beep(u16 tone, u8 frames) { PSG_setFrequency(1, tone); PSG_setEnvelope(1, 2); beep_left = frames; }
static void beep_tick(void) { if (beep_left) { beep_left--; PSG_setEnvelope(1, beep_left > 12 ? 2 : 15 - beep_left); } }
#endif
