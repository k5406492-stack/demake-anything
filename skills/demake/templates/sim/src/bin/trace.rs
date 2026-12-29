//! The rules on the PC. Reads lines and answers each with the state: "B" powers on, "K held pressed" is one tick.
//! proof/prove.py builds and runs it. Print every value that the proof should compare, by its name in LAYOUT there.
use sim::{Game, SEED};
use std::io::{BufRead, Write};

fn main() {
    let mut game = Game::new(SEED);
    let mut out = std::io::BufWriter::new(std::io::stdout());
    for line in std::io::stdin().lock().lines() {
        let line = line.unwrap();
        let n: Vec<u8> = line[1..].split_whitespace().map(|v| v.parse().unwrap()).collect();
        if line.starts_with('K') { game.step(n[0], n[1]) } else { game = Game::new(SEED) }
        writeln!(out, "tick={} x={} y={} score={}", game.tick, game.x, game.y, game.score).unwrap();
    }
}
