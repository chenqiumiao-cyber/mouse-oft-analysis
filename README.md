# mouse-oft-analysis

小鼠旷场（Open Field Test, OFT）视频轨迹分析：从俯拍视频逐帧识别小鼠位置，重建平面轨迹，
输出行为学指标、图表、Word/PDF 报告，以及一个纯前端的实时检测网页。

## 内容概览

| 路径 | 说明 |
|---|---|
| `analysis/` | 分析脚本：背景建模、前景提取、多目标关联、轨迹重建、报告生成 |
| `realtime_track.html` | 单文件网页，浏览器内实时识别并在右侧面板累积绘制全程轨迹 |
| `start_realtime.bat` | 启动本地静态服务器并打开实时检测页 |
| `camera_stand/` | 相机支架 CAD 模型（build123d 参数化脚本 + STEP） |
| `light_dark_box/` | 明暗对照箱 CAD 模型 |
| `tetra/` | 三棱台试样 CAD 模型 |
| `fig*.png` | 报告插图 |
| `*.docx` | 分析报告与调研文档 |

## 快速开始

```powershell
# 1. 准备依赖（Python 3.12）
pip install opencv-python numpy matplotlib python-docx

# 2. 逐帧跟踪并重建轨迹
python analysis/track_oft.py

# 3. 生成图表与报告
python analysis/report.py
```

实时检测网页无需后端：直接双击 `realtime_track.html`（Chrome/Edge）；
若摄像头权限被拒，运行 `start_realtime.bat` 后访问 `http://localhost:8000/realtime_track.html`。

## 详细文档

完整的方法、质控、指标与结论见 **[README_旷场轨迹分析.md](README_旷场轨迹分析.md)**，
报告正文见 `小鼠旷场轨迹分析报告_OFT_11.docx`。

## 说明

原始视频（`旷场视频/`）、分析中间产物与 Python 依赖库目录未纳入版本控制，
详见 `.gitignore`。指标摘要（OFT_11，分析窗口 2–598 s）：总路程 30.5 m，
平均速度 5.1 cm/s，中央区停留 14.8%，贴壁区停留 58.4%，有效检测率 97.7%。
