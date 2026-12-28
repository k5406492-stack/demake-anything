//! Reads keys for each tick on stdin ("x y a"), prints the game's state after it. The proof script uses this.
//! cargo run --release --features host --bin trace < keys.txt
use sim::{Game, Keys};
use std::io::{Read, Write};

fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let n: Vec<i32> = s.split_whitespace().map(|v| v.parse().unwrap()).collect();
    let mut game = Game::new(1);
    let mut out = std::io::BufWriter::new(std::io::stdout());
    for k in n.chunks_exact(3) {
        game.step(Keys { x: k[0], y: k[1], a: k[2] != 0 });
        writeln!(out, "{} {} {} {}", game.tick, game.x, game.y, game.score).unwrap();
    }
}
