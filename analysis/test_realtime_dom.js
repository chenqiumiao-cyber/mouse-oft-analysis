// DOM 冒烟测试：用最小假 DOM 运行页面脚本，检查绑定与初始化无异常。
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const html = fs.readFileSync(path.join(__dirname, '..', 'realtime_track.html'), 'utf8');
const code = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function makeCtx() {
  const noop = () => {};
  const ctx = {
    setTransform: noop, clearRect: noop, fillRect: noop, strokeRect: noop,
    beginPath: noop, moveTo: noop, lineTo: noop, closePath: noop, stroke: noop,
    fill: noop, arc: noop, drawImage: noop, fillText: noop, save: noop, restore: noop,
    scale: noop, translate: noop, setLineDash: noop, measureText: () => ({ width: 10 }),
    canvas: null,
  };
  return ctx;
}

function makeEl(tag) {
  const el = {
    tagName: tag, style: {}, className: '', textContent: '', innerHTML: '',
    disabled: false, value: '', width: 0, height: 0, files: null,
    addEventListener: () => {},
    removeEventListener: () => {},
    setPointerCapture: () => {},
    getBoundingClientRect: () => ({ width: 800, height: 450, left: 0, top: 0, right: 800, bottom: 450 }),
    getContext: () => makeCtx(),
    toDataURL: () => 'data:image/png;base64,',
    play: () => Promise.resolve(),
    pause: () => {},
    appendChild: () => {},
  };
  el.classList = { add: () => {}, remove: () => {} };
  return el;
}

const ids = new Map();
const document = {
  readyState: 'complete',
  getElementById: (id) => {
    if (!ids.has(id)) ids.set(id, makeEl('div'));
    return ids.get(id);
  },
  createElement: (tag) => makeEl(tag),
  addEventListener: () => {},
  body: makeEl('body'),
};

const sandbox = {
  console, Math, Date, JSON, Number, String, Array, Object, Error, Promise,
  Uint8Array, Int32Array, Float32Array, isNaN, parseInt, parseFloat,
  performance: { now: () => Date.now() },
  requestAnimationFrame: () => 1,
  cancelAnimationFrame: () => {},
  devicePixelRatio: 1,
  document,
  window: { addEventListener: () => {}, devicePixelRatio: 1 },
  navigator: { mediaDevices: { getUserMedia: () => Promise.reject(new Error('denied in test')) } },
  URL: { createObjectURL: () => 'blob:x', revokeObjectURL: () => {} },
  Blob: class { constructor(parts) { this.parts = parts; } },
};
sandbox.globalThis = sandbox;
sandbox.window.document = document;

let ok = true;
try {
  vm.runInNewContext(code, sandbox, { filename: 'realtime_track.html' });
  console.log('ok   script executed without exception');
} catch (e) {
  ok = false;
  console.log('FAIL script threw:', e && e.stack ? e.stack : e);
}

// 摄像头失败分支
const badge = ids.get('badge');
const status = ids.get('status');
console.log('ok   badge initially:', badge ? badge.textContent : '(none)');
if (!badge) { ok = false; }

// 检查关键的 id 都被取过（脚本里 $() 的调用会创建条目）
const wanted = ['video', 'overlay', 'hint', 'badge', 'status', 'traj', 'btnCam', 'btnStop',
                'file', 'thr', 'thrOut', 'minArea', 'minAreaOut', 'trailSec', 'trailOut',
                'fieldCm', 'polarity', 'btnReset', 'btnCsv', 'btnPng', 'btnArena',
                'stTime', 'stDist', 'stSpeed', 'stCenter', 'stFps', 'stPts'];
const htmlIds = new Set([...html.matchAll(/id="([^"]+)"/g)].map(m => m[1]));
const missing = wanted.filter(id => !htmlIds.has(id));
if (missing.length) { ok = false; console.log('FAIL ids missing from HTML:', missing.join(', ')); }
else console.log('ok   all', wanted.length, 'ids present in HTML');

// 摄像头失败分支：getUserMedia 在测试里被拒绝，应走 catch 并更新状态
const camBtn = ids.get('btnCam');
if (camBtn && typeof camBtn.onclick === 'function') {
  camBtn.onclick();
  setTimeout(() => {
    const b = ids.get('badge');
    const s = ids.get('status');
    const pass = b && b.textContent.includes('摄像头不可用') && s && s.textContent.includes('无法访问');
    console.log(pass ? 'ok   camera-denied branch handled' : ('FAIL camera branch: ' + (b && b.textContent)));
    console.log(pass ? '\nDOM SMOKE PASS' : '\nDOM SMOKE FAILED');
    process.exit(pass ? 0 : 1);
  }, 20);
} else {
  console.log('FAIL btnCam.onclick not bound');
  console.log('\nDOM SMOKE FAILED');
  process.exit(1);
}