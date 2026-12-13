// Node 单测：从 HTML 里抽出纯算法函数，用合成画面验证分割/连通域/选目标/轨迹。
const fs = require('fs');
const path = require('path');
const os = require('os');

const html = fs.readFileSync(path.join(__dirname, '..', 'realtime_track.html'), 'utf8');
const m = html.match(/<script>([\s\S]*?)<\/script>/);
if (!m) { console.error('no script block'); process.exit(1); }
const code = m[1] + '\nmodule.exports = { buildMask, cleanMask, labelBlobs, pickBlob, Trail, maskArena };\n';
const tmp = path.join(os.tmpdir(), 'rt_core_test.js');
fs.writeFileSync(tmp, code);
const core = require(tmp);

const W = 320, H = 180;
function makeFrame(cx, cy, rw, rh) {
  const data = new Uint8Array(W * H * 4);
  data.fill(230);                       // 亮地面
  for (let i = 3; i < data.length; i += 4) data[i] = 255;
  const x0 = Math.round(cx - rw / 2), x1 = Math.round(cx + rw / 2);
  const y0 = Math.round(cy - rh / 2), y1 = Math.round(cy + rh / 2);
  for (let y = Math.max(0, y0); y < Math.min(H, y1); y++) {
    for (let x = Math.max(0, x0); x < Math.min(W, x1); x++) {
      const p = (y * W + x) * 4;
      data[p] = 25; data[p + 1] = 25; data[p + 2] = 25;   // 黑鼠
    }
  }
  return data;
}

let fails = 0;
function check(name, cond, extra) {
  if (!cond) { fails++; console.log('FAIL', name, extra || ''); }
  else console.log('ok  ', name, extra || '');
}

// 1. 单帧定位精度
const frame = makeFrame(160, 90, 24, 14);
let mask = core.buildMask(frame, W, H, 85, 'dark');
mask = core.cleanMask(mask, W, H);
let blobs = core.labelBlobs(mask, W, H, 20, 20000);
check('blob count', blobs.length === 1, 'got ' + blobs.length);
const b0 = blobs[0];
check('centroid x', Math.abs(b0.cx - 160) <= 1.0, b0.cx.toFixed(2));
check('centroid y', Math.abs(b0.cy - 90) <= 1.0, b0.cy.toFixed(2));
check('box size', Math.abs(b0.w - 24) <= 2 && Math.abs(b0.h - 14) <= 2, `${b0.w}x${b0.h}`);

// 2. 连续帧跟踪（含一次快速移动）
let pred = null, trail = new core.Trail(0.4);
const positions = [[60, 40], [66, 42], [72, 44], [78, 46], [84, 48], [90, 50], [96, 52]];
let tracked = 0;
for (let i = 0; i < positions.length; i++) {
  const [cx, cy] = positions[i];
  let mk = core.cleanMask(core.buildMask(makeFrame(cx, cy, 24, 14), W, H, 85, 'dark'), W, H);
  const bs = core.labelBlobs(mk, W, H, 20, 20000);
  const b = core.pickBlob(bs, pred, 40);
  if (b) {
    tracked++;
    if (pred && Math.abs(b.cx - pred.x) > 12) { fails++; console.log('FAIL jump', i, b.cx, pred.x); }
    pred = { x: b.cx, y: b.cy };
    trail.add(i / 30, b.cx / W, b.cy / H, 40);
  } else {
    fails++; console.log('FAIL lost at', i);
  }
}
check('tracked frames', tracked === positions.length, tracked + '/' + positions.length);
check('trajectory length', trail.distCm > 4.5 && trail.distCm < 6.0, trail.distCm.toFixed(2) + ' cm');

// 3. 静止时不应累积距离
const t2 = new core.Trail(0.4);
for (let i = 0; i < 30; i++) t2.add(i / 30, 0.5 + (i % 2) * 0.0005, 0.5, 40);
check('dead zone', t2.distCm < 0.5, t2.distCm.toFixed(3) + ' cm');

// 4. 中央区百分比
const t3 = new core.Trail();
t3.add(0, 0.1, 0.1, 40); t3.add(1, 0.5, 0.5, 40); t3.add(2, 0.9, 0.9, 40); t3.add(3, 0.5, 0.51, 40);
check('center pct', Math.abs(t3.centerPct() - 50) < 1, t3.centerPct().toFixed(1) + '%');

// 4b. 场地裁剪
(() => {
  const all = new Uint8Array(W * H).fill(1);
  const cut = core.maskArena(all, W, H, { x0: 0.25, y0: 0.25, x1: 0.75, y1: 0.75 });
  const inside = cut.reduce((a, b) => a + b, 0);
  const expect = Math.round(W * 0.5) * Math.round(H * 0.5);
  check("arena crop", Math.abs(inside - expect) <= W, inside + " vs " + expect);
})();

// 5. 处理速度（合成 320x180）
const t0 = process.hrtime.bigint();
const N = 200;
for (let i = 0; i < N; i++) {
  const d = makeFrame(40 + i, 60, 24, 14);
  const mk = core.cleanMask(core.buildMask(d, W, H, 85, 'dark'), W, H);
  core.labelBlobs(mk, W, H, 20, 20000);
}
const ms = Number(process.hrtime.bigint() - t0) / 1e6 / N;
console.log(`perf: ${ms.toFixed(2)} ms/frame (mask+clean+label) => ${(1000 / ms).toFixed(0)} fps`);

console.log(fails ? `\n${fails} FAILED` : '\nALL PASS');
process.exit(fails ? 1 : 0);

