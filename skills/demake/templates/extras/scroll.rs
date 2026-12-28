//! Streams the big map into the GBA's small one. Copy into gba/src/ and set WIDE and HIGH.
//! Files: tiles.bin from gfx.TileSet, map.bin and front.bin as one u16 per square (0xffff = empty), and
//! colours.bin as one palette number per square.
//!
//! agb's own `InfiniteScrolledMap` leaves old tiles loaded off screen, which runs out of video memory on a
//! map where nearly every tile is different. This frees tiles as they leave, and loads rows one step early so
//! that a row and a column never have to be loaded in the same frame.
use crate::tiles;
use agb::display::{
    GraphicsFrame, Priority,
    tiled::{RegularBackground, RegularBackgroundId, RegularBackgroundSize, TileEffect, TileFormat, TileSet, TileSetting},
};
use agb::fixnum::vec2;

/// Which tile goes where: one u16 per map square, with mirror flags in the top two bits.
static GROUND: &[u8] = tiles!("../gfx/map.bin");
static FRONT: &[u8] = tiles!("../gfx/front.bin");
static COLOURS: &[u8] = tiles!("../gfx/colours.bin");
// SAFETY: `tiles!` aligns the data to a word and the file holds whole 32-byte tiles.
static LAND: TileSet = unsafe { TileSet::new(tiles!("../gfx/tiles.bin"), TileFormat::FourBpp) };

/// Map size in tiles.
const WIDE: i32 = 152;
const HIGH: i32 = 92;
/// Squares needed to cover the screen at any scroll position.
const COLUMNS: i32 = 31;
const ROWS: i32 = 21;

pub struct Scroller {
    ground: RegularBackground,
    front: RegularBackground,
    /// First loaded column, and the first and one-past-last loaded rows.
    left: i32,
    top: i32,
    end: i32,
    ready: bool,
}

fn pick(layer: &[u8], x: i32, y: i32) -> TileSetting {
    if !(0..WIDE).contains(&x) || !(0..HIGH).contains(&y) {
        return TileSetting::BLANK;
    }
    let i = (y * WIDE + x) as usize;
    let tile = u16::from_le_bytes([layer[i * 2], layer[i * 2 + 1]]);
    if tile == 0xffff {
        return TileSetting::BLANK;
    }
    TileSetting::new(tile & 0x3fff, TileEffect::new(tile & 1 << 14 != 0, tile & 1 << 15 != 0, COLOURS[i]))
}

impl Scroller {
    pub fn new() -> Self {
        let layer = |p| RegularBackground::new(p, RegularBackgroundSize::Background32x32, TileFormat::FourBpp);
        Self { ground: layer(Priority::P3), front: layer(Priority::P1), left: 0, top: 0, end: 0, ready: false }
    }
    fn load(&mut self, x: i32, y: i32) {
        self.ground.set_tile(vec2(x, y), &LAND, pick(GROUND, x, y));
        self.front.set_tile(vec2(x, y), &LAND, pick(FRONT, x, y));
    }
    fn free(&mut self, x: i32, y: i32) {
        self.ground.set_tile(vec2(x, y), &LAND, TileSetting::BLANK);
        self.front.set_tile(vec2(x, y), &LAND, TileSetting::BLANK);
    }
    fn row(&mut self, y: i32, load: bool) {
        for x in self.left..self.left + COLUMNS {
            if load { self.load(x, y) } else { self.free(x, y) }
        }
    }
    fn column(&mut self, x: i32, load: bool) {
        for y in self.top..self.end {
            if load { self.load(x, y) } else { self.free(x, y) }
        }
    }
    /// Moves the view to map pixel (px, py). Returns false while a jump to a new place is still loading.
    pub fn move_to(&mut self, px: i32, py: i32) -> bool {
        self.ground.set_scroll_pos(vec2(px, py));
        self.front.set_scroll_pos(vec2(px, py));
        let (x, y) = (px >> 3, py >> 3);
        if self.ready && ((x - self.left).abs() > 4 || y + ROWS < self.top || y > self.end) {
            self.ready = false;
        }
        if !self.ready {
            // A jump: empty one old row per frame, then fill two new ones per frame.
            if self.left != x || self.top != y {
                for _ in 0..4 {
                    if self.end > self.top {
                        self.end -= 1;
                        self.row(self.end, false);
                    }
                }
                if self.end > self.top {
                    return false;
                }
                (self.left, self.top, self.end) = (x, y, y);
            }
            for _ in 0..2 {
                self.row(self.end, true);
                self.end += 1;
            }
            self.ready = self.end >= y + ROWS;
            return self.ready;
        }
        let mut busy = false;
        while self.left < x {
            self.column(self.left, false);
            self.column(self.left + COLUMNS, true);
            self.left += 1;
            busy = true;
        }
        while self.left > x {
            self.left -= 1;
            self.column(self.left + COLUMNS, false);
            self.column(self.left, true);
            busy = true;
        }
        while self.top > y {
            self.top -= 1;
            self.row(self.top, true);
            busy = true;
        }
        while self.end < y + ROWS {
            self.row(self.end, true);
            self.end += 1;
            busy = true;
        }
        // On quiet frames, keep one spare row above and below, and drop anything further out.
        if !busy {
            if self.top < y - 1 {
                self.row(self.top, false);
                self.top += 1;
            } else if self.end > y + ROWS + 1 {
                self.end -= 1;
                self.row(self.end, false);
            } else if self.top > y - 1 {
                self.top -= 1;
                self.row(self.top, true);
            } else if self.end < y + ROWS + 1 {
                self.row(self.end, true);
                self.end += 1;
            }
        }
        true
    }
    pub fn show(&self, frame: &mut GraphicsFrame) -> Option<(RegularBackgroundId, RegularBackgroundId)> {
        self.ready.then(|| (self.ground.show(frame), self.front.show(frame)))
    }
}
