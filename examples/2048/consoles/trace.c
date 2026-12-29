/* The rules on the PC, for the proof. Takes the same commands as ../sim/src/bin/trace.rs and answers the same way. */
#include "rules.h"
#include <stdio.h>
#include <string.h>
static u32 rotl(u32 v, int n) { return n ? v << n | v >> (32 - n) : v; }
int main(void) {
    char line[256];
    saved_t kept;
    boot(0, 1); save(&kept); changed = 0;
    while (fgets(line, sizeof line, stdin)) {
        unsigned n[8] = {0}, b[3] = {0}, sum = 0; int i;
        sscanf(line + 1, "%u %u %u %u %u %u %u %u", n, n + 1, n + 2, n + 3, n + 4, n + 5, n + 6, n + 7);
        if (line[0] == 'B') boot(0, n[0]);
        else if (line[0] == 'R') boot(&kept, 0);
        else if (line[0] == 'L') {
            saved_t s; s.best = n[0]; s.flags = n[1] & 1 ? n[1] & (WON | KEEPING) : OVER; s.score = n[2]; s.seed = n[7];
            for (i = 0; i < 16; i++) s.cells[i] = n[3 + i / 4] >> i % 4 * 8;
            boot(&s, 0);
        } else { while (n[0]-- > 1) step(0); step(n[1]); }
        if (changed) { save(&kept); changed = 0; }          /* when the original saves, and at no other time */
        for (i = 0; i < 16; i++) b[i / 6] |= (unsigned)game.cells[i] << i % 6 * 5;
        for (i = 0; i < game.shown; i++) {
            unsigned w = game.shown_what[i], v = (w & 31) | (unsigned)game.shown_move[i] << 5 | (w >> 5) << 13;
            sum += rotl((v + 1) * 0x9e3779b1u, v % 31);
        }
        printf("%u %u %u %u %u %u %u %u %u %u\n", b[0], b[1], b[2], game.score, game.best, game.flags, game.seed, game.draws, sum, game.gain);
    }
    return 0;
}
