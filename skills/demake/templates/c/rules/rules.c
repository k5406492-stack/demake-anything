#include "rules.h"

game_t game;
u8 changed;

void boot(const saved_t *saved, u32 seed) {
    (void)seed;                         /* start your random numbers from it */
    game.tick = 0; game.score = 0; game.best = saved ? saved->best : 0; changed = 0;
    game.x = 64; game.y = 44; game.held = game.pressed = game.sound = 0;
}

void save(saved_t *to) { to->best = game.best; }

void step(u8 held, u8 pressed) {
    game.tick++; game.held = held; game.pressed = pressed; game.sound = 0;
    if ((held & LEFT) && game.x) game.x--;
    if ((held & RIGHT) && game.x != FIELD_W - 16) game.x++;
    if ((held & UP) && game.y) game.y--;
    if ((held & DOWN) && game.y != FIELD_H - 16) game.y++;
    if (pressed & ACT) {
        game.score++; game.sound = 1;
        if (game.score > game.best) { game.best = game.score; changed = 1; }
    }
}
