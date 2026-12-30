/* The ground: two layers of 64 x 32 tiles of which the screen shows a part. The map has 13,000 different tiles and the console room for about a thousand
   beside the figures, so tiles come and go. Each has its own place in video memory, which it shares only with tiles that are never loaded together with it:
   bake/art.py has seen to that. The world has six regions with colours and tiles of their own. Between two of them the screen goes dark for a moment. Cells are 16 x 16 pixels, four tiles. Everything is sent when the picture has ended. */
#ifndef GROUND_H
#define GROUND_H
#define VIEW_W 320
#define VIEW_H 208                      /* the bar covers the rest */
#define WIDE 21                         /* so many cells can be in view */
#define HIGH_ 14
#define MOST_WIDE 28                    /* so many are loaded at most: LOADED in bake/art.py */
#define PIECE_ 12                       /* so many are loaded in a frame, ahead of the time when they are needed */
#define SLOTS 936
#define T_GROUND 16
_Static_assert(GROUND_MOST <= SLOTS, "more tiles in one place than there is room for");
#define NONE 0xFFFF
#define NEW_MOST 128
static u16 lies_in[T_GROUND + SLOTS];   /* which tile is in a place now */
static s8 live_left[LIVES]; static u8 live_at[LIVES];
static const place_on_map_t *here; static const u16 *here_low, *here_top; static s16 left_, right_, top_, bottom_; static u8 at_once, ground_there, was_dark; static s16 view_at;       /* what is loaded: from left_ up to and without right_ */
static struct { u8 on, row, past; s16 at, next, end; } job;                      /* the column or row that is being loaded. past: at the far end */
static u16 new_place[NEW_MOST]; static u8 new_many; static u32 *new_art, *new_to;                      /* tiles that travel with the next picture */

static void ground_forget(void) { memset(lies_in, 255, sizeof lies_in); new_many = 0; }
static void tile_comes(u16 place, u16 id) {
    const u32 *a; if (id >= FIRST_LIVE) a = ground_tiles + ((u32)live_frames[live[id - FIRST_LIVE].first + live_at[id - FIRST_LIVE]] << 3); else a = ground_tiles + ((u32)id << 3);
    if (at_once) { vu32 *d = (vu32 *)0xC00000; *(vu32 *)0xC00004 = VDP_WRITE_VRAM_ADDR((u32)place << 5); *d = *a++; *d = *a++; *d = *a++; *d = *a++; *d = *a++; *d = *a++; *d = *a++; *d = *a; }
    else {
        if (new_many == NEW_MOST) { game.trouble |= 1; return; }
        if (!new_many) { new_to = new_art = DMA_allocateTemp(NEW_MOST * 16); if (!new_art) { game.trouble |= 1; return; } }
        new_place[new_many++] = place;
        __asm__ volatile("movem.l (%1),%%d0-%%d4/%%a2-%%a4\n\tmovem.l %%d0-%%d4/%%a2-%%a4,(%0)" : : "a"(new_to), "a"(a) : "d0", "d1", "d2", "d3", "d4", "a2", "a3", "a4", "memory"); new_to += 8;
    }
    lies_in[place] = id;
}
static inline u16 needs(const u16 *p) {                 /* an entry for the layer. Its tile is sent if it is not there */
    u16 e = p[0], *in = (u16 *)((u8 *)lies_in + (s16)((u16)(e + e) & 0xFFE)); if (*in != p[1]) tile_comes(e & 0x7FF, p[1]); return e;
}
static void send_words(const u16 *from, u16 to, u16 n, u16 step) {
    if (at_once) { VDP_setAutoInc(step); *(vu32 *)0xC00004 = VDP_WRITE_VRAM_ADDR((u32)to); while (n--) *(vu16 *)0xC00000 = *from++; VDP_setAutoInc(2); }
    else DMA_queueDma(DMA_VRAM, (void *)from, to, n, step);
}
static void load_cells(u8 row, s16 at, s16 from, u16 n) {                      /* n cells of a column or row, which do not wrap round in the layer */
    static u16 many_words[128]; u16 *b = at_once ? many_words : DMA_allocateTemp(n << 3), *c, w = n << 1, to, i; if (!b) { game.trouble |= 1; return; }
    s16 along = from - (row ? here->x : here->y), across = at - (row ? here->y : here->x), most = row ? here->w : here->h; u16 step = row ? 1 : here->w; const u16 *low, *p, *top; u8 inside = across >= 0 && across < (s16)(row ? here->h : here->w), l, r = row ? 4 : 2; u16 k;
    i = row ? (u16)across * here->w + along : (u16)along * here->w + across; low = here_low + i; top = here_top + i;
    for (c = b, i = n; i; i--, along++, low += step, top += step) {          /* c: this side of the layer below. w further the other side, then the same of the layer on top */
        if (!inside || along < 0 || along >= most) { u16 *z = c; for (l = 4; l; l--, z += w) z[0] = z[1] = 0; c += 2; continue; }
        p = ground_low + (*low << 3); { u16 *z = c; *z++ = needs(p); *z = needs(p + 6 - r); z += w - 1; *z++ = needs(p + r); *z = needs(p + 6); z += w - 1;
        if ((k = *top)) { p = ground_top + (k << 3); *z++ = p[0] ? needs(p) : 0; *z = p[6 - r] ? needs(p + 6 - r) : 0; z += w - 1; *z++ = p[r] ? needs(p + r) : 0; *z = p[6] ? needs(p + 6) : 0; }
        else { *z++ = 0; *z = 0; z += w - 1; *z++ = 0; *z = 0; } }
        c += 2;
    }
    if (row) { to = (at & 15) << 8 | (from & 31) << 2; i = 128; at = 2; } else { to = (from & 15) << 8 | (at & 31) << 2; i = 2; at = 128; }
    send_words(b, VDP_BG_B + to, w, at); send_words(b + w, VDP_BG_B + to + i, w, at); send_words(b + w * 2, VDP_BG_A + to, w, at); send_words(b + w * 3, VDP_BG_A + to + i, w, at);
}
static void job_start(u8 row, u8 past) {
    if (row && game.sliding) { s16 x = view_at >> 4; if (left_ < x) left_ = x; if (right_ > x + WIDE) right_ = x + WIDE; }              /* sliding up or down: only what can be seen */
    job.on = 1; job.row = row; job.past = past; job.next = row ? left_ : top_; job.end = row ? right_ : bottom_;
    if (row) { if (bottom_ - top_ == 16) { if (past) top_++; else bottom_--; } job.at = past ? bottom_ : top_ - 1; } else { if (right_ - left_ == MOST_WIDE) { if (past) left_++; else right_--; } job.at = past ? right_ : left_ - 1; }
}
static u16 job_run(u16 cells_) {                        /* says how many are left over when the column or row is done */
    while (cells_ && job.on) {
        u16 n = job.end - job.next, room = job.row ? 32 - (job.next & 31) : 16 - (job.next & 15); if (n > cells_) n = cells_; if (n > room) n = room;
        load_cells(job.row, job.at, job.next, n); job.next += n; cells_ -= n;
        if (job.next == job.end) { job.on = 0; if (job.row) { if (job.past) bottom_++; else top_--; } else if (job.past) right_++; else left_--; }
    }
    return cells_;
}
/* The region of one of the original's screens, by its corner */
static u8 region_at(s16 cam_x, s16 cam_y) { u16 a = (u16)(cam_x >> 4) / 28 * SCREENS_DOWN + (u16)(cam_y >> 4) / 12; return a < sizeof region_of ? region_of[a] : 0; }

/* Loads a piece of what will be needed soon. Sixteen rows fit in the layer and fourteen can be in view, so on the way up or down it can be two rows ahead. */
static s16 shown_x, shown_y, going_y; static u8 piece = PIECE_;
static void ground_ahead(void) {
    s16 x = shown_x >> 4, y = shown_y >> 4, more = game.x - shown_x > VIEW_W / 2 + 40 ? 5 : 2, less = 7 - more; u16 n = piece;      /* far on the side where the player is, because there the screen will slide */
    while (n) {
        if (!job.on) {
            if (going_y >= 0 && bottom_ < y + HIGH_ + 1 + (going_y > 0)) job_start(1, 1); else if (going_y <= 0 && top_ > y - 1 - (going_y < 0)) job_start(1, 0); else if (going_y) return; else if (right_ < x + WIDE + more) job_start(0, 1); else if (left_ > x - less) job_start(0, 0); else return;
        }
        n = job_run(n);
    }
}
static void go_dark(void) { VDP_waitVBlank(FALSE); VDP_setEnable(FALSE); }               /* between two pictures: in the middle of one, it would be torn */
/* Shows the map from this pixel on. After a jump everything is loaded behind a dark screen, which takes about three frames. */
static void ground_show(s16 vx, s16 vy, u8 region) {
    s16 x = vx >> 4, y = vy >> 4; const place_on_map_t *p = &places_on_map[region];
    view_at = shown_x = vx; going_y = vy - shown_y; shown_y = vy;
    if (p != here || !ground_there || x > right_ + 4 - WIDE || x < left_ - 4 || y > bottom_ + 3 - HIGH_ || y < top_ - 3) {
        go_dark(); at_once = was_dark = 1; if (p != here || !ground_there) PAL_setColors(0, ground_colours + p->colours * 32, 32, CPU);
        here = p; here_low = map_low + p->at; here_top = map_top + p->at; job.on = 0; left_ = right_ = x; top_ = y - 1; bottom_ = y + 15; while (right_ < x + WIDE) { job_start(0, 1); job_run(16); }
        at_once = 0; ground_there = 1; VDP_setHorizontalScroll(BG_A, -vx); VDP_setHorizontalScroll(BG_B, -vx); VDP_setVerticalScroll(BG_A, vy); VDP_setVerticalScroll(BG_B, vy); return;
    }
    for (;;) {                                          /* what is needed now, if it was not loaded ahead */
        u8 want = right_ < x + WIDE ? 1 : left_ > x ? 2 : bottom_ < y + HIGH_ ? 3 : top_ > y ? 4 : 0; if (!want) break;
        if (!job.on) job_start(want > 2, want & 1);
        job_run(32);
    }
    ground_ahead();
    VDP_setHorizontalScrollVSync(BG_A, -vx); VDP_setHorizontalScrollVSync(BG_B, -vx); VDP_setVerticalScrollVSync(BG_A, vy); VDP_setVerticalScrollVSync(BG_B, vy);
}
static void ground_live(void) {                         /* water, fires: a quarter of them on each picture */
    static u8 turn; u8 i, last; s8 *left; u8 *at; const live_t *l; if (!here) return;
    turn = (turn + 1) & 3; i = here->first_live + turn; last = here->first_live + here->lives; left = live_left + i; at = live_at + i; l = live + i;
    for (; i < last; i += 4, left += 4, at += 4, l += 4) {
        if ((*left -= 4) > 0) continue;
        *left += l->wait; if (++*at >= l->many) *at = 0;
        if (lies_in[l->home] == FIRST_LIVE + i) DMA_queueDma(DMA_VRAM, (void *)(ground_tiles + ((u32)live_frames[l->first + *at] << 3)), l->home << 5, 16, 2);
    }
}
static void ground_send(void) {                         /* the new tiles, neighbours together */
    u16 i, n;
    for (i = 0; i < new_many; i += n) { for (n = 1; i + n < new_many && new_place[i + n] == new_place[i] + n; n++) {} DMA_queueDma(DMA_VRAM, new_art + (i << 3), new_place[i] << 5, n << 4, 2); }
    new_many = 0; new_art = 0;
}
#endif
