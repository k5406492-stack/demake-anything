/* Made by bake/music.py. */
#ifndef TUNE_H
#define TUNE_H
#define TUNES 2
typedef struct { const u8 *voice[4], *loop[4]; u8 loud[4], pluck[4]; } tune_t;
extern const u16 music_pitch[];
extern const tune_t tune_beach;
#define TUNE_BEACH (&tune_beach)
extern const tune_t tune_village;
#define TUNE_VILLAGE (&tune_village)
#endif
