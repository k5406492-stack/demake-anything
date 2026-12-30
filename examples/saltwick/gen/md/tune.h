/* Made by bake/music.py. */
#ifndef TUNE_H
#define TUNE_H
#define TUNES 7
typedef struct { const u8 *voice[4], *loop[4]; u8 loud[4], pluck[4]; } tune_t;
extern const u16 music_pitch[];
extern const tune_t tune_beach;
#define TUNE_BEACH (&tune_beach)
extern const tune_t tune_boss;
#define TUNE_BOSS (&tune_boss)
extern const tune_t tune_cave;
#define TUNE_CAVE (&tune_cave)
extern const tune_t tune_desert;
#define TUNE_DESERT (&tune_desert)
extern const tune_t tune_forest;
#define TUNE_FOREST (&tune_forest)
extern const tune_t tune_lavaland;
#define TUNE_LAVALAND (&tune_lavaland)
extern const tune_t tune_village;
#define TUNE_VILLAGE (&tune_village)
#endif
