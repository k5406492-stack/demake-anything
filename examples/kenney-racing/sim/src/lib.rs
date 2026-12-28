//! The driving model of Kenney's Starter Kit Racing (three.js version), rebuilt in fixed point.
//!
//! The original rolls a sphere through a 3D physics engine. The track is flat, so this keeps only what
//! matters: the ball's velocity, its rolling speed, grip between the two, and round-against-box wall hits.
//! All values are Q16 fixed point (65536 = 1.0) and time moves in fixed 1/60 second ticks.
#![no_std]

pub mod walls;
use walls::*;

include!(concat!(env!("OUT_DIR"), "/sine.rs"));

pub const ONE: i32 = 1 << 16;
const RADIUS: i32 = ONE / 2;

/// A Q16 constant from a decimal.
const fn q(v: f64) -> i32 {
    (v * 65536.0) as i32
}
/// A Q30 factor from a decimal below 2.
const fn k(v: f64) -> i32 {
    (v * 1073741824.0) as i32
}
#[inline(always)]
fn mul(a: i32, b: i32) -> i32 {
    ((a as i64 * b as i64) >> 16) as i32
}
#[inline(always)]
fn scale(a: i32, k30: i32) -> i32 {
    ((a as i64 * k30 as i64 + (1 << 29)) >> 30) as i32
}
#[inline(always)]
fn rot(a: i32, c14: i32) -> i32 {
    ((a as i64 * c14 as i64) >> 14) as i32
}
fn isqrt(v: u32) -> u32 {
    let (mut rem, mut root, mut bit) = (v, 0u32, 1u32 << 30);
    while bit > rem {
        bit >>= 2;
    }
    while bit != 0 {
        if rem >= root + bit {
            rem -= root + bit;
            root = (root >> 1) + bit;
        } else {
            root >>= 1;
        }
        bit >>= 2;
    }
    root
}
/// Length of a Q16 vector, for lengths below about 100.
pub fn length(x: i32, z: i32) -> i32 {
    let (a, b) = (x.unsigned_abs(), z.unsigned_abs());
    let mut m = a.max(b);
    let mut s = 0;
    while m >= 1 << 15 {
        m >>= 1;
        s += 1;
    }
    let (a, b) = (a >> s, b >> s);
    // One extra bit pair of precision before the root, taken back by the final shift.
    let sum = a * a + b * b;
    if s >= 1 { (isqrt(sum) << s) as i32 } else { isqrt(sum) as i32 }
}
/// Sine of an angle where 65536 is a full turn.
pub fn sin(turn: i32) -> i32 {
    let t = turn & 0xffff;
    let (i, f) = ((t >> 6) as usize, t & 63);
    SINE[i] + (((SINE[i + 1] - SINE[i]) * f) >> 6)
}
pub fn cos(turn: i32) -> i32 {
    sin(turn + 0x4000)
}

/// A wall box: centre, direction, half thickness, half length.
pub struct Wall {
    pub x: i32,
    pub z: i32,
    pub c: i32,
    pub s: i32,
    pub thick: i32,
    pub len: i32,
}

impl Wall {
    /// Gap from the ball's edge to this wall, and the direction pointing away from the wall.
    #[cfg_attr(target_arch = "arm", unsafe(link_section = ".iwram.sim"), instruction_set(arm::a32))]
    #[inline(never)]
    fn gap(&self, x: i32, z: i32, within: i32) -> Option<(i32, i32, i32)> {
        let (dx, dz) = (x - self.x, z - self.z);
        // Too far away along either axis: skip the rotation.
        let far = self.len + self.thick + RADIUS + within;
        if dx.abs() > far || dz.abs() > far {
            return None;
        }
        let (lx, lz) = (rot(dx, self.c) - rot(dz, self.s), rot(dx, self.s) + rot(dz, self.c));
        let ex = lx - lx.clamp(-self.thick, self.thick);
        let ez = lz - lz.clamp(-self.len, self.len);
        let reach = RADIUS + within;
        if ex.abs() >= reach || ez.abs() >= reach {
            return None;
        }
        let (d, ux, uz) = if ez == 0 {
            (ex.abs(), ex.signum() * ONE, 0)
        } else if ex == 0 {
            (ez.abs(), 0, ez.signum() * ONE)
        } else {
            let d = length(ex, ez).max(1);
            (d, (ex << 14) / d << 2, (ez << 14) / d << 2)
        };
        if d >= reach || d == 0 {
            return None;
        }
        Some((d - RADIUS, rot(ux, self.c) + rot(uz, self.s), rot(uz, self.c) - rot(ux, self.s)))
    }
}

fn nearby(x: i32, z: i32) -> &'static [u8] {
    let (gx, gz) = (cell(x) - X0, cell(z) - Z0);
    if gx < 0 || gz < 0 || gx >= NX || gz >= NZ {
        return &[];
    }
    let i = (gz * NX + gx) as usize;
    &NEAR[START[i] as usize..START[i + 1] as usize]
}
/// Track cell number along one axis.
pub fn cell(v: i32) -> i32 {
    v.div_euclid(CELL)
}

#[derive(Clone, Default)]
pub struct Car {
    pub x: i32,
    pub z: i32,
    pub vx: i32,
    pub vz: i32,
    /// Rolling speed of the ball's surface. Grip pulls this and the velocity together.
    wx: i32,
    wz: i32,
    /// Heading in 1/2^32 turns; 0 faces +z.
    turn: u32,
    pub ang: i32,
    /// The original's `linearSpeed`: 1.5 is full throttle.
    pub speed: i32,
    accel: i32,
    /// Body lean in radians.
    pub roll: i32,
    pub tick: u32,
}

impl Car {
    pub fn new() -> Self {
        Self { x: q(3.5), z: q(5.0), ..Default::default() }
    }
    /// Heading where 65536 is a full turn.
    pub fn heading(&self) -> i32 {
        (self.turn >> 16) as i32
    }
    /// The original's `driftIntensity`. Skid marks start above 0.5.
    pub fn drift(&self) -> i32 {
        (self.speed - self.accel).abs() + self.roll.abs() * 2
    }
    pub fn velocity(&self) -> i32 {
        length(self.vx, self.vz)
    }

    /// Advance one tick. `steer` is -1 (left), 0, 1 (right); `gas` is -1, 0, 1.
    /// Returns how hard the car hit a wall this tick, or 0.
    pub fn step(&mut self, steer: i32, gas: i32) -> i32 {
        let hit = self.roll_ball();
        self.drive(steer, gas);
        self.tick += 1;
        hit
    }

    // On the GBA, run from fast memory in the 32-bit instruction set: about three times quicker.
    #[cfg_attr(target_arch = "arm", unsafe(link_section = ".iwram.sim"), instruction_set(arm::a32))]
    #[inline(never)]
    fn roll_ball(&mut self) -> i32 {
        const LIN: i32 = k(1.0 - 0.1 / 60.0);
        const ANG: i32 = k(1.0 - 4.0 / 60.0);
        const DT: i32 = k(1.0 / 60.0);
        const GRIP: i32 = q(5.0 * 9.81 * 1.5 / 60.0);
        const NEAR_WALL: i32 = q(0.02);
        self.vx = scale(self.vx, LIN);
        self.vz = scale(self.vz, LIN);
        self.wx = scale(self.wx, ANG);
        self.wz = scale(self.wz, ANG);

        let list = nearby(self.x, self.z);
        let mut touch = [(0i32, 0i32, 0i32, 0i32, 0i32); 4];
        let mut n = 0;
        let mut hit = 0;
        for &i in list {
            if let Some((g, nx, nz)) = WALLS[i as usize].gap(self.x, self.z, NEAR_WALL) {
                let into = mul(self.vx, nx) + mul(self.vz, nz);
                // Fast hits bounce back a tenth, like the original's restitution.
                let want = if into < -ONE { -into / 10 } else { 0 };
                hit = hit.max(-into);
                touch[n] = (nx, nz, want, 0, g);
                n += 1;
                if n == touch.len() {
                    break;
                }
            }
        }
        // The ball is dropped onto the track at the start and cannot grip until it lands.
        let limit = if self.tick < 7 { 0 } else { GRIP };
        let (mut fx, mut fz) = (0, 0);
        for _ in 0..if n > 0 { 6 } else { 1 } {
            const SHARE: i32 = k(1.0 / 3.5);
            let (ox, oz) = (fx, fz);
            fx += scale(self.wx - self.vx, SHARE);
            fz += scale(self.wz - self.vz, SHARE);
            if fx.abs() + fz.abs() > limit {
                let m = length(fx, fz);
                if m > limit {
                    fx = mul(fx, limit) / (m >> 8).max(1) << 8;
                    fz = mul(fz, limit) / (m >> 8).max(1) << 8;
                }
            }
            let (dx, dz) = (fx - ox, fz - oz);
            self.vx += dx;
            self.vz += dz;
            self.wx -= dx * 5 / 2;
            self.wz -= dz * 5 / 2;
            for t in &mut touch[..n] {
                let into = mul(self.vx, t.0) + mul(self.vz, t.1);
                let new = (t.3 + t.2 - into).max(0);
                let d = new - t.3;
                t.3 = new;
                self.vx += mul(d, t.0);
                self.vz += mul(d, t.1);
            }
        }

        // Move, stopping at the first wall in the way.
        let (dx, dz) = (scale(self.vx, DT), scale(self.vz, DT));
        let mut part = ONE;
        let mut wall = None;
        for &i in list {
            let w = &WALLS[i as usize];
            if let Some((after, nx, nz)) = w.gap(self.x + dx, self.z + dz, 0)
                && after < 0
                && mul(dx, nx) + mul(dz, nz) < 0
            {
                let before = w.gap(self.x, self.z, ONE).map_or(0, |g| g.0).max(0);
                let f = (before << 12) / (before - after) << 4;
                if f < part {
                    part = f;
                    wall = Some((nx, nz));
                }
            }
        }
        if let Some((nx, nz)) = wall {
            const SLOP: i32 = q(0.02);
            let into = -(mul(dx, nx) + mul(dz, nz));
            if into > 0 {
                part += (ONE - part).min((SLOP << 12) / into << 4);
            }
            let v = -(mul(self.vx, nx) + mul(self.vz, nz));
            if v > 0 {
                hit = hit.max(v);
                let back = v + if v > ONE { v / 10 } else { 0 };
                self.vx += mul(back, nx);
                self.vz += mul(back, nz);
            }
        }
        self.x += mul(dx, part);
        self.z += mul(dz, part);
        for t in &touch[..n] {
            let deep = -t.4 - NEAR_WALL;
            if deep > 0 {
                self.x += mul(t.0, deep / 5);
                self.z += mul(t.1, deep / 5);
            }
        }
        hit
    }

    fn drive(&mut self, steer: i32, gas: i32) {
        const DT4: i32 = k(4.0 / 60.0);
        /// One tick of turning, from radians per second to 1/2^32 turns, times 2^-8.
        const TURN: i64 = (4294967296.0 / core::f64::consts::TAU / 60.0 / 256.0) as i64;
        let way = if self.speed != 0 {
            self.speed.signum()
        } else if gas != 0 {
            gas
        } else {
            1
        };
        let grip = self.speed.abs().clamp(q(0.2), ONE);
        self.ang += scale(-steer * way * grip * 4 - self.ang, DT4);
        self.turn = self.turn.wrapping_add(((self.ang as i64 * TURN) >> 8) as u32);

        if gas < 0 && self.speed > q(0.01) {
            self.speed -= scale(self.speed, k(8.0 / 60.0));
        } else if gas < 0 {
            self.speed += scale(-ONE / 2 - self.speed, k(2.0 / 60.0));
        } else {
            self.speed += scale(gas * (ONE * 3 / 2) - self.speed, k(1.5 / 60.0));
        }
        self.speed = scale(self.speed, k(1.0 - 0.1 / 60.0));

        let push = scale(self.speed, k(100.0 * 0.5 / 60.0));
        let h = self.heading();
        self.wx += mul(sin(h), push);
        self.wz += mul(cos(h), push);

        let goal = self.speed + mul(self.speed, self.speed.abs()) / 4;
        self.accel += scale(goal - self.accel, k(1.0 / 60.0));
        self.roll += scale(-steer * (self.speed / 5) - self.roll, k(5.0 / 60.0));
    }
}

/// The original's lap rules: the clock starts with the first key press, and a lap counts when the car has
/// been through every piece of the track and then crosses the finish line forwards.
#[derive(Clone, Default)]
pub struct Laps {
    pub running: bool,
    /// Ticks since this lap began.
    pub now: u32,
    pub lap: u32,
    pub last: u32,
    pub best: u32,
    seen: u32,
    before: Option<i32>,
}

impl Laps {
    /// `best` is a saved best lap in ticks, or 0.
    pub fn new(best: u32) -> Self {
        Self { lap: 1, best, ..Default::default() }
    }
    /// Call once per tick. Returns true when a lap was completed.
    pub fn update(&mut self, car: &Car, any_key: bool) -> bool {
        if !self.running && !any_key {
            return false;
        }
        self.running = true;
        self.now += 1;
        let (gx, gz) = (cell(car.x) - X0, cell(car.z) - Z0);
        if (0..NX).contains(&gx) && (0..NZ).contains(&gz) {
            self.seen |= (1 << (gz * NX + gx)) & MUST_VISIT;
        }
        let (ahead, side) = (car.z - CELL / 2, (car.x - CELL / 2).abs());
        let mut done = false;
        if let Some(b) = self.before
            && side <= CELL / 2
            && (ahead - b).abs() < 5 * ONE
            && b < 0
            && ahead >= 0
        {
            if self.seen == MUST_VISIT {
                self.last = self.now;
                if self.best == 0 || self.now < self.best {
                    self.best = self.now;
                }
                self.lap += 1;
                self.now = 0;
                done = true;
            }
            self.seen = 0;
        }
        self.before = Some(ahead);
        done
    }
}
