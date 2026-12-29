/* The rules of 2048, once, for every console but the Game Boy Advance (that one came first, in Rust: ../sim).
   Plain C that all the compilers take: no floating point, no 64-bit numbers, no variable-length anything. */
#ifndef RULES_H
#define RULES_H
#if defined(CONSOLE_MD)
#include <genesis.h>                    /* the Mega Drive and Super Nintendo kits have their own u8, u16 and u32 */
#elif defined(CONSOLE_SNES)
#include <snes.h>
#else
#include <stdint.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int16_t s16;
#endif

/* What the player asked for on one tick, handled in this order: new game, keep going, up, right, down, left. */
enum { UP = 1, RIGHT = 2, DOWN = 4, LEFT = 8, NEW = 16, KEEP = 32 };
enum { OVER = 1, WON = 2, KEEPING = 4, SAYS_OVER = 8, SAYS_WON = 16 };          /* flags */
enum { SLIDE = 0, FRESH = 0x20, MERGED = 0x40 };                                /* with the exponent in shown_what */

/* Everything the proof compares, in one block. Copied to the telemetry as it is. Squares are x * 4 + y. */
typedef struct {
    u32 tick, score, best, seed, gain, draws;
    u8 cells[16];                       /* powers of two, 0 for empty */
    u8 actions, flags, shown, load;     /* load is filled in by the console's own code */
    u8 shown_what[32], shown_move[32];  /* the tiles as drawn: exponent and kind, then from | to << 4 */
} game_t;
extern game_t game;
extern u8 changed;                      /* set when there is something to store and to draw anew; the caller clears it */

/* What a cartridge keeps. A lost game is not kept, only the best score. */
typedef struct { u32 best, score, seed; u8 flags, cells[16]; } saved_t;

void boot(const saved_t *saved, u32 seed);   /* saved may be 0 */
void step(u8 actions);                       /* one tick of 1/60 second */
u8 one_key(u8 pressed);                      /* the next action to use, when several keys go down at once */
extern u8 busy;                              /* one_key() used a key or made the random numbers ready: this frame has work enough */
void save(saved_t *to);
#endif
