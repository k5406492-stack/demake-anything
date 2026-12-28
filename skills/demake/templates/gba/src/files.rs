//! `tiles!("../gfx/x.bin")` puts a file in the ROM.
/// Loads a file made by tools/gfx.py, word-aligned so tiles copy quickly.
#[macro_export]
macro_rules! tiles {
    ($file:literal) => {{
        #[repr(align(4))]
        struct Aligned<T: ?Sized>(T);
        static DATA: &Aligned<[u8]> = &Aligned(*include_bytes!($file));
        &DATA.0
    }};
}
