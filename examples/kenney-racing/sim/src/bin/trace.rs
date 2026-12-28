//! Reads "steer gas" lines on stdin, prints the car after every tick. Used by compare/score.py.
use racing_sim::Car;
use std::io::{Read, Write};
fn main() {
    let mut s = String::new();
    std::io::stdin().read_to_string(&mut s).unwrap();
    let n: Vec<i32> = s.split_whitespace().map(|v| v.parse().unwrap()).collect();
    let mut car = Car::new();
    let mut out = std::io::BufWriter::new(std::io::stdout());
    for k in n.chunks_exact(2) {
        let hit = car.step(k[0], k[1]);
        writeln!(out, "{} {} {} {} {} {} {} {hit}", car.x, car.z, car.heading(), car.speed, car.vx, car.vz, car.drift()).unwrap();
    }
}
