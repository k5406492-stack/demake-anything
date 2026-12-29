/* The rules on the PC. It reads lines, and answers each with the whole of game_t as numbers, so it never needs changing:
       B              power on with an empty cartridge
       P              power off and on again: the cartridge keeps what save() writes NOW. The console saved when `changed` was
                      last set. So what changes all the time (random numbers) must be kept as it was at that moment
       K held pressed one tick
   proof/prove.py builds and runs it. */
#include "rules.h"
#include <stdio.h>
#include <string.h>
int main(void) {
    char line[128]; unsigned held, pressed, i; saved_t kept; u32 words[sizeof(game_t) / 4];
    _Static_assert(sizeof(game_t) % 4 == 0 && sizeof(game_t) <= 256, "game_t must be a multiple of 4 bytes, and at most 256");
    while (fgets(line, sizeof line, stdin)) {
        held = pressed = 0; sscanf(line + 1, "%u %u", &held, &pressed);
        if (line[0] == 'B') boot(0, SEED);
        else if (line[0] == 'P') { save(&kept); boot(&kept, SEED); }
        else step((u8)held, (u8)pressed);
        memcpy(words, &game, sizeof words); putchar('W');
        for (i = 0; i < sizeof words / 4; i++) printf(" %x", (unsigned)words[i]);
        putchar('\n');
    }
    return 0;
}
