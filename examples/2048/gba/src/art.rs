//! Made by bake/art.py. Change that, not this.
#![cfg_attr(rustfmt, rustfmt_skip)]
use agb::display::{Palette16, Rgb15};

pub const BOARD_X: i32 = 4;
pub const BOARD_Y: i32 = 3;
pub const GAP: i32 = 5;
pub const STEP: i32 = 37;
pub const BOX_X: i32 = 162;
pub const BOX_WIDTH: i32 = 74;
pub const SCORE_Y: i32 = 49;
pub const BEST_Y: i32 = 84;
/// Background palettes: the page, then the sheet for a loss (6) and for a win (7).
pub static PAGE: [Palette16; 8] = [
    Palette16::new([Rgb15(0x77de), Rgb15(0x31ae), Rgb15(0x35f0), Rgb15(0x31f1), Rgb15(0x3a13), Rgb15(0x3e33), Rgb15(0x4675), Rgb15(0x52b6), Rgb15(0x4eb7), Rgb15(0x56d8), Rgb15(0x5b19), Rgb15(0x6339), Rgb15(0x675b), Rgb15(0x6f9c), Rgb15(0x6fbd), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x0000), Rgb15(0x4eb7), Rgb15(0x52d7), Rgb15(0x52d8), Rgb15(0x56d8), Rgb15(0x56f8), Rgb15(0x56f9), Rgb15(0x5af9), Rgb15(0x5b19), Rgb15(0x5f1a), Rgb15(0x633b), Rgb15(0x635b), Rgb15(0x675b), Rgb15(0x677c), Rgb15(0x6b7c), Rgb15(0x6f9d)]),
    Palette16::new([Rgb15(0x0000), Rgb15(0x31f1), Rgb15(0x3a13), Rgb15(0x4e96), Rgb15(0x5af8), Rgb15(0x6b7c), Rgb15(0x6f9d), Rgb15(0x77de), Rgb15(0x31f1), Rgb15(0x31f1), Rgb15(0x31f1), Rgb15(0x31f1), Rgb15(0x31f1), Rgb15(0x31f1), Rgb15(0x31f1), Rgb15(0x31f1)]),
    Palette16::new([Rgb15(0x0000), Rgb15(0x4eb7), Rgb15(0x52b7), Rgb15(0x52d7), Rgb15(0x56d8), Rgb15(0x56f8), Rgb15(0x5af9), Rgb15(0x5b19), Rgb15(0x5f1a), Rgb15(0x635b), Rgb15(0x675b), Rgb15(0x6f9d), Rgb15(0x4eb7), Rgb15(0x4eb7), Rgb15(0x4eb7), Rgb15(0x4eb7)]),
    Palette16::new([Rgb15(0x0000), Rgb15(0x31ae), Rgb15(0x35f0), Rgb15(0x31f1), Rgb15(0x4232), Rgb15(0x4653), Rgb15(0x4a74), Rgb15(0x4e95), Rgb15(0x52b6), Rgb15(0x52d6), Rgb15(0x5af8), Rgb15(0x5f19), Rgb15(0x633a), Rgb15(0x6f9c), Rgb15(0x73bd), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x0000), Rgb15(0x31ae), Rgb15(0x35cf), Rgb15(0x39f0), Rgb15(0x3e11), Rgb15(0x4232), Rgb15(0x4a73), Rgb15(0x4e95), Rgb15(0x56d6), Rgb15(0x5af8), Rgb15(0x5f19), Rgb15(0x675a), Rgb15(0x6b7c), Rgb15(0x73bd), Rgb15(0x73be), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x0000), Rgb15(0x6f9d), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000)]),
    Palette16::new([Rgb15(0x0000), Rgb15(0x1b1d), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000), Rgb15(0x0000)]),
];
pub const VEIL_OVER: u8 = 6;
pub const VEIL_WON: u8 = 7;
pub static TILES: [Palette16; 12] = [
    Palette16::new([Rgb15(0x6f9d), Rgb15(0x6f9d), Rgb15(0x6f9d), Rgb15(0x677c), Rgb15(0x635b), Rgb15(0x5f1a), Rgb15(0x5af8), Rgb15(0x56d7), Rgb15(0x52b6), Rgb15(0x4e95), Rgb15(0x4a74), Rgb15(0x4653), Rgb15(0x4232), Rgb15(0x3a11), Rgb15(0x35d0), Rgb15(0x31ae)]),
    Palette16::new([Rgb15(0x637d), Rgb15(0x637d), Rgb15(0x637d), Rgb15(0x5f5c), Rgb15(0x5b3b), Rgb15(0x5b1a), Rgb15(0x56f8), Rgb15(0x52d7), Rgb15(0x4eb6), Rgb15(0x4a95), Rgb15(0x4674), Rgb15(0x4253), Rgb15(0x3e32), Rgb15(0x3a11), Rgb15(0x35d0), Rgb15(0x31ae)]),
    Palette16::new([Rgb15(0x3edd), Rgb15(0x3edd), Rgb15(0x3edd), Rgb15(0x42dd), Rgb15(0x46fe), Rgb15(0x4afe), Rgb15(0x4f1e), Rgb15(0x533e), Rgb15(0x573e), Rgb15(0x5f5e), Rgb15(0x637e), Rgb15(0x677e), Rgb15(0x6b9e), Rgb15(0x6fbe), Rgb15(0x73be), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x325e), Rgb15(0x325e), Rgb15(0x325e), Rgb15(0x367e), Rgb15(0x3e9e), Rgb15(0x42be), Rgb15(0x46de), Rgb15(0x4efe), Rgb15(0x531e), Rgb15(0x571e), Rgb15(0x5f3e), Rgb15(0x635e), Rgb15(0x677e), Rgb15(0x6f9e), Rgb15(0x73be), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x31fe), Rgb15(0x31fe), Rgb15(0x31fe), Rgb15(0x361e), Rgb15(0x3a3e), Rgb15(0x425e), Rgb15(0x469e), Rgb15(0x4abe), Rgb15(0x52de), Rgb15(0x56fe), Rgb15(0x5f1e), Rgb15(0x633e), Rgb15(0x675e), Rgb15(0x6f9e), Rgb15(0x73be), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x1d7e), Rgb15(0x1d7e), Rgb15(0x1d7e), Rgb15(0x25be), Rgb15(0x2dde), Rgb15(0x321e), Rgb15(0x3a3e), Rgb15(0x427e), Rgb15(0x469e), Rgb15(0x4ebe), Rgb15(0x56fe), Rgb15(0x5f1e), Rgb15(0x635e), Rgb15(0x6b7e), Rgb15(0x739e), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x3b3d), Rgb15(0x3b3d), Rgb15(0x4b5d), Rgb15(0x3f5d), Rgb15(0x435d), Rgb15(0x475d), Rgb15(0x4f7d), Rgb15(0x537d), Rgb15(0x577d), Rgb15(0x5b9e), Rgb15(0x5f9e), Rgb15(0x679e), Rgb15(0x6bbe), Rgb15(0x6fbe), Rgb15(0x73de), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x333d), Rgb15(0x333d), Rgb15(0x477d), Rgb15(0x373d), Rgb15(0x3f5d), Rgb15(0x435d), Rgb15(0x475d), Rgb15(0x4f7d), Rgb15(0x537d), Rgb15(0x579e), Rgb15(0x5f9e), Rgb15(0x639e), Rgb15(0x67be), Rgb15(0x6fbe), Rgb15(0x73de), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x2b1d), Rgb15(0x2b1d), Rgb15(0x477e), Rgb15(0x2f3d), Rgb15(0x373d), Rgb15(0x3b5d), Rgb15(0x435d), Rgb15(0x475d), Rgb15(0x4f7d), Rgb15(0x537e), Rgb15(0x5b9e), Rgb15(0x5f9e), Rgb15(0x67be), Rgb15(0x6bbe), Rgb15(0x73be), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x231d), Rgb15(0x231d), Rgb15(0x4b7e), Rgb15(0x271d), Rgb15(0x2f3d), Rgb15(0x373d), Rgb15(0x3b5d), Rgb15(0x435d), Rgb15(0x4b7d), Rgb15(0x4f7e), Rgb15(0x579e), Rgb15(0x5f9e), Rgb15(0x63be), Rgb15(0x6bbe), Rgb15(0x73be), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x1b1d), Rgb15(0x1b1d), Rgb15(0x4b7e), Rgb15(0x1f1d), Rgb15(0x273d), Rgb15(0x2f3d), Rgb15(0x375d), Rgb15(0x3f5d), Rgb15(0x477d), Rgb15(0x4b7e), Rgb15(0x537e), Rgb15(0x5b9e), Rgb15(0x639e), Rgb15(0x6bbe), Rgb15(0x73be), Rgb15(0x77de)]),
    Palette16::new([Rgb15(0x18e7), Rgb15(0x18e7), Rgb15(0x18e7), Rgb15(0x2129), Rgb15(0x296b), Rgb15(0x2d8d), Rgb15(0x35ce), Rgb15(0x3e10), Rgb15(0x4652), Rgb15(0x4e74), Rgb15(0x52b5), Rgb15(0x5af7), Rgb15(0x6339), Rgb15(0x6b5b), Rgb15(0x739d), Rgb15(0x77de)]),
];
pub static FIGURES: [Palette16; 2] = [
    Palette16::new([Rgb15(0x4eb7), Rgb15(0x52d7), Rgb15(0x56d8), Rgb15(0x5af8), Rgb15(0x5f19), Rgb15(0x5f19), Rgb15(0x633a), Rgb15(0x675b), Rgb15(0x6b5b), Rgb15(0x6b7c), Rgb15(0x6f9c), Rgb15(0x739d), Rgb15(0x77bd), Rgb15(0x77de), Rgb15(0x7bde), Rgb15(0x7fff)]),
    Palette16::new([Rgb15(0x635b), Rgb15(0x5f3a), Rgb15(0x5f19), Rgb15(0x5af8), Rgb15(0x56d7), Rgb15(0x52d7), Rgb15(0x4eb6), Rgb15(0x4e95), Rgb15(0x4a74), Rgb15(0x4653), Rgb15(0x4232), Rgb15(0x3e32), Rgb15(0x3e11), Rgb15(0x39f0), Rgb15(0x35cf), Rgb15(0x31ae)]),
];
pub static MESSAGES: [Palette16; 2] = [
    Palette16::new([Rgb15(0x0000), Rgb15(0x35cf), Rgb15(0x4e96), Rgb15(0x31f1), Rgb15(0x31ae), Rgb15(0x77be), Rgb15(0x739d), Rgb15(0x4254), Rgb15(0x4a75), Rgb15(0x52d7), Rgb15(0x3e32), Rgb15(0x77de), Rgb15(0x6f9c), Rgb15(0x4253), Rgb15(0x39f0), Rgb15(0x3a12)]),
    Palette16::new([Rgb15(0x0000), Rgb15(0x6b5b), Rgb15(0x31f1), Rgb15(0x535c), Rgb15(0x4b3c), Rgb15(0x5f19), Rgb15(0x77de), Rgb15(0x5b7d), Rgb15(0x639d), Rgb15(0x4a96), Rgb15(0x73bd), Rgb15(0x3e33), Rgb15(0x6b9d), Rgb15(0x6f9c), Rgb15(0x56d8), Rgb15(0x4675)]),
];
/// How far a tile has slid after so many ticks, out of 256.
pub static SLIDE: [i32; 7] = [0, 14, 59, 128, 197, 242, 256];
/// One over the size, times 256, on each tick a new tile grows and a merged one pops.
pub static GROW: [i32; 12] = [3616, 1160, 627, 445, 363, 319, 293, 277, 267, 260, 257, 256];
pub static POP: [i32; 12] = [967, 370, 266, 231, 217, 213, 221, 236, 246, 252, 255, 256];
/// The +4 above the score: how far down, and how solid out of 16.
pub static RISE: [(i32, u8); 36] = [(3, 16), (3, 16), (3, 16), (3, 16), (2, 16), (2, 15), (2, 15), (1, 15), (1, 15), (0, 15), (0, 14), (-1, 14), (-2, 14), (-2, 13), (-3, 13), (-4, 12), (-4, 12), (-5, 11), (-6, 11), (-7, 10), (-8, 10), (-9, 9), (-10, 9), (-11, 8), (-12, 8), (-13, 7), (-14, 7), (-15, 6), (-16, 5), (-17, 5), (-18, 4), (-20, 4), (-21, 3), (-22, 2), (-23, 1), (-25, 1)];
/// How solid the sheet over the board is, out of 16.
pub static FADE: [u8; 49] = [0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5, 5, 5, 6, 6, 6, 6, 6, 7, 7, 7, 7, 7, 7, 7, 7, 7, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8];
