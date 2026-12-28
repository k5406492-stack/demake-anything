// Bakes a sine table so the game never needs floating point.
use std::{env, fmt::Write, fs, path::Path};
fn main() {
    println!("cargo:rerun-if-changed=build.rs");
    let mut s = String::from("static SINE: [i32; 1025] = [");
    for i in 0..=1024 {
        let v = (i as f64 / 1024.0 * std::f64::consts::TAU).sin() * 65536.0;
        write!(s, "{},", v.round() as i32).unwrap();
    }
    s.push_str("];");
    fs::write(Path::new(&env::var("OUT_DIR").unwrap()).join("sine.rs"), s).unwrap();
}
