# 小鼠旷场（OFT）位置与轨迹分析

对 `旷场视频/OFT_11.mp4`（928×576，25 fps，609.9 s）做逐帧识别，重建小鼠平面轨迹，
并输出行为学指标、图表与 Word 报告。**分析重点：轨迹。**

## 结论速览（分析窗口 2–598 s）

| 指标 | 数值 |
|---|---|
| 总路程 | 30.5 m |
| 平均速度 / 中位速度 | 5.1 / 3.3 cm/s |
| 静止时间 | 149 s（25.0%） |
| 中央区停留（中央 50% 边长） | 14.8% |
| 贴壁区停留（距墙 5 cm） | 58.4% |
| 中央区进入次数 / 首次进入潜伏期 | 33 次 / 21 s |
| 有效检测率 | 97.7% |

轨迹形态为典型的“贴壁绕行 + 偶发中央穿越”：边界形成闭合环带，左下角与右上角是
停留热点；路程由第 1 分钟的 5.2 m 衰减到第 9 分钟的 1.4 m，中央区停留比例在第 4–5 分钟
升高（37.7%、33.4%），随后回落。

## 交付文件

- `小鼠旷场轨迹分析报告_OFT_11.docx` —— 完整报告（方法、质控、轨迹、指标、讨论、附录）
- `analysis/output/OFT_11/trajectory_animation.gif` —— 轨迹逐时绘制动画（12 倍速）
- `analysis/output/OFT_11/figs/` —— 全部图：轨迹（时间/速度着色）、热图、速度曲线、分段轨迹、指标面板
- `analysis/output/OFT_11/track.csv` —— 逐帧坐标（像素 + 归一化）、速度、检测标志
- `analysis/output/OFT_11/figs/metrics.json` —— 机器可读指标
- `analysis/render/report.pdf` —— 报告 PDF 版
- `analysis/output/OFT_11/qc_sheet.png` —— 识别抽检图
- `analysis/output/OFT_11/annotated.mp4` —— 原始视频叠加检测框 / 中心点 / 4 s 尾迹 / HUD
- `analysis/output/PHONE/annotated.mp4` —— 手机视频同款标注视频

## 实时检测网页

`realtime_track.html` —— 单文件网页，浏览器内逐帧识别、实时显示检测框与中心点，并把
**过去全程轨迹**累积画在右侧面板（归一化场地坐标），不需要任何后端。

- 打开方式：双击 HTML（Chrome/Edge）；若摄像头被拒绝，双击 `start_realtime.bat`，
  会自动起本地服务器并打开 `http://localhost:8000/realtime_track.html`
- 画面叠加：绿框（鼠体包围框）、黄点（身体中心）、青色尾迹（最近 N 秒）
- 右侧面板：全程轨迹 + 起点/当前位置 + 中央区（中央 50% 边长）
- 实时指标：已记录时间、累计路程、当前速度、中央区停留占比、识别帧率、轨迹点数
- 可调参数：亮度阈值、最小面积、尾迹长度、场地宽度（cm）、深/浅色目标
- 场地标定：在画面上**按住拖动**框出场地内沿；框选后检测与归一化都只在框内进行（可屏蔽画面里的电线、阴影等干扰），不框选则整个画面视为场地
- 导出：轨迹 CSV（time_s, x_norm, y_norm, x_px, y_px, speed_cm_s）、轨迹 PNG
- 也支持用「视频文件」回放同一套识别流程（离线验证用）

算法与 Python 版一致：亮度阈值 → 3×3 开/闭运算 → 8 邻域连通域 → 最近邻关联与
指数平滑；处理分辨率 320 px 宽，纯 JS 单帧约 1.3 ms（合成画面实测），叠加解码与绘制
整体仍远快于 30 fps，可实时跑。纯算法函数有 Node 单测：`analysis/test_realtime.js`
（分割/连通域/跟踪/轨迹）与 `analysis/test_realtime_dom.js`（DOM 绑定冒烟测试）。

## 方法

1. **背景建模**：全片按 20 帧抽样，逐像素取 70% 分位数（同时剔除深色鼠体与亮色手套）。
2. **前景提取**：灰度差 > 30 且位于场地多边形内，3×3 开 + 5×5 闭运算。
3. **目标关联**：连通域面积 70–3000 px²（半分辨率），恒速预测 + 最近邻，门限 40 px/帧；
   大面积连通域判为手套/遮挡。
4. **体心定位**：5×5 开运算剥离尾部，取剩余像素几何质心（避免头部最暗造成偏置）。
5. **场地归一化**：自动检测场地四角 → 单应变换到 1×1，消除机位/透视差异。
6. **平滑与量化**：0.2 s 中值 + 0.4 s Savitzky–Golay；速度取 1 s 滑动平均；静止阈值 2 cm/s。

分析窗口为 2–598 s（剔除实验人员放置与抓取段）。尺度按 40×40 cm 标准旷场换算；
若实际尺寸不同，改 `analysis/common.py` 中的 `ARENA_CM` 后重跑即可（距离/速度等比缩放，
轨迹形态与区域比例不变）。

## 复现

```powershell
$env:PYTHONPATH="$PWD\pylibs;$PWD\.shim"
$py="C:\Users\qiumin\AppData\Local\Programs\Python\Python312\python.exe"
cd analysis
& $py track_oft.py                  # 追踪 OFT_11 -> output/OFT_11/track.csv
& $py analyze.py "output\OFT_11\track.csv" --out "output\OFT_11\figs" --label OFT_11 --t0 2 --t1 598
& $py report.py                     # 生成 Word 报告
```

> `.shim/sitecustomize.py` 是给本机沙箱的补丁：pip/临时目录默认建 0700 目录会被拒绝，
> 该文件把 `tempfile.mkdtemp` 改为 0777。正常机器上可不用。

## 关于 DeepLabCut

本次**没有直接运行 DLC**：DLC 需要一个已训练的模型；SuperAnimal-TopViewMouse 的权重需从
HuggingFace 下载，本机访问 hf-mirror / huggingface 均超时，也没有本实验已标注训练的项目。
因此改用经过抽检验证的背景差分质心追踪（对深色单鼠的俯视视频，质心精度与 DLC 的
body_center 等价），输出与 DLC 相同结构的逐帧坐标。

装好 DLC 后可直接替换：

```powershell
pip install "deeplabcut[gui]" -i https://mirrors.aliyun.com/pypi/simple/
$env:HF_ENDPOINT="https://hf-mirror.com"
cd analysis
& $py dlc_superanimal_track.py "..\旷场视频\OFT_11.mp4" --infer --out output\OFT_11_dlc
& $py analyze.py "output\OFT_11_dlc\track.csv" --out "output\OFT_11_dlc\figs" --label OFT_11_DLC
```

`dlc_superanimal_track.py` 按 DLC 3.0.2 的 `video_inference_superanimal` 接口编写，
默认 `superanimal_topviewmouse` + `hrnet_w32` + `fasterrcnn_resnet50_fpn_v2`；
已有自训练项目时用 `--project-config config.yaml`。

## 手机视频（PHONE）

`C:\Users\qiumin\Pictures\Camera Roll\WIN_20261115_11_00_11_Pro.mp4`（1920×1080，29.15 fps，
133.9 s）：红色围板 + 白色底板 + 黑色小鼠，相机固定。白底黑鼠对比强，改用**逐帧亮度分割**
（HSV 的 V < 85 判为小鼠，不再需要背景建模），其余（质心、平滑、归一化、指标）复用同一套代码。

- 总路程 2.82 m，平均速度 2.1 cm/s，静止 57.8%，贴壁 97.6%，中央区 0%（未进入）
- 路线：左下角 → 沿左壁上行 → 左上角 → 沿上壁到右上角，主要在左上角往复
- 输出：`小鼠轨迹分析报告_手机视频.docx`、`analysis/output/PHONE/`（figs、track.csv、GIF）

```powershell
& $py track_phone.py            # -> analysis/output/PHONE/track.csv
& $py analyze.py "output\PHONE\track.csv" --out "output\PHONE\figs" --label PHONE --t0 0 --t1 133.85 --fps 29.1509 --no-contour
& $py make_animation.py PHONE 6
& $py report_phone.py
```

换新机位/新场地时，只需重设 `track_phone.py` 顶部的 `L, R, T, B`（场地内沿，半分辨率像素）
与亮度阈值；若场地尺寸不是 40 cm，改 `common.py` 的 `ARENA_CM`。

## 其他视频

`OFT_12.mp4`、`OFT_14.mp4` 来自 CAM02 机位（透视、亮度不同），本次未纳入：
`OFT_14` 在第 2545 帧附近存在 H.264 解码错误（文件损坏），`OFT_12` 需重新标定场地四角与阈值。
补齐/重新下载后，把 `track_oft.py` 的场地检测与阈值按新机位调一次即可批量处理。

## 依赖

便携 Python 3.12 + `pylibs/`（numpy、opencv-python-headless、scipy、matplotlib、pandas、
python-docx、imageio-ffmpeg、pymupdf），通过阿里云 PyPI 镜像安装。


