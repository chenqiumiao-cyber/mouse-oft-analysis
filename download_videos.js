// 从 Zenodo 下载小鼠旷场（OFT）原始视频（CC BY 4.0）
const fs = require("fs");
const path = require("path");
const { pipeline } = require("stream/promises");

const UA =
  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36";
const BASE = "https://zenodo.org/records/3608658/files/";
const OUT = path.join(__dirname, "旷场视频");
const NAMES = process.argv.slice(2);

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  for (const name of NAMES) {
    const dest = path.join(OUT, name);
    if (fs.existsSync(dest) && fs.statSync(dest).size > 1e6) {
      console.log(`[skip] ${name} 已存在 ${(fs.statSync(dest).size / 1048576).toFixed(1)} MB`);
      continue;
    }
    let ok = false;
    for (let attempt = 1; attempt <= 3 && !ok; attempt++) {
      try {
        const res = await fetch(`${BASE}${name}?download=1`, {
          headers: { "User-Agent": UA, Accept: "*/*" },
          signal: AbortSignal.timeout(600000),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const total = Number(res.headers.get("content-length") || 0);
        await pipeline(res.body, fs.createWriteStream(dest + ".part"));
        const got = fs.statSync(dest + ".part").size;
        if (total && got !== total) throw new Error(`size mismatch ${got}/${total}`);
        fs.renameSync(dest + ".part", dest);
        console.log(`[ok] ${name} ${(got / 1048576).toFixed(1)} MB`);
        ok = true;
      } catch (e) {
        console.log(`[retry ${attempt}] ${name}: ${e.message}`);
        try { fs.unlinkSync(dest + ".part"); } catch {}
        if (attempt === 3) console.log(`[fail] ${name}`);
      }
    }
  }
  console.log("DONE");
})();
