/* Made by bake/art.py. */
#ifndef ART_H
#define ART_H
#include <genesis.h>
typedef struct { u16 first; u8 wait, many; u16 home; } live_t;                      /* a tile that moves: its pictures in live_frames, how many ticks each stays, and its place in video memory */
typedef struct { u32 at; u16 x, y, w, h, first_live; u8 lives, colours; } place_on_map_t;            /* a region: where its cells begin in the maps, its place in the world, its tiles that move, its colours */
typedef struct { u16 at; s8 x, x_flipped, y; u8 size, look, more; } pic_t;         /* look: its palette, as the console wants it. more: so many more pieces follow */
typedef struct { u16 first[10]; u8 many[10]; } sheet_t;                 /* by picture of rules.h: its place in pic_numbers, or 65535 */
typedef struct { u16 at; u8 w, h; } words_t;
extern const u32 ground_tiles[104904];
extern const u16 ground_low[45712];
extern const u16 ground_top[2376];
extern const u16 map_low[79336];
extern const u16 map_top[79336];
extern const u16 live_frames[696];
extern const live_t live[138];
extern const place_on_map_t places_on_map[6];
extern const u8 region_of[156];
extern const u16 ground_colours[192];
extern const u16 figure_colours[32];
extern const u32 figure_tiles[37776];
extern const pic_t pics[1240];
extern const u16 pic_numbers[1108];
extern const sheet_t sheets[61];
extern const u32 said_tiles[43040];
extern const words_t said[91];
extern const u32 bar_tiles[208];
extern const u32 note_tiles[5280];
extern const u32 won_tiles[3200];
extern const u32 page_tiles[6736];
extern const words_t page_lines[79];
extern const u32 sign_tiles[288];
extern const u32 single_tiles[1856];
extern const words_t singles[5];
extern const u8 won_ids[19];
enum { F_CLOTHARMOR, F_LEATHERARMOR, F_MAILARMOR, F_PLATEARMOR, F_REDARMOR, F_GOLDENARMOR, F_FIRE, F_SWORD1, F_SWORD2, F_AXE, F_MORNINGSTAR, F_BLUESWORD, F_REDSWORD, F_GOLDENSWORD, F_RAT, F_CRAB, F_GOBLIN, F_SKELETON, F_SKELETON2, F_OGRE, F_SPECTRE, F_EYE, F_SNAKE, F_BAT, F_BOSS, F_DEATHKNIGHT, F_DEATH, F_GUARD, F_KING, F_OCTOCAT, F_VILLAGEGIRL, F_VILLAGER, F_PRIEST, F_SCIENTIST, F_AGENT, F_SORCERER, F_BEACHNPC, F_CODER, F_DESERTNPC, F_SINGER, F_FLYER, F_CHEST, F_ITEM_SWORD1, F_ITEM_SWORD2, F_ITEM_AXE, F_ITEM_MORNINGSTAR, F_ITEM_BLUESWORD, F_ITEM_REDSWORD, F_ITEM_GOLDENSWORD, F_ITEM_CLOTHARMOR, F_ITEM_LEATHERARMOR, F_ITEM_MAILARMOR, F_ITEM_PLATEARMOR, F_ITEM_REDARMOR, F_ITEM_GOLDENARMOR, F_ITEM_FLASK, F_ITEM_BURGER, F_ITEM_FIREPOTION, F_ITEM_CAKE, F_SPARKS, F_SHADOW16 };
enum { SAYS_GUARD, SAYS_KING, SAYS_OCTOCAT, SAYS_VILLAGEGIRL, SAYS_VILLAGER, SAYS_PRIEST, SAYS_SCIENTIST, SAYS_AGENT, SAYS_SORCERER, SAYS_BEACHNPC, SAYS_CODER, SAYS_DESERTNPC, SAYS_SINGER, SAYS_FLYER };
static const u8 says_first[] = {0, 4, 15, 18, 24, 31, 41, 48, 52, 63, 67, 70, 75, 87, 91};
enum { ONE_NAME, ONE_START, ONE_CREDIT, ONE_DEAD, ONE_AGAIN };
#define FIRST_LIVE 13113
#define LIVES 138
#define SCREENS_DOWN 26
#define GROUND_MOST 936
#define SAID_MOST 100
#define WON_MANY 19
#define PAL_WRITING 1
#define PAL_BAR 1
#define PAL_SIGNS 1
#define PAL_NAME 0
#define BAR_WOOD 4
#define INK_COLOUR 1
#endif
