/* The rules: see rules.h. Names in brackets are the original's functions, so that the two can be read side by side. */
#include "rules.h"
#include "world.h"
#include <string.h>
#if defined(CONSOLE_MD)                 /* the kit has no memmove. Here everything moves towards the front */
static void close_up(void *to, const void *from, u16 n) {
    if (((u32)to | (u32)from | n) & 1) { u8 *t = to; const u8 *f = from; while (n--) *t++ = *f++; }
    else { u16 *t = to; const u16 *f = from; n >>= 1; while (n--) *t++ = *f++; }
}
#define memmove close_up
#endif

game_t game; u8 changed; u32 now;
walker_t known_[KNOWN_MOST + 1]; u16 at_[MOVERS_ALL]; stander_t standers[PEOPLE_ALL - MOVERS_ALL]; item_t items[ITEMS_MOST]; info_t infos[INFOS_MOST]; u8 items_many, infos_many, items_news; static u8 loose; static u32 items_due;       /* loose: something may be nowhere now. items_due: until then no thing changes its picture */
walker_t *near_w[KNOWN_MOST + 1];
u16 near_[KNOWN_MOST + 1 + PEOPLE_ALL - MOVERS_ALL]; u8 near_movers, near_all, near_news; static u8 near_old;      /* near_old: somebody came or went since the list was made */
static void near_list(void);
/* everybody near who can walk, by number */
#define EACH_NEAR(i) if (near_old) near_list(); for (const u16 *n_ = near_, *e_ = near_ + near_movers; n_ < e_ && (i = *n_, 1); n_++)
#define EACH_WALKER(w) if (near_old) near_list(); for (walker_t *const *n_ = near_w, *const *e_ = near_w + near_movers; n_ < e_ && (w = *n_, 1); n_++)
#define ME (&known_[1])
#define T0 1000000UL
_Static_assert(MOVERS == MOVERS_ALL && PEOPLE == PEOPLE_ALL, "rules.h: the lists have another length");

/* ---- numbers that go with a kind of thing */
static const sort_t sorts[15] = {                       /* pictures, then ms: a cell, a picture of a blow, of standing, of walking, between two blows; health; jump at the start of a cell; armour, weapon, angry, down; what it leaves */
    [HERO] = {{5, 5, 5, 4, 4, 4, 2, 2, 2, 6}, 120, 50, 450, 100, 800, 80, 3, 1, 1, 0, 0, {{0}}},
    [RAT] = {{6, 4, 4, 3, 4, 4, 2, 4, 4, 4}, 350, 50, 700, 100, 800, 25, 1, 1, 1, 0, 0, {{FLASK, 40}, {BURGER, 10}, {POTION, 5}}},
    [SKELETON] = {{3, 3, 3, 4, 4, 4, 2, 3, 3, 6}, 350, 100, 800, 100, 1300, 110, 1, 2, 2, 1, 0, {{FLASK, 40}, {MAIL, 10}, {AXE, 20}, {POTION, 5}}},
    [GOBLIN] = {{3, 3, 3, 3, 4, 4, 2, 2, 2, 6}, 150, 60, 600, 100, 700, 90, 2, 2, 1, 1, 0, {{FLASK, 50}, {LEATHER, 20}, {AXE, 10}, {POTION, 5}}},
    [OGRE] = {{3, 3, 3, 6, 5, 6, 2, 2, 2, 6}, 300, 100, 600, 100, 800, 200, 1, 3, 2, 1, 0, {{BURGER, 10}, {FLASK, 50}, {PLATE, 20}, {STAR, 20}, {POTION, 5}}},
    [SPECTRE] = {{8, 6, 6, 4, 8, 4, 2, 8, 2, 6}, 150, 50, 200, 200, 900, 250, 2, 2, 4, 1, 0, {{FLASK, 30}, {RUBY, 40}, {REDSWORD, 30}, {POTION, 5}}},
    [CRAB] = {{7, 8, 8, 6, 6, 6, 4, 4, 7, 6}, 200, 40, 500, 100, 800, 60, 2, 2, 1, 1, 0, {{FLASK, 50}, {AXE, 20}, {LEATHER, 10}, {POTION, 5}}},
    [BAT] = {{5, 5, 5, 5, 5, 5, 5, 5, 5, 6}, 120, 90, 90, 85, 800, 80, 3, 2, 1, 0, 0, {{FLASK, 50}, {AXE, 10}, {POTION, 5}}},
    [EYE] = {{6, 4, 8, 4, 4, 4, 14, 14, 14, 6}, 200, 40, 50, 100, 800, 200, 2, 3, 3, 1, 0, {{FLASK, 50}, {RUBY, 20}, {REDSWORD, 10}, {POTION, 5}}},
    [SNAKE] = {{5, 5, 5, 4, 4, 4, 4, 4, 6, 6}, 200, 40, 250, 100, 800, 150, 2, 3, 2, 1, 0, {{FLASK, 50}, {MAIL, 10}, {STAR, 10}, {POTION, 5}}},
    [SKELETON2] = {{3, 3, 3, 4, 4, 4, 2, 2, 3, 6}, 200, 100, 800, 200, 1300, 200, 2, 3, 3, 1, 0, {{FLASK, 60}, {PLATE, 15}, {BLUESWORD, 15}, {POTION, 5}}},
    [BOSS] = {{6, 5, 6, 3, 4, 4, 4, 4, 4, 6}, 300, 50, 400, 100, 2000, 700, 1, 6, 7, 3, 1, {{GOLDSWORD, 100}}},
    [KNIGHT] = {{5, 5, 5, 4, 4, 4, 2, 2, 2, 6}, 220, 50, 450, 100, 800, 250, 1, 3, 3, 3, 1, {{BURGER, 95}, {POTION, 5}}}};
#define sort_of(who) (&sorts[people[who].kind])
static u8 weapon_rank(u8 kind) { static const u8 rank[7] = {0, 1, 5, 6, 3, 2, 4}; return kind >= STEEL - 1 && kind <= BLUESWORD ? rank[kind - (STEEL - 1)] : 0; }
static u8 armor_rank(u8 kind) { return kind >= LEATHER && kind <= GOLD ? kind - LEATHER + 1 : 0; }
static u8 is_weapon(u8 k) { return k >= STEEL; }
static u8 is_armor(u8 k) { return k >= LEATHER && k <= GOLD; }
u8 person_kind(u16 who) { return people[who].kind; }
void person_place(u16 who, s16 *x, s16 *y) { *x = people[who].x; *y = people[who].y; }
u32 item_id(u16 n) { return n < 10 ? 90UL + n : n < 100 ? 900UL + n : n < 1000 ? 9000UL + n : 90000UL + n; }

/* ---- chance. (Utils.random, Utils.randomInt): the original's number between 0 and 1 is this one's upper half / 65536 */
static u16 chance(u16 many) { u32 x = game.rng; x ^= x << 13; x ^= x >> 17; x ^= x << 5; game.rng = x; return (u16)(((x >> 16) * many) >> 16); }
static s16 between(s16 a, s16 b) { return a + (s16)chance((u16)(b - a + 1)); }

/* ---- the ground. Bit 0 of a byte: somebody stands there, or it is a wall (the client's pathingGrid); the rest is find()'s. The world is 54,000 cells and
   the console has no room for that many. It keeps 96 rows of the open country and 40 of the houses and caves, two rings in which a row's place follows from
   its number, and moves on when a search needs others. Between the last row and the first is one more that is all wall. Cells whose bit is not what the map
   says are written down in odd[] while their row is away, so nothing is ever forgotten. */
enum { HIGH = 16, CLOSED = 32, CLOSED_THERE = 64, DOOR = 128 };
#define SIZE_OUT (ROWS_OUT * INDOORS)
#define SIZE_ALL (SIZE_OUT + ROWS_IN * (MAP_W - INDOORS))
#define ODDS 96
static union { u8 at[SIZE_ALL]; u32 four[SIZE_ALL / 4]; } ground;             /* by fours it goes four times as fast */
static s16 first_row[2]; static struct { s16 y; u8 x; } odd[ODDS]; static u8 odds;
static const s16 rows_in_view[2] = {ROWS_OUT - 1, ROWS_IN - 1};
static u16 cell(s16 x, s16 y) { return (u16)y * MAP_W + (u16)x; }
static u8 on_map(s16 x, s16 y) { return x >= 0 && x < MAP_W && y >= 0 && y < MAP_H; }
static u8 wall(s16 x, s16 y) { return !on_map(x, y) || cells[cell(x, y)] & CLOSED; }
static u8 server_ok(s16 x, s16 y) { return on_map(x, y) && !(cells[cell(x, y)] & CLOSED_THERE); }     /* (isValidPosition) */
static u8 *spot(s16 x, s16 y) {                         /* 0: its row is away */
    if (x < INDOORS) return (u16)(y - first_row[0]) < ROWS_OUT - 1 ? ground.at + row_out[y] + x : 0;
    return (u16)(y - first_row[1]) < ROWS_IN - 1 ? ground.at + row_in[y] + (x - INDOORS) : 0;
}
static void odd_one(s16 x, s16 y, u8 on) {              /* on 2: turn it round */
    u8 i; for (i = 0; i < odds; i++) if (odd[i].x == x && odd[i].y == y) { if (on != (cells[cell(x, y)] >> 5 & 1)) return; odd[i] = odd[--odds]; return; }
    if (on == (cells[cell(x, y)] >> 5 & 1)) return;
    if (odds == ODDS) { game.trouble |= 16; return; }
    odd[odds].x = x; odd[odds++].y = y;
}
static void block(s16 x, s16 y) { u8 *p = spot(x, y); if (p) *p |= 1; else odd_one(x, y, 1); }
static void unblock(s16 x, s16 y) { u8 *p = spot(x, y); if (p) *p &= ~1; else odd_one(x, y, 0); }
static u8 blocked(s16 x, s16 y) { u8 *p = spot(x, y), i; if (p) return *p & 1; for (i = 0; i < odds; i++) if (odd[i].x == x && odd[i].y == y) return !wall(x, y); return wall(x, y); }
#define ROW_OF(half, y, n) u32 *g = (u32 *)(ground.at + ((half) ? row_in[y] : row_out[y])); const u32 *c = (const u32 *)(cells + cell((half) ? INDOORS : 0, y)); u16 n = ((half) ? MAP_W - INDOORS : INDOORS) / 4
static void row_goes(u8 half, s16 y) {
    ROW_OF(half, y, n); u16 i, k; for (i = 0; i < n; i++, g++, c++) if ((*g ^ *c >> 5) & 0x01010101) for (k = 0; k < 4; k++) if ((((const u8 *)g)[k] ^ ((const u8 *)c)[k] >> 5) & 1) {
        if (odds == ODDS) { game.trouble |= 16; return; }
        odd[odds].x = (half ? INDOORS : 0) + i * 4 + k; odd[odds++].y = y;
    }
}
static void row_comes(u8 half, s16 y) {
    ROW_OF(half, y, n); u8 i; while (n--) *g++ = *c++ >> 5 & 0x01010101;
    for (i = 0; i < odds;) if (odd[i].y == y && (odd[i].x >= INDOORS) == half) { *spot(odd[i].x, y) ^= 1; odd[i] = odd[--odds]; } else i++;
}
static void rows_from(u8 half, s16 to) {                /* the rows in memory begin here now */
    s16 many = rows_in_view[half], old = first_row[half], y, last; u8 *g; u16 n;
    if (to < 0) to = 0;
    if (to > MAP_H - many) to = MAP_H - many;
    if (to == old) return;
    for (y = old; y < old + many; y++) if (y < to || y >= to + many) row_goes(half, y);
    first_row[half] = to; for (y = to; y < to + many; y++) if (y < old || y >= old + many) row_comes(half, y);
    last = to ? to - 1 : to + many; g = ground.at + (half ? row_in[last] : row_out[last]); for (n = half ? MAP_W - INDOORS : INDOORS; n; n--) *g++ = 1;
}
static void rows_for(u8 half, s16 a, s16 b) {           /* a search from row a to row b, or the other way: there should be some more on both sides */
    s16 many = rows_in_view[half], room, from = first_row[half]; if (a > b) { room = a; a = b; b = room; }
    room = (many - 1 - (b - a)) >> 1; if (room < 0) { game.trouble |= 32; return; }
    if (room > (half ? 8 : 20)) room = half ? 8 : 20;
    if ((a - room >= from || !from) && (b + room < from + many || from == MAP_H - many)) return;
    rows_from(half, ((a + b) >> 1) - (many >> 1));
}
static void rows_drift(s16 x, s16 y) {                  /* one row a tick towards the middle, so that a search seldom has to move them all at once */
    u8 half = x >= INDOORS; s16 want = y - (rows_in_view[half] >> 1), first = first_row[half]; if (want < 0) want = 0; if (want > MAP_H - rows_in_view[half]) want = MAP_H - rows_in_view[half];
    if (want > first + 3) rows_from(half, first + 1); else if (want < first - 3) rows_from(half, first - 1);
}
static void rows_around(s16 x, s16 y) { u8 half = x >= INDOORS; s16 many = rows_in_view[half]; if (y < first_row[half] + 12 || y > first_row[half] + many - 12) rows_from(half, y - (many >> 1)); }        /* somebody arrives far away. It takes a while, but then the screen is dark */
static void ground_clear(void) { u8 h; s16 y, to; odds = 0; for (h = 0; h < 2; h++) { to = first_row[h]; first_row[h] = to ? to - 1 : 1; for (y = first_row[h]; y < first_row[h] + rows_in_view[h]; y++) row_comes(h, y); rows_from(h, to); } }

/* ---- timers, in the order they go off. The server's own beat of 20 ms is apart */
enum { T_HELLO, T_RESPAWN, T_RETURN, T_BLINK, T_GONE, T_BACK, T_WEAPON, T_ARMOR, T_POWER, T_OVER, T_ALIVE, T_COWARD };
typedef struct { u32 due, seq; u16 n; u8 what, who, left; } alarm_t;
#define ALARMS 128
static alarm_t alarms[ALARMS]; static u8 alarms_many; static u8 third; static u32 clock, seq, beat_due, beat_seq, hurt_due;
static u16 alarm(u8 what, u16 who, u16 n, u8 left, u32 ms) {
    u16 i; u32 due = clock + ms;
    if (alarms_many == ALARMS) { game.trouble |= 1; return 0; }
    for (i = alarms_many++; i && alarms[i - 1].due > due; i--) alarms[i] = alarms[i - 1];
    if (!(u16)++seq) seq++; alarms[i].due = due; alarms[i].seq = seq; alarms[i].what = what; alarms[i].who = who; alarms[i].n = n; alarms[i].left = left; return (u16)seq;
}
static void alarm_off(u16 i) { alarms_many--; memmove(&alarms[i], &alarms[i + 1], (u16)(alarms_many - i) * sizeof(alarm_t)); }
static void alarm_stop(u16 id) { u16 i; if (id) for (i = 0; i < alarms_many; i++) if ((u16)alarms[i].seq == id) { alarm_off(i); return; } }
static void alarm_stop_item(u16 n) { u16 i; for (i = alarms_many; i--;) if ((alarms[i].what == T_BLINK || alarms[i].what == T_GONE) && alarms[i].n == n) alarm_off(i); }

/* ---- what the server sends, a beat's worth at a time */
enum { M_LIST, M_SPAWN, M_ITEM, M_GONE, M_OPEN, M_MOVE, M_ATTACK, M_HEALTH, M_DROP, M_DAMAGE, M_KILL, M_DESTROY, M_BLINK };
typedef struct { u16 a, n, y; u8 what, x, b, none; } message_t;
#define MESSAGES 128
static message_t box[2][MESSAGES]; static u8 filling, full[2];
static message_t *send(u8 what) { message_t *m; if (full[filling] == MESSAGES) { game.trouble |= 2; full[filling]--; } m = &box[filling][full[filling]++]; m->what = what; return m; }
typedef struct { u8 people[(PEOPLE + 7) / 8], many; u16 items[ITEMS_MOST]; } list_t;
static list_t lists[2]; static u8 next_list;

/* ================ the server ================ */
typedef struct { s16 hp; u16 y, home_y, return_id; u8 x, home_x, group, in_world : 1, target : 1, hates : 1, hated : 1, attacks : 1, turn : 3; } being_t;         /* attacks: is among the player's attackers. hates: has the player on its list. hated: is on the player's list of those who do (haters) */
static being_t beings[MOVERS];                     /* the player's own is beings[PLAYER] */
#define HIM (&beings[PLAYER])
static s16 most_hp; static u8 weapon_level, armor_level, last_place, regen_count; static u16 item_count; static u8 attackers;       /* attackers: how many have .attacks */
static u8 attack_set[(MOVERS_ALL + 7) / 8], hurt_set[(MOVERS_ALL + 7) / 8];     /* who attacks, and who may have lost health: a bit each, so that nobody has to ask all 240 */
#define PUT_IN(set, i) set[(i) >> 3] |= (u8)(1 << ((i) & 7))
#define TAKE_OUT(set, i) set[(i) >> 3] &= (u8)~(1 << ((i) & 7))
#define EACH_IN(set, i) for (u16 a_ = 0; a_ < sizeof set; a_++) if (set[a_]) for (i = a_ << 3; i < (a_ << 3) + 8; i++) if (set[a_] >> (i & 7) & 1)
typedef struct { u16 people, item; u8 group; } coming_t;                    /* (incoming) */
#define COMINGS 48
static coming_t comings[COMINGS]; static u8 comings_many;
static struct { u8 many, all_back, size; } guards[GUARDED];

#define NOWHERE 255
#define NO_PICTURE 255
static u8 group_of(s16 x, s16 y) { u16 a = (u16)(x - 1), b = (u16)(y - 1); if (a >= 168 || b >= GROUPS_DOWN * 12) return NOWHERE; return (u8)(a / 28 * GROUPS_DOWN + b / 12); }
static u8 seen_from(u8 group, u8 by) { return group != NOWHERE && by != NOWHERE && sees[by][group >> 3] >> (group & 7) & 1; }
static u8 heard(u8 group) { return HIM->in_world && seen_from(group, HIM->group); }        /* does a message to this group's neighbours reach the player? */
static void coming(u16 who, u16 item, u8 group) { if (comings_many == COMINGS) { game.trouble |= 4; return; } comings[comings_many].people = who; comings[comings_many].item = item; comings[comings_many++].group = group; }
static void join(u16 who) { being_t *b = &beings[who]; u8 g = group_of(b->x, b->y); if (b->group == NOWHERE || b->group != g) { coming(who, 0, g); b->group = g; } }        /* (handleEntityGroupMembership) */
static u8 join_player(void) { u8 g = group_of(HIM->x, HIM->y); if (HIM->group != NOWHERE && HIM->group == g) return 0; HIM->group = g; return 1; }
static void move_to_cell(u16 who, s16 x, s16 y) { beings[who].x = x; beings[who].y = y; join(who); }
static void place_next_to(u8 x, u16 y, s16 *px, s16 *py) {                                 /* (findPositionNextTo) */
    u16 r; do { r = chance(4); *px = x - (r == 2) + (r == 3); *py = y - (r == 0) + (r == 1); } while (!server_ok(*px, *py));
}
static void spawn(u16 who) { message_t *m = send(M_SPAWN); m->a = who; if (who < MOVERS) { being_t *b = &beings[who]; m->x = b->x; m->y = b->y; m->b = b->turn | b->target << 7; } else { m->x = people[who].x; m->y = people[who].y; m->b = 0; } }
static void item_message(u8 what, const item_t *i) { message_t *m = send(what); m->n = i->number; m->a = i->kind; m->x = i->x; m->y = i->y; }
static item_t *item_by(u16 n) {                         /* they are in the order of their numbers, and mostly asked for one after the other */
    static u8 next; u8 a = 0, b = items_many, m; if (next < b && items[next].number == n) return &items[next++];
    while (a < b) { m = (u8)((a + b) >> 1); if (items[m].number == n) { next = m + 1; return &items[m]; } if (items[m].number < n) a = m + 1; else b = m; }
    return 0;
}
static u8 standing_group(u16 who) { return group_of(people[who].x, people[who].y); }

/* (pushRelevantEntityListTo): everybody and everything around the player now, by number */
static void send_list(void) {
    list_t *l = &lists[next_list]; message_t *m; u16 i, g;
    memset(l, 0, sizeof *l);
    static const u8 bits[8] = {1, 2, 4, 8, 16, 32, 64, 128}; const u8 *mine = HIM->group == NOWHERE ? 0 : sees[HIM->group]; const being_t *b = beings; u8 *to = l->people;
    if (mine) for (i = 0; i < MOVERS; i++, b++) { u8 at = b->group; if (at != NOWHERE && mine[at >> 3] & bits[at & 7]) to[i >> 3] |= bits[i & 7]; }
    l->people[PLAYER >> 3] &= (u8)~(1 << (PLAYER & 7));
    for (i = MOVERS; i < PEOPLE; i++) { g = standing_group(i); if (seen_from(g, HIM->group)) l->people[i >> 3] |= 1 << (i & 7); }
    for (i = 0; i < items_many; i++) if (items[i].in_world && seen_from(items[i].group, HIM->group)) l->items[l->many++] = items[i].number;
    m = send(M_LIST); m->a = next_list; next_list ^= 1;
}

/* items */
static void item_enter(item_t *i) { u8 g = group_of(i->x, i->y); i->in_world = 1; i->group = g; if (i->kind == CHEST || i->stays || i->from_chest) coming(NOBODY, i->number, g); }
static item_t *item_make(u8 kind, u8 x, u16 y) {
    item_t *i; if (items_many == ITEMS_MOST) { game.trouble |= 8; items_many--; }
    i = &items[items_many++]; memset(i, 0, sizeof *i); i->number = item_count++; i->kind = kind; i->x = x; i->y = y; loose = 1; return i;
}
static void item_leaves_later(item_t *i) { alarm(T_BLINK, 0, i->number, 0, 10000); }        /* (handleItemDespawn) */
static void item_remove(item_t *i) { alarm_stop_item(i->number); if (i->stays) alarm(T_BACK, 0, i->number, 0, 30000); i->in_world = 0; i->group = NOWHERE; loose = 1; }

/* mobs */
static void forget(u16 who, u16 wait) { being_t *b = &beings[who]; b->hates = 0; b->target = 0; b->return_id = alarm(T_RETURN, who, 0, 0, wait); }      /* (forgetPlayer, returnToSpawningPosition) */
static void place_in_area(u16 who) {                     /* (_getRandomPositionInsideArea) */
    const area_t *a = &areas[people[who].area]; being_t *b = &beings[who]; s16 x, y;
    do { x = a->x + (s16)chance(a->w + 1); y = a->y + (s16)chance(a->h + 1); } while (!server_ok(x, y));
    b->x = x; b->y = y;
}
static void choose_target(u16 who) {                     /* (chooseMobTarget) */
    being_t *b = &beings[who]; s16 x, y; message_t *m;
    if (!b->hates || !HIM->in_world || b->attacks) return;
    b->attacks = 1; PUT_IN(attack_set, who); attackers++; b->target = 1;
    if (heard(b->group)) { m = send(M_ATTACK); m->a = who; }
    place_next_to(HIM->x, HIM->y, &x, &y); move_to_cell(who, x, y);
}
static void hate(u16 who) {                              /* (handleMobHate) */
    being_t *b = &beings[who]; if (!b->in_world || !HIM->in_world) return;
    b->hates = b->hated = 1; alarm_stop(b->return_id); b->return_id = 0;
    if (b->hp > 0) choose_target(who);
}
static u8 guarded_by(u16 who) { u16 i; const person_t *p = &people[who]; if (p->how == 2) for (i = 0; i < GUARDED; i++) if (p->x >= guarded[i].x && p->y >= guarded[i].y && p->x < guarded[i].x + guarded[i].w && p->y < guarded[i].y + guarded[i].h) return (u8)i; return GUARDED; }
static void mob_remove(u16 who) {                        /* (removeEntity, Mob.destroy, handleRespawn) */
    being_t *b = &beings[who]; u8 g;
    if (b->hates) b->hated = 0;
    b->in_world = 0; if (b->attacks) { attackers--; TAKE_OUT(attack_set, who); } TAKE_OUT(hurt_set, who); b->attacks = 0; b->hates = 0; b->target = 0; b->hp = sort_of(who)->hp; b->x = b->home_x; b->y = b->home_y;
    g = guarded_by(who);
    if (g != GUARDED && !--guards[g].many && guards[g].all_back) {           /* (handleEmptyChestArea) */
        item_t *i = item_make(CHEST, guarded[g].tx, guarded[g].ty); i->holds[0] = guarded[g].holds[0]; i->holds[1] = guarded[g].holds[1]; guards[g].all_back = 0; item_enter(i); item_leaves_later(i);
    }
    alarm(T_RESPAWN, who, 0, 0, 30000); b->group = NOWHERE;
}
static void guard_back(u16 who) { u8 g = guarded_by(who); if (g != GUARDED && ++guards[g].many == guards[g].size) guards[g].all_back = 1; }

static u16 damage(u8 weapon, u8 armor) { s16 d = (s16)(weapon * between(5, 10)); d -= (s16)(armor * between(1, 3)); return d <= 0 ? between(0, 3) : d; }     /* (Formulas.dmg) */
static void send_health(u8 regen) { message_t *m = send(M_HEALTH); m->n = (u16)HIM->hp; m->a = regen; }
static void heal(being_t *b, s16 most, s16 by) { if (b->hp < most) b->hp = b->hp + by <= most ? b->hp + by : most; }

/* what the client asks for */
static void vanish(void) {                              /* (handlePlayerVanish) */
    u16 i; if (attackers) EACH_IN(attack_set, i) { beings[i].attacks = 0; TAKE_OUT(attack_set, i); attackers--; forget(i, 1000); }
    join_player();
}
static void server_follow(void) {                       /* (move_callback) */
    u16 i; s16 x, y, a, b; being_t *m; if (!attackers) return;
    EACH_IN(attack_set, i) {
        m = &beings[i]; if (!m->target) continue;
        place_next_to(HIM->x, HIM->y, &x, &y); a = x - m->home_x; b = y - (s16)m->home_y; if (a < 0) a = -a; if (b < 0) b = -b;
        if ((a > b ? a : b) > 50) { m->target = 0; forget(i, 1); m->attacks = 0; TAKE_OUT(attack_set, i); attackers--; } else move_to_cell(i, x, y);
    }
}
static void server_move(s16 x, s16 y) { if (!server_ok(x, y)) return; HIM->x = x; HIM->y = y; server_follow(); }
static void server_loot_move(s16 x, s16 y, const item_t *i) { HIM->x = x; HIM->y = y; if (i->in_world) server_follow(); }
static void server_zone(void) { if (join_player()) send_list(); }
static void server_hit(u16 who) {
    being_t *b; const sort_t *s; u16 d; message_t *m; u8 k, v, p; item_t *i;
    if (who >= MOVERS) { if (who < AN_ITEM || items[who - AN_ITEM].in_world) { chance(6); chance(3); } return; }              /* somebody the player should not hit, or a chest: the original works out a number that is no number. Not for a chest that has just been opened */
    b = &beings[who]; if (!b->in_world) return;
    s = sort_of(who); d = damage(weapon_level, s->armor); if (!d) return;
    b->hp -= d; PUT_IN(hurt_set, who); hate(who); m = send(M_DAMAGE); m->a = who; m->n = d;
    if (b->hp > 0) return;
    v = chance(100); p = 0; i = 0;                      /* (getDroppedItem) */
    for (k = 0; k < 5 && s->drops[k].kind; k++) { p += s->drops[k].percent; if (v <= p) { i = item_make(s->drops[k].kind, b->x, b->y); item_enter(i); break; } }
    m = send(M_KILL); m->a = people[who].kind; if (heard(b->group)) { m = send(M_GONE); m->a = who; }
    if (i) { if (heard(b->group)) { item_message(M_DROP, i); box[filling][full[filling] - 1].b = who; } item_leaves_later(i); }
    mob_remove(who);
}
static void server_hurt(u16 who) {
    u16 i; if (!beings[who].in_world || HIM->hp <= 0) return;
    HIM->hp -= damage(sort_of(who)->weapon, armor_level); send_health(0);
    if (HIM->hp > 0) return;
    vanish(); if (heard(HIM->group)) send(M_GONE)->a = PLAYER;
    HIM->in_world = 0;                        /* (removeEntity, Player.destroy): all who hated the player forget, those who attacked for the second time */
    for (i = 0; i < MOVERS; i++) if (beings[i].hated) { beings[i].hated = 0; forget(i, 4000); }
    HIM->group = NOWHERE;
}

/* ================ the screen ================ */
static u8 saved_weapon, saved_armor, waiting_health; static s16 new_health;     /* (storage.data.player); a message the server sends at once, not with the next beat */
static u32 seen_at;                                     /* (game.currentTime): the time of the last picture. Messages between two pictures use it */
static u32 idle_at;                                     /* (playerAggroTimer) */
static struct { s16 from, to, qx[4], qy[4]; u32 at; u8 turn, on, moving, many; } slide;       /* (currentZoning, zoningQueue) */
static u8 pad_dir, aside, to_loot, on_high, my_frames[10];        /* aside: (adjacentTiles). to_loot: (isLootMoving) */
static u8 wanted, greeted, played, talker;              /* wanted: the weapon last picked up. greeted: the server has met the player */
static s16 my_hp, info_x, info_y;
static struct { u16 who; s16 x, y; } dead_at;           /* (deathpositions): of the last one. What it leaves comes with the same post */

static void won(u8 id) { if (game.won >> id & 1) return; game.won |= 1UL << id; game.new_won = id; game.sound |= S_WON; changed = 1; }
static void say(u8 note) { game.note = note; game.notes++; }

static void place(u16 who, s16 *x, s16 *y) { if (who < MOVERS) { *x = W(who)->gx; *y = W(who)->gy; } else if (who >= AN_ITEM) { *x = items[who - AN_ITEM].gx; *y = items[who - AN_ITEM].gy; } else { *x = people[who].x; *y = people[who].y; } }
static s16 gap(s16 a, s16 b) { return a > b ? a - b : b - a; }
static s16 distance(u16 a, u16 b) { s16 ax, ay, bx, by; place(a, &ax, &ay); place(b, &bx, &by); ax = gap(ax, bx); ay = gap(ay, by); return ax > ay ? ax : ay; }       /* (getDistanceToEntity) */
static u8 beside(u16 a, u16 b) { s16 ax, ay, bx, by; place(a, &ax, &ay); place(b, &bx, &by); return gap(ax, bx) + gap(ay, by) <= 1; }                         /* (isAdjacentNonDiagonal) */
static u8 on_screen(s16 x, s16 y) { s16 a = game.cam_x >> 4, b = game.cam_y >> 4; return y >= b && y < b + 14 && x >= a && x < a + 30; }

/* where somebody is listed (entityGrid, pathingGrid) */
static void unlist(walker_t *w) {
    u16 c = cell(w->gx, w->gy); u16 i; for (i = 0; i < 4; i++) if (w->marks[i] == c) w->marks[i] = 0;
    unblock(w->gx, w->gy);
    if (w->nx >= 0) { c = cell(w->nx, w->ny); for (i = 0; i < 4; i++) if (w->marks[i] == c) w->marks[i] = 0; unblock(w->nx, w->ny); }
}
static void mark(walker_t *w, u16 c) { u16 i; for (i = 0; i < 4; i++) if (w->marks[i] == c) return; for (i = 0; i < 4; i++) if (!w->marks[i]) { w->marks[i] = c; return; } game.trouble |= 16; }
static void list_one(walker_t *w) { u16 c = cell(w->gx, w->gy); mark(w, c); if (w != ME) block(w->gx, w->gy); }          /* (registerEntityPosition) */
static void list_both(walker_t *w) {                    /* (registerEntityDualPosition) */
    u16 c; mark(w, cell(w->gx, w->gy)); if (w->nx < 0) return;
    c = cell(w->nx, w->ny); mark(w, c); if (w != ME) block(w->nx, w->ny);
}
static u8 listed_at(const walker_t *w, u16 c) { return w->known && (w->marks[0] == c || w->marks[1] == c || w->marks[2] == c || w->marks[3] == c); }
static u16 who_at(s16 x, s16 y) {                        /* (getEntityAt), without things that can be picked up: of several the one with the lowest number */
    u16 c; u16 i, best = NOBODY; walker_t *w; if (!on_map(x, y)) return NOBODY;
    c = cell(x, y); EACH_WALKER(w) if (listed_at(w, c)) { best = w->who; break; }
    for (i = MOVERS; i < PEOPLE; i++) if (standers[i - MOVERS].known && people[i].x == x && (s16)people[i].y == y) { if (best == NOBODY || people[i].id < people[best].id) best = i; break; }
    for (i = 0; i < items_many; i++) if (items[i].known && items[i].kind == CHEST && items[i].gx == x && items[i].gy == y && (best == NOBODY || item_id(items[i].number) < people[best].id)) return AN_ITEM + i;
    return best;
}
static item_t *item_at(s16 x, s16 y) {                  /* (getItemAt): the last of those to eat or drink, or else the first */
    u16 i, k; item_t *first = 0, *last = 0;
    for (i = 0; i < items_many; i++) if (items[i].known && items[i].gx == x && items[i].gy == y && (k = items[i].kind) != CHEST) { if (k >= FLASK && k <= CAKE) last = &items[i]; else if (!first) first = &items[i]; }
    return last ? last : first;
}

/* ---- pictures (Animation). Each remembers where it was when it is shown again */
static u8 frames_of(const walker_t *w, u8 picture) { return w == ME ? my_frames[picture] : w->sort->frames[picture]; }
static u8 power_frames(u16 i) { return game.power && !ME->dying ? i == IDLE ? 5 : i == WALK + 1 ? 8 : sorts[HERO].frames[i] : sorts[HERO].frames[i]; }   /* the original's fire fox has a few more pictures */
static void new_pictures(walker_t *w) {                 /* (setSprite): fresh pictures, but the old one plays on until another is asked for */
    u16 i; for (i = 0; i < 10; i++) if (i != w->picture) { w->frame[i] = 0; w->last[i] = 0; }
    w->orphan = 1; if (w == ME) { hurt_due = 0; for (i = 0; i < 10; i++) if (i != w->picture) my_frames[i] = power_frames(i); }
}
static void show(walker_t *w, u8 picture, u16 speed, u8 count) {                           /* (animate, setAnimation) */
    if (w->picture == DEATH) return;
    w->flip = 0;
    if (picture != DEATH) { picture += w->turn == TURN_UP ? 1 : w->turn == TURN_DOWN ? 2 : 0; w->flip = w->turn == TURN_LEFT; }
    if (w->picture == picture) return;
    if (w->orphan && w->picture < 10) { w->frame[w->picture] = 0; w->last[w->picture] = 0; if (w == ME) my_frames[w->picture] = power_frames(w->picture); }
    w->orphan = 0;
    w->picture = picture; if (picture < WALK) { w->frame[picture] = 0; w->last[picture] = 0; }
    w->speed = speed; w->count = count; w->due = 0;
}
static void idle(walker_t *w) { if (w->sort->down && w->target == NOBODY) w->turn = TURN_DOWN; show(w, IDLE, w->sort->idle, 0); }
static void turn_to(walker_t *w, u8 turn) { w->turn = turn; idle(w); }
static void leaves(u16 who);
static void play(walker_t *w, u16 who) {                 /* (update, tick) */
    u8 p = w->picture, f;
    if (p < WALK && !w->last[p]) w->last[p] = now;
    if (now - w->last[p] <= w->speed) { w->due = w->last[p] + w->speed; return; }
    w->last[p] = now; w->due = now + w->speed; f = w->frame[p] + 1; if (f >= frames_of(w, p)) f = 0;
    w->frame[p] = f;
    if (w->count && !f) {                                 /* attacks and deaths end after one time */
        w->count = 0; if (p != DEATH) { idle(w); return; }
        leaves(who);
        if (w == ME) { u16 i; for (i = alarms_many; i--;) if (alarms[i].what >= T_WEAPON && alarms[i].what <= T_POWER) alarm_off(i); hurt_due = 0; alarm(T_OVER, 0, 0, 0, 1000); }
    }
}

/* ---- the way there (AStar). The original looks through a list for the best cell so far, and of equals takes the one that went in first. On a
   grid the best is always one of two values, so two queues give the same order without looking. */
typedef struct node_ { struct node_ *next; u8 *at; u8 x, y; } node_t;          /* a cell to look at. at: in the ground. y: from the first row there */
#define NODES 400
static node_t nodes[NODES]; static u8 stamp; static u16 sweep, swept;
/* Old marks are wiped a piece at a time, before their number comes round again after 31 searches: 140 fours of cells for each search. Ticks do some
   of it ahead, for at most four searches, because several often fall on the same tick. 31 x 140 less those 560 is still more than the whole ground. */
static void wipe(u16 n) { u32 *g = &ground.four[sweep]; for (; n; n--) { *g++ &= 0x01010101; if (++sweep == SIZE_ALL / 4) { sweep = 0; g = ground.four; } } }
_Static_assert(31 * 140 - 560 > SIZE_ALL / 4, "wipe more");
#if !defined(CONSOLE_MD)
u32 rows_missed;                                        /* the PC counts how often even that was not enough */
#endif
static u8 found[256];                                   /* the steps, from the first */
static const s8 step_x[4] = {0, 1, 0, -1}, step_y[4] = {-1, 0, 1, 0};
static u16 find_level;
#define ABOVE(p) ((p) - jump < low ? (p) - jump + size : (p) - jump)
#define BELOW(p) ((p) + jump >= high ? (p) + jump - size : (p) + jump)
/* A way that never turns back. The search below takes, of all the shortest ways, the one that comes first when the four directions are put in the order
   up, right, down, left; so where there is one without a detour, this goes straight to it: the first direction as long as it can, else the second, and
   back a step from where neither goes on. It looks at a dozen cells instead of all of them in between. 0: there is no such way. */
static u16 straight_here(s16 sx, s16 sy, s16 ex, s16 ey) {
    u8 *p = spot(sx, sy), *q, *low, *high, half = sx >= INDOORS, d1, d2, d, mark_, *f = found; u16 a, b; s16 jump, size;
    q = spot(ex, ey); if (!p || !q || *q & 1) return 0;
    d1 = ey < sy ? 0 : ex > sx ? 1 : ey > sy ? 2 : 3; d2 = ex < sx ? 3 : ey > sy ? 2 : 1; a = d1 & 1 ? gap(sx, ex) : gap(sy, ey); b = d1 == d2 ? 0 : d2 & 1 ? gap(sx, ex) : gap(sy, ey); if (a + b > 250) return 0;
    low = ground.at + (half ? SIZE_OUT : 0); size = half ? SIZE_ALL - SIZE_OUT : SIZE_OUT; high = low + size; jump = half ? MAP_W - INDOORS : INDOORS; mark_ = 0;
#define NEXT(d) ((d) == 0 ? ABOVE(p) : (d) == 1 ? p + 1 : (d) == 2 ? BELOW(p) : p - 1)
    while (a | b) {
        if (a) { q = NEXT(d1); if (!(*q & 1) && !(mark_ && (*q & 0xF8) == mark_)) { p = q; *f++ = d1; a--; continue; } }
        if (b) { q = NEXT(d2); if (!(*q & 1) && !(mark_ && (*q & 0xF8) == mark_)) { p = q; *f++ = d2; b--; continue; } }
        if (f == found) return 0;
        if (!mark_) { if (swept < 140) { wipe(140 - swept); swept = 0; } else swept -= 140; if (++stamp == 32) stamp = 1; mark_ = stamp << 3; }
        *p = (*p & 7) | mark_; d = *--f; p = d == 0 ? BELOW(p) : d == 1 ? p - 1 : d == 2 ? ABOVE(p) : p + 1; if (d == d1) a++; else b++;
    }
    return (u16)(f - found) + 1;
}
static u16 find_here(s16 sx, s16 sy, s16 ex, s16 ey, u16 most) {
    node_t *head, *tail, *late = 0, *late_tail = 0, *spare = 0, *fresh = nodes, *n_; u16 n, level; u8 *at, *end_at, *start_at, *low, *high, x, y, mark_, to_x = ex, to_y, half = sx >= INDOORS; s16 jump, size;
    end_at = spot(ex, ey); start_at = spot(sx, sy); if (!end_at || !start_at || *end_at & 1) return 0;
    low = ground.at + (half ? SIZE_OUT : 0); size = half ? SIZE_ALL - SIZE_OUT : SIZE_OUT; high = low + size; jump = half ? MAP_W - INDOORS : INDOORS;
    if (gap(sx, ex) + gap(sy, ey) > 1 && *ABOVE(end_at) & end_at[1] & *BELOW(end_at) & end_at[-1] & 1) return 0;            /* somebody stands on every side of it, and none of them is where the way begins: the same */
    if (swept < 140) { wipe(140 - swept); swept = 0; } else swept -= 140;
    if (++stamp == 32) stamp = 1;
    mark_ = stamp << 3; to_y = ey - first_row[half];
    find_level = level = gap(sx, ex) + gap(sy, ey); head = tail = fresh++; head->next = 0; head->at = start_at; head->x = sx; head->y = sy - first_row[half];          /* spare: those used before, in a chain. fresh: from here on nobody was used */
#define LOOK_AT(d, where, X, Y, nearer) { \
        u8 *to = where, is = *to; \
        if (!(is & 1) && (is & 0xF8) != mark_) { \
            *to = mark_ | (d) << 1; n_ = spare; if (n_) spare = n_->next; else if (fresh < nodes + NODES) n_ = fresh++; else { game.trouble |= 32; return 0; } \
            n_->next = 0; n_->at = to; n_->x = (X); n_->y = (Y); \
            if (nearer) { if (head) tail->next = n_; else head = n_; tail = n_; } else { if (late) late_tail->next = n_; else late = n_; late_tail = n_; } \
        } }
    for (;;) {
        if (!head) { if (!late) return 0; head = late; tail = late_tail; late = late_tail = 0; level += 2; find_level = level; if (level > most) return 0; }
        n_ = head; head = n_->next; at = n_->at; x = n_->x; y = n_->y; n_->next = spare; spare = n_;
        if (at == end_at) break;
        LOOK_AT(0, ABOVE(at), x, y - 1, y > to_y) LOOK_AT(1, at + 1, x + 1, y, x < to_x) LOOK_AT(2, BELOW(at), x, y + 1, y < to_y) LOOK_AT(3, at - 1, x - 1, y, x > to_x)
    }
    for (n = 0; at != start_at; n++) { u8 d; if (n == 255) { game.trouble |= 64; return 0; } d = *at >> 1 & 3; found[255 - n] = d; if (d == 0) at = BELOW(at); else if (d == 1) at--; else if (d == 2) at = ABOVE(at); else at++; }
    memmove(found, found + 256 - n, n); return n + 1;
}
static u8 end_seen(u8 half, s16 y) {                    /* did the last search look at a cell of this row? */
    const u8 *g = spot(half ? INDOORS : 0, y); u16 n = half ? MAP_W - INDOORS : INDOORS; u8 m = stamp << 3; if (!g) return 0;
    for (; n; n--) if ((*g++ & 0xF8) == m) return 1;
    return 0;
}
/* Returns how many cells the way has, with both ends, or 0. most: give up on ways of more steps than this. When it comes to the first or the last row
   that is in memory, the memory moves on that way and it looks once more. */
static u16 find(s16 sx, s16 sy, s16 ex, s16 ey, u16 most) {
    u8 half = sx >= INDOORS, was = stamp, up, down; s16 many = rows_in_view[half], first; u16 n;
    if (sx == ex && sy == ey) return 1;
    n = piece_of[cell(sx, sy)]; first = piece_of[cell(ex, ey)]; if ((n && first && n != (u16)first) || half != (ex >= INDOORS)) return 0;       /* another piece of ground: the original looks everywhere, and finds nothing */
    if (gap(sx, ex) + gap(sy, ey) > most) return 0;
    rows_for(half, sy, ey); n = straight_here(sx, sy, ex, ey); if (n) return n;
    was = stamp; n = find_here(sx, sy, ex, ey, most); if (stamp == was || find_level < (half ? 8 : 12)) return n;
    first = first_row[half]; up = first && end_seen(half, first); down = first < MAP_H - many && end_seen(half, first + many - 1); if (!up && !down) return n;
    rows_from(half, up && down ? ((sy + ey) >> 1) - (many >> 1) : up ? (sy > ey ? sy : ey) + 2 - many : (sy < ey ? sy : ey) - 1);
    n = find_here(sx, sy, ex, ey, most);
#if !defined(CONSOLE_MD)
    first = first_row[half]; if ((first && end_seen(half, first)) || (first < MAP_H - many && end_seen(half, first + many - 1))) rows_missed++;
#endif
    return n;
}
static void step_aside(u16 who, u8 back) {               /* (applyIgnoreList_). What it puts back is a 1, whatever was there before */
    s16 x, y; if (who == NOBODY) return;
    if (who < MOVERS && W(who)->moving) { x = W(who)->nx; y = W(who)->ny; } else place(who, &x, &y);
    if (x >= 0 && y >= 0) { if (back) block(x, y); else unblock(x, y); }
}
static u16 way_to(u16 who, s16 x, s16 y, u16 aim, u8 others, u16 most) {                     /* (findPath) */
    walker_t *w = W(who), *o; u8 back; u16 n = 0;
    if (wall(x, y)) return 0;
    for (back = 0; back < 2; back++) {
        step_aside(who, back); step_aside(aim, back); if (others) { EACH_WALKER(o) if (o->on_player) { s16 x_ = o->moving ? o->nx : o->gx, y_ = o->moving ? o->ny : o->gy; if (x_ >= 0 && y_ >= 0) { if (back) block(x_, y_); else unblock(x_, y_); } } }
        if (!back) n = find(w->gx, w->gy, x, y, most);
    }
    return n;
}
static u16 ask_way(u16 who, s16 x, s16 y) {              /* (onRequestPath) */
    walker_t *w = W(who); u16 aim = w->target;
    if (who != PLAYER && aim == NOBODY) aim = w->was_target;
    return way_to(who, x, y, aim, who != PLAYER && aim != NOBODY, 65535);
}

/* ---- walking (Character) */
static void next_step(u16 who);
static void no_target(u16 who) { W(who)->target = NOBODY; if (who != PLAYER) W(who)->on_player = 0; }                    /* (removeTarget) */
static void disengage(u16 who) { W(who)->attacking = W(who)->following = 0; if (W(who)->target != NOBODY) no_target(who); }
static void set_target(u16 who, u16 t) { walker_t *w = W(who); if (w->target == t) return; if (w->target != NOBODY) no_target(who); w->waiting = 0; w->target = t; }
static void follow_path(u16 who, u16 n) {                /* n: how many cells found[] goes through */
    walker_t *w = W(who); u16 i; u8 *p = W(who)->path; s16 x, y;
    if (n < 2) return;
    if (w->following) n--;
    if (n > 256) { game.trouble |= 64; n = 256; }
    w->moving = 1; w->step = 0; w->steps = n - 1; w->px = w->gx; w->py = w->gy;
    for (i = 0; i < w->steps; i++) { if (!(i & 3)) p[i >> 2] = 0; p[i >> 2] |= found[i] << ((i & 3) << 1); }
    if (who == PLAYER) {                                /* (onStartPathing) */
        for (i = 0, x = w->gx, y = w->gy; i < w->steps; i++) { x += step_x[found[i]]; y += step_y[found[i]]; }
        if (to_loot) to_loot = 0; else if (!w->attacking) server_move(x, y);
    }
    next_step(who);
}
static void move_to(u16 who, s16 x, s16 y) {
    walker_t *w = W(who); if (who == PLAYER) aside = 0;
    if (w->moving) { w->to_x = x; w->to_y = y; w->renewed = 1; } else follow_path(who, ask_way(who, x, y));
}
static void go(u16 who, s16 x, s16 y) { walker_t *w = W(who); if (w->attacking) disengage(who); else if (w->following) { w->following = 0; w->target = NOBODY; } move_to(who, x, y); }
static void follow(u16 who, u16 t) { s16 x, y; W(who)->following = 1; place(t, &x, &y); move_to(who, x, y); }
static void attack_link(u16 who, u16 t) {                 /* (createAttackLink, engage) */
    if (W(who)->target != NOBODY) no_target(who);
    W(who)->attacking = 1; set_target(who, t); follow(who, t); if (who != PLAYER) W(who)->on_player = 1;
}
static u8 turn_towards(u16 who, u16 t) { s16 ax, ay, bx, by; place(who, &ax, &ay); place(t, &bx, &by); return ax < bx ? TURN_RIGHT : ax > bx ? TURN_LEFT : ay > by ? TURN_UP : TURN_DOWN; }
static void look(u16 who) { if (W(who)->target != NOBODY) turn_to(W(who), turn_towards(who, W(who)->target)); }
static void hit(u16 who) { show(W(who), ATTACK_, W(who)->sort->attack, 1); }

static void anger(void) {                               /* (checkAggro) */
    walker_t *w; s16 x = ME->gx, y = ME->gy, d;
    EACH_WALKER(w) {
        if (w->on_player || w->attacking || !(d = w->sort->angry)) continue;
        if (gap(w->gx, x) > d || gap(w->gy, y) > d || w->waiting || !w->known || w == ME) continue;
        hate(w->who); w->waiting = 1;
    }
}
static void slide_drop(void) { u16 i; slide.many--; for (i = 0; i < slide.many; i++) { slide.qx[i] = slide.qx[i + 1]; slide.qy[i] = slide.qy[i + 1]; } }
static void hush(void) { u16 i; for (i = 0; i < PEOPLE - MOVERS; i++) standers[i].said = 0; }                /* (bubbleManager.clean) */
static void focus(void) { game.cam_x = (ME->gx - 1) / 28 * 448; game.cam_y = (ME->gy - 1) / 12 * 192; }           /* (focusEntity) */
static void slide_next(void) {                          /* (startZoningFrom) */
    s16 a, b;
    while (slide.many) {
        a = slide.qx[0] - (game.cam_x >> 4); b = slide.qy[0] - (game.cam_y >> 4); slide.turn = a == 0 ? TURN_LEFT : b == 0 ? TURN_UP : a == 29 ? TURN_RIGHT : b == 13 ? TURN_DOWN : 0;
        if (slide.turn) { slide.on = 1; slide.moving = 0; hush(); server_zone(); return; }
        slide_drop();                                   /* repaired: the original waits for ever for a slide that goes nowhere */
    }
}
static void slide_ask(s16 x, s16 y) { if (slide.many == 4) { game.trouble |= 128; return; } slide.qx[slide.many] = x; slide.qy[slide.many] = y; if (++slide.many == 1) slide_next(); }
static void slide_step(u8 start) {                          /* (updateZoning, and its part of updateTransitions) */
    s16 *c = slide.turn == TURN_LEFT || slide.turn == TURN_RIGHT ? &game.cam_x : &game.cam_y, far = c == &game.cam_x ? 448 : 192, d = far - 16, v; u16 gone; u8 back = slide.turn == TURN_LEFT || slide.turn == TURN_UP;
    if (!slide.moving) { slide.moving = 1; slide.at = now; slide.from = back ? *c - 16 : *c + 16; slide.to = back ? *c - far : *c + far; if (start) return; }
    gone = now - slide.at > 500 ? 500 : (u16)(now - slide.at); v = (s16)(((u32)(u16)d * gone + (back ? 249 : 250)) / 500); v = back ? slide.from - v : slide.from + v;
    *c = v; if (gone < 500 && v != slide.to) return;
    *c = slide.to; slide.on = slide.moving = 0; hush(); slide_drop(); slide_next();                               /* (endZoning) */
}
static u8 at_edge(s16 x, s16 y) { x -= game.cam_x >> 4; y -= game.cam_y >> 4; return x == 0 || y == 0 || x == 29 || y == 13; }
static u8 music_here(void) { u8 i; s16 x = ME->gx, y = ME->gy; const music_t *m = musics; for (i = MUSICS; i; i--, m++) if (x >= m->x && x < m->x + m->w && y >= (s16)m->y && y < (s16)m->y + m->h) return m->tune; return 0; }
static void tune(void) { game.music = music_here(); }

static void step_player(void) {                         /* (player.onStep) */
    walker_t *w = ME, *o; u16 i;
    if (w->steps > w->step) list_both(w);
    if (at_edge(w->gx, w->gy)) slide_ask(w->gx, w->gy);
    EACH_WALKER(o) if (o->on_player) { if (distance(o->who, PLAYER) <= 1) look(o->who); else follow(o->who, PLAYER); }
    if (w->gx <= 85) switch (w->gy) { case 179: case 266: won(WON_WILD); break; case 293: won(WON_SHORE); break; case 100: won(WON_DESERT); break; case 51: won(WON_HOT); break; }
    if (w->gx <= 27 && w->gy <= 123 && w->gy > 112) won(WON_TOMB);
    for (i = 0; i < PLACES; i++) if (w->gx >= places[i].x && w->gx < places[i].x + places[i].w && w->gy >= (s16)places[i].y && w->gy < (s16)places[i].y + places[i].h) { last_place = i + 1; break; }
    if (!ME->dying) tune();
}
static void change_armor(u8 to) { if (to == game.armor) return; game.armor = to; new_pictures(ME); alarm(T_ARMOR, 0, 0, 0, 90); }               /* (switchArmor) */
static void power_ends(void) { u16 i; game.power = 0; new_pictures(ME); for (i = alarms_many; i--;) if (alarms[i].what == T_POWER) alarm_off(i); }
static void power_begins(void) {
    u16 i; if (game.power) { for (i = alarms_many; i--;) if (alarms[i].what == T_POWER) alarm_off(i); } else { game.power = 1; new_pictures(ME); alarm(T_ARMOR, 0, 0, 0, 90); }
    alarm(T_POWER, 0, 0, 0, 15000);
}
static void loot(item_t *i) {                           /* (Player.loot, and what follows it in onStopPathing) */
    u8 k = i->kind, rank = 0; s8 mine; s16 was;
    if (is_armor(k)) { rank = armor_rank(k); mine = (s8)(game.armor - 1); } else if (is_weapon(k)) { rank = weapon_rank(k); mine = (s8)(game.weapon - 1); } else mine = 0;
    if (rank && mine && (s8)rank <= mine) { say(is_armor(k) ? rank == mine ? N_HAVE_ARMOR : N_BETTER_ARMOR : rank == mine ? N_HAVE_WEAPON : N_BETTER_WEAPON); game.sound |= S_NOLOOT; return; }
    if (is_armor(k) && game.power) power_ends();
    if (is_weapon(k)) { if (rank + 1 != game.weapon) { wanted = rank + 1; alarm(T_WEAPON, wanted, 0, 0, 90); } }
    else if (is_armor(k)) change_armor(rank + 1);
    else if (k == POTION) power_begins();
    /* now the server */
    if (i->in_world) {
        item_remove(i);
        if (k == POTION) { most_hp = HIM->hp = 80 + (armor_level - 1) * 30; waiting_health = 1; new_health = most_hp; }
        else if (k == FLASK || k == BURGER) { was = HIM->hp; heal(HIM, most_hp, k == FLASK ? 40 : 100); if (was != most_hp) send_health(0); }
        else if (is_armor(k)) { armor_level = rank + 1; most_hp = HIM->hp = 80 + rank * 30; waiting_health = 1; new_health = most_hp; }
        else if (is_weapon(k)) weapon_level = rank + 1;
    }
    i->known = 0; loose = 1; items_news++;
    say(is_weapon(k) ? N_STEEL + weapon_rank(k) - 1 : is_armor(k) ? N_LEATHER + k - LEATHER : k == FLASK ? N_FLASK : k == BURGER ? N_BURGER : k == CAKE ? N_CAKE : N_POWER);
    if (is_armor(k)) won(WON_ARMOR);
    if (is_weapon(k)) won(WON_WARRIOR);
    if (k == CAKE) won(WON_SCIENCE);
    if (k == POTION) { won(WON_POWER); game.sound |= S_POWER; }
    game.sound |= k == FLASK || k == BURGER ? S_HEAL : S_LOOT;
}
static const door_t *door_at(s16 x, s16 y) { u16 i; if (on_map(x, y) && cells[cell(x, y)] & DOOR) for (i = 0; i < DOORS; i++) if (doors[i].x == x && (s16)doors[i].y == y) return &doors[i]; return 0; }
static void talk(u16 who) {                              /* (makeNpcTalk, Npc.talk) */
    static const u8 lines[16] = {4, 11, 3, 6, 7, 10, 7, 4, 12, 4, 11, 4, 2, 5, 2, 3}; stander_t *n = &standers[who - MOVERS]; u8 many = lines[people[who].kind - GUARD];
    if (n->talk > many) n->talk = 0;
    if (n->talk < many) { n->line = n->talk; n->said = 1; n->said_at = seen_at; talker = (u8)(who - MOVERS + 1); game.sound |= S_TALK; } else { n->said = 0; game.sound |= S_TALKED; }
    n->talk++; won(WON_TALK); if (people[who].kind == SINGER) won(WON_SINGER);
}
static void open_chest(item_t *i) {                     /* (handleOpenedChest) */
    u8 k; item_t *new_; game.sound |= S_CHEST;
    if (!i->in_world) return;
    if (heard(i->group)) item_message(M_OPEN, i);
    item_remove(i); k = i->holds[chance(i->holds[1] ? 2 : 1)]; new_ = item_make(k, i->x, i->y); new_->from_chest = 1; item_enter(new_); item_leaves_later(new_);
}
static void stop_player(void) {                         /* (player.onStopPathing) */
    walker_t *w = ME; u16 i, some = 0; item_t *it; const door_t *d;
    look(PLAYER);
    if ((it = item_at(w->gx, w->gy))) loot(it);
    if (w->target == NOBODY && (d = door_at(w->gx, w->gy))) {
        w->gx = w->nx = d->tx; w->gy = w->ny = d->ty; rows_around(w->gx, w->gy); w->x = w->gx << 4; w->y = w->gy << 4; turn_to(w, d->turn);
        if (server_ok(d->tx, d->ty)) { HIM->x = d->tx; HIM->y = d->ty; vanish(); send_list(); }
        on_high = cells[cell(w->gx, w->gy)] & HIGH; if (!d->portal) { focus(); hush(); }
        EACH_NEAR(i) if (W(i)->on_player) { some = 1; disengage(i); idle(W(i)); }
        if (some) alarm(T_COWARD, 0, 0, 0, 500);
        if (music_here() == 4) won(WON_CAVE);
        if (d->portal) game.sound |= S_TELEPORT;
        if (!ME->dying) tune();
    }
    if (w->target != NOBODY && w->target >= AN_ITEM) open_chest(&items[w->target - AN_ITEM]); else if (w->target != NOBODY && w->target >= MOVERS) talk(w->target);
    EACH_NEAR(i) if (W(i)->on_player && !beside(i, PLAYER)) follow(i, PLAYER);
    unlist(w); list_one(w);
}
static void next_step(u16 who) {
    walker_t *w = W(who); u8 d, stop = 0; u16 n;
    if (!w->moving) return;
    unlist(w); w->gx = w->px; w->gy = w->py; w->x = w->gx << 4; w->y = w->gy << 4;
    if (who == PLAYER) anger();
    d = w->path[w->step >> 2] >> ((w->step & 3) << 1) & 3;
    if (w->steps > w->step) { w->nx = w->px + step_x[d]; w->ny = w->py + step_y[d]; }
    if (who == PLAYER) step_player(); else if (!w->dying) list_both(w);
    if (w->renewed) { n = ask_way(who, w->to_x, w->to_y); w->renewed = 0; if (n < 2) stop = 1; else follow_path(who, n); }
    else if (w->steps > w->step) { w->step++; w->px = w->nx; w->py = w->ny; w->turn = d == 0 ? TURN_UP : d == 1 ? TURN_RIGHT : d == 2 ? TURN_DOWN : TURN_LEFT; show(w, WALK, w->sort->walk, 0); }
    else stop = 1;
    if (!stop) return;
    w->moving = 0; idle(w);
    if (who == PLAYER) stop_player(); else if (!w->dying) { if (w->target != NOBODY && distance(who, w->target) <= 1) look(who); unlist(w); list_one(w); }
}
static void leaves(u16 who) {                            /* (removeEntity). Repaired: the original goes on counting somebody who is gone among those who attack, or as the one attacked */
    walker_t *w; s16 x, y; near_old = 1;
    if (ME->target == who && who != PLAYER) disengage(PLAYER);
    if (who < MOVERS) { w = W(who); unlist(w); w->known = w->moving = w->walking = w->attacking = w->following = w->on_player = 0; w->target = w->was_target = NOBODY; if (who != PLAYER) at_[who] = 0; return; }
    place(who, &x, &y); unblock(x, y);
    if (who >= AN_ITEM) { items[who - AN_ITEM].known = 0; loose = 1; items_news++; } else standers[who - MOVERS].known = 0;
}

/* ================ messages from the server ================ */
static void add_info(s16 value, u8 kind) {              /* (addDamageInfo). kind: 0 given, 1 taken, 2 healed. Two that are quite the same are one */
    info_t *n; u16 i; s16 x, y; x = info_x; y = info_y - 15;
    for (i = 0; i < infos_many; i++) if (infos[i].born == seen_at && infos[i].x == x && infos[i].y == y && (infos[i].value < 0 ? -infos[i].value : infos[i].value) == (value < 0 ? -value : value)) break;
    if (i == INFOS_MOST) { memmove(infos, infos + 1, sizeof *infos * (INFOS_MOST - 1)); i--; game.trouble |= 64; } else if (i == infos_many) infos_many++;
    n = &infos[i]; n->value = value; n->x = x; n->y = y; n->kind = kind; n->born = seen_at; n->last = 0; n->ticks = 0;
}
static void die(void) {                                 /* (player.die) */
    u16 i; if (ME->target != NOBODY) no_target(PLAYER);
    ME->dying = 1; game.shown = 1; new_pictures(ME); show(ME, DEATH, 120, 1);
    EACH_NEAR(i) if (W(i)->on_player) { disengage(i); idle(W(i)); }
    game.music = 0; game.sound |= S_DEATH;
}
static void mob_dies(u16 who) {
    walker_t *w = W(who); u16 c = cell(w->gx, w->gy); u16 i;
    if (w->target != NOBODY) no_target(who);
    dead_at.who = who; dead_at.x = w->gx; dead_at.y = w->gy; w->dying = 1;
    if (people[who].kind != RAT) new_pictures(w);
    show(w, DEATH, 120, 1);
    if (ME->target == who) disengage(PLAYER);
    for (i = 0; i < 4; i++) if (w->marks[i] == c) w->marks[i] = 0;
    unblock(w->gx, w->gy); if (on_screen(w->gx, w->gy)) game.sound |= S_KILL;
}
static walker_t *room_for(u16 who) {
    static u8 last = 2; walker_t *w; u8 n; if (last > KNOWN_MOST || last < 2) last = 2;
    for (n = KNOWN_MOST - 1, w = &known_[last]; n; n--) { if (!w->known) { at_[who] = (u16)((u8 *)w - (u8 *)known_); return w; } w++; if (++last > KNOWN_MOST) { last = 2; w = known_ + 2; } }
    game.trouble |= 8; return 0; }
static void comes(const message_t *m) {                 /* (onSpawnCharacter) */
    walker_t *w; stander_t *n;
    if (m->a >= MOVERS) { n = &standers[m->a - MOVERS]; if (n->known) return; n->known = near_old = 1; n->frame = n->fresh = n->talk = 0; n->last = 0; block(people[m->a].x, (s16)people[m->a].y); return; }
    if (at_[m->a] || !(w = room_for(m->a))) return;
    memset(w, 0, sizeof *w); w->who = (u8)m->a; w->kind = person_kind(m->a); w->sort = sort_of(m->a); w->target = w->was_target = NOBODY; w->nx = w->ny = -1; w->picture = NO_PICTURE; w->known = near_old = 1; w->turn = m->b & 127;
    w->gx = m->x; w->gy = m->y; w->x = w->gx << 4; w->y = w->gy << 4; idle(w); list_one(w);
    if (m->b & 128 && ME->known) attack_link(m->a, PLAYER);
}
static void item_comes(const message_t *m, s16 x, s16 y) {
    item_t *i = item_by(m->n); if (!i || i->known) return;
    i->known = 1; items_due = 0; items_news++; i->gx = x; i->gy = y; i->last = 0; i->frame = i->blinking = i->opening = 0; if (i->kind == CHEST) block(x, y);
}
static void send_who(const list_t *l) {                 /* (onEntityList): out with who is not on the list, and ask who the others are, by number */
    u16 i, k = 0; u8 new_[(PEOPLE + 7) / 8]; item_t *t; u32 id; u16 wanted[ITEMS_MOST]; u8 many = 0;
    memset(new_, 0, sizeof new_);
    for (i = 0; i < PEOPLE;) {
        u8 on = l->people[i >> 3], bit; do {
            bit = on & 1; on >>= 1;
            if (i < MOVERS ? at_[i] : standers[i - MOVERS].known) { if (!bit && i != PLAYER) leaves(i); } else if (bit && i != PLAYER) new_[i >> 3] |= 1 << (i & 7);
        } while (++i & 7 && i < PEOPLE);
    }
    for (i = 0; i < l->many; i++) { t = item_by(l->items[i]); if (t && !t->known) wanted[many++] = l->items[i]; }
    for (i = k = 0; i < items_many; i++) if (items[i].known) { while (k < l->many && l->items[k] < items[i].number) k++; if (k == l->many || l->items[k] != items[i].number) leaves(AN_ITEM + i); }          /* both in the order of their numbers */
    for (i = k = 0; i < PEOPLE || k < many;) {          /* (pushSpawnsToPlayer) */
        if (i < PEOPLE && !new_[i >> 3]) { i = (i | 7) + 1; if (i > PEOPLE) i = PEOPLE; continue; }
        if (i < PEOPLE && !(new_[i >> 3] >> (i & 7) & 1)) { i++; continue; }
        id = i < PEOPLE ? people[i].id : 0xFFFFFFFF;
        if (k < many && item_id(wanted[k]) < id) { t = item_by(wanted[k++]); if (t && t->in_world) item_message(M_ITEM, t); continue; }
        if (i >= MOVERS || beings[i].in_world) spawn(i);
        i++;
    }
}
static void hear(const message_t *m) {
    u16 who = m->a; walker_t *w = who < MOVERS ? W(who) : 0; item_t *i; s16 d; u8 regen;
    if (!ME->known) return;                             /* (client.disable) */
    switch (m->what) {
    case M_LIST: send_who(&lists[m->a]); break;
    case M_SPAWN: comes(m); break;
    case M_ITEM: item_comes(m, m->x, m->y); break;
    case M_GONE: if (!w->known) break; if (who == PLAYER) die(); else mob_dies(who); break;
    case M_OPEN: if ((i = item_by(m->n)) && i->known) { i->opening = 1; items_due = 0; i->blinking = 0; i->frame = 0; i->last = 0; } break;
    case M_MOVE: if (!w->known) break; if (w->on_player) won(WON_COWARD); disengage(who); idle(w); go(who, m->x, m->y); break;
    case M_ATTACK: if (w->known) attack_link(who, PLAYER); break;
    case M_DROP: if (dead_at.who == m->b) { item_comes(m, dead_at.x, dead_at.y); dead_at.who = NOBODY; } break;
    case M_DAMAGE: if (w->known) { info_x = w->x; info_y = w->y; add_info(m->n, 0); } break;
    case M_KILL:
        say(N_KILLED + m->a - RAT - (m->a > 9)); if (game.kills < 50) { game.kills++; changed = 1; } if (game.kills >= 50) won(WON_HUNTER);
        if (m->a == RAT) { if (game.rats < 10) { game.rats++; changed = 1; } if (game.rats >= 10) won(WON_RATS); }
        if (m->a == SKELETON || m->a == SKELETON2) { if (game.skulls < 10) { game.skulls++; changed = 1; } if (game.skulls >= 10) won(WON_SKULLS); }
        if (m->a == BOSS) won(WON_HERO);
        break;
    case M_DESTROY: if ((i = item_by(m->n)) && i->known) { if (i->kind == CHEST) leaves(AN_ITEM + (u8)(i - items)); else { i->known = 0; loose = 1; items_news++; } } break;
    case M_BLINK: if ((i = item_by(m->n)) && i->known) { i->blinking = 1; i->blink_at = clock; } break;
    case M_HEALTH:
        if (ME->dying || game.power) break;
        regen = m->a; d = (s16)m->n - my_hp; my_hp = (s16)m->n; if (my_hp <= 0) die();
        info_x = ME->x; info_y = ME->y;
        if (d <= 0) { hurt_due = clock + 75; add_info(d, 1); game.sound |= S_HURT; if (game.damage < 5000) { game.damage -= d; changed = 1; } if (game.damage >= 5000) won(WON_SHIELD); }
        else if (!regen) add_info(d, 2);
        break;
    }
}
static void welcome(void) {                             /* (onWelcome) */
    walker_t *w = ME; memset(w, 0, sizeof *w); w->who = PLAYER; w->kind = HERO; w->sort = &sorts[HERO]; w->target = w->was_target = NOBODY; w->nx = w->ny = -1; w->picture = NO_PICTURE; w->turn = TURN_DOWN; w->known = near_old = 1;
    game.power = 0; game.shown = 1; game.weapon = saved_weapon; game.armor = saved_armor; to_loot = aside = 0; memcpy(my_frames, sorts[HERO].frames, 10);
    w->gx = HIM->x; w->gy = HIM->y; rows_around(w->gx, w->gy); w->x = w->gx << 4; w->y = w->gy << 4; idle(w); my_hp = HIM->hp; game.hp_most = HIM->hp; focus(); hush(); on_high = cells[cell(w->gx, w->gy)] & HIGH; tune(); list_one(w);
    alarm(T_ALIVE, 0, 0, 0, 1500); if (played) say(N_BACK); else { played = 1; changed = 1; say(N_WELCOME); }
}
static void hello(void) {                               /* the server's side of it (Messages.HELLO) */
    const place_t *p; u16 i;
    armor_level = saved_armor; weapon_level = saved_weapon; chance(4); most_hp = HIM->hp = 80 + (armor_level - 1) * 30;
    p = last_place ? &places[last_place - 1] : &places[chance(STARTS)]; HIM->x = p->x + (u8)chance(p->w); HIM->y = p->y + chance(p->h);
    HIM->in_world = 1; HIM->group = NOWHERE; for (i = 0; i < MOVERS; i++) beings[i].hated = 0;
    join_player(); full[filling] = 0; send_list(); welcome();
}

/* ================ time ================ */
static void deliver_direct(void) { if (waiting_health) { waiting_health = 0; if (ME->known) game.hp_most = my_hp = new_health; } }
static void beat(void) {                                /* every 20 ms (processGroups, processQueues, onRegenTick) */
    u16 i, b; item_t *t;
    for (i = 0; i < comings_many; i++) if (heard(comings[i].group)) { if (comings[i].people != NOBODY) spawn(comings[i].people); else if ((t = item_by(comings[i].item))) item_message(M_ITEM, t); }
    comings_many = 0; b = filling; filling ^= 1; full[filling] = 0;
    if (regen_count < 100) regen_count++;
    else {
        regen_count = 0; if (greeted && HIM->hp != most_hp) { heal(HIM, most_hp, most_hp / 25); send_health(1); }
        EACH_IN(hurt_set, i) if (beings[i].in_world) { heal(&beings[i], sort_of(i)->hp, sort_of(i)->hp / 25); if (beings[i].hp == (s16)sort_of(i)->hp) TAKE_OUT(hurt_set, i); }
    }
    for (i = 0; i < full[b]; i++) hear(&box[b][i]);
}
static void tick(void);
static void rings(const alarm_t *a) {
    being_t *b = &beings[a->who]; item_t *i; message_t *m; u8 k;
    switch (a->what) {
    case T_HELLO: chance(4); greeted = 1; hello(); seen_at = now; tick(); break;      /* the first picture is drawn at once */
    case T_RESPAWN: if (people[a->who].how == 1) place_in_area(a->who); b->in_world = 1; join(a->who); guard_back(a->who); break;
    case T_RETURN: if (b->return_id == (u16)a->seq) b->return_id = 0; b->x = b->home_x; b->y = b->home_y; if (heard(b->group)) { m = send(M_MOVE); m->a = a->who; m->x = b->x; m->y = b->y; } join(a->who); break;
    case T_BLINK: if (!(i = item_by(a->n))) break; if (heard(i->group)) item_message(M_BLINK, i); alarm(T_GONE, 0, a->n, 0, 4000); break;
    case T_GONE: if (!(i = item_by(a->n))) break; if (heard(i->group)) item_message(M_DESTROY, i); item_remove(i); break;
    case T_BACK: if ((i = item_by(a->n))) item_enter(i); break;
    case T_WEAPON: case T_ARMOR:
        k = a->left + 1; if (a->what == T_WEAPON) game.weapon = k & 1 ? a->who : 0; else game.shown = k & 1;
        if (k < 13) { alarm(a->what, a->who, 0, k, 90); break; }
        saved_weapon = game.weapon ? game.weapon : wanted; saved_armor = game.armor; changed = 1; break;       /* (savePlayer). Repaired: the original may write down no weapon */
    case T_POWER: power_ends(); idle(ME); break;
    case T_OVER: game.over = 1; break;
    case T_ALIVE: if (game.revives >= 5) won(WON_ALIVE); break;
    case T_COWARD: won(WON_COWARD); break;
    }
}
static void run_until(u32 end) {
    alarm_t a;
    for (;;) {
        if (alarms_many && (alarms[0].due < beat_due || (alarms[0].due == beat_due && alarms[0].seq < beat_seq))) { if (alarms[0].due > end) break; a = alarms[0]; clock = a.due; alarm_off(0); rings(&a); }
        else { if (beat_due > end) break; clock = beat_due; beat(); beat_due += 20; beat_seq = ++seq; }
        deliver_direct();
    }
    clock = end; if (hurt_due && hurt_due <= end) hurt_due = 0;
}

/* ================ one picture ================ */
static u8 step_off(u16 who) {                            /* (tryMovingToADifferentTile): two in one place make room */
    static const s8 ox[5] = {0, 0, 0, -1, 1}, oy[5] = {0, -1, 1, 0, 0}; static const u8 order[4] = {TURN_LEFT, TURN_UP, TURN_RIGHT, TURN_DOWN};
    walker_t *w = W(who), *o_; u8 o = 0, some; u16 c, i; s16 x, y;
    if (w->target != PLAYER || ME->moving) return 0;
    if (w->gx == ME->gx && w->gy == ME->gy) o = ME->turn;
    else if (beside(who, PLAYER)) {
        c = cell(w->gx, w->gy); some = 0; EACH_WALKER(o_) if (o_ != w && o_ != ME && listed_at(o_, c)) { some = 1; break; }
        if (!some) return 0;
        for (i = 0; i < 4; i++) { u16 at; x = ME->gx + ox[order[i]]; y = ME->gy + oy[order[i]]; if (wall(x, y)) continue; at = who_at(x, y); if (at == NOBODY || at >= MOVERS || at == PLAYER) { o = order[i]; break; } }
        if (!o || aside >> o & 1 || ME->target == who) return 0;
    } else return 0;
    x = ME->gx + ox[o]; y = ME->gy + oy[o]; w->was_target = PLAYER; disengage(who); idle(w); go(who, x, y); aside |= 1 << o; return 1;
}
static void acts(u16 who) {                              /* (updateCharacter, onCharacterUpdate) */
    walker_t *w = W(who); u8 away;
    if (w->moving && !w->walking) { w->walking = 1; w->walk_at = now; w->walk_turn = w->turn; w->from = w->turn == TURN_LEFT || w->turn == TURN_RIGHT ? w->x : w->y; }
    if (w->was_target != NOBODY && !w->moving && ME->known) { w->was_target = NOBODY; attack_link(who, PLAYER); return; }
    if (!w->attacking || w->was_target != NOBODY) return;
    away = who != PLAYER && step_off(who);
    if (w->target != NOBODY && beside(who, w->target) && now - w->attack_at > w->sort->rate) {
        w->attack_at = now; if (away) return;
        if (turn_towards(who, w->target) != w->turn) look(who);
        hit(who);
        if (who == PLAYER) { server_hit(w->target); if (on_screen(w->gx, w->gy)) game.sound |= S_HIT; }
        else if (w->target == PLAYER && ME->known && !game.power) server_hurt(who);
    } else if (w->target == PLAYER && who != PLAYER && !ME->moving && distance(who, PLAYER) <= 1 && !beside(who, PLAYER)) follow(who, PLAYER);
}
static void walks(u16 who) {                             /* (its part of updateTransitions): from a first jump to the next cell, evenly */
    walker_t *w = W(who); u16 time = w->sort->move, gone; s16 jump = w->sort->jump, d, v; u8 back, across;
    if (!w->walking) return;
    gone = now - w->walk_at > time ? time : (u16)(now - w->walk_at); back = w->walk_turn == TURN_LEFT || w->walk_turn == TURN_UP; across = w->walk_turn == TURN_LEFT || w->walk_turn == TURN_RIGHT;
    d = 16 - jump; v = (s16)(((u16)d * gone + ((time - back) >> 1)) / time) + jump; if (gone == time) v = 16;
    v = back ? w->from - v : w->from + v; if (across) w->x = v; else w->y = v;
    if (v == (back ? w->from - 16 : w->from + 16)) { w->walking = 0; next_step(who); }
}
static void near_list(void) {
    u16 i, *n = near_; const u16 *a = at_; stander_t *s = standers; near_old = 0; near_news++;
    walker_t **w = near_w;
    for (i = 0; i < MOVERS; i++, a++) if (*a) { *n++ = i; *w++ = W(i); }
    near_movers = (u8)(n - near_); for (; i < PEOPLE; i++, s++) if (s->known) *n++ = i;
    near_all = (u8)(n - near_);
}
static u8 item_frames(const item_t *i) { return i->kind == CAKE ? 3 : 6; }
static void tick(void) {
    u16 i, k, sliding = slide.on; const u16 *n; info_t *o; item_t *t; walker_t *w, **e, **l;
    if (sliding && !slide.moving) slide_step(1);
    if (near_old) near_list();
    e = near_w + near_movers;                           /* most of them do nothing most of the time: only a look at each */
    for (l = near_w; l < e; l++) { w = *l; if (w->known && (w->attacking || (w->moving && !w->walking) || w->was_target != NOBODY)) acts(w->who); }
    if (ME->known && !ME->moving && !ME->attacking && now - idle_at > 1000) { idle_at = now; anger(); }
    for (l = near_w; l < e; l++) { w = *l; if (w->walking && w->known) walks(w->who); }
    if (sliding) slide_step(0);                         /* not one that began just now */
    for (l = near_w; l < e; l++) { w = *l; if (now > w->due && w->known) play(w, w->who); }
    n = near_ + near_movers;
    for (k = near_all - near_movers; k; k--, n++) {
        static const u8 frames[16] = {2, 2, 4, 2, 2, 2, 2, 2, 4, 6, 6, 2, 2, 2, 2, 2}; stander_t *s = &standers[*n - MOVERS]; u8 kind;
        if (now - s->last > 50 && (kind = people[*n].kind, kind == FLYER || (now - s->last > 150 && (kind == SORCERER || now - s->last > 450)))) { s->last = now; if (++s->frame >= frames[kind - GUARD]) s->frame = 0; }
        if (s->said && now - s->said_at > 5000) s->said = 0;
    }
    if (now > items_due) {
        items_due = now + 150;
        for (i = 0, t = items; i < items_many; i++, t++) if (t->known && (t->kind != CHEST || t->opening)) {
            u32 due = t->last + (t->opening ? 120 : 150);
            if (now > due) { t->last = now; due = now + (t->opening ? 120 : 150); if (++t->frame >= item_frames(t)) { t->frame = 0; if (t->opening) leaves(AN_ITEM + i); } }
            if (due < items_due) items_due = due;
        }
    }
    for (i = 0; i < infos_many;) { o = &infos[i]; if (now - o->last > 100) { o->last = now; o->y--; if (++o->ticks == 15) { infos_many--; memmove(o, o + 1, (u16)(infos_many - i) * sizeof *o); continue; } } i++; }
}
u8 item_shown(const item_t *i) { return !i->blinking || !((u16)(now - i->blink_at) / 150 & 1); }

/* ================ the pad: what a mouse would do in the original ================ */
static void click(s16 x, s16 y) {                       /* (movecursor, click) */
    u16 who; item_t *i;
    if (slide.on || at_edge(ME->nx, ME->ny) || wall(x, y) || !(cells[cell(x, y)] & HIGH) != !on_high) return;
    who = who_at(x, y); i = who == NOBODY ? item_at(x, y) : 0;
    if (i) { to_loot = 1; go(PLAYER, i->gx, i->gy); server_loot_move(i->gx, i->gy, i); }
    else if (who == NOBODY || who == PLAYER) go(PLAYER, x, y);
    else if (who < MOVERS) attack_link(PLAYER, who);
    else if (who < AN_ITEM && beside(PLAYER, who)) talk(who);
    else { set_target(PLAYER, who); follow(PLAYER, who); }
}
static u8 usable(u16 who) {
    s16 x, y; if (who < MOVERS ? who == PLAYER || !W(who)->known || W(who)->dying : who < AN_ITEM ? !standers[who - MOVERS].known : !items[who - AN_ITEM].known || items[who - AN_ITEM].kind != CHEST || items[who - AN_ITEM].opening) return 0;
    place(who, &x, &y); return gap(x, ME->gx) + gap(y, ME->gy) <= 8 && on_screen(x, y);
}
static u32 number_of(u16 who) { return who < AN_ITEM ? people[who].id : item_id(items[who - AN_ITEM].number); }
static void act(void) {                                 /* who stands in front, or else the nearest that the player can walk to */
    u16 list[48], many = 0, i, k, it = NOBODY, best; s16 x, y, ax = ME->gx + (ME->turn == TURN_RIGHT) - (ME->turn == TURN_LEFT), ay = ME->gy + (ME->turn == TURN_DOWN) - (ME->turn == TURN_UP), d, far; u16 n;
    if (near_old) near_list(); for (i = 0; i < near_all && many < 48; i++) if (usable(near_[i])) list[many++] = near_[i];
    for (i = 0; i < items_many && many < 48; i++) if (usable(AN_ITEM + i)) list[many++] = AN_ITEM + i;
    for (i = 0; i < many; i++) { place(list[i], &x, &y); if (x == ax && y == ay && (it == NOBODY || number_of(list[i]) < number_of(it))) it = list[i]; }
    if (it == NOBODY) for (k = 0; k < 3; k++) {
        for (best = NOBODY, far = 99, i = 0; i < many; i++) {
            if (list[i] == NOBODY) continue;
            place(list[i], &x, &y); d = gap(x, ME->gx) + gap(y, ME->gy);
            if (d && (d < far || (d == far && number_of(list[i]) < number_of(list[best])))) { far = d; best = i; }
        }
        if (best == NOBODY) break;
        place(list[best], &x, &y); n = way_to(PLAYER, x, y, list[best], 0, 11); if (n > 1) { it = list[best]; break; }
        list[best] = NOBODY;
    }
    if (it != NOBODY) { if (!(ME->attacking && ME->target == it)) { place(it, &x, &y); click(x, y); } } else if (!ME->moving && !ME->attacking) hit(PLAYER);
}
static void again(void) {                               /* (restart) */
    u16 i; ground_clear();
    memset(at_, 0, sizeof at_); at_[PLAYER] = sizeof(walker_t); for (i = 0; i <= KNOWN_MOST; i++) known_[i].known = known_[i].on_player = 0;
    near_old = 1;
    for (i = 0; i < PEOPLE - MOVERS; i++) standers[i].known = 0;
    for (i = 0; i < items_many; i++) items[i].known = 0;
    loose = 1; items_news++;
    hello(); if (game.revives < 5) { game.revives++; changed = 1; }
}
static void pad(u8 held, u8 pressed) {
    walker_t *w = ME; u8 d = pressed & 15, turn; s16 x, y, tx, ty;
    if (d) d &= -d; else { d = held & pad_dir; if (!d) { d = held & 15; d &= -d; } }
    pad_dir = d;
    if (game.over) { if (pressed & (ACT | START_)) { game.over = 0; game.sound |= S_REVIVE; again(); } return; }
    if (!w->known || w->dying) return;
    if (pressed & ACT) act();
    else if (d) {
        turn = d == UP ? TURN_UP : d == RIGHT ? TURN_RIGHT : d == DOWN ? TURN_DOWN : TURN_LEFT; x = w->moving ? w->nx : w->gx; y = w->moving ? w->ny : w->gy; tx = x + (d == RIGHT) - (d == LEFT); ty = y + (d == DOWN) - (d == UP);
        if (!wall(tx, ty) && !blocked(tx, ty)) { if (!(w->moving && (item_at(x, y) || door_at(x, y))) && !(w->renewed && w->to_x == tx && w->to_y == ty)) click(tx, ty); }
        else if (!w->moving && !w->attacking && w->turn != turn) turn_to(w, turn);
    }
}

/* ================ power on, and one tick ================ */
static void begin(void) {                               /* the world as the server makes it */
    u16 i, g; item_t *t;
    near_old = 1; memset(known_, 0, sizeof known_); memset(at_, 0, sizeof at_); at_[PLAYER] = sizeof(walker_t); for (i = 0; i <= KNOWN_MOST; i++) { known_[i].target = known_[i].was_target = NOBODY; known_[i].sort = &sorts[HERO]; } ME->who = PLAYER; memset(standers, 0, sizeof standers); memset(items, 0, sizeof items); memset(beings, 0, sizeof beings); memset(guards, 0, sizeof guards); dead_at.who = NOBODY; memset(&slide, 0, sizeof slide);
    memset(attack_set, 0, sizeof attack_set); memset(hurt_set, 0, sizeof hurt_set);
    attackers = items_many = infos_many = alarms_many = comings_many = regen_count = last_place = full[0] = full[1] = filling = next_list = waiting_health = greeted = pad_dir = stamp = 0; seq = 0; item_count = 0; hurt_due = idle_at = 0; sweep = swept = 0;
    ground_clear();
    clock = now = T0; third = 0; for (i = 0; i < MOVERS; i++) beings[i].group = NOWHERE;
    beat_due = T0 + 20; beat_seq = ++seq;
    for (i = 0; i < MOVERS - 1; i++) {
        u16 who = made[i], r; being_t *b = &beings[who]; if (people[who].how == 1) place_in_area(who);
        r = chance(4); if (people[who].how == 2) { b->x = people[who].x; b->y = people[who].y; if ((g = guarded_by(who)) != GUARDED) { guards[g].many++; guards[g].size++; guards[g].all_back = 1; } }
        b->turn = r == 0 ? TURN_LEFT : r == 1 ? TURN_RIGHT : r == 2 ? TURN_UP : TURN_DOWN; b->home_x = b->x; b->home_y = b->y; b->hp = sort_of(who)->hp; b->in_world = 1; b->group = group_of(b->x, b->y);
    }
    for (i = 0; i < THINGS_KEPT; i++) { t = item_make(kept[i].kind, kept[i].x, kept[i].y); t->stays = 1; t->holds[0] = kept[i].holds[0]; t->holds[1] = kept[i].holds[1]; t->in_world = 1; t->group = group_of(t->x, t->y); }
    alarm(T_HELLO, 0, 0, 0, 100); game.playing = 1;
}
void boot(const saved_t *s, u32 seed) {
    memset(&game, 0, sizeof game); ME->known = 0; near_movers = near_all = 0; infos_many = items_many = 0; hush(); game.rng = seed; changed = played = 0; saved_weapon = saved_armor = 1; my_hp = 0;
    if (s) { game.won = s->won; game.kills = s->kills; game.damage = s->damage; game.rats = s->rats; game.skulls = s->skulls; game.revives = s->revives; played = s->played; saved_weapon = s->weapon; saved_armor = s->armor; }
}
void save(saved_t *s) { memset(s, 0, sizeof *s); s->won = game.won; s->kills = game.kills; s->damage = game.damage; s->rats = game.rats; s->skulls = game.skulls; s->revives = game.revives; s->played = played; s->weapon = saved_weapon; s->armor = saved_armor; }

static void stir(u32 v) { game.sum = (game.sum << 5 | game.sum >> 27) ^ v; }
static void show_state(void) {                          /* fills in what the proof compares */
    walker_t *w = ME; u16 i = (u16)game.tick % MOVERS, j;
    game.x = w->x; game.y = w->y; game.hp = my_hp; game.there = w->known; game.turn = w->turn; game.frame = w->known ? w->frame[w->picture] : 0; game.picture = w->picture; game.flip = w->flip; game.hurting = hurt_due != 0; game.dead = w->dying; game.sliding = slide.on;
    game.talking = talker && standers[talker - 1].said ? talker : 0;
    w = W(i); stir((u32)(u16)w->x << 16 | (u16)w->y); stir((u32)w->known << 24 | (u32)w->target << 16 | (u32)w->picture << 8 | (w->known ? w->frame[w->picture] : 0));
    stir((u32)(u16)beings[i].hp << 16 | (u32)beings[i].x << 8 | (u8)beings[i].y); if (items_many) { j = i % items_many; stir((u32)items[j].number << 8 | items[j].known << 1 | items[j].in_world); }
    if (infos_many) { const info_t *o = &infos[i % infos_many]; stir((u32)(u16)o->value << 16 | (u16)(o->x ^ o->y << 4) ); }
}
void step(u8 held, u8 pressed) {
    u16 i, k; item_t *t;
    game.tick++; game.held = held; game.pressed = pressed; game.sound = 0; game.new_won = 0;
    if (!game.playing) { if (pressed & (ACT | START_)) { game.rng ^= game.tick * 0x9e3779b1UL; if (!game.rng) game.rng = 1; begin(); } return; }
    now += third ? 17 : 16; if (++third == 3) third = 0;
    run_until(now); pad(held, pressed); deliver_direct();
    if (greeted) { seen_at = now; tick(); deliver_direct(); }
    if (loose) for (i = loose = 0, t = items; i < items_many;) {           /* forget things that are nowhere */
        if (t->in_world || t->stays || t->known) { i++; t++; continue; }
        items_news++; items_many--; memmove(&items[i], &items[i + 1], (u16)(items_many - i) * sizeof *items); k = AN_ITEM + i; if (ME->target != NOBODY && ME->target > k) ME->target--;
    }
    if (swept < 560) { wipe(24); swept += 24; }
    if (game.tick & 1 && ME->known) rows_drift(ME->gx, ME->gy);
    show_state();
}

#if !defined(CONSOLE_MD)
static u32 name_of(u16 who) { return who == NOBODY ? 0 : number_of(who); }
u16 state(u32 *v) {                                     /* in the order of state() in proof/original.js */
    u32 *o = v; u16 i, j; walker_t *w = ME;
    *v++ = game.rng; *v++ = game.won; *v++ = game.note; *v++ = game.notes; *v++ = game.music; *v++ = game.over; *v++ = game.sound; *v++ = game.cam_x; *v++ = game.cam_y; *v++ = slide.on; *v++ = game.rats; *v++ = game.skulls; *v++ = game.kills; *v++ = game.damage; *v++ = game.revives;
#define LOOK(w) *v++ = (w)->picture; *v++ = (w)->frame[(w)->picture]; *v++ = (w)->flip; *v++ = (w)->turn
    if (w->known) { *v++ = w->x; *v++ = w->y; *v++ = w->gx; *v++ = w->gy; LOOK(w); *v++ = my_hp; *v++ = game.hp_most; *v++ = w->moving; *v++ = w->attacking; *v++ = w->following; *v++ = name_of(w->target); *v++ = game.power; *v++ = w->dying; *v++ = game.shown; *v++ = hurt_due != 0; *v++ = game.weapon; *v++ = w->dying ? 0 : game.armor; }
    for (i = 0, j = MOVERS; i < MOVERS || j < PEOPLE;) if (j == PEOPLE || (i < MOVERS && people[i].id < people[j].id)) {       /* both lists are sorted, and here they become one */
        w = W(i); if (i++ == PLAYER || !w->known) continue;
        *v++ = people[i - 1].id; *v++ = w->x; *v++ = w->y; *v++ = w->gx; *v++ = w->gy; LOOK(w); *v++ = w->moving; *v++ = w->attacking; *v++ = name_of(w->target); *v++ = w->dying;
    } else {
        const stander_t *s = &standers[j - MOVERS]; const person_t *p = &people[j++]; if (!s->known) continue;
        *v++ = p->id; *v++ = p->x << 4; *v++ = p->y << 4; *v++ = p->x; *v++ = p->y; *v++ = IDLE + 2; *v++ = s->frame; *v++ = 0; *v++ = TURN_DOWN; *v++ = s->talk; *v++ = s->said;
    }
    *v++ = 0; for (i = 0; i < items_many; i++) if (items[i].known) { *v++ = item_id(items[i].number); *v++ = items[i].kind; *v++ = items[i].gx; *v++ = items[i].gy; *v++ = item_shown(&items[i]); *v++ = items[i].frame; }
    *v++ = 0; for (i = 0; i < infos_many; i++) { *v++ = infos[i].value; *v++ = infos[i].x; *v++ = infos[i].y; }
    *v++ = 0; for (i = 0; i < MOVERS; i++) if (i != PLAYER && beings[i].in_world) { *v++ = people[i].id; *v++ = beings[i].x; *v++ = beings[i].y; *v++ = beings[i].hp; }
    if (HIM->in_world) { *v++ = HIM->x; *v++ = HIM->y; *v++ = HIM->hp; }
    return (u16)(v - o);
}
#endif
