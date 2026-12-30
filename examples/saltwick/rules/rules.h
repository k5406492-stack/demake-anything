/* The game's rules, once, for the console and for the PC (trace.c), where they are tested against the original.
   The original is two programs, a server and what runs in the browser, that send each other messages. Both are here, message by message:
   who is where, who hits whom and when all come from how the two talk. No floating point and no 64-bit numbers. */
#ifndef RULES_H
#define RULES_H
#if defined(CONSOLE_MD)
#include <genesis.h>                    /* the kit has its own u8, u16, s16 and u32 */
#else
#include <stdint.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef int8_t s8; typedef int16_t s16; typedef int32_t s32;
#endif

enum { UP = 1, RIGHT = 2, DOWN = 4, LEFT = 8, ACT = 16, START_ = 32 };      /* what the player asks for, not which button it is */
#define SEED 1                          /* the console code and the proof both start from it. The moment START is pressed is stirred in */
#define MOVERS_ALL 240                  /* those that can walk come first in the list of people */
#define PEOPLE_ALL 263
#define KNOWN_MOST 63                   /* so many of those that can walk are on or near the screen at most */
#define ITEMS_MOST 60
#define INFOS_MOST 20
#define NOBODY 1023
#define AN_ITEM 512                     /* 512 + a place in items[]: a chest somebody walks to */

/* The original's own numbers for kinds of things (shared/js/gametypes.js) */
enum { HERO = 1, RAT, SKELETON, GOBLIN, OGRE, SPECTRE, CRAB, BAT, EYE = 10, SNAKE, SKELETON2, BOSS, KNIGHT, LEATHER = 22, MAIL, PLATE, RUBY, GOLD, FLASK = 35, BURGER, CHEST, POTION, CAKE, GUARD = 40, KING, OCTOCAT, GIRL, VILLAGER, PRIEST, SCIENTIST, AGENT, SINGER, FLYER, SORCERER, BEACHMAN, DESERTMAN = 53, CODER = 55, STEEL = 61, REDSWORD, GOLDSWORD, STAR, AXE, BLUESWORD };
enum { TURN_UP = 1, TURN_DOWN, TURN_LEFT, TURN_RIGHT };
enum { ATTACK_ = 0, WALK = 3, IDLE = 6, DEATH = 9 };                        /* and + 0 for right and left, 1 for up, 2 for down */
/* bits of game.sound, several can begin on one tick */
enum { S_LOOT = 1, S_HIT = 2, S_HURT = 4, S_HEAL = 8, S_REVIVE = 16, S_DEATH = 32, S_POWER = 64, S_WON = 128, S_KILL = 256, S_NOLOOT = 512, S_TELEPORT = 1024, S_CHEST = 2048, S_TALK = 4096, S_TALKED = 8192 };
/* game.note: what the line at the bottom says */
enum { N_WELCOME = 1, N_BACK, N_KILLED, /* one for each kind, from RAT to KNIGHT without 9 */ N_STEEL = N_KILLED + 12, N_AXE, N_STAR, N_BLUE, N_RED, N_GOLDSWORD, N_LEATHER, N_MAIL, N_PLATE, N_RUBY, N_GOLD, N_FLASK, N_BURGER, N_CAKE, N_POWER, N_HAVE_WEAPON, N_HAVE_ARMOR, N_BETTER_WEAPON, N_BETTER_ARMOR };
/* the original's achievements, as bits of game.won. Number 11 is for what somebody else fought for, and here is nobody else */
enum { WON_WARRIOR = 1, WON_WILD, WON_RATS, WON_TALK, WON_ARMOR, WON_CAVE, WON_SHORE, WON_COWARD, WON_TOMB, WON_SKULLS, WON_DESERT = 12, WON_HUNTER, WON_ALIVE, WON_SHIELD, WON_HOT, WON_HERO, WON_POWER, WON_SCIENCE, WON_SINGER };

/* What the proof compares. It is copied to the telemetry as it is, so: the tick first, sizes in falling order, a multiple of four bytes. */
typedef struct {
    u32 tick, rng, sum, won;                    /* sum: a few numbers of the whole world, mixed; a different few on each tick */
    s16 x, y, cam_x, cam_y, hp, hp_most;        /* cam: the corner of the original's screen of 30 x 14 cells */
    u16 sound, notes, kills, damage;            /* notes: how many there have been */
    u8 playing, there, turn, frame, picture, flip, weapon, armor;           /* weapon and armor from 1; weapon 0 while the hand blinks */
    u8 shown, hurting, power, dead, over, sliding, music, note;
    u8 rats, revives, new_won, trouble;         /* trouble: a list here was too short. It must stay 0 */
    u8 held, pressed, talking;                  /* talking: somebody's words are on the screen: 1 + which of the standers, or 0 */
    u8 skulls, spare[3];                        /* skeletons killed, up to 10 */
    u8 load, steps, steps_before, held_before, dark;         /* filled in by the console's own code: how many steps this picture took, and the one before, and its buttons. dark: how often the clock stood still behind a dark screen */
} game_t;
extern game_t game;

/* Everybody. The first half is what the server knows, the second what is on the screen; they are not always of one mind. */
typedef struct {                        /* the numbers that go with a kind */
    u8 frames[10]; u16 move, attack, idle, walk, rate, hp; u8 jump, armor, weapon, angry, down; struct { u8 kind, percent; } drops[5];       /* angry: from how far it attacks by itself. down: looks down when it has no target */
} sort_t;
typedef struct {
    s16 x, y, gx, gy, nx, ny, px, py, to_x, to_y;                           /* x, y in pixels. g: cell, n: next cell, p: how far along the path */
    s16 from, walk_gone;
    u32 walk_at, attack_at, last[10], due;                                      /* due: until then its picture stays */
    const sort_t *sort; u16 speed, marks[4], target, was_target;               /* marks: cells where it is listed */
    u8 known, dying, turn, picture, flip, frame[10], count, orphan;
    u8 moving, walking, walk_turn, attacking, following, waiting, on_player, renewed, step, steps, who, kind, fresh;       /* fresh: for the console's code */
    u8 path[64];                                                               /* two bits a step: up, right, down, left */
} walker_t;
typedef struct { u32 last, said_at; u8 known, frame, talk, line, said, fresh; } stander_t;
typedef struct { u32 last, blink_at; u16 number, y; s16 gx, gy; u8 kind, x, holds[2], stays, from_chest, group, in_world, known, frame, blinking, opening; } item_t;        /* x, y: where the server has it. gx, gy: where it is on the screen */
typedef struct { u32 last, born; s16 value, x, y; u8 kind, ticks; } info_t;     /* a number that floats up. kind: 0 given, 1 taken, 2 healed */
extern walker_t known_[KNOWN_MOST + 1]; extern u16 at_[MOVERS_ALL];            /* only those near the screen have a walker_t: at_ says where, in bytes. The first is nobody's and never known */
#define W(who) ((walker_t *)((u8 *)known_ + at_[who]))
extern stander_t standers[PEOPLE_ALL - MOVERS_ALL];
extern item_t items[ITEMS_MOST];
extern info_t infos[INFOS_MOST];
extern u8 items_many, infos_many, items_news;                             /* items_news: goes up when one comes or goes */
extern walker_t *near_w[KNOWN_MOST + 1]; extern u16 near_[KNOWN_MOST + 1 + PEOPLE_ALL - MOVERS_ALL]; extern u8 near_movers, near_all, near_news;             /* who is on or near the screen, by number: first those who can walk. near_news goes up when the list changes. near_w: the same, only those who can walk */
extern u32 now;                         /* the time of this tick, in thousandths of a second */

/* What the cartridge keeps: what the original keeps in the browser. */
typedef struct { u32 won; u16 kills, damage; u8 played, weapon, armor, rats, revives, skulls, spare[2]; } saved_t;

void boot(const saved_t *saved, u32 seed);      /* power on. saved is 0 when the cartridge is empty */
void save(saved_t *to);
extern u8 changed;                      /* set when there is something to keep; the console's code clears it */
void step(u8 held, u8 pressed);         /* one tick of 1/60 second */
u8 person_kind(u16 who);
void person_place(u16 who, s16 *x, s16 *y);      /* somebody who never moves: the cell */
u32 item_id(u16 number);
u32 deep(void);                         /* everything there is, mixed into one number. Only for the PC */
u16 state(u32 *v);                     /* the same, one number after another */
u8 item_shown(const item_t *i);
#endif
