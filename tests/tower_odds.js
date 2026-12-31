// Plays Mall Stack with made-up humans, from clumsy to very good, who each cash out at the best moment for them.
// Prints how often they could reach the top and what a bet pays back. Run: node tests/tower_odds.js
const src = require('fs').readFileSync(require('path').join(__dirname, '..', 'tower.html'), 'utf8');
const rules = src.slice(src.indexOf('const COLS = 7'), src.indexOf("const KEY = 'frigate-tower'"));
function tables(patch) {
  const R = new Function(patch(rules) + '; return { COLS, ROWS, WIDEST, LEVELS, beat, slide, stopRow };')(), N = 5000, out = {};
  // The player picks a spot 0.3 seconds ahead, misjudges the rhythm a bit, then presses with some error. The uneven hops do the rest.
  const odds = (lv, r, w, sd) => {      // chance of keeping 0..w cubes when the row below is w wide
    const cw = Math.min(w, R.WIDEST[r]), got = Array(w + 1).fill(0), b = R.beat(R.LEVELS[lv], r), ahead = Math.max(1, Math.ceil(.3 / b));
    for (let i = 0; i < N; i++) {
      const bx = Math.floor(Math.random() * (R.COLS - w + 1)), t = { lv, rows: [{ x: bx, w }], cur: { r, w: cw, x: 0, dir: 1, left: 0 } }, path = []; let x = Math.floor(Math.random() * (R.COLS - cw + 1)), d = Math.random() < .5 ? -1 : 1;
      const x0 = x, d0 = d; for (let k = 0; k < 40; k++) { if (x + d < 0 || x + d > R.COLS - cw) d = -d; x += d; path.push(Math.max(0, Math.min(x + cw, bx + w) - Math.max(x, bx))); }
      let k = ahead; while (path[k - 1] < cw) k++;                        // first full overlap they have time to see coming
      while (path[k] === cw) k++; const run = (() => { let q = k; while (q > ahead && path[q - 2] === cw) q--; return k - q + 1; })();
      t.cur.x = x0; t.cur.dir = d0; t.cur.left = 1e-9; const g = Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(6.2831853 * Math.random()), mid = k - (run - 1) / 2;
      // wait for the hop they react to, then the rest is planned
      const seen = Math.max(0, Math.floor(mid) - ahead), g2 = Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(6.2831853 * Math.random()); let guard = 0; for (let h = 0; h <= seen; h++) { R.slide(t, t.cur.left, Math.random); if (++guard > 60) break; }
      R.slide(t, Math.max(0, (mid - seen - .5) * b * (1 + g2 * sd * 1.6) + g * sd), Math.random); got[R.stopRow(t).kept]++;
    } return got.map(v => v / N);
  };
  for (const lv in R.LEVELS) { out[lv] = {}; for (const [who, sd] of [['clumsy', .1], ['average', .075], ['good', .055], ['great', .038]]) {
    const P = R.LEVELS[lv].pays, V = Array.from({ length: R.ROWS + 1 }, () => [0, 0, 0, 0, 0]), T = V.map(a => [...a]), M = V.map(a => [...a]); for (let w = 1; w < 5; w++) { V[R.ROWS][w] = P[R.ROWS - 1]; T[R.ROWS][w] = 1; }
    for (let r = R.ROWS - 1; r >= 1; r--) for (let w = 1; w <= Math.min(4, R.WIDEST[r - 1]); w++) { const o = odds(lv, r, w, sd); let v = 0, top = 0; o.forEach((p, k) => { if (k) { v += p * V[r + 1][k]; top += p * T[r + 1][k]; } }); M[r][w] = v > P[r - 1] ? 1 : 0; V[r][w] = Math.max(P[r - 1], v); T[r][w] = top; }
    out[lv][who] = { pays: V[1][4], top: T[1][4] }; } } return { out, R };
}
const show = (name, { out, R }) => { console.log(`\n${name}  widths ${R.WIDEST.join(' ')}`); for (const lv in out) console.log(lv.padEnd(7), Object.entries(out[lv]).map(([w, o]) => `${w}: top ${(o.top * 100).toFixed(1).padStart(5)}% pays ${o.pays.toFixed(2)}`).join(' | ')); };
module.exports = { tables, show };
if (require.main === module) show('Mall Stack', tables(s => s));
