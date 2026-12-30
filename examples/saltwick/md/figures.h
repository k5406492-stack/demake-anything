/* Everybody and everything that is not ground. A figure's picture is sent when it is first needed and stays until its place is wanted for another.
   Big ones are laid out of pieces of at most six tiles, which come and go like the small ones. */
#ifndef FIGURES_H
#define FIGURES_H
#define FIG_SLOTS 60
#define FIG_TILES 6
#define T_FIG (T_GROUND + SLOTS)
#define T_SAID (T_FIG + FIG_SLOTS * FIG_TILES)
#define T_BAR (T_SAID + SAID_MOST)
#define T_NOTE (T_BAR + 26)
#define T_SIGNS (T_NOTE + 40)
#define T_END (T_SIGNS + 36)
#define PICS (sizeof pics / sizeof *pics)
static u8 fig_of[PICS]; static u16 pic_in[FIG_SLOTS], fig_used[FIG_SLOTS]; static u16 fig_clock; static u16 fig_sent;
static u8 many;                         /* sprites so far. The first is in front */

static void figures_forget(void) { u8 i; memset(fig_of, 0, sizeof fig_of); for (i = 0; i < FIG_SLOTS; i++) { pic_in[i] = NONE; fig_used[i] = 0; } }
static inline void sprite(s16 x, s16 y, u8 size, u16 attr) { if (many < 80 && x > -32 && x < 320 && y > -32 && y < 224) { VDPSprite *v = &vdpSpriteCache[many]; v->y = y + 128; v->size = size; v->link = ++many; v->attribut = attr; v->x = x + 128; } }
static __attribute__((noinline)) u8 pic_load(u16 n) {    /* finds a place for this picture in video memory: 1 and up, or 0 when all of them are on the screen at this moment */
    u8 i, s = 0; u16 old = 0, age, size; const pic_t *p = &pics[n];
    for (i = 0; i < FIG_SLOTS; i++) { if (pic_in[i] == NONE) { s = i; old = 1; break; } age = fig_clock - fig_used[i]; if (age > old) { old = age; s = i; } }
    if (!old) return 0;
    if (pic_in[s] != NONE) fig_of[pic_in[s]] = 0;
    size = (u16)((p->size >> 2) + 1) * ((p->size & 3) + 1);
    pic_in[s] = n; fig_of[n] = ++s; DMA_queueDma(DMA_VRAM, (void *)(figure_tiles + ((u32)p->at << 3)), (T_FIG + (s - 1) * FIG_TILES) << 5, size << 4, 2); fig_sent += size << 5;
    return s;
}
#define FLIPPED 0x800
#define IN_FRONT 0x8000
/* The first piece of the picture, and the others after it. look: FLIPPED, IN_FRONT. This and the next few are where the time goes: written so that the processor has little to fetch */
static void pieces(u16 n, u16 look, s16 x, s16 y) {
    const pic_t *p = &pics[n]; const u8 *in = &fig_of[n]; VDPSprite *v = &vdpSpriteCache[many]; u16 a, b, s; u8 more;
    x += 23; y += 23;
    do {
        a = (u16)(x + (look & FLIPPED ? p->x_flipped : p->x)); b = (u16)(y + p->y);
        if (a < 343 && b < 247 && many < 80) {
            s = *in; if (!s) s = pic_load((u16)(p - pics));
            if (s) { s--; fig_used[s] = fig_clock; s += s; v->y = b + 105; v->size = p->size; v->link = ++many; v->attribut = (u16)(((u16)p->look << 8 | look) + T_FIG + s + s + s); v->x = a + 105; v++; }
        }
        more = p->more; p++; in++;
    } while (more);
}
static u16 pic_number(u8 sheet, u8 what, u8 frame) { const sheet_t *s = &sheets[sheet]; u16 n = s->first[what]; u8 m = s->many[what]; if (n == NONE) return NONE; while (frame >= m) frame -= m; return pic_numbers[n + frame]; }
static inline void picture(u8 sheet, u8 what, u8 frame, u8 flip, s16 x, s16 y, u16 front) {       /* x, y: the figure's cell on the screen */
    u16 n = pic_number(sheet, what, frame); if (n != NONE) pieces(n, (flip ? FLIPPED : 0) | (front ? IN_FRONT : 0), x, y);
}
/* The same small picture under everybody: where it is, is looked up once for each picture of the game */
static u16 shadow_look; static const pic_t *shadow_pic;
static void shadows(void) {
    static u16 n; u8 s; if (!shadow_pic) { n = pic_numbers[sheets[F_SHADOW16].first[IDLE]]; shadow_pic = &pics[n]; }
    shadow_look = 0; s = fig_of[n]; if (!s) s = pic_load(n); if (!s) return;
    fig_used[s - 1] = fig_clock; shadow_look = (u16)((u16)shadow_pic->look << 8) + T_FIG + (s - 1) * FIG_TILES;
}
static inline void shadow(s16 x, s16 y) { if (shadow_look) sprite(x + shadow_pic->x, y + shadow_pic->y, shadow_pic->size, shadow_look); }
static const u8 sheet_of[BLUESWORD + 1] = {[RAT] = F_RAT, [SKELETON] = F_SKELETON, [GOBLIN] = F_GOBLIN, [OGRE] = F_OGRE, [SPECTRE] = F_SPECTRE, [CRAB] = F_CRAB, [BAT] = F_BAT, [EYE] = F_EYE, [SNAKE] = F_SNAKE, [SKELETON2] = F_SKELETON2, [BOSS] = F_BOSS, [KNIGHT] = F_DEATHKNIGHT,
    [LEATHER] = F_ITEM_LEATHERARMOR, [MAIL] = F_ITEM_MAILARMOR, [PLATE] = F_ITEM_PLATEARMOR, [RUBY] = F_ITEM_REDARMOR, [GOLD] = F_ITEM_GOLDENARMOR, [FLASK] = F_ITEM_FLASK, [BURGER] = F_ITEM_BURGER, [CHEST] = F_CHEST, [POTION] = F_ITEM_FIREPOTION, [CAKE] = F_ITEM_CAKE,
    [GUARD] = F_GUARD, [KING] = F_KING, [OCTOCAT] = F_OCTOCAT, [GIRL] = F_VILLAGEGIRL, [VILLAGER] = F_VILLAGER, [PRIEST] = F_PRIEST, [SCIENTIST] = F_SCIENTIST, [AGENT] = F_AGENT, [SINGER] = F_SINGER, [FLYER] = F_FLYER, [SORCERER] = F_SORCERER, [BEACHMAN] = F_BEACHNPC, [DESERTMAN] = F_DESERTNPC, [CODER] = F_CODER,
    [STEEL] = F_ITEM_SWORD2, [REDSWORD] = F_ITEM_REDSWORD, [GOLDSWORD] = F_ITEM_GOLDENSWORD, [STAR] = F_ITEM_MORNINGSTAR, [AXE] = F_ITEM_AXE, [BLUESWORD] = F_ITEM_BLUESWORD};
static const u8 says_of[16] = {SAYS_GUARD, SAYS_KING, SAYS_OCTOCAT, SAYS_VILLAGEGIRL, SAYS_VILLAGER, SAYS_PRIEST, SAYS_SCIENTIST, SAYS_AGENT, SAYS_SINGER, SAYS_FLYER, SAYS_SORCERER, SAYS_BEACHNPC, 0, SAYS_DESERTNPC, 0, SAYS_CODER};
static const s8 shadow_y[KNIGHT + 1] = {[RAT] = -2, [SKELETON] = 1, [SKELETON2] = 1, [SPECTRE] = 1, [SNAKE] = -4};
/* They appear little by little: fresh is 0 when somebody comes, and then counts down to 1 */
static u8 not_yet(u8 *fresh) { if (!*fresh) *fresh = 41; if (*fresh == 1) return 0; return --*fresh & 1; }
static void one_stander(u16 who, s16 x, s16 y) { stander_t *s = &standers[who - MOVERS_ALL]; if (not_yet(&s->fresh)) return; picture(sheet_of[person_kind(who)], IDLE + 2, s->frame, 0, x, y, 0); shadow(x, y); }
static void one_walker(walker_t *w, s16 x, s16 y) {
    u8 kind = w->kind, what = w->picture, sheet;
    if ((w->fresh != 1 && not_yet(&w->fresh)) || what > DEATH) return;
    if (kind == HERO) {
        if (!game.shown) return;
        if (w->dying || what == DEATH) { picture(F_DEATH, DEATH, w->frame[DEATH], 0, x, y, 0); return; }
        sheet = game.power || game.hurting ? F_FIRE : F_CLOTHARMOR + game.armor - 1;
        if (game.weapon) picture(F_SWORD1 + game.weapon - 1, what, w->frame[what], w->flip, x, y, 0);
    } else sheet = what == DEATH && kind != RAT ? F_DEATH : sheet_of[kind];
    picture(sheet, what, w->frame[what], w->flip, x, y, 0);
    if (what != DEATH) shadow(x, y + shadow_y[kind]);
}
static void one_item(const item_t *i, s16 x, s16 y) {
    if (i->kind == CHEST) { if (i->opening) picture(F_DEATH, DEATH, i->frame, 0, x, y, 0); else picture(F_CHEST, IDLE + 2, 0, 0, x, y, 0); return; }
    if (!item_shown(i)) return;
    if (i->kind != CAKE) picture(F_SPARKS, IDLE, (u8)((u16)((u16)game.tick >> 3) % 6), 0, x, y, 0);
    picture(sheet_of[i->kind], IDLE, i->frame, 0, x, y, 0); shadow(x, y);
}
typedef struct { s16 y, x; void *what; u16 who; } seen_t;              /* who: NOBODY when it is a walker_t */
static seen_t seen_[48]; static u8 seen_many, things_news, things_many, things_[ITEMS_MOST];
static void put(s16 y, s16 x, void *what, u16 who) { seen_t *s; u8 k; if (seen_many == 48) return; s = &seen_[seen_many]; for (k = seen_many++; k && s[-1].y < y; k--, s--) *s = s[-1]; s->y = y; s->x = x; s->what = what; s->who = who; }
static void everybody(s16 vx, s16 vy) {                 /* the lower on the screen, the further in front */
    u8 i; const u16 *n; s16 x, y; const seen_t *s; walker_t *w, **l;
    if (things_news != items_news) { things_news = items_news; for (i = things_many = 0; i < items_many; i++) if (items[i].known) things_[things_many++] = i; }
    seen_many = 0; vx -= 40; vy -= 40;
    for (i = near_movers, l = near_w; i; i--) { w = *l++; x = w->x - vx; if ((u16)x >= 384) continue; y = w->y - vy; if ((u16)y < 288 && w->known) put(y, x, w, NOBODY); }
    for (i = near_all - near_movers, n = near_ + near_movers; i; i--, n++) { person_place(*n, &x, &y); x = (x << 4) - vx; y = (y << 4) - vy; if ((u16)x < 384 && (u16)y < 288 && standers[*n - MOVERS_ALL].known) put(y, x, 0, *n); }
    for (i = 0; i < things_many; i++) { item_t *m = &items[things_[i]]; x = (m->gx << 4) - vx; y = (m->gy << 4) - vy; if ((u16)x < 384 && (u16)y < 288 && m->known) put(y - 1, x, m, AN_ITEM); }
    shadows();
    for (i = seen_many, s = seen_; i; i--, s++) { x = s->x - 40; y = s->y - 40; if (s->who == NOBODY) one_walker(s->what, x, y); else if (s->who == AN_ITEM) one_item(s->what, x, y + 1); else one_stander(s->who, x, y); }
}
static void numbers(s16 vx, s16 vy) {
    u8 i; for (i = 0; i < infos_many; i++) {
        info_t *n = &infos[i]; u8 d[5], k = 0; u16 v = n->value < 0 ? -n->value : n->value, base = T_SIGNS + n->kind * 12; s16 x;
        if (n->ticks > 10 && game.tick & 1) continue;                          /* going */
        do { d[k++] = v % 10; v /= 10; } while (v && k < 4);
        if (n->kind) d[k++] = n->kind == 2 ? 10 : 11;
        for (x = n->x - vx + 8 - k * 3; k; x += 6) sprite(x, n->y - vy - 6, SPRITE_SIZE(1, 1), TILE_ATTR_FULL(PAL2 + PAL_SIGNS, TRUE, FALSE, FALSE, base + d[--k]));
    }
}
/* Words made of sprites of up to 4 x 4 tiles, in the order in which bake/art.py put them */
static void words(const words_t *w, u16 tile, s16 x, s16 y, u8 palette) {
    u8 a, b, wide, tall; for (b = 0; b < w->h; b += 4) for (a = 0; a < w->w; a += 4) { wide = w->w - a > 4 ? 4 : w->w - a; tall = w->h - b > 4 ? 4 : w->h - b; sprite(x + (a << 3), y + (b << 3), (wide - 1) << 2 | (tall - 1), TILE_ATTR_FULL(palette, TRUE, FALSE, FALSE, tile)); tile += wide * tall; }
}
static void words_send(const u32 *art, const words_t *w, u16 tile) { DMA_queueDma(DMA_VRAM, (void *)(art + ((u32)w->at << 3)), tile << 5, (u16)(w->w * w->h) << 4, 2); }
static u8 said_who, said_line;
static void speech(s16 vx, s16 vy) {
    s16 x, y; const words_t *w; u16 who = game.talking + MOVERS_ALL - 1; const stander_t *s = &standers[game.talking - 1];
    if (!game.talking) { said_who = 0; return; }
    w = &said[says_first[says_of[person_kind(who) - GUARD]] + s->line]; if (said_who != game.talking || said_line != s->line) { said_who = game.talking; said_line = s->line; words_send(said_tiles, w, T_SAID); }
    person_place(who, &x, &y); x = (x << 4) - vx + 8 - (w->w << 2); y = (y << 4) - vy - 9 - (w->h << 3);
    if (x + (w->w << 3) > 320) x = 320 - (w->w << 3);
    if (x < 0) x = 0;
    if (y < 0) y = 0;
    words(w, T_SAID, x, y, PAL2 + PAL_WRITING);
}
#endif
