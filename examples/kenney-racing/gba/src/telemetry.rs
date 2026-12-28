//! A block of numbers in RAM that the test tools read after every frame.
//! It starts with the magic bytes `DEMAKE02` and a word count.
use racing_sim::{Car, Laps};

const WORDS: usize = 19;
#[repr(C, align(4))]
struct Block {
    magic: [u8; 8],
    count: u32,
    live: u32,
    words: [[i32; WORDS]; 2],
}
static mut BLOCK: Block = Block { magic: *b"DEMAKE02", count: WORDS as u32, live: 0, words: [[0; WORDS]; 2] };
static mut STAGES: i32 = 0;

/// Screen lines gone by since this frame's work began. The screen has 228 lines and work starts at line 160.
fn lines() -> i32 {
    let line = unsafe { (0x0400_0006 as *const u16).read_volatile() } as i32;
    (line + 228 - 160) % 228
}
/// Notes the time after a stage of work: 0 driving, 1 scrolling, 2 sprites. (Sound mixing comes last.)
pub fn stage(n: i32) {
    unsafe { STAGES = (STAGES & !(0xff << (n * 8))) | lines() << (n * 8) }
}

pub struct Frame<'a> {
    pub car: &'a Car,
    pub laps: &'a Laps,
    pub steer: i32,
    pub gas: i32,
    pub hit: i32,
    pub state: i32,
    pub marks: i32,
    pub rpm: i32,
}

pub fn publish(f: &Frame) {
    let c = f.car;
    let words = [
        c.tick as i32, f.steer, f.gas, c.x, c.z, c.heading(), c.speed, c.drift(), c.vx, c.vz, f.hit, f.state,
        f.laps.lap as i32, f.laps.now as i32, f.laps.last as i32, f.laps.best as i32, lines(), f.marks | f.rpm << 8, unsafe { STAGES },
    ];
    unsafe {
        // Fill the copy nobody reads, then switch. The reader may look at any moment, even halfway through this.
        let next = 1 - (&raw const BLOCK.live).read_volatile();
        (&raw mut BLOCK.words[next as usize]).write_volatile(words);
        (&raw mut BLOCK.live).write_volatile(next);
        core::hint::black_box(&raw const BLOCK);
    }
}
