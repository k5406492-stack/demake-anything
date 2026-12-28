//! 2048 for the Game Boy Advance: read keys -> step the rules -> draw -> publish telemetry -> commit.
#![no_std]
#![no_main]
extern crate alloc;

mod art;
mod draw;
mod telemetry;

use agb::input::{Button, ButtonController};
use sim::{Game, SAVE_WORDS, action};

#[agb::entry]
fn main(mut gba: agb::Gba) -> ! {
    let mut gfx = gba.graphics.get();
    let mut keys = ButtonController::new();
    let pictures = draw::Pictures::new(&mut gfx);

    // Without a working save chip the game still plays; it only forgets.
    let mut cartridge = gba.save.init_sram::<()>(1, *b"2048 demake, one game and best  ").ok();
    let saved = cartridge.as_mut().and_then(|c| c.read::<[u32; SAVE_WORDS]>(0).ok());
    let mut game = Game::boot(saved, 0x2048);
    let mut stored = 0;

    loop {
        keys.update();
        let mut actions = 0;
        for (button, bit) in [
            (Button::Up, action::UP),
            (Button::Right, action::RIGHT),
            (Button::Down, action::DOWN),
            (Button::Left, action::LEFT),
            (Button::Start, action::NEW),
            (Button::A, action::KEEP),
        ] {
            if keys.is_just_pressed(button) {
                actions |= bit;
            }
        }
        game.step(actions);
        let after_rules = telemetry::lines();

        // The original stores the game every time it redraws it.
        if stored != game.actuations {
            stored = game.actuations;
            if let Some(c) = cartridge.as_mut() {
                let _ = c.write(0, &game.save(), &());
            }
        }
        let after_save = telemetry::lines();

        let mut frame = gfx.frame();
        pictures.draw(&mut frame, &game);
        let s = game.state().map(|v| v as i32);
        telemetry::publish(&[
            game.tick as i32, actions as i32, s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[8], s[9],
            after_rules, after_save, saved.is_some() as i32,
        ]);
        frame.commit();
    }
}
