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
use sim::{Game, Keys};

static BOX_COLOURS: Palette16 = Palette16::new([Rgb15(0x7fff); 16]);

#[agb::entry]
fn main(mut gba: agb::Gba) -> ! {
    let mut gfx = gba.graphics.get();
    gfx.set_background_palette_colour(0, 0, Rgb15(0x2483));
    let mut keys = ButtonController::new();
    let text = text::Text::new();
    let square: SpriteVram = DynamicSprite16::from_bytes(Size::S8x8, &[0x11; 32]).to_vram(&BOX_COLOURS);
    let mut game = Game::new(1);

    loop {
        keys.update();
        let on = |b| keys.is_pressed(b) as i32;
        let used = Keys { x: on(Button::Right) - on(Button::Left), y: on(Button::Down) - on(Button::Up), a: keys.is_just_pressed(Button::A) };
        game.step(used);

        let mut frame = gfx.frame();
        text.write(&mut frame, 8, 8, "SCORE ");
        text.number(&mut frame, 44, 8, game.score);
        Object::new(square.clone()).set_pos(vec2(game.x, game.y)).show(&mut frame);
        telemetry::publish(&[game.tick as i32, used.x, used.y, used.a as i32, game.x, game.y, game.score as i32]);
        frame.commit();
    }
}
