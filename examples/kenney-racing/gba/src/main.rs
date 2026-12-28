//! Kenney's Starter Kit Racing (three.js version), demade for the Game Boy Advance.
//! The driving lives in the `racing-sim` crate, so the same code can be tested on a PC.
#![no_std]
#![no_main]
extern crate alloc;

/// `include_bytes!`, but word-aligned so tiles copy quickly.
#[macro_export]
macro_rules! tiles {
    ($file:literal) => {{
        #[repr(align(4))]
        struct Aligned<T: ?Sized>(T);
        static DATA: &Aligned<[u8]> = &Aligned(*include_bytes!($file));
        &DATA.0
    }};
}
mod art;
mod marks;
mod scroll;
mod sound;
mod telemetry;
mod text;

use agb::{
    display::{
        Priority,
        object::{DynamicSprite16, GraphicsMode, Object, PaletteVramSingle, Size, SpriteVram},
    },
    fixnum::{num, vec2},
    input::{Button, ButtonController},
    save::SaveSlotManager,
};
use marks::Marks;
use racing_sim::{Car, Laps, ONE, cos, length, sin, walls::DEMO};
use sound::Sound;
use text::Text;

const SAVE_NAME: [u8; 32] = *b"demake-anything kenney racing v1";

static TRUCK: &[u8] = tiles!("../gfx/truck.bin");
static SHADOW: &[u8] = tiles!("../gfx/shadow.bin");

#[derive(Clone, Copy, PartialEq)]
enum State {
    Title,
    Race,
    Paused,
}

/// Where a point on the ground lands on the map, in pixels.
pub fn project(x: i32, z: i32) -> (i32, i32) {
    let f = |v: i32, k: i32| ((v as i64 * k as i64) >> 32) as i32;
    (art::ORIGIN.0 + f(x - z, art::RIGHT), art::ORIGIN.1 + f(x + z, art::DOWN))
}

/// The original's camera: it runs ahead of the truck, but never lets it leave a 5-unit circle.
struct Camera {
    x: i32,
    z: i32,
}
impl Camera {
    const RADIUS: i32 = 5 * ONE;
    fn follow(&mut self, car: &Car, snap: bool) {
        let lead = (car.velocity() * 3).min(Self::RADIUS);
        let h = car.heading();
        let ahead = |s: i32| ((s as i64 * lead as i64) >> 16) as i32;
        let (gx, gz) = (car.x + ahead(sin(h)), car.z + ahead(cos(h)));
        if snap {
            (self.x, self.z) = (gx, gz);
        }
        // 1 - e^(-2/60) of the way each tick.
        const EASE: i64 = 2149;
        self.x += (((gx - self.x) as i64 * EASE) >> 16) as i32;
        self.z += (((gz - self.z) as i64 * EASE) >> 16) as i32;
        let (dx, dz) = (car.x - self.x, car.z - self.z);
        let far = length(dx, dz);
        if far > Self::RADIUS {
            let k = (((far - Self::RADIUS) as i64) << 16) / far as i64;
            self.x += ((dx as i64 * k) >> 16) as i32;
            self.z += ((dz as i64 * k) >> 16) as i32;
        }
    }
    /// Map pixel at the top left of the screen.
    fn corner(&self) -> (i32, i32) {
        const SHIFT: i32 = 46341; // one unit towards the viewer, split over x and z
        let (x, y) = project(self.x + SHIFT, self.z + SHIFT);
        ((x - 120).clamp(0, art::MAP_W - 240), (y - 80).clamp(0, art::MAP_H - 160))
    }
}

/// Holds the current 32x32 picture of something that turns, and swaps it only when needed.
struct Turning {
    sheet: &'static [u8],
    colours: PaletteVramSingle,
    shown: usize,
    sprite: SpriteVram,
}
impl Turning {
    fn new(sheet: &'static [u8], colours: PaletteVramSingle) -> Self {
        let sprite = Self::load(sheet, 0, &colours);
        Self { sheet, colours, shown: 0, sprite }
    }
    fn load(sheet: &[u8], i: usize, colours: &PaletteVramSingle) -> SpriteVram {
        DynamicSprite16::from_bytes(Size::S32x32, &sheet[i * 512..(i + 1) * 512]).to_vram(colours.clone())
    }
    fn get(&mut self, i: usize) -> SpriteVram {
        if i != self.shown {
            self.sprite = Self::load(self.sheet, i, &self.colours);
            self.shown = i;
        }
        self.sprite.clone()
    }
}

#[agb::entry]
fn main(mut gba: agb::Gba) -> ! {
    let mut gfx = gba.graphics.get();
    gfx.set_background_palettes(&art::LAND_COLOURS);
    let mut land = scroll::Scroller::new();

    let mut save: Option<SaveSlotManager> = gba.save.init_sram(1, SAVE_NAME).ok();
    let mut best: u32 = save.as_mut().and_then(|s| s.read(0).ok()).unwrap_or(0);

    let mut mixer = gba.mixer.mixer(agb::sound::mixer::Frequency::Hz18157);
    let mut sound = Sound::new(&mut mixer);
    let text = Text::new();
    let mut marks = Marks::new();
    let mut truck = Turning::new(TRUCK, (&art::TRUCK_COLOURS).into());
    let mut shadow = Turning::new(SHADOW, (&art::DARK_COLOURS).into());

    let mut keys = ButtonController::new();
    let mut car = Car::new();
    let mut laps = Laps::new(best);
    let mut camera = Camera { x: 0, z: 0 };
    let mut state = State::Title;
    let mut lean = 0i32;
    let mut flash = (0u32, false);
    let mut demo = (0usize, 0u16);
    let mut clock = 0u32;
    let mut loading = true;
    camera.follow(&car, true);

    loop {
        keys.update();
        clock += 1;
        let mut steer = 0;
        let mut gas = 0;
        let mut hit = 0;
        match state {
            _ if loading => {}
            State::Title => {
                // Replay one recorded drive while waiting.
                let (ticks, s, g) = DEMO[demo.0];
                (steer, gas) = (s as i32, g as i32);
                demo.1 += 1;
                if demo.1 >= ticks {
                    demo = (demo.0 + 1, 0);
                }
                if demo.0 >= DEMO.len() {
                    demo = (0, 0);
                    car = Car::new();
                    marks.clear();
                    camera.follow(&car, true);
                }
                if keys.is_just_pressed(Button::Start) || keys.is_just_pressed(Button::A) {
                    state = State::Race;
                    car = Car::new();
                    laps = Laps::new(best);
                    marks.clear();
                    camera.follow(&car, true);
                    loading = true;
                    (steer, gas) = (0, 0);
                }
            }
            State::Race => {
                let on = |b| keys.is_pressed(b) as i32;
                steer = on(Button::Right) - on(Button::Left);
                gas = (on(Button::A) | on(Button::Up)) - (on(Button::B) | on(Button::Down));
                if keys.is_just_pressed(Button::Start) {
                    state = State::Paused;
                }
            }
            State::Paused => {
                if keys.is_just_pressed(Button::Start) {
                    state = State::Race;
                } else if keys.is_just_pressed(Button::Select) {
                    state = State::Title;
                    car = Car::new();
                    demo = (0, 0);
                    marks.clear();
                    camera.follow(&car, true);
                    loading = true;
                }
            }
        }

        let moving = !loading && state != State::Paused;
        if moving {
            hit = car.step(steer, gas);
            camera.follow(&car, false);
            marks.update(&car);
            if state == State::Race && laps.update(&car, steer != 0 || gas != 0) {
                flash = (72, laps.best == laps.last && laps.best != best);
                if laps.best != best {
                    best = laps.best;
                    if let Some(s) = &mut save {
                        let _ = s.write(0, &best, &());
                    }
                }
            }
            flash.0 = flash.0.saturating_sub(1);
            // The picture leans and steers a few ticks behind the keys, like the original's easing.
            lean = (lean + steer * 2 - lean.signum() * (steer == 0) as i32).clamp(-8, 8);
        }
        sound.update(&mut mixer, &car, gas, hit, moving && state == State::Race);

        telemetry::stage(0);
        let (sx, sy) = camera.corner();
        loading &= !land.move_to(sx, sy);

        telemetry::stage(1);
        let mut frame = gfx.frame();
        if let Some((g, f)) = land.show(&mut frame) {
            frame.blend().object_transparency(num!(0.4375), num!(0.5625)).enable_background(g).enable_background(f);
        }
        if !loading {
            match state {
                State::Title => {
                    text.logo(&mut frame);
                    if clock & 32 == 0 {
                        text.centred(&mut frame, 112, "PRESS START");
                    }
                    text.centred(&mut frame, 146, "A DEMAKE. ART BY KENNEY");
                }
                State::Race | State::Paused => {
                    text.hud(&mut frame, &laps, flash);
                    if state == State::Paused {
                        text.centred(&mut frame, 68, "PAUSED");
                        text.centred(&mut frame, 84, "SELECT - BACK TO TITLE");
                    }
                }
            }
            let (px, py) = project(car.x, car.z);
            let at = vec2(px - sx - 16, py - sy - 16);
            let turn = ((car.heading() + 65536 / art::HEADINGS / 2) * art::HEADINGS >> 16) & (art::HEADINGS - 1);
            let pose = if lean > 3 { 2 } else if lean < -3 { 0 } else { 1 };
            Object::new(truck.get((pose * art::HEADINGS + turn) as usize)).set_pos(at).set_priority(Priority::P2).show(&mut frame);
            marks.show_smoke(&mut frame, sx, sy);
            Object::new(shadow.get(turn as usize))
                .set_pos(at)
                .set_priority(Priority::P2)
                .set_graphics_mode(GraphicsMode::AlphaBlending)
                .show(&mut frame);
            marks.show_skids(&mut frame, sx, sy);
        }
        telemetry::stage(2);
        mixer.frame();
        telemetry::publish(&telemetry::Frame { car: &car, laps: &laps, steer, gas, hit, state: if loading { -1 } else { state as i32 }, marks: marks.count(), rpm: sound.rpm() });
        frame.commit();
    }
}
