//! Numbers in RAM that tools/gbarun.py reads after every frame: the magic `DEMAKE01`, a count, then the words.
//! Put these first: the tick number, then the keys the game really used on that tick. The proof replays them.
const WORDS: usize = 24;
#[repr(C, align(4))]
struct Block {
    magic: [u8; 8],
    count: u32,
    words: [i32; WORDS],
}
static mut BLOCK: Block = Block { magic: *b"DEMAKE01", count: WORDS as u32, words: [0; WORDS] };

/// Screen lines gone by since this frame's work began, out of 228. Work starts at line 160.
pub fn lines() -> i32 {
    let line = unsafe { (0x0400_0006 as *const u16).read_volatile() } as i32;
    (line + 228 - 160) % 228
}

/// Call once per frame, just before `frame.commit()`. The last word is always `lines()`.
pub fn publish(values: &[i32]) {
    let mut words = [0; WORDS];
    words[..values.len()].copy_from_slice(values);
    words[WORDS - 1] = lines();
    unsafe {
        (&raw mut BLOCK.words).write_volatile(words);
        core::hint::black_box(&raw const BLOCK);
    }
}
