/* Made by bake/art.py. */
#ifndef ART_H
#define ART_H
#include <genesis.h>
typedef struct { u16 first; u8 wait, many; u16 home; } live_t;                      /* a tile that moves: its pictures in live_frames, how many ticks each stays, and its place in video memory */
typedef struct { u16 x, y, w, h, at; u8 colours; } place_on_map_t;   /* a piece of the map: where, how big, where it begins in the maps, which colours */
typedef struct { u16 at; s8 x, y; u8 w, h, palette, size; } pic_t;
typedef struct { u16 first[10]; u8 many[10]; } sheet_t;                 /* by picture of rules.h: its place in pic_numbers, or 65535 */
typedef struct { u16 at; u8 w, h; } words_t;
extern const u32 ground_tiles[29696];
extern const u16 ground_low[12312];
extern const u16 ground_top[984];
extern const u16 map_low[13256];
extern const u8 map_top[13256];
extern const u16 live_frames[273];
extern const live_t live[56];
extern const place_on_map_t places_on_map[7];
extern const u16 ground_colours[64];
extern const u16 figure_colours[32];
extern const u32 figure_tiles[14216];
extern const pic_t pics[363];
extern const u16 pic_numbers[457];
extern const sheet_t sheets[35];
extern const u32 said_tiles[33184];
extern const words_t said[70];
extern const u32 bar_tiles[208];
extern const u32 note_tiles[2720];
extern const u32 won_tiles[2080];
extern const u32 page_tiles[4056];
extern const words_t page_lines[50];
extern const u32 sign_tiles[288];
extern const u32 single_tiles[1856];
extern const words_t singles[5];
extern const u8 won_ids[12];
enum { F_CLOTHARMOR, F_LEATHERARMOR, F_MAILARMOR, F_FIRE, F_SWORD1, F_SWORD2, F_AXE, F_RAT, F_CRAB, F_GOBLIN, F_DEATH, F_GUARD, F_KING, F_OCTOCAT, F_VILLAGEGIRL, F_VILLAGER, F_PRIEST, F_SCIENTIST, F_AGENT, F_SORCERER, F_BEACHNPC, F_CODER, F_CHEST, F_ITEM_SWORD1, F_ITEM_CLOTHARMOR, F_ITEM_SWORD2, F_ITEM_AXE, F_ITEM_LEATHERARMOR, F_ITEM_MAILARMOR, F_ITEM_FLASK, F_ITEM_BURGER, F_ITEM_FIREPOTION, F_ITEM_CAKE, F_SPARKS, F_SHADOW16 };
enum { SAYS_GUARD, SAYS_KING, SAYS_OCTOCAT, SAYS_VILLAGEGIRL, SAYS_VILLAGER, SAYS_PRIEST, SAYS_SCIENTIST, SAYS_AGENT, SAYS_SORCERER, SAYS_BEACHNPC, SAYS_CODER };
static const u8 says_first[] = {0, 4, 15, 18, 24, 31, 41, 48, 52, 63, 67, 70};
enum { ONE_NAME, ONE_START, ONE_CREDIT, ONE_DEAD, ONE_AGAIN };
#define FIRST_LIVE 3712
#define LIVES 56
#define PLACES_ON_MAP 7
#define GROUND_MOST 916
#define SAID_MOST 100
#define WON_MANY 12
#define PAL_WRITING 0
#define PAL_BAR 0
#define PAL_SIGNS 0
#define PAL_NAME 0
#define BAR_WOOD 3
#define INK_COLOUR 1
#endif
