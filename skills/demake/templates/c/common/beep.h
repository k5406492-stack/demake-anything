/* Short tones that fade, on the console's own sound chip:  beep(TONE(880), 12);  and beep_tick() once a frame.
   One voice. For more, use the other channels the same way. The Super Nintendo plays samples instead (snes/main.c). */
static u8 beep_left;
#if defined(CONSOLE_GB) || defined(CONSOLE_GBC)
#define TONE(hz) ((u16)(2048 - 131072UL / (hz)))
static void beep_open(void) { NR52_REG = 0x80; NR50_REG = 0x77; NR51_REG = 0xFF; }
static void beep(u16 tone, u8 frames) { NR21_REG = 0x80; NR22_REG = 0xF2; NR23_REG = (u8)tone; NR24_REG = 0x80 | (u8)(tone >> 8); beep_left = frames; }   /* the chip fades by itself */
static void beep_tick(void) { if (beep_left && !--beep_left) NR22_REG = 0; }
#elif defined(CONSOLE_NES)
#define TONE(hz) ((u16)(1789773UL / 16 / (hz) - 1))
#define APU(n) (*(volatile u8 *)(0x4000 + (n)))
static void beep_open(void) { APU(0x15) = 1; APU(1) = 0; }
static void beep(u16 tone, u8 frames) { APU(0) = 0xBA; APU(2) = (u8)tone; APU(3) = (u8)(tone >> 8); beep_left = frames; }
static void beep_tick(void) { if (beep_left) { beep_left--; APU(0) = 0xB0 | (beep_left > 10 ? 10 : beep_left); } }
#elif defined(CONSOLE_SMS) || defined(CONSOLE_GG)
#define TONE(hz) ((u16)(3579545UL / 32 / (hz)))
static void beep_open(void) { PSG = 0x9F; PSG = 0xBF; PSG = 0xDF; PSG = 0xFF; }
static void beep(u16 tone, u8 frames) { PSG = 0x80 | (u8)(tone & 15); PSG = (u8)(tone >> 4) & 63; PSG = 0x92; beep_left = frames; }
static void beep_tick(void) { if (beep_left) { beep_left--; PSG = 0x90 | (beep_left > 12 ? 2 : 15 - beep_left); } }
#elif defined(CONSOLE_MD)
#define TONE(hz) (hz)
static void beep_open(void) { PSG_reset(); }
static void beep(u16 tone, u8 frames) { PSG_setFrequency(0, tone); PSG_setEnvelope(0, 2); beep_left = frames; }
static void beep_tick(void) { if (beep_left) { beep_left--; PSG_setEnvelope(0, beep_left > 12 ? 2 : 15 - beep_left); } }
#endif
