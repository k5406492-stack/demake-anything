#!/bin/sh
# Builds the ROM and drives it: run.sh <drive name> [frames]
cd "$(dirname "$0")" && (cd gba && cargo build --release 2>&1 | grep -E "^(error|warning: un)" -A7)
python compare/inputs.py compare/runs/$1.json out/$1.txt
python ../../skills/demake/tools/gbarun.py gba/target/thumbv4t-none-eabi/release/kenney_racing --frames ${2:-1200} --input out/$1.txt --telemetry out/$1.csv --out out/$1 --timeout 60 ${3:+--every $3}
