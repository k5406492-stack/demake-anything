//! Writes capitals, digits and . - ' : with 8x8 sprites. Each letter costs one of the GBA's 128 sprites.
use agb::display::{
    GraphicsFrame, Palette16, Rgb15,
    object::{DynamicSprite16, Object, Size, SpriteVram},
};
use agb::fixnum::vec2;
use alloc::vec::Vec;

const LETTERS: &str = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-':";
static COLOURS: Palette16 = Palette16::new([
    Rgb15(0), Rgb15(0x7fff), Rgb15(0x1883), Rgb15(0), Rgb15(0), Rgb15(0), Rgb15(0), Rgb15(0),
    Rgb15(0), Rgb15(0), Rgb15(0), Rgb15(0), Rgb15(0), Rgb15(0), Rgb15(0), Rgb15(0),
]);

/// Loads a file made by tools/gfx.py, word-aligned so tiles copy quickly.
#[macro_export]
macro_rules! tiles {
    ($file:literal) => {{
        #[repr(align(4))]
        struct Aligned<T: ?Sized>(T);
        static DATA: &Aligned<[u8]> = &Aligned(*include_bytes!($file));
        &DATA.0
    }};
}

pub struct Text {
    letters: Vec<SpriteVram>,
}

impl Text {
    pub fn new() -> Self {
        let font: &[u8] = tiles!("../gfx/font.bin");
        Self { letters: font.chunks_exact(32).map(|c| DynamicSprite16::from_bytes(Size::S8x8, c).to_vram(&COLOURS)).collect() }
    }
    fn put(&self, frame: &mut GraphicsFrame, x: i32, y: i32, ch: u8) {
        if let Some(i) = LETTERS.bytes().position(|l| l == ch) {
            Object::new(self.letters[i].clone()).set_pos(vec2(x, y)).show(frame);
        }
    }
    /// Letters are 6 pixels apart.
    pub fn write(&self, frame: &mut GraphicsFrame, x: i32, y: i32, words: &str) {
        for (i, ch) in words.bytes().enumerate() {
            self.put(frame, x + i as i32 * 6, y, ch);
        }
    }
    pub fn number(&self, frame: &mut GraphicsFrame, x: i32, y: i32, mut n: u32) {
        let mut digits = [0u8; 10];
        let mut len = 0;
        loop {
            digits[len] = b'0' + (n % 10) as u8;
            len += 1;
            n /= 10;
            if n == 0 { break; }
        }
        for (i, d) in digits[..len].iter().rev().enumerate() {
            self.put(frame, x + i as i32 * 6, y, *d);
        }
    }
}
