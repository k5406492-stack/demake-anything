#!/usr/bin/env python3
"""Turns the original's map into tables for rules/rules.c:  python bake/world.py    (after fetch_original.py)

Writes gen/world.h: every cell, everybody who lives there, everything that lies about, the doors, and which parts of the world see each other. It is the
original's own map from end to end. Nothing is left out."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
client = json.loads((ROOT / "ref/client/maps/world_client.json").read_text()); server = json.loads((ROOT / "ref/server/maps/world_server.json").read_text())
W, H = client["width"], client["height"]
ROWS = 97, 41                                           # so many rows of each half are in the console's memory at once, one of them a wall between the last and the first
INDOORS = 112                                           # houses and caves begin here: everything out of doors is further left
# Types.Entities of shared/js/gametypes.js
KINDS = dict(rat=2, skeleton=3, goblin=4, ogre=5, spectre=6, crab=7, bat=8, eye=10, snake=11, skeleton2=12, boss=13, deathknight=14, flask=35, burger=36, cake=39, firepotion=38, guard=40, king=41, octocat=42, villagegirl=43, villager=44, priest=45, scientist=46, agent=47,
             rick=48, nyan=49, sorcerer=50, beachnpc=51, desertnpc=53, coder=55, sword2=61, redsword=62, morningstar=64, axe=65, bluesword=66)
MOBS = {k for k, v in KINDS.items() if v < 15}; ITEMS = {k for k, v in KINDS.items() if 35 <= v < 40 or v > 60}
PLAYER_ID = 5420                                        # the original's server gives '5', a random number and a count
c, s = client, server; hit_c, hit_s, plateau = set(c["collisions"]) | set(c["blocking"]), set(s["collisions"]), set(c["plateau"])
CELLS = [(x, y) for y in range(H) for x in range(W)]


def pieces():
    """Which cells are joined on foot, whatever stands on them. 0: a wall."""
    piece, n = {}, 0
    for p in CELLS:
        if p in piece or p[1] * W + p[0] in hit_c: continue
        n += 1; piece[p] = n; todo = [p]
        for x, y in todo:
            for q in ((x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)):
                if 0 <= q[0] < W and 0 <= q[1] < H and q not in piece and q[1] * W + q[0] not in hit_c: piece[q] = n; todo.append(q)
    return [piece.get(p, 0) for p in CELLS], n


TUNES = ["village", "beach", "forest", "cave", "desert", "lavaland", "boss"]
ACROSS, DOWN = W // 28, H // 12
def groups():
    """Which groups of entities a player sees, as Map.getAdjacentGroupPositions() of server/js/map.js gives them, with its slip: a group behind a
    door is left out when any group before it in the list has the same x."""
    of = lambda x, y: ((x - 1) // 28, (y - 1) // 12); doors, near = {}, {}
    for d in s["doors"]: doors.setdefault(of(d["x"], d["y"]), []).append(of(d["tx"], d["ty"]))
    for g in [(x, y) for x in range(ACROSS) for y in range(DOWN)]:
        l = [(g[0] + dx, g[1] + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
        for d in doors.get(g, []):
            if not any(p[0] == d[0] for p in l): l.append(d)
        near[g] = {p for p in l if 0 <= p[0] < ACROSS and 0 <= p[1] < DOWN}
    return near


def main():
    piece, n = pieces(); assert n < 255; (ROOT / "gen").mkdir(exist_ok=True); doors = {(d["x"], d["y"]) for d in c["doors"]}; at = lambda x, y: piece[y * W + x]
    walked = {at(d["x"], d["y"]) for d in c["doors"]} | {at(d["tx"], d["ty"]) for d in c["doors"]}; inside = [(x, y) for x, y in CELLS if at(x, y) in walked]; assert all(0 < x < W - 1 and 0 < y < H - 1 and x not in (INDOORS - 1, INDOORS) for x, y in inside), "open ground at an edge"
    flags = [(y * W + x in plateau) << 4 | (y * W + x in hit_c) << 5 | (y * W + x in hit_s) << 6 | ((x, y) in doors) << 7 for x, y in CELLS]
    # Everybody, in the order of their numbers in the original: it goes through them in that order.
    people = [(PLAYER_ID, "player", 0, 0, 0)]
    made = []                                           # the order they are made in
    for a in s["roamingAreas"]:
        for i in range(a["nb"]): people.append((int(f"1{a['id']}{KINDS[a['type']]}{i}"), a["type"], s["roamingAreas"].index(a), 0, 1)); made.append(people[-1][0])
    count, items = 0, [(ch["x"], ch["y"], "chest", ch["i"]) for ch in s["staticChests"]]
    for k in sorted(s["staticEntities"], key=int):
        v = s["staticEntities"][k]; x, y = (int(k) - 1) % W + 1, (int(k) - 1) // W
        if v in MOBS: people.append((int(f"7{KINDS[v]}{count}"), v, x, y, 2)); made.append(people[-1][0]); count += 1
        elif v in ITEMS: items.append((x, y, v, []))
        else: people.append((int(f"8{x}{y}"), v, x, y, 0))
    people.sort(key=lambda p: (p[1] not in MOBS and p[1] != "player", p[0])); assert len({p[0] for p in people}) == len(people); slot = {p[0]: i for i, p in enumerate(people)}
    near = groups(); names = sorted(near)
    kind = lambda v: 1 if v == "player" else 37 if v == "chest" else KINDS[v]; row = lambda v: ", ".join(map(str, v)); lines = lambda v, k=40: ",\n    ".join(row(v[i:i + k]) for i in range(0, len(v), k)); o = {"u": 1, "d": 2, "l": 3, "r": 4}
    h = f"""/* Made by bake/world.py from the original's map. */
#define MAP_W {W}
#define MAP_H {H}
#define INDOORS {INDOORS}
#define CELLS {len(CELLS)}
#define ROWS_OUT {ROWS[0]}
#define ROWS_IN {ROWS[1]}
/* where a row is in the memory: out of doors, and in the houses and caves */
static const u16 row_out[MAP_H] = {{{row(y % ROWS[0] * INDOORS for y in range(H))}}};
static const u16 row_in[MAP_H] = {{{row(ROWS[0] * INDOORS + y % ROWS[1] * (W - INDOORS) for y in range(H))}}};
#define PEOPLE {len(people)}
#define PLAYER {slot[PLAYER_ID]}
#define MOVERS {sum(p[4] != 0 for p in people) + 1}
#define THINGS_KEPT {len(items)}
/* 16: a plateau. 32: closed on the client's map. 64: closed on the server's. 128: a door */
static const u8 cells[CELLS] __attribute__((aligned(4))) = {{
    {lines(flags, 86)}}};
/* which piece of ground, 0 for a wall. There is no way on foot from one to another */
static const u8 piece_of[CELLS] = {{
    {lines(piece, 86)}}};
typedef struct {{ u32 id; u8 kind, how, area, x; u16 y; }} person_t;         /* how: 0 stands there, 1 anywhere in an area, 2 has a place of its own */
static const person_t people[PEOPLE] = {{
    {", ".join(f"{{{i}, {kind(k)}, {how}, {x if how == 1 else 0}, {0 if how == 1 else x}, {y}}}" for i, k, x, y, how in people)}}};
static const u8 made[MOVERS - 1] = {{{row(slot[i] for i in made)}}};              /* the order the server makes the mobs in */
typedef struct {{ u8 x, w, h; u16 y; }} area_t;
static const area_t areas[] = {{{", ".join(f"{{{a['x']}, {a['width']}, {a['height']}, {a['y']}}}" for a in s["roamingAreas"])}}};
typedef struct {{ u8 x, kind, holds[2]; u16 y; }} kept_t;                    /* things that come back. holds: what may be in a chest */
static const kept_t kept[THINGS_KEPT] = {{{", ".join(f"{{{x}, {kind(v)}, {{{row((i + [0, 0])[:2])}}}, {y}}}" for x, y, v, i in items)}}};
typedef struct {{ u8 x, w, h, tx, holds[2]; u16 y, ty; }} guarded_t;         /* a chest comes here when everybody who lives here is dead */
#define GUARDED {len(s["chestAreas"])}
static const guarded_t guarded[GUARDED] = {{{", ".join(f"{{{a['x']}, {a['w']}, {a['h']}, {a['tx']}, {{{row((a['i'] + [0])[:2])}}}, {a['y']}, {a['ty']}}}" for a in s["chestAreas"])}}};
typedef struct {{ u8 x, tx, turn, portal; u16 y, ty; }} door_t;
#define DOORS {len(c["doors"])}
static const door_t doors[DOORS] = {{{", ".join(f"{{{d['x']}, {d['tx']}, {o[d['to']]}, {d['p']}, {d['y']}, {d['ty']}}}" for d in c["doors"])}}};
typedef struct {{ u8 id, x, w, h, start; u16 y; }} place_t;                  /* where a player comes back */
#define PLACES {len(c["checkpoints"])}
static const place_t places[PLACES] = {{{", ".join(f"{{{p['id']}, {p['x']}, {p['w']}, {p['h']}, {p['s']}, {p['y']}}}" for p in s["checkpoints"])}}};
#define STARTS {sum(p["s"] for p in s["checkpoints"])}
/* Groups are 28 x 12 cells, counted downwards. sees[a][b >> 3] has bit b & 7 when a player in group a sees who is in group b. */
#define GROUPS_DOWN {DOWN}
#define GROUPS {len(names)}
static const u8 sees[GROUPS][{len(names) + 7 >> 3}] = {{{", ".join("{" + row(sum(1 << i for i, b in enumerate(names) if a in near[b]).to_bytes(len(names) + 7 >> 3, "little")) + "}" for a in names)}}};
/* What is heard where: the first of these that the player is in. 1 village, 2 beach, 3 forest, 4 cave, 5 desert, 6 lava, 7 boss */
typedef struct {{ u8 x, w, h, tune; u16 y; }} music_t;
#define MUSICS {len(c["musicAreas"])}
static const music_t musics[MUSICS] = {{{", ".join(f"{{{a['x']}, {a['w']}, {a['h']}, {TUNES.index(a['id']) + 1}, {a['y']}}}" for a in c["musicAreas"])}}};
"""
    (ROOT / "gen/world.h").write_text(h, newline="\n"); print(len(inside), "cells to walk on,", len(walked), "pieces of ground,", len(people), "people,", sum(p[4] != 0 for p in people), "of them mobs,", len(items), "things,", len(names), "groups")


if __name__ == "__main__": main()
