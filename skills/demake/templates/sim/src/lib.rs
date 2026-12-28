//! The game's rules, with no graphics and no hardware. Built for the PC (to test against the original)
//! and for the GBA (to ship). No floating point: the GBA has no maths chip for it.
#![no_std]

#[derive(Clone, Copy, Default)]
pub struct Keys {
    pub x: i32,
    pub y: i32,
    pub a: bool,
}

pub struct Game {
    pub tick: u32,
    pub x: i32,
    pub y: i32,
    pub score: u32,
}

impl Game {
    /// `seed` feeds the game's random numbers, so a test can repeat a run exactly.
    pub fn new(_seed: u32) -> Self {
        Self { tick: 0, x: 116, y: 76, score: 0 }
    }
    /// One 1/60 second tick.
    pub fn step(&mut self, keys: Keys) {
        self.x = (self.x + keys.x).clamp(0, 232);
        self.y = (self.y + keys.y).clamp(0, 152);
        self.score += keys.a as u32;
        self.tick += 1;
    }
}
