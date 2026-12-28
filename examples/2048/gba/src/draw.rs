//! Draws the game with the original's animations: 100 ms to slide, then 200 ms for new tiles to grow and merged
//! ones to pop, a "+4" that floats off the score, and the sheet that fades in over the board at the end.
use crate::art;
use agb::display::{
    Graphics, GraphicsFrame, Layer, Palette16, Priority,
    AffineMatrix,
    object::{AffineMatrixObject, AffineMode, DynamicSprite16, GraphicsMode, Object, ObjectAffine, Size, SpriteVram},
    tiled::{RegularBackground, RegularBackgroundSize, TileEffect, TileFormat, TileSet, TileSetting},
};
use agb::fixnum::{Num, vec2};
use alloc::vec::Vec;
use sim::{Game, Kind, Message};

/// Loads a file made by bake/art.py, word-aligned so tiles copy quickly.
macro_rules! file {
    ($file:literal) => {{
        #[repr(align(4))]
        struct Aligned<T: ?Sized>(T);
        static DATA: &Aligned<[u8]> = &Aligned(*include_bytes!($file));
        &DATA.0
    }};
}

// SAFETY: the files are aligned by file! and hold whole 32-byte tiles.
static PAGE: TileSet = unsafe { TileSet::new(file!("../gfx/page.bin"), TileFormat::FourBpp) };
static VEIL: TileSet = unsafe { TileSet::new(file!("../gfx/veil.bin"), TileFormat::FourBpp) };
static PAGE_MAP: &[u8] = file!("../gfx/page_map.bin");
static VEIL_MAP: &[u8] = file!("../gfx/veil_map.bin");
static OVER: &[u8] = file!("../gfx/over.bin");
static WON: &[u8] = file!("../gfx/won.bin");

/// Ticks: the delay before tiles grow, and before the sheet fades in (style/main.css: 100 ms and 1200 ms).
const GROW_AFTER: usize = 6;
const FADE_AFTER: usize = 72;

pub struct Pictures {
    page: RegularBackground,
    veils: [RegularBackground; 2],
    tiles: Vec<SpriteVram>,
    figures: [Vec<SpriteVram>; 2],
    messages: [Vec<SpriteVram>; 2],
}

fn sprites(size: Size, bytes: &[u8], palette: &'static Palette16) -> Vec<SpriteVram> {
    bytes.chunks_exact(size.size_bytes_16()).map(|b| DynamicSprite16::from_bytes(size, b).to_vram(palette)).collect()
}

fn word(map: &[u8], i: usize) -> u16 {
    u16::from_le_bytes([map[i * 2], map[i * 2 + 1]])
}

fn setting(number: u16, palette: u8) -> TileSetting {
    TileSetting::new(number & 0x3fff, TileEffect::new(number & 1 << 14 != 0, number & 1 << 15 != 0, palette))
}

impl Pictures {
    pub fn new(gfx: &mut Graphics) -> Self {
        gfx.set_background_palettes(&art::PAGE);
        let sheet = |priority| RegularBackground::new(priority, RegularBackgroundSize::Background32x32, TileFormat::FourBpp);
        let (mut page, mut veils) = (sheet(Priority::P3), [sheet(Priority::P1), sheet(Priority::P1)]);
        for i in 0..600 {
            let at = vec2(i as i32 % 30, i as i32 / 30);
            page.set_tile(at, &PAGE, setting(word(PAGE_MAP, i * 2), word(PAGE_MAP, i * 2 + 1) as u8));
            for (veil, palette) in veils.iter_mut().zip([art::VEIL_OVER, art::VEIL_WON]) {
                veil.set_tile(at, &VEIL, setting(word(VEIL_MAP, i), palette));
            }
        }
        let tiles = file!("../gfx/tiles.bin")
            .chunks_exact(512)
            .enumerate()
            .map(|(i, b)| DynamicSprite16::from_bytes(Size::S32x32, b).to_vram(&art::TILES[i.min(11)]))
            .collect();
        let figures = [0, 1].map(|i| sprites(Size::S8x16, file!("../gfx/figures.bin"), &art::FIGURES[i]));
        let messages = [(OVER, 0), (WON, 1)].map(|(b, i)| sprites(Size::S64x32, b, &art::MESSAGES[i]));
        Self { page, veils, tiles, figures, messages }
    }

    pub fn draw(&self, frame: &mut GraphicsFrame, game: &Game) {
        let t = (game.tick - game.shown_at) as usize;
        let page = self.page.show(frame);

        // The first sprite shown is on top.
        let message = match game.message() {
            Message::None => None,
            Message::Over => Some(0),
            Message::Won => Some(1),
        };
        if let (Some(m), true) = (message, t >= FADE_AFTER) {
            let veil = self.veils[m].show(frame);
            let solid = art::FADE[(t - FADE_AFTER).min(art::FADE.len() - 1)];
            let half = Num::from_raw(solid);
            frame
                .blend()
                .alpha(half, Num::new(1) - half)
                .enable_background(Layer::Top, veil)
                .enable_background(Layer::Bottom, page)
                .enable_object(Layer::Bottom)
                .enable_backdrop(Layer::Bottom);
            // A see-through sprite would show the sheet at full strength behind it, so the words do not fade.
            // They come in when the sheet is half way.
            if solid >= 4 {
                for (i, piece) in self.messages[m].iter().enumerate() {
                    Object::new(piece.clone())
                        .set_pos(vec2(art::BOARD_X + i as i32 % 3 * 64, art::BOARD_Y + 62 + i as i32 / 3 * 32))
                        .set_priority(Priority::P0)
                        .show(frame);
                }
            }
        } else if game.gain > 0 && t < art::RISE.len() {
            let (down, solid) = art::RISE[t];
            let solid = Num::from_raw(solid);
            frame.blend().object_transparency(solid, Num::new(1) - solid).enable_background(page);
            self.number(frame, 1, art::SCORE_Y + down, game.gain, true);
        }
        self.number(frame, 0, art::SCORE_Y, game.score, false);
        self.number(frame, 0, art::BEST_Y, game.best, false);

        // Merged tiles go over the two they came from, which are left out once they are covered.
        let grown = t.saturating_sub(GROW_AFTER);
        let slid = art::SLIDE[t.min(art::SLIDE.len() - 1)];
        // The GBA can only draw so many sprite pixels on one line, and a tile larger than life needs a box of 64 x 64.
        // Six fit beside everything else. Seven or eight merges in one move grow to full size and stop there.
        let merges = game.shown().iter().filter(|s| s.kind == Kind::Merged).count();
        let mut covered = false;
        for (kind, sizes) in [(Kind::Merged, &art::POP), (Kind::New, &art::GROW)] {
            if grown == 0 {
                break;
            }
            // Asked for once a frame, so every tile that grows shares one matrix.
            let size = sizes.get(grown - 1).map(|s| if merges > 6 { (*s).max(256) } else { *s }).filter(|s| *s != 256);
            let matrix = size.map(|s| {
                let s: Num<i32, 8> = Num::from_raw(s);
                AffineMatrixObject::new(AffineMatrix::from_scale(vec2(s, s)))
            });
            let large = size.is_some_and(|s| s < 256);
            if kind == Kind::Merged {
                covered = size.is_none_or(|s| s <= 256);
            }
            for tile in game.shown().iter().filter(|s| s.kind == kind) {
                let (x, y) = square(tile.to);
                let picture = self.tiles[tile.exponent as usize - 1].clone();
                match &matrix {
                    None => _ = Object::new(picture).set_pos(vec2(x, y)).set_priority(Priority::P2).show(frame),
                    Some(m) if large => ObjectAffine::new(picture, m.clone(), AffineMode::AffineDouble)
                        .set_pos(vec2(x - 16, y - 16))
                        .set_priority(Priority::P2)
                        .show(frame),
                    Some(m) => ObjectAffine::new(picture, m.clone(), AffineMode::Affine)
                        .set_pos(vec2(x, y))
                        .set_priority(Priority::P2)
                        .show(frame),
                }
            }
        }
        for tile in game.shown().iter().filter(|s| s.kind == Kind::Slide) {
            if covered && game.shown().iter().any(|m| m.kind == Kind::Merged && m.to == tile.to) {
                continue;
            }
            let ((x0, y0), (x1, y1)) = (square(tile.from), square(tile.to));
            Object::new(self.tiles[tile.exponent as usize - 1].clone())
                .set_pos(vec2(x0 + ((x1 - x0) * slid + 128 >> 8), y0 + ((y1 - y0) * slid + 128 >> 8)))
                .set_priority(Priority::P2)
                .show(frame);
        }
    }

    /// A number in the middle of a score box.
    fn number(&self, frame: &mut GraphicsFrame, ink: usize, y: i32, mut n: u32, plus: bool) {
        let mut figures = [10usize; 11];
        let mut len = 0;
        loop {
            figures[len] = (n % 10) as usize;
            len += 1;
            n /= 10;
            if n == 0 {
                break;
            }
        }
        len += plus as usize;
        let x = art::BOX_X + (art::BOX_WIDTH - len as i32 * 8) / 2;
        for (i, f) in figures[..len].iter().rev().enumerate() {
            Object::new(self.figures[ink][*f].clone())
                .set_pos(vec2(x + i as i32 * 8, y))
                .set_priority(Priority::P2)
                .set_graphics_mode(if plus { GraphicsMode::AlphaBlending } else { GraphicsMode::Normal })
                .show(frame);
        }
    }
}

/// The corner of a square, in pixels. Squares are x * 4 + y.
fn square(i: u8) -> (i32, i32) {
    let i = i as i32;
    (art::BOARD_X + art::GAP + i / 4 * art::STEP, art::BOARD_Y + art::GAP + i % 4 * art::STEP)
}
