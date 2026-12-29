// A player that looks two moves ahead, only to reach big tiles. It chooses keys; it decides nothing about the rules.
const LINES = [0, 1, 2, 3].map(d => [0, 1, 2, 3].map(i => [0, 1, 2, 3].map(j => [i * 4 + j, (3 - j) * 4 + i, i * 4 + 3 - j, j * 4 + i][d])));
function slide(b, d) { let out = b.slice(), moved = false; for (const l of LINES[d]) { const t = l.map(i => b[i]).filter(Boolean), r = []; for (let i = 0; i < t.length; i++) if (t[i] === t[i + 1]) { r.push(t[i] + 1); i++; } else r.push(t[i]); l.forEach((c, i) => { if (out[c] !== (r[i] || 0)) moved = true; out[c] = r[i] || 0; }); } return moved && out; }
const SNAKE = [15, 14, 13, 12, 8, 9, 10, 11, 7, 6, 5, 4, 0, 1, 2, 3];
const value = b => b.reduce((v, e, i) => v + (e ? 2 ** (e + SNAKE[i] / 2 - 8) : 1.5), 0);
function look(b, depth) { let best = -1; for (let d = 0; d < 4; d++) { const n = slide(b, d); if (!n) continue; let v = value(n); if (depth) { const free = [...n.keys()].filter(i => !n[i]).slice(0, 4); v = free.reduce((a, i) => { n[i] = 1; const r = look(n, depth - 1)[0]; n[i] = 0; return a + r; }, 0) / free.length; } if (v > best) best = v, look.d = d; } const d = look.d; return [best, d]; }
function choose(b, depth) { let best = -1, pick = 0; for (let d = 0; d < 4; d++) { const n = slide(b, d); if (!n) continue; const free = [...n.keys()].filter(i => !n[i]).slice(0, 5); const v = depth ? free.reduce((a, i) => { n[i] = 1; const r = look(n, depth - 1)[0]; n[i] = 0; return a + r; }, 0) / free.length : value(n); if (v > best) best = v, pick = d; } return pick; }
module.exports = { slide, choose };
