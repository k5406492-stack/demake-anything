//! Numbers in RAM that tools/play.py reads after every frame: the magic `DEMAKE02`, a count,
//! which copy is live, then two copies of the words. Up to 63 values fit: raise WORDS (at most 64) if you need more than 23.
//! Put these first: the tick number, then the keys the game really used on that tick. The proof replays them.
//! Name the values, in this order, as LAYOUT in proof/prove.py.
const WORDS: usize = 24;
#[repr(C, align(4))]
struct Block {
    magic: [u8; 8],
    count: u32,
    live: u32,
    words: [[i32; WORDS]; 2],
}
static mut BLOCK: Block = Block { magic: *b"DEMAKE02", count: WORDS as u32, live: 0, words: [[0; WORDS]; 2] };

/// Screen lines gone by since this frame's work began, out of 228. Work starts at line 160.
pub fn lines() -> i32 {
    let line = unsafe { (0x0400_0006 as *const u16).read_volatile() } as i32;
    (line + 228 - 160) % 228
}

/// Call once per frame, just before `frame.commit()`. The last word is always `lines()`.
pub fn publish(values: &[i32]) {
    assert!(values.len() < WORDS, "too many telemetry values: raise WORDS");
    let mut words = [0; WORDS];
    words[..values.len()].copy_from_slice(values);
    words[WORDS - 1] = lines();
    unsafe {
        // Fill the copy nobody reads, then switch. The reader may look at any moment, even halfway through this.
        let next = 1 - (&raw const BLOCK.live).read_volatile();
        (&raw mut BLOCK.words[next as usize]).write_volatile(words);
        (&raw mut BLOCK.live).write_volatile(next);
        core::hint::black_box(&raw const BLOCK);
    }
}
