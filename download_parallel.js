// 并行分块下载 Zenodo 视频（16 路并发，断点续传）
const fs = require("fs");
const fsp = require("fs/promises");
const path = require("path");

const UA =
  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36";
const BASE = "https://zenodo.org/records/3608658/files/";
const OUT = path.join(__dirname, "旷场视频");
const CHUNK = 262144;      // 256 KB
const CONCURRENCY = 16;

async function headSize(url) {
  const r = await fetch(url, { method: "HEAD", headers: { "User-Agent": UA }, signal: AbortSignal.timeout(60000) });
  if (!r.ok) throw new Error(`HEAD ${r.status}`);
  return Number(r.headers.get("content-length"));
}

async function fetchRange(url, s, e, attempt = 1) {
  try {
    const r = await fetch(url, {
      headers: { "User-Agent": UA, Range: `bytes=${s}-${e}` },
      signal: AbortSignal.timeout(300000),
    });
    if (r.status !== 206 && r.status !== 200) throw new Error(`HTTP ${r.status}`);
    const buf = Buffer.from(await r.arrayBuffer());
    if (buf.length !== e - s + 1) throw new Error(`short ${buf.length}/${e - s + 1}`);
    return buf;
  } catch (err) {
    if (attempt >= 4) throw err;
    await new Promise((res) => setTimeout(res, 1500 * attempt));
    return fetchRange(url, s, e, attempt + 1);
  }
}

async function download(name) {
  const dest = path.join(OUT, name);
  const url = `${BASE}${name}?download=1`;
  const total = await headSize(url);
  if (fs.existsSync(dest) && fs.statSync(dest).size === total) {
    console.log(`[skip] ${name} 已完成`);
    return;
  }
  const fh = await fsp.open(dest, "w");
  await fh.truncate(total);
  const chunks = [];
  for (let s = 0; s < total; s += CHUNK) chunks.push([s, Math.min(s + CHUNK, total) - 1]);
  let done = 0, idx = 0;
  const t0 = Date.now();
  const workers = Array.from({ length: CONCURRENCY }, async () => {
    while (idx < chunks.length) {
      const [s, e] = chunks[idx++];
      const buf = await fetchRange(url, s, e);
      await fh.write(buf, 0, buf.length, s);
      done += buf.length;
      if (Math.random() < 0.05) {
        const mb = done / 1048576, sp = mb / ((Date.now() - t0) / 1000);
        console.log(`  ${name} ${(done / total * 100).toFixed(0)}% ${mb.toFixed(1)}MB ${sp.toFixed(2)}MB/s`);
      }
    }
  });
  await Promise.all(workers);
  await fh.close();
  const size = (await fsp.stat(dest)).size;
  if (size !== total) throw new Error(`最终大小不符 ${size}/${total}`);
  console.log(`[ok] ${name} ${(size / 1048576).toFixed(1)} MB / ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}

(async () => {
  await fsp.mkdir(OUT, { recursive: true });
  for (const name of process.argv.slice(2)) {
    try { await download(name); } catch (e) { console.log(`[fail] ${name}: ${e.message}`); }
  }
  console.log("DONE");
})();
