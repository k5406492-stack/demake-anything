// The original's answer to the commands that sim/src/bin/trace.rs takes (B, R and K). Same output, from the original's code.
const { Console } = require("./console.js"); let pc; const out = [];
for (const line of require("fs").readFileSync(0, "utf8").trim().split(/\r?\n/)) {
  const [c, ...n] = line.split(" "); if (c === "B") pc = new Console(+n[0]); else if (c === "R") pc.cycle(); else pc.run(+n[0], +n[1]); out.push(pc.state().join(" "));
}
process.stdout.write(out.join("\n") + "\n");
