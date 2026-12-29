//! The shared C rules, seen from Rust. The structs and constants are made from ../rules/rules.h by build.rs.
#![allow(non_camel_case_types, dead_code)]
include!(concat!(env!("OUT_DIR"), "/rules.rs"));

mod c {
    use super::{game_t, saved_t};
    unsafe extern "C" {
        pub static mut game: game_t;
        pub static mut changed: u8;
        pub fn boot(saved: *const saved_t, seed: u32);
        pub fn step(held: u8, pressed: u8);
        pub fn save(to: *mut saved_t);
    }
}

// SAFETY, for all of these: one thread, no interrupt touches the rules, and the C code keeps no pointers.
pub fn boot(saved: Option<&saved_t>) { unsafe { c::boot(saved.map_or(core::ptr::null(), |s| s), SEED as u32) } }
pub fn step(held: u8, pressed: u8) { unsafe { c::step(held, pressed) } }
/// A copy of the game's state, to draw from.
pub fn game() -> game_t { unsafe { (&raw const c::game).read_volatile() } }
/// True once after something worth keeping changed.
pub fn changed() -> bool { unsafe { let was = (&raw const c::changed).read_volatile(); (&raw mut c::changed).write_volatile(0); was != 0 } }

const KEPT: usize = size_of::<saved_t>().div_ceil(4);
/// What the cartridge should hold.
pub fn keep() -> [u32; KEPT] {
    let mut to = [0u32; KEPT];
    unsafe { c::save(to.as_mut_ptr().cast()) };
    to
}
pub fn kept(words: &[u32; KEPT]) -> saved_t { unsafe { words.as_ptr().cast::<saved_t>().read() } }

const WORDS: usize = size_of::<game_t>() / 4;
#[repr(C, align(4))]
struct Block { magic: [u8; 8], count: u32, live: u32, copies: [game_t; 2] }
static mut BLOCK: Block = Block { magic: *b"DEMAKE02", count: WORDS as u32, live: 0, copies: unsafe { core::mem::zeroed() } };

/// What tools/play.py reads. Call once per frame, just before `frame.commit()`.
pub fn publish() {
    let mut now = game();
    now.load = ((unsafe { (0x0400_0006 as *const u16).read_volatile() } as i32 + 228 - 160) % 228) as u8;      // lines gone by, of 228
    unsafe {
        // Fill the copy nobody reads, then switch.
        let next = 1 - (&raw const BLOCK.live).read_volatile();
        (&raw mut BLOCK.copies[next as usize]).write_volatile(now);
        (&raw mut BLOCK.live).write_volatile(next);
        core::hint::black_box(&raw const BLOCK);
    }
}
