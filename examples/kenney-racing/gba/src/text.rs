//! Title, lap clock and messages, all drawn with small sprites.
use agb::display::{
    GraphicsFrame, Palette16, Priority, Rgb,
    object::{DynamicSprite16, Object, PaletteVramSingle, Size, SpriteVram},
};
use agb::fixnum::vec2;
use alloc::vec::Vec;
use racing_sim::Laps;

const LETTERS: &str = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-':";
const fn colours(top: Rgb, low: Rgb) -> Palette16 {
    let mut c = [Rgb::new(0, 0, 0).to_rgb15(); 16];
    c[1] = top.to_rgb15();
    c[2] = Rgb::new(28, 32, 48).to_rgb15();
    c[3] = low.to_rgb15();
    c[4] = Rgb::new(255, 214, 92).to_rgb15();
    c[5] = Rgb::new(240, 112, 64).to_rgb15();
    Palette16::new(c)
}
static WHITE: Palette16 = colours(Rgb::new(255, 255, 255), Rgb::new(206, 216, 236));
static GREEN: Palette16 = colours(Rgb::new(144, 255, 152), Rgb::new(90, 241, 104));
static RED: Palette16 = colours(Rgb::new(255, 160, 160), Rgb::new(255, 110, 110));

pub struct Text {
    small: Vec<SpriteVram>,
    /// Clock digits in white, green (new best) and red (slower).
    big: [Vec<SpriteVram>; 3],
    logo: Vec<SpriteVram>,
}

/// Writes m:ss.cc for a number of 1/60 second ticks.
pub fn format_time(ticks: u32) -> [u8; 7] {
    let hundredths = (ticks.min(35999) * 100 + 30) / 60;
    let (m, s, c) = (hundredths / 6000, hundredths / 100 % 60, hundredths % 100);
    let d = |v: u32| b'0' + v as u8;
    [d(m), b':', d(s / 10), d(s % 10), b'.', d(c / 10), d(c % 10)]
}

impl Text {
    pub fn new() -> Self {
        let load = |data: &[u8], size, bytes: usize, p: &'static Palette16| {
            let p: PaletteVramSingle = p.into();
            data.chunks_exact(bytes).map(|c| DynamicSprite16::from_bytes(size, c).to_vram(p.clone())).collect::<Vec<_>>()
        };
        let digits = tiles!("../gfx/big.bin");
        Self {
            small: load(tiles!("../gfx/small.bin"), Size::S8x8, 32, &WHITE),
            big: [&WHITE, &GREEN, &RED].map(|p| load(digits, Size::S8x16, 64, p)),
            logo: load(tiles!("../gfx/logo.bin"), Size::S64x32, 1024, &WHITE),
        }
    }
    fn write(&self, frame: &mut GraphicsFrame, mut x: i32, y: i32, words: impl Iterator<Item = u8>) {
        for ch in words {
            if let Some(i) = LETTERS.bytes().position(|l| l == ch) {
                Object::new(self.small[i].clone()).set_pos(vec2(x, y)).set_priority(Priority::P0).show(frame);
            }
            x += if ch == b' ' { 4 } else { 6 };
        }
    }
    pub fn centred(&self, frame: &mut GraphicsFrame, y: i32, words: &str) {
        let wide: i32 = words.bytes().map(|c| if c == b' ' { 4 } else { 6 }).sum();
        self.write(frame, 120 - wide / 2, y, words.bytes());
    }
    pub fn logo(&self, frame: &mut GraphicsFrame) {
        for (i, part) in self.logo.iter().enumerate() {
            Object::new(part.clone()).set_pos(vec2(24 + i as i32 * 64, 8)).set_priority(Priority::P0).show(frame);
        }
    }
    pub fn hud(&self, frame: &mut GraphicsFrame, laps: &Laps, flash: (u32, bool)) {
        let lap = laps.lap.min(99);
        let n = [b'0' + (lap / 10) as u8, b'0' + (lap % 10) as u8];
        self.write(frame, 6, 6, b"LAP ".iter().chain(if lap > 9 { &n[..] } else { &n[1..] }).copied());
        // After a lap the clock shows that lap's time for a moment, in green for a new best.
        let (shown, digits) = match flash {
            (0, _) => (laps.now, &self.big[0]),
            (_, true) => (laps.last, &self.big[1]),
            (_, false) => (laps.last, &self.big[2]),
        };
        let mut x = 6;
        for ch in format_time(shown) {
            let i = match ch {
                b':' => 10,
                b'.' => 11,
                d => (d - b'0') as usize,
            };
            Object::new(digits[i].clone()).set_pos(vec2(x, 15)).set_priority(Priority::P0).show(frame);
            x += if i >= 10 { 5 } else { 7 };
        }
        for (y, name, t) in [(33, b"LAST ", laps.last), (42, b"BEST ", laps.best)] {
            if t > 0 {
                self.write(frame, 6, y, name.iter().copied().chain(format_time(t)));
            }
        }
    }
}
