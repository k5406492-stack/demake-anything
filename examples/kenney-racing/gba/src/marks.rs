//! Skid marks and tyre smoke, both dropped by the back wheels when the truck slides.
use crate::{art, project};
use agb::display::{
    GraphicsFrame, Priority,
    object::{DynamicSprite16, GraphicsMode, Object, PaletteVramSingle, Size, SpriteVram},
};
use agb::fixnum::vec2;
use alloc::vec::Vec;
use racing_sim::{Car, ONE, cos, length, sin};

const SKIDS: usize = 56;
const PUFFS: usize = 12;
const PUFF_LIFE: i32 = 48;
/// A new mark is laid each time a wheel has moved this far.
const STEP: i32 = ONE * 45 / 100;

#[derive(Clone, Copy, Default)]
struct Puff {
    x: i32,
    y: i32,
    life: i32,
}

pub struct Marks {
    skid: Vec<SpriteVram>,
    smoke: Vec<SpriteVram>,
    laid: [(i16, i16, u8); SKIDS],
    count: usize,
    next: usize,
    wheel: [Option<(i32, i32)>; 2],
    puffs: [Puff; PUFFS],
    puff: usize,
}

impl Marks {
    pub fn new() -> Self {
        let load = |data: &[u8], size, bytes: usize, p: &PaletteVramSingle| {
            data.chunks_exact(bytes).map(|c| DynamicSprite16::from_bytes(size, c).to_vram(p.clone())).collect()
        };
        Self {
            skid: load(tiles!("../gfx/skid.bin"), Size::S8x8, 32, &(&art::SKID_COLOURS).into()),
            smoke: load(tiles!("../gfx/smoke.bin"), Size::S16x16, 128, &(&art::SMOKE_COLOURS).into()),
            laid: [(0, 0, 0); SKIDS],
            count: 0,
            next: 0,
            wheel: [None; 2],
            puffs: [Puff::default(); PUFFS],
            puff: 0,
        }
    }
    pub fn clear(&mut self) {
        (self.count, self.next, self.wheel) = (0, 0, [None; 2]);
        self.puffs = [Puff::default(); PUFFS];
    }
    pub fn count(&self) -> i32 {
        self.count as i32
    }
    pub fn update(&mut self, car: &Car) {
        for p in &mut self.puffs {
            p.life = (p.life - 1).max(0);
        }
        let drift = car.drift();
        if drift <= ONE / 2 || car.speed.abs() <= ONE * 15 / 100 {
            self.wheel = [None; 2];
            return;
        }
        let (s, c) = (sin(car.heading()), cos(car.heading()));
        let part = |a: i32, k: i32| ((a as i64 * k as i64) >> 16) as i32;
        const SIDE: i32 = ONE * 275 / 1000;
        const BACK: i32 = ONE * 33 / 100;
        for i in 0..2 {
            let side = if i == 0 { SIDE } else { -SIDE };
            let (x, z) = (car.x + part(c, side) - part(s, BACK), car.z - part(s, side) - part(c, BACK));
            let Some((ox, oz)) = self.wheel[i] else {
                self.wheel[i] = Some((x, z));
                continue;
            };
            let (dx, dz) = (x - ox, z - oz);
            if length(dx, dz) < STEP {
                continue;
            }
            self.wheel[i] = Some((x, z));
            // Pick the drawn streak whose direction is nearest.
            let along = |k: i32| (part(sin(k * 2048), dx) + part(cos(k * 2048), dz)).abs();
            let k = (0..16).max_by_key(|&k| along(k)).unwrap_or(0);
            let (px, py) = project((x + ox) / 2, (z + oz) / 2);
            self.laid[self.next] = (px as i16, py as i16, k as u8);
            self.next = (self.next + 1) % SKIDS;
            self.count = (self.count + 1).min(SKIDS);
        }
        if drift > ONE * 7 / 10 && car.tick % 5 == 0 {
            let side = if car.tick % 10 == 0 { SIDE } else { -SIDE };
            let (x, y) = project(car.x + part(c, side) - part(s, BACK), car.z - part(s, side) - part(c, BACK));
            self.puffs[self.puff] = Puff { x, y, life: PUFF_LIFE };
            self.puff = (self.puff + 1) % PUFFS;
        }
    }
    pub fn show_smoke(&self, frame: &mut GraphicsFrame, sx: i32, sy: i32) {
        for p in self.puffs.iter().filter(|p| p.life > 0) {
            let age = PUFF_LIFE - p.life;
            Object::new(self.smoke[(age / 12) as usize].clone())
                .set_pos(vec2(p.x - sx - 8, p.y - sy - 10 - age / 5))
                .set_priority(Priority::P2)
                .set_graphics_mode(GraphicsMode::AlphaBlending)
                .show(frame);
        }
    }
    pub fn show_skids(&self, frame: &mut GraphicsFrame, sx: i32, sy: i32) {
        for &(x, y, k) in &self.laid[..self.count] {
            let (x, y) = (x as i32 - sx - 4, y as i32 - sy - 4);
            if x > -8 && y > -8 && x < 240 && y < 160 {
                Object::new(self.skid[k as usize].clone())
                    .set_pos(vec2(x, y))
                    .set_priority(Priority::P3)
                    .set_graphics_mode(GraphicsMode::AlphaBlending)
                    .show(frame);
            }
        }
    }
}
