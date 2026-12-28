//! Engine, skid and crash sounds. The gearbox rules and volumes follow the original's Audio.js.
use agb::{
    fixnum::Num,
    include_wav,
    sound::mixer::{ChannelId, Mixer, SoundChannel, SoundData},
};
use racing_sim::{Car, ONE, cos, sin};

static LOW: SoundData = include_wav!("sfx/engine_low.wav");
static HIGH: SoundData = include_wav!("sfx/engine_high.wav");
static COAST: SoundData = include_wav!("sfx/engine_coast.wav");
static SKID: SoundData = include_wav!("sfx/skid.wav");
static KNOCK: SoundData = include_wav!("sfx/knock.wav");
static CRASH: [SoundData; 2] = [include_wav!("sfx/crash1.wav"), include_wav!("sfx/crash2.wav")];

const fn q(v: f64) -> i32 {
    (v * 65536.0) as i32
}
fn mul(a: i32, b: i32) -> i32 {
    ((a as i64 * b as i64) >> 16) as i32
}

pub struct Sound {
    engine: [Option<ChannelId>; 3],
    skid: Option<ChannelId>,
    rpm: i32,
    gear: i32,
    wait: i32,
    load: i32,
    level: i32,
    skid_level: i32,
    skid_speed: i32,
    quiet_since_hit: u32,
    hits: usize,
}

impl Sound {
    pub fn new(mixer: &mut Mixer) -> Self {
        let mut start = |d: SoundData| {
            let mut c = SoundChannel::new_high_priority(d);
            c.should_loop().volume(Num::from_raw(0));
            mixer.play_sound(c)
        };
        Self {
            engine: [start(LOW), start(HIGH), start(COAST)],
            skid: start(SKID),
            rpm: 0,
            gear: 0,
            wait: 0,
            load: 0,
            level: 0,
            skid_level: 0,
            skid_speed: ONE,
            quiet_since_hit: 0,
            hits: 0,
        }
    }
    /// Engine speed from 0 to 255, for telemetry.
    pub fn rpm(&self) -> i32 {
        (self.rpm >> 8).clamp(0, 255)
    }
    fn set(mixer: &mut Mixer, id: &Option<ChannelId>, volume: i32, speed: i32) {
        if let Some(c) = id.as_ref().and_then(|id| mixer.channel(id)) {
            // agb 0.25.0 overruns its copy buffer at a speed of exactly 1.5 (fixed after that release).
            let speed = if speed >> 8 == q(1.5) >> 8 { q(1.51) } else { speed };
            c.volume(Num::<i16, 8>::from_raw((volume >> 8) as i16)).playback(Num::<u32, 8>::from_raw((speed >> 8) as u32));
        }
    }
    pub fn update(&mut self, mixer: &mut Mixer, car: &Car, gas: i32, hit: i32, on: bool) {
        let speed = (car.speed / 3 * 2).abs().min(ONE); // the original divides by its top speed of 1.5
        let load = if gas > 0 { ONE } else { 0 };

        // Three gears: revs climb inside a gear, drop on each change.
        const GEAR: i32 = ONE / 3;
        let in_gear = ((speed - self.gear * GEAR) * 3).clamp(0, ONE);
        let goal = (mul(in_gear, q(0.85)) + load / 5).clamp(0, q(1.05));
        let rate = if goal > self.rpm { mul(q(4.0 / 60.0), q(0.3) + load) } else { q(4.0 / 60.0) };
        self.rpm += mul(goal - self.rpm, rate);
        self.wait = (self.wait - 1).max(0);
        if self.wait == 0 {
            if self.rpm > q(0.92) && self.gear < 2 && load > 0 {
                (self.gear, self.rpm, self.wait) = (self.gear + 1, q(0.45), 21);
            } else if self.rpm < q(0.35) && self.gear > 0 {
                (self.gear, self.rpm, self.wait) = (self.gear - 1, q(0.78), 21);
            }
        }
        let cut = self.wait > 14;
        self.load += mul((if cut { 0 } else { load }) - self.load, q(0.24));
        let want = if on { q(0.12) + mul(speed + load / 2, q(0.37)) } else { 0 };
        self.level += mul(want - self.level, q(0.19));

        // Blend three recordings of the original's engine synth, each sped up or down to the revs.
        let real = 1000 + mul(5700, self.rpm);
        let high = ((real - 2400) * (ONE / 1400)).clamp(0, ONE);
        let power = mul(self.level, self.load);
        Self::set(mixer, &self.engine[0], mul(power, ONE - high), real * (ONE / 2200));
        Self::set(mixer, &self.engine[1], mul(power, high), real * (ONE / 4400));
        Self::set(mixer, &self.engine[2], mul(self.level, ONE - self.load) * 3 / 4, real * (ONE / 2200));

        let drift = car.drift();
        let want = if on && drift > ONE / 2 { q(0.14) + mul((drift - ONE / 2).min(ONE * 3 / 2), q(0.26)) } else { 0 };
        self.skid_level += mul(want - self.skid_level, q(0.28));
        self.skid_speed += (car.speed.abs().clamp(ONE, 3 * ONE) - self.skid_speed) / 10;
        Self::set(mixer, &self.skid, self.skid_level, self.skid_speed);

        // One crash per contact, as loud as the truck was fast.
        if hit > 0 {
            if self.quiet_since_hit > 6 && on {
                let h = car.heading();
                let v = (mul(car.vx, sin(h)) + mul(car.vz, cos(h))).abs();
                let data = if v < q(2.5) { KNOCK } else { CRASH[self.hits & 1] };
                self.hits += 1;
                let mut c = SoundChannel::new(data);
                c.volume(Num::<i16, 8>::from_raw(((v / 6).clamp(q(0.03), q(1.0)) >> 8) as i16))
                    .playback(Num::<u32, 8>::from_raw(230 + (car.tick % 52)));
                mixer.play_sound(c);
            }
            self.quiet_since_hit = 0;
        } else {
            self.quiet_since_hit += 1;
        }
    }
}
