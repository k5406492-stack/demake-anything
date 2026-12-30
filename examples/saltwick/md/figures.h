/* Everybody and everything that is not ground. A figure's picture is sent when it is first needed and stays until its place is wanted for another. */
#ifndef FIGURES_H
#define FIGURES_H
#define FIG_SLOTS 40
#define T_FIG (T_GROUND + SLOTS)
#define T_SAID (T_FIG + FIG_SLOTS * 9)
#define T_BAR (T_SAID + SAID_MOST)
#define T_NOTE (T_BAR + 26)
#define T_SIGNS (T_NOTE + 40)
#define T_END (T_SIGNS + 36)
#define PICS (sizeof pics / sizeof *pics)
static u8 fig_of[PICS]; static u16 pic_in[FIG_SLOTS], fig_used[FIG_SLOTS]; static u16 fig_clock; static u16 fig_sent;
static u8 many;                         /* sprites so far. The first is in front */
static u8 fresh[PEOPLE_MOST], was_there[PEOPLE_MOST];          /* how long somebody has been here: they appear little by little */

static void figures_forget(void) { u8 i; memset(fig_of, 0, sizeof fig_of); for (i = 0; i < FIG_SLOTS; i++) { pic_in[i] = NONE; fig_used[i] = 0; } }
static inline void sprite(s16 x, s16 y, u8 size, u16 attr) { if (many < 80 && x > -32 && x < 320 && y > -32 && y < 224) { VDPSprite *v = &vdpSpriteCache[many]; v->y = y + 128; v->size = size; v->link = ++many; v->attribut = attr; v->x = x + 128; } }
static u16 pic_tile(u16 n) {                            /* where this picture is in video memory */
    u8 i, s = fig_of[n]; const pic_t *p;
    if (!s) {
        u16 old = 0, age; for (i = 0; i < FIG_SLOTS; i++) { if (pic_in[i] == NONE) { s = i; old = 1; break; } age = fig_clock - fig_used[i]; if (age > old) { old = age; s = i; } }
        if (!old) return 0;                             /* all of them on the screen at this moment */
        if (pic_in[s] != NONE) fig_of[pic_in[s]] = 0;
        p = &pics[n]; pic_in[s] = n; fig_of[n] = ++s; DMA_queueDma(DMA_VRAM, (void *)(figure_tiles + ((u32)p->at << 3)), (T_FIG + (s - 1) * 9) << 5, (u16)(p->w * p->h) << 4, 2); fig_sent += (u16)(p->w * p->h) << 5;
    }
    fig_used[s - 1] = fig_clock; return T_FIG + (s - 1) * 9;
}
static void picture(u8 sheet, u8 what, u8 frame, u8 flip, s16 x, s16 y, u16 front) {       /* x, y: the figure's cell on the screen */
    const sheet_t *s = &sheets[sheet]; u16 n = s->first[what], t; const pic_t *p; if (n == NONE) return;
    while (frame >= s->many[what]) frame -= s->many[what];
    n = pic_numbers[n + frame]; p = &pics[n]; x += flip ? 16 - p->x - (p->w << 3) : p->x; y += p->y;
    if (x <= -24 || x >= 320 || y <= -24 || y >= 224) return;
    t = pic_tile(n); if (t) sprite(x, y, p->size, TILE_ATTR_FULL(PAL2 + p->palette, front, FALSE, flip, t));
}
static void shadow(s16 x, s16 y) {                      /* the same small picture under everybody */
    static const pic_t *p; static u16 n; u8 s; if (!p) { n = pic_numbers[sheets[F_SHADOW16].first[IDLE]]; p = &pics[n]; }
    s = fig_of[n]; if (!s) { if (!pic_tile(n)) return; s = fig_of[n]; }
    fig_used[s - 1] = fig_clock; sprite(x + p->x, y + p->y, p->size, TILE_ATTR_FULL(PAL2 + p->palette, FALSE, FALSE, FALSE, T_FIG + (s - 1) * 9));
}
static u8 sheet_of(u8 kind) {
    switch (kind) {
    case RAT: return F_RAT; case GOBLIN: return F_GOBLIN; case CRAB: return F_CRAB; case GUARD: return F_GUARD; case KING: return F_KING; case OCTOCAT: return F_OCTOCAT; case GIRL: return F_VILLAGEGIRL; case VILLAGER: return F_VILLAGER;
    case PRIEST: return F_PRIEST; case SCIENTIST: return F_SCIENTIST; case AGENT: return F_AGENT; case SORCERER: return F_SORCERER; case BEACHMAN: return F_BEACHNPC; case CODER: return F_CODER; case CHEST: return F_CHEST;
    case STEEL: return F_ITEM_SWORD2; case AXE: return F_ITEM_AXE; case LEATHER: return F_ITEM_LEATHERARMOR; case MAIL: return F_ITEM_MAILARMOR; case FLASK: return F_ITEM_FLASK; case BURGER: return F_ITEM_BURGER; case POTION: return F_ITEM_FIREPOTION;
    default: return F_ITEM_CAKE;
    }
}
static void one_person(u8 who, s16 vx, s16 vy) {
    walker_t *w; u8 kind = person_kind(who), sheet = sheet_of(kind); s16 x, y;
    if (fresh[who] && (--fresh[who] & 1)) return;
    if (who >= MOVERS_MOST) { person_place(who, &x, &y); x = (x << 4) - vx; y = (y << 4) - vy; picture(sheet, IDLE + 2, standers[who - MOVERS_MOST].frame, 0, x, y, 0); shadow(x, y); return; }
    w = &walkers[who]; x = w->x - vx; y = w->y - vy; if (w->picture > DEATH) return;
    if (kind == HERO) {
        if (!game.shown) return;
        if (w->dying || w->picture == DEATH) { picture(F_DEATH, DEATH, w->frame[DEATH], 0, x, y, 0); return; }
        sheet = game.power || game.hurting ? F_FIRE : F_CLOTHARMOR + game.armor - 1;
        if (game.weapon) picture(F_SWORD1 + game.weapon - 1, w->picture, w->frame[w->picture], w->flip, x, y, 0);
    } else if (w->picture == DEATH && kind != RAT) sheet = F_DEATH;
    picture(sheet, w->picture, w->frame[w->picture], w->flip, x, y, 0);
    if (w->picture != DEATH) shadow(x, y + (kind == RAT ? -2 : kind == HERO ? 0 : 1));
}
static void one_item(const item_t *i, s16 vx, s16 vy) {
    s16 x = (i->gx << 4) - vx, y = (i->gy << 4) - vy;
    if (i->kind == CHEST) { if (i->opening) picture(F_DEATH, DEATH, i->frame, 0, x, y, 0); else picture(F_CHEST, IDLE + 2, 0, 0, x, y, 0); return; }
    if (!item_shown(i)) return;
    if (i->kind != CAKE) picture(F_SPARKS, IDLE, (u8)((u16)((u16)game.tick >> 3) % 6), 0, x, y, 0);
    picture(sheet_of(i->kind), IDLE, i->frame, 0, x, y, 0); shadow(x, y);
}
typedef struct { s16 y; u8 who; } seen_t;
static seen_t seen_[48]; static u8 seen_many;
static void put(s16 y, u8 who) { seen_t *s; u8 k; if (seen_many == 48) return; s = &seen_[seen_many++]; for (k = seen_many - 1; k && s[-1].y < y; k--, s--) *s = s[-1]; s->y = y; s->who = who; }
static void everybody(s16 vx, s16 vy) {                 /* the lower on the screen, the further in front */
    static u8 news; u8 i, k; const u8 *n; s16 x, y; item_t *m; const seen_t *s;
    if (news != near_news) {                            /* somebody came or went */
        news = near_news; for (i = near_all, n = near_; i; i--) { k = *n++; if (!was_there[k]) { was_there[k] = 1; fresh[k] = 40; } was_there[k] |= 2; }
        for (i = 0; i < PEOPLE_MOST; i++) was_there[i] = was_there[i] >> 1;
    }
    seen_many = 0; vx -= 24; vy -= 24;
    for (i = near_movers, n = near_; i; i--) { walker_t *w = &walkers[k = *n++]; if ((u16)(w->x - vx) < 352 && (u16)(w->y - vy) < 256 && w->known) put(w->y, k); }
    for (i = near_all - near_movers; i; i--) { person_place(k = *n++, &x, &y); x <<= 4; y <<= 4; if ((u16)(x - vx) < 352 && (u16)(y - vy) < 256 && standers[k - MOVERS_MOST].known) put(y, k); }
    for (i = 0, m = items; i < items_many; i++, m++) if (m->known) { x = m->gx << 4; y = m->gy << 4; if ((u16)(x - vx) < 352 && (u16)(y - vy) < 256) put(y - 1, 128 + i); }
    vx += 24; vy += 24;
    for (i = seen_many, s = seen_; i; i--, s++) if (s->who >= 128) one_item(&items[s->who - 128], vx, vy); else one_person(s->who, vx, vy);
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
    s16 x, y; const words_t *w; u8 who = game.talking - 1, kind; u16 n;
    if (!game.talking) { said_who = 0; return; }
    kind = person_kind(who); n = says_first[kind <= AGENT ? kind == GUARD ? SAYS_GUARD : kind == KING ? SAYS_KING : kind == OCTOCAT ? SAYS_OCTOCAT : kind == GIRL ? SAYS_VILLAGEGIRL : kind == VILLAGER ? SAYS_VILLAGER : kind == PRIEST ? SAYS_PRIEST : kind == SCIENTIST ? SAYS_SCIENTIST : SAYS_AGENT : kind == SORCERER ? SAYS_SORCERER : kind == BEACHMAN ? SAYS_BEACHNPC : SAYS_CODER] + standers[who - MOVERS_MOST].line;
    w = &said[n]; if (said_who != game.talking || said_line != standers[who - MOVERS_MOST].line) { said_who = game.talking; said_line = standers[who - MOVERS_MOST].line; words_send(said_tiles, w, T_SAID); }
    person_place(who, &x, &y); x = (x << 4) - vx + 8 - (w->w << 2); y = (y << 4) - vy - 9 - (w->h << 3);
    if (x + (w->w << 3) > 320) x = 320 - (w->w << 3);
    if (x < 0) x = 0;
    if (y < 0) y = 0;
    words(w, T_SAID, x, y, PAL2 + PAL_WRITING);
}
#endif
