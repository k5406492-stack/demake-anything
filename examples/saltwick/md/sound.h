/* The original's own sounds, one at a time, and seven tunes. The sounds are played by the second processor, the tunes from here. */
#ifndef SOUND_H
#define SOUND_H
#define MUSIC_BESIDE_PCM
#include "music.h"
#include "sounds.h"
static u8 tune_now, sound_rank; static u16 sound_left;    /* what sounds now, how much it matters and for how many pictures more */

static void sound_open(void) { (void)beep; (void)beep_tick; music_open(); Z80_loadDriver(Z80_DRIVER_PCM, TRUE); }
static void sound_play(const u8 *s, u32 size, u8 rank) {
    if (sound_left && rank < sound_rank) return;        /* a blow does not cut off the fanfare */
    sound_rank = rank; sound_left = (u16)(size / 223); SND_PCM_startPlay(s, size, SOUND_PCM_RATE_13400, SOUND_PAN_CENTER, FALSE);
}
#define PLAY(name, rank) sound_play(sound_##name, sizeof sound_##name, rank)
static void sound_plays(u16 s) {                        /* of several that begin together the most important is heard */
    static u8 other; if (!s) return;
    if (s & S_DEATH) PLAY(death, 5);
    else if (s & S_WON) PLAY(achievement, 4);
    else if (s & S_REVIVE) PLAY(revive, 1);
    else if (s & S_POWER) PLAY(power, 3);
    else if (s & S_TELEPORT) PLAY(teleport, 3);
    else if (s & S_CHEST) PLAY(chest, 3);
    else if (s & S_HEAL) PLAY(heal, 3);
    else if (s & S_LOOT) PLAY(loot, 3);
    else if (s & S_NOLOOT) PLAY(noloot, 3);
    else if (s & S_TALKED) PLAY(npc_end, 2);
    else if (s & S_TALK) PLAY(npc, 2);
    else if (s & S_KILL) { if (++other & 1) PLAY(kill1, 2); else PLAY(kill2, 2); }
    else if (s & S_HURT) PLAY(hurt, 1);
    else if (s & S_HIT) { if (++other & 1) PLAY(hit1, 1); else PLAY(hit2, 1); }
}
static void sound_hush(void) { music_stop(); SND_PCM_stopPlay(); sound_left = 0; tune_now = 0; }        /* sound_tick begins the tune again */
static void sound_tick(void) {
    static const tune_t *const tunes[7] = {TUNE_VILLAGE, TUNE_BEACH, TUNE_FOREST, TUNE_CAVE, TUNE_DESERT, TUNE_LAVALAND, TUNE_BOSS};
    if (sound_left) sound_left--;
    u8 want = game.playing ? game.music : 1;              /* the title has the village's tune too */
    if (tune_now != want) { tune_now = want; if (want) music_play(tunes[want - 1]); else music_stop(); }
    music_tick();
}
#endif
