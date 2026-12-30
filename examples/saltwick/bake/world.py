#!/usr/bin/env python3
"""Cuts the village and the beach out of the original's map:  python bake/world.py    (after fetch_original.py)

Writes gen/world_client.json and gen/world_server.json, the original's own two map files with everything else taken away, for the original's
code to run on in the proof; and gen/world.h, the same for rules/rules.c. Both come from here, so both play in the same world."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
client = json.loads((ROOT / "ref/client/maps/world_client.json").read_text()); server = json.loads((ROOT / "ref/server/maps/world_server.json").read_text())
W, H = client["width"], client["height"]
NORTH = 194                                             # the first row that is open: the bridges to the forest are shut here
OUT = (0, NORTH - 1, 88, H)                                 # x, y, and where they end
ROOMS = [(112, 132), (140, 132), (112, 156), (140, 276), (112, 288), (140, 300)]            # houses and caves: one screen each, as big as the original's
ROOM_W, ROOM_H = 30, 14
TOP = 132                                               # rows are counted from here in the tables
inside = lambda x, y: OUT[0] <= x < OUT[2] and NORTH <= y < OUT[3] or any(a <= x < a + ROOM_W and b <= y < b + ROOM_H for a, b in ROOMS)
# Types.Entities of shared/js/gametypes.js
KINDS = dict(rat=2, goblin=4, crab=7, flask=35, burger=36, cake=39, firepotion=38, guard=40, king=41, octocat=42, villagegirl=43, villager=44, priest=45, scientist=46, agent=47, sorcerer=50, beachnpc=51, coder=55, sword2=61, axe=65, leatherarmor=22, mailarmor=23)
MOBS = {"rat", "goblin", "crab"}; ITEMS = {"flask", "cake", "firepotion", "sword2"}
PLAYER_ID = 5420                                        # the original's server gives '5', a random number and a count


def cut():
    c, s = json.loads(json.dumps(client)), json.loads(json.dumps(server)); out = {y * W + x for y in range(H) for x in range(W) if not inside(x, y)}
    c["collisions"] = sorted(set(c["collisions"]) | out); s["collisions"] = sorted(set(s["collisions"]) | out); c["blocking"] = [i for i in c["blocking"] if i not in out]; c["plateau"] = [i for i in c["plateau"] if i not in out]
    for m in (c, s): m["doors"] = [d for d in m["doors"] if inside(d["x"], d["y"]) and inside(d["tx"], d["ty"])]; m["checkpoints"] = [p for p in m["checkpoints"] if inside(p["x"], p["y"])]
    s["roamingAreas"] = [a for a in s["roamingAreas"] if inside(a["x"], a["y"])]; s["chestAreas"] = [a for a in s["chestAreas"] if inside(a["tx"], a["ty"])]; s["staticChests"] = [a for a in s["staticChests"] if inside(a["x"], a["y"])]
    s["staticEntities"] = {k: v for k, v in s["staticEntities"].items() if inside(int(k) % W, (int(k) - 1) // W)}
    return c, s


c, s = cut(); hit_c, hit_s, plateau = set(c["collisions"]) | set(c["blocking"]), set(s["collisions"]), set(c["plateau"])
CELLS = [(x, y) for y in range(OUT[1], OUT[3]) for x in range(OUT[0], OUT[2])]; ROW_OUT = [(y - NORTH + 1) * 88 if y >= NORTH else 0 for y in range(TOP, H)]; ROW_ROOM = [0] * (H - TOP)
for y in sorted({y for _, b in ROOMS for y in range(b, min(b + ROOM_H, H))}):
    ROW_ROOM[y - TOP] = len(CELLS); CELLS += [(x, y) for x in range(112, 172)]
AT = {p: i for i, p in enumerate(CELLS)}


def pieces():
    """Which cells are joined on foot, whatever stands on them. 0: a wall. Ground that nobody can get to becomes wall, on both maps."""
    piece, n = {}, 0
    for p in CELLS:
        if p in piece or p[1] * W + p[0] in hit_c: continue
        n += 1; piece[p] = n; todo = [p]
        for x, y in todo:
            for q in ((x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)):
                if q in AT and q not in piece and q[1] * W + q[0] not in hit_c: piece[q] = n; todo.append(q)
    used = {piece.get((x, y)) for d in c["doors"] for x, y in ((d["x"], d["y"]), (d["tx"], d["ty"]))} - {None}; number = {p: i + 1 for i, p in enumerate(sorted(used))}
    for x, y in CELLS:
        if piece.get((x, y)) not in used: hit_c.add(y * W + x); hit_s.add(y * W + x)
    c["collisions"] = sorted(hit_c); s["collisions"] = sorted(hit_s)
    return [number.get(piece.get(p), 0) for p in CELLS], len(number)


def groups():
    """Which groups of entities a player sees, as Map.getAdjacentGroupPositions() of server/js/map.js gives them, with its slip: a group behind a
    door is left out when any group before it in the list has the same x."""
    of = lambda x, y: ((x - 1) // 28, (y - 1) // 12); doors, near = {}, {}
    for d in s["doors"]: doors.setdefault(of(d["x"], d["y"]), []).append(of(d["tx"], d["ty"]))
    for g in {of(x, y) for x, y in CELLS if y * W + x not in hit_s}:
        l = [(g[0] + dx, g[1] + dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
        for d in doors.get(g, []):
            if not any(p[0] == d[0] for p in l): l.append(d)
        near[g] = {p for p in l if 0 <= p[0] < W // 28 and 0 <= p[1] < H // 12}
    return near


def main():
    piece, n = pieces(); assert n < 16; on = {p for p, k in zip(CELLS, piece) if k}; assert all(q in AT for x, y in on for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))), "open ground at the edge of the tables"; (ROOT / "gen").mkdir(exist_ok=True); (ROOT / "gen/world_client.json").write_text(json.dumps(c)); (ROOT / "gen/world_server.json").write_text(json.dumps(s)); doors = {(d["x"], d["y"]) for d in c["doors"]}
    flags = [p | (y * W + x in plateau) << 4 | (y * W + x in hit_c) << 5 | (y * W + x in hit_s) << 6 | ((x, y) in doors) << 7 for (x, y), p in zip(CELLS, piece)]; assert not plateau & {y * W + x for (x, y), p in zip(CELLS, piece) if p == piece[AT[60, 260]]}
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
    people.sort(); assert len({p[0] for p in people}) == len(people); slot = {p[0]: i for i, p in enumerate(people)}
    near = groups(); names = sorted(near, key=lambda g: (g[0], g[1])); index = {g: i for i, g in enumerate(names)}; assert len(names) <= 40
    kind = lambda v: 1 if v == "player" else 37 if v == "chest" else KINDS[v]; row = lambda v: ", ".join(map(str, v)); lines = lambda v, k=40: ",\n    ".join(row(v[i:i + k]) for i in range(0, len(v), k)); o = {"u": 1, "d": 2, "l": 3, "r": 4}
    h = f"""/* Made by bake/world.py from the original's map. */
#define ROW_TOP {TOP}
#define NORTH {NORTH}
#define CELLS {len(CELLS)}
#define PEOPLE {len(people)}
#define PLAYER {slot[PLAYER_ID]}
#define MOVERS {sum(p[4] != 0 for p in people) + 1}
#define THINGS_KEPT {len(items)}
#define GROUPS {len(names)}
/* where a row begins in cells[]: out of doors (x < 88), and in the rooms (from x = 112) */
static const u16 row_out[{H - TOP}] = {{{row(ROW_OUT)}}};
static const u16 row_room[{H - TOP}] = {{{row(ROW_ROOM)}}};
/* bits 0-3: which piece of ground, 0 for a wall. 16: a plateau. 32: closed on the client's map. 64: closed on the server's. 128: a door */
static const u8 cells[(CELLS + 3) / 4 * 4] __attribute__((aligned(4))) = {{
    {lines(flags)}}};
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
/* Groups are 28 x 12 cells. group_at[x][y - {min(g[1] for g in names)}] is a group's number, or 255; sees[a][b >> 3] has bit b & 7 when a player in group a sees who is in group b. */
#define GROUP_TOP {min(g[1] for g in names)}
static const u8 group_at[6][{max(g[1] for g in names) - min(g[1] for g in names) + 1}] = {{{", ".join("{" + row(index.get((x, y), 255) for y in range(min(g[1] for g in names), max(g[1] for g in names) + 1)) + "}" for x in range(6))}}};
static const u8 sees[GROUPS][5] = {{{", ".join("{" + row(sum(1 << index[b] for b in names if a in near[b]).to_bytes(5, "little")) + "}" for a in names)}}};
"""
    (ROOT / "gen/world.h").write_text(h, newline="\n"); print(len(CELLS), "cells,", n, "pieces of ground,", len(people), "people,", sum(p[4] != 0 for p in people), "of them mobs,", len(items), "things,", len(names), "groups")


if __name__ == "__main__": main()
