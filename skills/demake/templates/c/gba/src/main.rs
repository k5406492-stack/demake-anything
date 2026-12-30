//! Starting point for the Game Boy Advance with the shared C rules. Keep the shape:
//! read keys -> step the rules -> draw -> publish -> commit.
#![no_std]
#![no_main]
extern crate alloc;

#[macro_use]
mod files;
mod rules;
mod sound;
mod text;

use agb::{
    display::{
        Palette16, Rgb15,
        object::{DynamicSprite16, Object, Size, SpriteVram},
    },
    fixnum::vec2,
    input::{Button, ButtonController},
};

static HERO: Palette16 = Palette16::new([Rgb15(0x211c); 16]);
static FIELD: Palette16 = Palette16::new([Rgb15(0x334e); 16]);
const X: i32 = (240 - rules::FIELD_W) / 2;
const Y: i32 = (160 - rules::FIELD_H) / 2 + 8;

#[agb::entry]
fn main(mut gba: agb::Gba) -> ! {
    let mut card = gba.save.init_sram::<()>(1, *b"MY GAME, 32 letters exactly.....").ok();
    let saved = card.as_mut().and_then(|c| c.read(0).ok());
    rules::boot(saved.as_ref().map(rules::kept).as_ref());
    let mut unsaved = true;
    sound::open();
    sound::play(sound::example());

    let mut gfx = gba.graphics.get();
    gfx.set_background_palette_colour(0, 0, Rgb15(0x2483));
    let mut keys = ButtonController::new();
    let text = text::Text::new();
    let hero: SpriteVram = DynamicSprite16::from_bytes(Size::S16x16, &[0x11; 128]).to_vram(&HERO);
    let corner: SpriteVram = DynamicSprite16::from_bytes(Size::S8x8, &[0x11; 32]).to_vram(&FIELD);

    loop {
        keys.update();
        let bits = |on: &dyn Fn(Button) -> bool| [(Button::Up, rules::UP), (Button::Right, rules::RIGHT), (Button::Down, rules::DOWN), (Button::Left, rules::LEFT), (Button::A, rules::ACT), (Button::Start, rules::START_)].iter().map(|&(b, bit)| if on(b) { bit } else { 0 }).sum();
        rules::step(bits(&|b| keys.is_pressed(b)), bits(&|b| keys.is_just_pressed(b)));
        let game = rules::game();
        if game.sound != 0 { sound::beep(880, 12); }
        sound::tick();

        let mut frame = gfx.frame();
        text.write(&mut frame, X, 8, "SCORE ");
        text.number(&mut frame, X + 36, 8, game.score);
        Object::new(hero.clone()).set_pos(vec2(X + game.x as i32, Y + game.y as i32)).show(&mut frame);
        for (x, y) in [(-8, -8), (rules::FIELD_W, -8), (-8, rules::FIELD_H), (rules::FIELD_W, rules::FIELD_H)] {
            Object::new(corner.clone()).set_pos(vec2(X + x, Y + y)).show(&mut frame);
        }
        if unsaved {
            unsaved = false;
            let _ = card.as_mut().map(|c| c.write(0, &rules::keep(), &()));
        }
        unsaved |= rules::changed();
        rules::publish();
        frame.commit();
    }
}
