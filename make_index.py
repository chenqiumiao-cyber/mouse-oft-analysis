# -*- coding: utf-8 -*-
"""扫描 旷场视频 目录，读取 MP4 元数据并生成可离线播放的 index.html。"""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mp4info import info

HERE = os.path.dirname(os.path.abspath(__file__))
VID_DIR = os.path.join(HERE, "旷场视频")

NOTES = {
    "OFT_11.mp4": "俯视拍摄，成年雄性小鼠，旷场自由探索",
    "OFT_12.mp4": "俯视拍摄，成年雄性小鼠，旷场自由探索",
    "OFT_14.mp4": "俯视拍摄，成年雄性小鼠，旷场自由探索",
    "OFT_15.mp4": "俯视拍摄，成年雄性小鼠，旷场自由探索",
    "OFT_5.mp4": "俯视拍摄，成年雄性小鼠，旷场自由探索",
    "OFT_6.mp4": "俯视拍摄，成年雄性小鼠，旷场自由探索",
    "OFT_16.mp4": "俯视拍摄，成年雄性小鼠，旷场自由探索",
}


def main():
    files = sorted(f for f in os.listdir(VID_DIR) if f.lower().endswith(".mp4"))
    rows, cards, total = [], [], 0.0
    for f in files:
        p = os.path.join(VID_DIR, f)
        try:
            meta = info(p)
        except Exception:
            continue
        mb = meta["bytes"] / 1048576
        total += mb
        dur = meta.get("duration_s") or 0
        rows.append((f, dur, meta.get("size", "-"), mb))
        cards.append(
            f"""    <figure class="card">
      <video controls preload="metadata" src="%E6%97%B7%E5%9C%BA%E8%A7%86%E9%A2%91/{html.escape(f)}"></video>
      <figcaption><b>{html.escape(f)}</b><span>{dur:.0f} s · {meta.get('size','-')} · {mb:.1f} MB</span>
      <em>{html.escape(NOTES.get(f, ''))}</em></figcaption>
    </figure>"""
        )

    page = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>小鼠旷场实验视频（本地）</title>
<style>
 :root {{ color-scheme: light; }}
 body {{ font-family: "Microsoft YaHei", system-ui, sans-serif; margin: 0; background:#f4f6f8; color:#22303c; }}
 header {{ padding: 28px 32px 18px; background:#fff; border-bottom:1px solid #dde3ea; }}
 h1 {{ margin:0 0 6px; font-size:22px; }}
 .sub {{ color:#66727e; font-size:13px; line-height:1.7; }}
 .sub a {{ color:#1f6fb2; }}
 main {{ padding: 24px 32px 48px; display:grid; gap:20px; grid-template-columns:repeat(auto-fill,minmax(330px,1fr)); }}
 .card {{ margin:0; background:#fff; border:1px solid #e0e6ed; border-radius:10px; overflow:hidden; }}
 video {{ width:100%; display:block; background:#000; aspect-ratio:16/10; }}
 figcaption {{ padding:10px 12px 12px; font-size:12.5px; display:flex; flex-direction:column; gap:3px; }}
 figcaption span {{ color:#66727e; }}
 figcaption em {{ color:#8a949e; font-style:normal; font-size:12px; }}
 footer {{ padding:0 32px 40px; color:#66727e; font-size:12px; line-height:1.8; }}
</style></head>
<body>
<header>
  <h1>小鼠旷场实验视频（本地文件）</h1>
  <div class="sub">共 {len(files)} 段 · 合计 {total:.0f} MB ｜ 来源：Zenodo 记录
  <a href="https://zenodo.org/records/3608658">3608658</a>（ETH Zurich，CC BY 4.0）<br>
  双击本页即可离线播放；视频文件在同目录「旷场视频」文件夹内。</div>
</header>
<main>
{chr(10).join(cards)}
</main>
<footer>许可：Creative Commons Attribution 4.0 International（CC BY 4.0），可自由使用、修改与再分发，使用时请注明出处：
von Ziegler L, Sturman O, Bohacek J. Videos for deeplabcut, noldus ethovision X14 and TSE multi conditioning systems
comparisons. Zenodo, 2020. DOI: 10.5281/zenodo.3608658</footer>
</body></html>"""
    out = os.path.join(HERE, "旷场视频", "index.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"index: {out}")
    for r in rows:
        print(f"{r[0]}\t{r[1]:.1f}s\t{r[2]}\t{r[3]:.1f}MB")


if __name__ == "__main__":
    main()
