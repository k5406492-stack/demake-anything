/* The rules on the PC. It reads lines, and answers each:
       B              power on with an empty cartridge
       P              power off and on again: the cartridge keeps what save() writes NOW
       K held pressed one tick
       D              everything there is to know now, as numbers, in the order of state() in proof/original.js
   The answer to the first three is the whole of game_t as numbers; or, when it is started as `trace deep`, one number made of everything in D.
   proof/prove.py builds and runs it. */
#include "rules.h"
#include <stdio.h>
#include <string.h>
int main(int many, char **words_) {
    static u32 v[4096]; char line[128]; unsigned held, pressed, i, n; saved_t kept; u32 words[sizeof(game_t) / 4], h;
    _Static_assert(sizeof(game_t) % 4 == 0 && sizeof(game_t) <= 256, "game_t must be a multiple of 4 bytes, and at most 256");
    while (fgets(line, sizeof line, stdin)) {
        held = pressed = 0; sscanf(line + 1, "%u %u", &held, &pressed);
        if (line[0] == 'D') { n = state(v); putchar('D'); for (i = 0; i < n; i++) printf(" %u", (unsigned)v[i]); putchar('\n'); continue; }
        if (line[0] == 'B') boot(0, SEED);
        else if (line[0] == 'P') { save(&kept); boot(&kept, SEED); }
        else step((u8)held, (u8)pressed);
        if (many > 1) {
            h = 0; if (game.playing) { n = state(v); h = 0x811c9dc5u; for (i = 0; i < n; i++) h = (h ^ v[i]) * 0x01000193u; }
            printf("tick=%u deep=%u\n", (unsigned)game.tick, (unsigned)h); if (game.trouble) { fprintf(stderr, "trouble %u\n", game.trouble); return 1; }
            continue;
        }
        memcpy(words, &game, sizeof words); putchar('W');
        for (i = 0; i < sizeof words / 4; i++) printf(" %x", (unsigned)words[i]);
        putchar('\n');
    }
    (void)words_; return 0;
}
