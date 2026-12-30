/* Music made by bake/music.py from the tunes in music/. Include it instead of beep.h.

       music_open();                       once, in place of beep_open(). On the Super Nintendo: music_open(size of your sounds in bytes)
       music_play(TUNE_EXAMPLE);           from the beginning; TUNE_ and the name of the file
       music_stop();
       beep_tick(); music_tick();          once a frame, in this order, after this frame's beep()

   The four voices, by console:   lead        second      bass        drums
     Game Boys                    pulse 1     pulse 2     wave        noise
     NES                          pulse 1     pulse 2     triangle    noise
     Master System, Game Gear     tone 1      tone 2      tone 3      noise
     Mega Drive                   FM 1        FM 2        FM 3        PSG noise, and beep() has a voice of its own
     Super Nintendo               samples, played by the kit's own driver; it keeps time by itself
   Mega Drive: this talks to the FM chip directly, so it cannot go with the kit's music drivers (XGM2_playPCM).
   Recorded sounds go through the kit's plain sample player instead: #define MUSIC_BESIDE_PCM before this file, call music_open() and then
   Z80_loadDriver(Z80_DRIVER_PCM, TRUE), and play them with SND_PCM_startPlay. */
#ifndef MUSIC_H
#define MUSIC_H
#include "tune.h"
#if defined(CONSOLE_SNES)
extern char SOUNDBANK__;
static void music_open(u16 sounds) {                                        /* the sounds' place must be set aside before a tune is loaded */
    spcBoot();
#if TUNES
    spcSetBank((u8 *)&SOUNDBANK__);
#endif
    spcAllocateSoundRegion((u8)(sounds >> 8) + 1);
}
static void music_play(u16 tune) { spcStop(); spcLoad(tune); spcPlay(0); }
#define music_stop() spcStop()
#define music_tick() spcProcess()
#else
#include "beep.h"
static const tune_t *music_on;
static const u8 *music_at[4];
static u8 music_left[4], music_note[4], music_loud[4], music_age[4], music_beeped;

#if defined(CONSOLE_GB) || defined(CONSOLE_GBC) || defined(CONSOLE_GBA)
static const u8 music_wave[16] = {0x89, 0xBC, 0xDE, 0xEF, 0xFF, 0xFE, 0xED, 0xCB, 0x86, 0x43, 0x21, 0x10, 0x00, 0x01, 0x12, 0x34};
static const u8 music_drum[3] = {0x46, 0x42, 0x10}, music_long[3] = {32, 26, 52};                /* how long: 64 less this, in 256ths of a second */
static void music_open(void) {
    static u8 i;
    beep_open(); NR10_REG = 0; NR30_REG = 0x40;                             /* on the Advance: write one half of the wave memory while the other plays. No effect on the others */
#ifdef CONSOLE_GBA
    for (i = 0; i != 16; i++) R8(0x90 + i) = music_wave[i];
#else
    for (i = 0; i != 16; i++) *(volatile u8 *)(0xFF30 + i) = music_wave[i];
#endif
    NR30_REG = 0x80;
}
static void music_start(u8 v) {
    static u16 p; static u8 n, l;
    n = music_note[v]; l = music_on->loud[v];
    if (v == 3) {
        if (n) { NR41_REG = music_long[n - 1]; NR42_REG = (u8)(l << 4) | 1; NR43_REG = music_drum[n - 1]; NR44_REG = 0xC0; }
        return;                                                             /* a drum fades by itself */
    }
    if (v == 2) {
        if (!n) { NR32_REG = 0; return; }
        p = music_pitch[n - 1]; NR32_REG = l > 9 ? 0x20 : l > 4 ? 0x40 : 0x60; NR33_REG = (u8)p; NR34_REG = 0x80 | (u8)(p >> 8); return;
    }
    if (n) { p = music_pitch[n - 1]; l = (u8)(l << 4) | (music_on->pluck[v] ? 3 : 0); } else l = 0;
    if (v) { NR21_REG = 0x40; NR22_REG = l; NR23_REG = (u8)p; NR24_REG = 0x80 | (u8)(p >> 8); }
    else { NR11_REG = 0x80; NR12_REG = l; NR13_REG = (u8)p; NR14_REG = 0x80 | (u8)(p >> 8); }
}
#define music_fade(v)

#else                                                                       /* these chips do not fade by themselves: music_fade() does it, every frame */
#if defined(CONSOLE_NES)
static const u8 music_drum[3] = {13, 6, 1};
static void music_open(void) { beep_open(); }
static void music_volume(u8 v) {
    static u8 l; l = music_loud[v];
    if (v == 1) APU(4) = 0x70 | l; else if (v == 3) APU(12) = 0x30 | l; else if (v != 2) APU(0) = 0xB0 | l;      /* not `v == 0`: this compiler gets that wrong here */
}
static void music_pitch_to(u8 v) {
    static u16 p; static u8 n;
    n = music_note[v];
    if (v == 3) { APU(14) = music_drum[n - 1]; APU(15) = 0; return; }
    p = music_pitch[n - 1];
    if (v == 1) { APU(6) = (u8)p; APU(7) = (u8)(p >> 8); }
    else if (v == 2) { APU(8) = 0xFF; APU(10) = (u8)p; APU(11) = (u8)(p >> 8); }      /* the triangle has one loudness: on or off */
    else { APU(2) = (u8)p; APU(3) = (u8)(p >> 8); }
}
#elif defined(CONSOLE_MD)
static const u8 music_drum[3] = {0xE6, 0xE5, 0xE4};
/* Two pairs of operators each: the first of a pair bends the second, which is heard. Rows: multiple, level, attack, decay, second decay, sustain and release. */
static const u8 music_hold[24] = {1, 2, 1, 1, 34, 40, 0, 0, 31, 31, 28, 28, 8, 8, 4, 4, 0, 0, 0, 0, 0x26, 0x26, 0x1A, 0x1A};
static const u8 music_pluck[24] = {1, 3, 1, 1, 30, 38, 0, 0, 31, 31, 31, 31, 14, 16, 9, 9, 6, 6, 7, 7, 0x4A, 0x4A, 0x3A, 0x3A};
static void music_fm(u8 reg, u8 value) { YM2612_writeReg(0, reg, value); }
#ifdef MUSIC_BESIDE_PCM                                                     /* the sample player sends its bytes to the register that was named last, so that must be its own again */
#define MUSIC_GIVES_BACK() YM2612_write(0, 0x2A)
#else
#define MUSIC_GIVES_BACK()
#endif
static void music_open(void) { beep_open(); Z80_requestBus(TRUE); YM2612_reset(); Z80_releaseBus(); }
static void music_patch(u8 v) {
    const u8 *p = music_on->pluck[v] ? music_pluck : music_hold; u8 i, o;
    for (i = 0; i != 4; i++) {                                              /* the operators in the chip's order: 1, 3, 2, 4 */
        o = i * 4 + v;
        music_fm(0x30 + o, p[i]); music_fm(0x40 + o, i > 1 ? p[4 + i] + (15 - music_on->loud[v]) * 3 + 8 : p[4 + i]); music_fm(0x50 + o, p[8 + i]);
        music_fm(0x60 + o, p[12 + i]); music_fm(0x70 + o, p[16 + i]); music_fm(0x80 + o, p[20 + i]); music_fm(0x90 + o, 0);
    }
    music_fm(0xB0 + v, 0x1C); music_fm(0xB4 + v, 0xC0);
}
static void music_volume(u8 v) { if (v == 3) PSG_write(0xF0 | (15 - music_loud[3])); else if (!music_note[v]) music_fm(0x28, v); }
static void music_pitch_to(u8 v) {
    u16 p;
    if (v == 3) { PSG_write(music_drum[music_note[3] - 1]); return; }
    p = music_pitch[music_note[v] - 1]; music_fm(0x28, v); music_fm(0xA4 + v, p >> 8); music_fm(0xA0 + v, p); music_fm(0x28, 0xF0 | v);
}
#else                                                                       /* Master System, Game Gear */
static const u8 music_drum[3] = {0xE6, 0xE5, 0xE4};
static void music_open(void) { beep_open(); }
static void music_volume(u8 v) { PSG = 0x90 | (u8)(v << 5) | (15 - music_loud[v]); }
static void music_pitch_to(u8 v) {
    static u16 p;
    if (v == 3) { PSG = music_drum[music_note[3] - 1]; return; }
    p = music_pitch[music_note[v] - 1]; PSG = 0x80 | (u8)(v << 5) | (u8)(p & 15); PSG = (u8)(p >> 4) & 63;
}
#endif
static void music_start(u8 v) {
    music_age[v] = 0;
    if (music_note[v]) { music_loud[v] = music_on->loud[v]; music_pitch_to(v); } else { music_loud[v] = 0; if (v == 3) return; }
#ifdef CONSOLE_NES
    if (v == 2 && !music_note[2]) { APU(8) = 0x80; APU(11) = 0; }
#endif
    music_volume(v);
}
static void music_fade(u8 v) {
    if (!music_loud[v]) return;
#ifdef CONSOLE_MD
    if (v != 3) return;                                                     /* FM fades by itself */
#endif
    if (v == 3) music_loud[3] = music_loud[3] > 2 ? music_loud[3] - (music_note[3] == 3 ? 3 : 1) : 0;
    else { if (!music_on->pluck[v] || (++music_age[v] & 3)) return; music_loud[v]--; }
    if (music_loud[v] > 15) music_loud[v] = 0;
    music_volume(v);
}
#endif

#ifdef CONSOLE_MD
#define MUSIC_LENDS 0
#else
#define MUSIC_LENDS 1                                                       /* `second` is lent to beep() */
#endif
static void music_stop(void) {
    static u8 v;
    if (!music_on) return;
#ifdef CONSOLE_MD
    Z80_requestBus(TRUE);
#endif
    for (v = 0; v != 4; v++) { music_note[v] = 0; if (v != 1 || !MUSIC_LENDS || !beep_left) music_start(v); }
#if defined(CONSOLE_GB) || defined(CONSOLE_GBC) || defined(CONSOLE_GBA)
    NR42_REG = 0;
#else
    music_loud[3] = 0; music_volume(3);
#endif
#ifdef CONSOLE_MD
    MUSIC_GIVES_BACK(); Z80_releaseBus();
#endif
    music_on = 0;
}
static void music_play(const tune_t *tune) {
    static u8 v;
    music_stop(); music_on = tune;
    for (v = 0; v != 4; v++) { music_at[v] = tune->voice[v]; music_left[v] = 1; music_note[v] = 0; }
#ifdef CONSOLE_MD
    Z80_requestBus(TRUE); for (v = 0; v != 3; v++) music_patch(v); MUSIC_GIVES_BACK(); Z80_releaseBus();
#endif
}
static void music_tick(void) {
    static u8 v, n; static const u8 *p;
    if (!music_on) return;
#ifdef CONSOLE_MD
    Z80_requestBus(TRUE);
#endif
    for (v = 0; v != 4; v++) {
        if (--music_left[v]) { if (v != 1 || !MUSIC_LENDS || !beep_left) { music_fade(v); } continue; }
        p = music_at[v]; n = *p++;
        if (n == 255) { p = music_on->loop[v]; n = *p++; }                  /* the end: go on from the loop */
        music_left[v] = *p++; music_at[v] = p;
        if (n == 254) continue;                                             /* the same note goes on */
        music_note[v] = n;
        if (v != 1 || !MUSIC_LENDS || !beep_left) music_start(v);
    }
    if (MUSIC_LENDS && music_beeped && !beep_left && music_note[1]) music_start(1);     /* the sound is over: the voice takes up its note again */
    music_beeped = beep_left;
#ifdef CONSOLE_MD
    MUSIC_GIVES_BACK(); Z80_releaseBus();
#endif
}
#endif
#endif
