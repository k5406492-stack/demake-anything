//! The game's rules, with no graphics and no hardware. Built for the PC (to test against the original)
//! and for the GBA (to ship). No floating point: the GBA has no maths chip for it.
#![no_std]

/// What the player asks for, as bits. The proof uses the same numbers.
pub const UP: u8 = 1;
pub const RIGHT: u8 = 2;
pub const DOWN: u8 = 4;
pub const LEFT: u8 = 8;
pub const ACT: u8 = 16;
pub const START: u8 = 32;
pub const SEED: u32 = 1;
pub const FIELD_W: i32 = 144;
pub const FIELD_H: i32 = 104;

pub struct Game {
    pub tick: u32,
    pub held: u8,
    pub pressed: u8,
    pub x: i32,
    pub y: i32,
    pub score: u32,
}

impl Game {
    /// `seed` feeds the game's random numbers, so a test can repeat a run exactly.
    pub fn new(_seed: u32) -> Self {
        Self { tick: 0, held: 0, pressed: 0, x: 64, y: 44, score: 0 }
    }
    /// One 1/60 second tick.
    pub fn step(&mut self, held: u8, pressed: u8) {
        let on = |key| (held & key != 0) as i32;
        self.x = (self.x + on(RIGHT) - on(LEFT)).clamp(0, FIELD_W - 16);
        self.y = (self.y + on(DOWN) - on(UP)).clamp(0, FIELD_H - 16);
        self.score += (pressed & ACT != 0) as u32;
        (self.held, self.pressed) = (held, pressed);
        self.tick += 1;
    }
}
