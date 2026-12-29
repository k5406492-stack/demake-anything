/* The game's rules, once, for every console and for the PC (trace.c), where they are tested against the original.
   Plain C that every compiler here takes. No floating point, no 64-bit numbers, no arrays on the stack, no `for` without a
   condition. On 8-bit consoles use static locals and pointers in busy loops, and turn 32-bit shifts into whole bytes. */
#ifndef RULES_H
#define RULES_H
#if defined(CONSOLE_MD)
#include <genesis.h>                    /* these two kits have their own u8, u16, s16 and u32 */
#elif defined(CONSOLE_SNES)
#include <snes.h>
#else
#include <stdint.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef int8_t s8; typedef int16_t s16; typedef int32_t s32;
#endif

enum { UP = 1, RIGHT = 2, DOWN = 4, LEFT = 8, ACT = 16, START_ = 32 };      /* what the player asks for, not which button it is */
#define SEED 1                          /* the console code and the proof both start from it */
#define FIELD_W 144
#define FIELD_H 104

/* Everything the proof compares. It is copied to the telemetry as it is, so: the tick first, sizes in falling order,
   and a multiple of four bytes in all. */
typedef struct {
    u32 tick, score, best;
    s16 x, y;
    u8 held, pressed;                   /* the keys this tick really used */
    u8 sound;                           /* which sound begins on this tick, 0 for none */
    u8 load;                            /* filled in by the console's own code */
} game_t;
extern game_t game;

/* What the cartridge keeps. */
typedef struct { u32 best; } saved_t;

void boot(const saved_t *saved, u32 seed);      /* power on. saved is 0 when the cartridge is empty */
void save(saved_t *to);
extern u8 changed;                      /* set when there is something to keep; the console's code clears it */
void step(u8 held, u8 pressed);         /* one tick of 1/60 second */
#endif
