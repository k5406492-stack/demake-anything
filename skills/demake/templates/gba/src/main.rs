//! Starting point: a square you can move, some text, and telemetry. Replace the parts, keep the shape:
//! read keys -> step the sim -> draw -> publish telemetry -> commit.
#![no_std]
#![no_main]
extern crate alloc;

#[macro_use]
mod files;
mod telemetry;
mod text;

use agb::{
    display::{
        Palette16, Rgb15,
        object::{DynamicSprite16, Object, Size, SpriteVram},
    },
    fixnum::vec2,
    input::{Button, ButtonController},
};
use sim::Game;

static BOX_COLOURS: Palette16 = Palette16::new([Rgb15(0x7fff); 16]);

#[agb::entry]
fn main(mut gba: agb::Gba) -> ! {
    let mut gfx = gba.graphics.get();
    gfx.set_background_palette_colour(0, 0, Rgb15(0x2483));
    let mut keys = ButtonController::new();
    let text = text::Text::new();
    let square: SpriteVram = DynamicSprite16::from_bytes(Size::S8x8, &[0x11; 32]).to_vram(&BOX_COLOURS);
    let mut game = Game::new(sim::SEED);

    loop {
        keys.update();
        let bits = |on: &dyn Fn(Button) -> bool| [(Button::Up, sim::UP), (Button::Right, sim::RIGHT), (Button::Down, sim::DOWN), (Button::Left, sim::LEFT), (Button::A, sim::ACT), (Button::Start, sim::START)].iter().map(|&(b, bit)| if on(b) { bit } else { 0 }).sum();
        game.step(bits(&|b| keys.is_pressed(b)), bits(&|b| keys.is_just_pressed(b)));

        let mut frame = gfx.frame();
        text.write(&mut frame, 8, 8, "SCORE ");
        text.number(&mut frame, 44, 8, game.score);
        Object::new(square.clone()).set_pos(vec2(game.x, game.y)).show(&mut frame);
        telemetry::publish(&[game.tick as i32, game.held as i32, game.pressed as i32, game.x, game.y, game.score as i32]);
        frame.commit();
    }
}
