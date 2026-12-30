/* The Game Boy Advance's music and tones are the same C as on the other consoles. Called from src/sound.rs. */
#include "rules.h"
#include "music.h"
void sound_open(void) { music_open(); }
void sound_play(const tune_t *tune) { if (tune) music_play(tune); else music_stop(); }
void sound_beep(u32 hz, u32 frames) { beep(TONE(hz), (u8)frames); }
void sound_tick(void) { beep_tick(); music_tick(); }
