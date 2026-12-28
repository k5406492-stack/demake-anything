//! The rules of 2048, with no graphics and no hardware. Built for the PC (to test against the original)
//! and for the GBA (to ship). File and line references are to the original's js/ folder.
#![no_std]

/// What the player asked for on one tick, as bits. Handled in this order within a tick:
/// new game, keep going, then the moves up, right, down, left (the original's directions 0 to 3).
pub mod action {
    pub const UP: u32 = 1;
    pub const RIGHT: u32 = 2;
    pub const DOWN: u32 = 4;
    pub const LEFT: u32 = 8;
    pub const NEW: u32 = 16;
    pub const KEEP: u32 = 32;
}

const VECTORS: [(i32, i32); 4] = [(0, -1), (1, 0), (0, 1), (-1, 0)];

/// The sfc32 generator. The original asks `Math.random()`; this gives the same kind of number as u / 2^32.
#[derive(Clone, Copy)]
pub struct Rng {
    a: u32,
    b: u32,
    c: u32,
    n: u32,
    pub draws: u32,
}

impl Rng {
    pub fn new(seed: u32) -> Self {
        let mut r = Self { a: 0x9e37_79b9, b: 0x243f_6a88, c: seed, n: 1, draws: 0 };
        for _ in 0..12 {
            r.next();
        }
        r.draws = 0;
        r
    }
    fn next(&mut self) -> u32 {
        let t = self.a.wrapping_add(self.b).wrapping_add(self.n);
        self.n = self.n.wrapping_add(1);
        self.a = self.b ^ (self.b >> 9);
        self.b = self.c.wrapping_add(self.c << 3);
        self.c = self.c.rotate_left(21).wrapping_add(t);
        self.draws += 1;
        t
    }
    /// A seed for the next power-on, taken without drawing a number.
    fn hint(&self) -> u32 {
        self.a ^ self.b.rotate_left(11) ^ self.c.rotate_left(22)
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Kind {
    /// Slides from its old square. Nothing else happens to it.
    Slide,
    /// Appeared on this move.
    New,
    /// Two tiles met here. Both are also in the list, as slides.
    Merged,
}

/// One tile as the original draws it (js/html_actuator.js:49-93). Squares are x * 4 + y.
#[derive(Clone, Copy, Debug)]
pub struct Shown {
    pub exponent: u8,
    pub from: u8,
    pub to: u8,
    pub kind: Kind,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Message {
    None,
    Over,
    Won,
}

pub const SAVE_WORDS: usize = 8;

pub struct Game {
    pub tick: u32,
    /// Powers of two, 0 for empty, at x * 4 + y.
    pub cells: [u8; 16],
    pub score: u32,
    pub best: u32,
    pub over: bool,
    pub won: bool,
    pub keep_playing: bool,
    /// Counts the times the original would redraw and store the game. It changes when there is something to save.
    pub actuations: u32,
    /// The tick of the last redraw. Animations count from here.
    pub shown_at: u32,
    /// The "+4" that floats up from the score.
    pub gain: u32,
    shown_score: u32,
    shown: [Shown; 32],
    shown_len: usize,
    pub rng: Rng,
    /// The seed the generator last started from.
    pub seed: u32,
    stirred: bool,
}

impl Game {
    /// Power on. `saved` is what `save()` last returned; `seed` is only used without it.
    pub fn boot(saved: Option<[u32; SAVE_WORDS]>, seed: u32) -> Self {
        let seed = saved.map_or(seed, |s| s[7]);
        let mut g = Self {
            tick: 0,
            cells: [0; 16],
            score: 0,
            best: 0,
            over: false,
            won: false,
            keep_playing: false,
            actuations: 0,
            shown_at: 0,
            gain: 0,
            shown_score: 0,
            shown: [Shown { exponent: 0, from: 0, to: 0, kind: Kind::New }; 32],
            shown_len: 0,
            rng: Rng::new(seed),
            seed,
            stirred: false,
        };
        match saved {
            Some(s) => {
                g.best = s[0];
                if s[1] & 1 != 0 {
                    g.won = s[1] & 2 != 0;
                    g.keep_playing = s[1] & 4 != 0;
                    g.score = s[2];
                    for i in 0..16 {
                        g.cells[i] = (s[3 + i / 4] >> (i % 4 * 8)) as u8;
                    }
                    g.show_all_new();
                    g.actuate();
                } else {
                    g.setup();
                }
            }
            None => g.setup(),
        }
        g
    }

    /// What the original keeps in localStorage. A lost game is not kept, only its best score (game_manager.js:84-89).
    pub fn save(&self) -> [u32; SAVE_WORDS] {
        let mut s = [0; SAVE_WORDS];
        s[0] = self.best;
        if !self.over {
            s[1] = 1 | (self.won as u32) << 1 | (self.keep_playing as u32) << 2;
            s[2] = self.score;
            for i in 0..16 {
                s[3 + i / 4] |= (self.cells[i] as u32) << (i % 4 * 8);
            }
        }
        s[7] = self.rng.hint();
        s
    }

    /// One 1/60 second tick.
    pub fn step(&mut self, actions: u32) {
        self.tick += 1;
        // A console has no clock to seed from. How long the player waited before the first press does the job.
        if actions != 0 && !self.stirred {
            self.stirred = true;
            self.seed ^= self.tick.wrapping_mul(0x9e37_79b9);
            self.rng = Rng::new(self.seed);
        }
        if actions & action::NEW != 0 {
            self.setup();
        }
        // The original's button only shows with the "You win!" message.
        if actions & action::KEEP != 0 && self.message() == Message::Won {
            self.keep_playing = true;
        }
        for direction in 0..4 {
            if actions & 1 << direction != 0 {
                self.shift(direction);
            }
        }
    }

    /// js/game_manager.js:30-32
    pub fn terminated(&self) -> bool {
        self.over || (self.won && !self.keep_playing)
    }

    /// js/html_actuator.js:27-33
    pub fn message(&self) -> Message {
        match (self.terminated(), self.over) {
            (false, _) => Message::None,
            (true, true) => Message::Over,
            (true, false) => Message::Won,
        }
    }

    pub fn shown(&self) -> &[Shown] {
        &self.shown[..self.shown_len]
    }

    /// js/game_manager.js:35-66, for a game with nothing stored
    fn setup(&mut self) {
        self.cells = [0; 16];
        self.score = 0;
        self.over = false;
        self.won = false;
        self.keep_playing = false;
        self.add_random_tile();
        self.add_random_tile();
        self.show_all_new();
        self.actuate();
    }

    fn show(&mut self, exponent: u8, from: usize, to: usize, kind: Kind) {
        self.shown[self.shown_len] = Shown { exponent, from: from as u8, to: to as u8, kind };
        self.shown_len += 1;
    }

    fn show_all_new(&mut self) {
        self.shown_len = 0;
        for i in 0..16 {
            if self.cells[i] != 0 {
                self.show(self.cells[i], i, i, Kind::New);
            }
        }
    }

    fn actuate(&mut self) {
        self.best = self.best.max(self.score);
        self.gain = self.score.saturating_sub(self.shown_score);
        self.shown_score = self.score;
        self.shown_at = self.tick;
        self.actuations += 1;
    }

    /// js/game_manager.js:69-76 and js/grid.js:37-55. Returns the square used.
    fn add_random_tile(&mut self) -> Option<usize> {
        let free = self.cells.iter().filter(|c| **c == 0).count() as u32;
        if free == 0 {
            return None;
        }
        // Math.random() < 0.9 is u < 3865470566.4
        let exponent = if self.rng.next() <= 3_865_470_566 { 1 } else { 2 };
        let pick = ((self.rng.next() as u64 * free as u64) >> 32) as usize;
        let at = (0..16).filter(|i| self.cells[*i] == 0).nth(pick)?;
        self.cells[at] = exponent;
        Some(at)
    }

    /// js/game_manager.js:130-190
    fn shift(&mut self, direction: usize) {
        if self.terminated() {
            return;
        }
        let (dx, dy) = VECTORS[direction];
        let before = self.cells;
        let mut merged = [false; 16];
        // Where each tile of `before` ends up.
        let mut to = [0usize; 16];
        let mut moved = false;
        for a in 0..4 {
            for b in 0..4 {
                // Start from the side the tiles move towards.
                let x = if dx == 1 { 3 - a } else { a };
                let y = if dy == 1 { 3 - b } else { b };
                let at = (x * 4 + y) as usize;
                let e = self.cells[at];
                if e == 0 {
                    continue;
                }
                let (mut farthest, mut nx, mut ny) = (at, x + dx, y + dy);
                let mut next = None;
                while (0..4).contains(&nx) && (0..4).contains(&ny) {
                    let n = (nx * 4 + ny) as usize;
                    if self.cells[n] != 0 {
                        next = Some(n);
                        break;
                    }
                    farthest = n;
                    nx += dx;
                    ny += dy;
                }
                self.cells[at] = 0;
                match next {
                    Some(n) if self.cells[n] == e && !merged[n] => {
                        self.cells[n] = e + 1;
                        merged[n] = true;
                        self.score += 1 << (e + 1);
                        self.won |= e + 1 == 11;
                        to[at] = n;
                    }
                    _ => {
                        self.cells[farthest] = e;
                        to[at] = farthest;
                    }
                }
                moved |= to[at] != at;
            }
        }
        if !moved {
            // Two keys in one frame, the second doing nothing: the original forgets the first key's animation
            // before it draws, because every key clears the notes it animates from (js/game_manager.js:113-120).
            if self.shown_at == self.tick {
                self.shown_len = 0;
                for i in 0..16 {
                    if before[i] != 0 {
                        self.show(before[i], i, i, Kind::Slide);
                    }
                }
            }
            return;
        }
        self.shown_len = 0;
        for i in 0..16 {
            if before[i] != 0 {
                self.show(before[i], i, to[i], Kind::Slide);
            }
        }
        for i in 0..16 {
            if merged[i] {
                self.show(self.cells[i], i, i, Kind::Merged);
            }
        }
        if let Some(at) = self.add_random_tile() {
            self.show(self.cells[at], at, at, Kind::New);
        }
        self.over = !self.moves_available();
        self.actuate();
    }

    /// js/game_manager.js:238-268
    fn moves_available(&self) -> bool {
        let c = &self.cells;
        (0..16).any(|i| c[i] == 0 || (i % 4 < 3 && c[i] == c[i + 1]) || (i < 12 && c[i] == c[i + 4]))
    }
}

impl Game {
    /// The state as whole numbers, for the proof: board (3 words, 5 bits a square), score, best, flags, seed, draws,
    /// and a sum over what is drawn (order does not matter to it).
    pub fn state(&self) -> [u32; 10] {
        let mut b = [0u32; 3];
        for i in 0..16 {
            b[i / 6] |= (self.cells[i] as u32) << (i % 6 * 5);
        }
        let flags = self.over as u32 | (self.won as u32) << 1 | (self.keep_playing as u32) << 2 | (self.message() as u32) << 3;
        let drawn = self.shown().iter().fold(0u32, |sum, s| {
            let v = s.exponent as u32 | (s.from as u32) << 5 | (s.to as u32) << 9 | (s.kind as u32) << 13;
            sum.wrapping_add((v + 1).wrapping_mul(0x9e37_79b1).rotate_left(v % 31))
        });
        [b[0], b[1], b[2], self.score, self.best, flags, self.seed, self.rng.draws, drawn, self.gain]
    }
}
