//! Compiles the C rules and the music for the GBA with Zig, and writes their structs and constants out in Rust, read from rules.h.
use std::{env, fs, process::Command};

fn main() {
    let out = env::var("OUT_DIR").unwrap();
    let zig = env::var("ZIG").unwrap_or("zig".into());
    println!("cargo:rerun-if-changed=../rules");
    println!("cargo:rerun-if-env-changed=ZIG");
    let made = env::var("GEN").unwrap_or("../gen/gba".into());                   // where bake/music.py wrote the tunes
    println!("cargo:rerun-if-env-changed=GEN");
    for f in ["sound.c", "../common", &made] { println!("cargo:rerun-if-changed={f}"); }
    let tunes = fs::read_to_string(format!("{made}/tune.h")).expect("no tunes yet: run python bake/music.py");
    let mut functions = String::new();
    for line in tunes.lines().filter_map(|l| l.strip_prefix("extern const tune_t ")) {
        let name = line.trim_end_matches(';');
        functions += &format!("unsafe extern \"C\" {{ static {name}: Tune; }}\npub fn {}() -> &'static Tune {{ unsafe {{ &{name} }} }}\n", name.strip_prefix("tune_").unwrap());
    }
    fs::write(format!("{out}/tunes.rs"), functions).unwrap();
    for file in fs::read_dir("../rules").unwrap().map(|f| f.unwrap().path()).chain(["sound.c".into(), format!("{made}/tune.c").into()]) {
        let name = file.file_stem().unwrap().to_str().unwrap().to_string();
        if !(name.starts_with("rules") || name == "sound" || name == "tune") || file.extension().is_none_or(|e| e != "c") { continue; }
        let object = format!("{out}/{name}.o");
        let ok = Command::new(&zig).args(["cc", "-target", "thumb-freestanding-eabi", "-mcpu=arm7tdmi", "-O2", "-g0", "-ffreestanding", "-fno-sanitize=undefined", "-DCONSOLE_GBA", "-I../rules", "-I../common", &format!("-I{made}"), "-c"]).arg(&file).args(["-o", &object]).status().expect("Zig is missing: set ZIG to the program").success();
        assert!(ok, "Zig could not compile {}", file.display());
        println!("cargo:rustc-link-arg={object}");
    }
    let mut text = fs::read_to_string("../rules/rules.h").unwrap();
    while let Some(a) = text.find("/*") { let b = text[a..].find("*/").unwrap(); text.replace_range(a..a + b + 2, " "); }
    let mut rust = String::new();
    for line in text.lines() {                                              // #define NAME number
        let words: Vec<&str> = line.split_whitespace().collect();
        if words.len() == 3 && words[0] == "#define" && words[2].parse::<i64>().is_ok() { rust += &format!("pub const {}: i32 = {};\n", words[1], words[2]); }
    }
    for part in text.split("enum {").skip(1) {                              // enum { NAME = number, ... }
        for item in part[..part.find('}').unwrap()].split(',') {
            if let Some((name, value)) = item.split_once('=') { rust += &format!("pub const {}: u8 = {};\n", name.trim(), value.trim()); }
        }
    }
    for part in text.split("typedef struct {").skip(1) {                    // typedef struct { u32 a, b; u8 c[4]; } name;
        let end = part.find('}').unwrap();
        let name = part[end + 1..].split(';').next().unwrap().trim();
        rust += &format!("#[repr(C)] #[derive(Clone, Copy)] pub struct {name} {{");
        for field in part[..end].split(';').map(str::trim).filter(|f| !f.is_empty()) {
            let (kind, names) = field.split_once(' ').unwrap();
            let kind = kind.replace('s', "i");
            for n in names.split(',').map(str::trim) {
                let (n, kind) = match n.split_once('[') { Some((n, size)) => (n, format!("[{kind}; {}]", size.trim_end_matches(']'))), None => (n, kind.clone()) };
                rust += &format!(" pub {n}: {kind},");
            }
        }
        rust += " }\n";
    }
    fs::write(format!("{out}/rules.rs"), rust).unwrap();
}
