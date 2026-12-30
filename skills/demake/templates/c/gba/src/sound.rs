//! Music and tones, from ../common/music.h. The tunes are made by bake/music.py; build.rs writes a function for each.
#![allow(dead_code)]
#[repr(C)]
pub struct Tune { _made_in_c: [u8; 0] }
// The Game Boy's sound chip begins after this is set up. Recorded sounds (agb's mixer) can play beside it: open the mixer first.
mod c {
    unsafe extern "C" {
        pub fn sound_open();
        pub fn sound_play(tune: *const super::Tune);
        pub fn sound_beep(hz: u32, frames: u32);
        pub fn sound_tick();
    }
}
include!(concat!(env!("OUT_DIR"), "/tunes.rs"));

// SAFETY, for all of these: one thread, no interrupt touches this chip, and the tunes are constants.
pub fn open() { unsafe { c::sound_open() } }
pub fn play(tune: &'static Tune) { unsafe { c::sound_play(tune) } }
pub fn stop() { unsafe { c::sound_play(core::ptr::null()) } }
pub fn beep(hz: u32, frames: u32) { unsafe { c::sound_beep(hz, frames) } }
/// Once a frame.
pub fn tick() { unsafe { c::sound_tick() } }
