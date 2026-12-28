//! Plays the game on the PC for the proof. Commands on stdin, one per line; each prints one line of state.
//!   B seed            power on with an empty cartridge
//!   L w0 .. w7        power on with these saved words
//!   R                 power off and on again
//!   K ticks actions   that many ticks, with the actions on the last one
use sim::{Game, SAVE_WORDS};
use std::io::{BufRead, Write};

fn main() {
    let mut out = std::io::BufWriter::new(std::io::stdout());
    let mut game = Game::boot(None, 1);
    let mut saved = game.save();
    for line in std::io::stdin().lock().lines() {
        let line = line.unwrap();
        let n: Vec<u32> = line.split_whitespace().skip(1).map(|v| v.parse().unwrap()).collect();
        let mut actuations = game.actuations;
        match line.as_bytes()[0] {
            b'B' => { game = Game::boot(None, n[0]); actuations = 0 }
            b'L' => { game = Game::boot(Some(<[u32; SAVE_WORDS]>::try_from(&n[..]).unwrap()), 0); actuations = 0 }
            b'R' => { game = Game::boot(Some(saved), 0); actuations = 0 }
            _ => {
                for _ in 1..n[0] { game.step(0); }
                game.step(n[1]);
            }
        }
        // Save when the original does, and not at any other time.
        if game.actuations != actuations { saved = game.save(); }
        let s: Vec<String> = game.state().iter().map(|v| v.to_string()).collect();
        writeln!(out, "{}", s.join(" ")).unwrap();
    }
}
