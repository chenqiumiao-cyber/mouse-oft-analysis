@echo off
rem 启动本地静态服务器并打开实时检测页面（摄像头需要 localhost 或 https）
cd /d "%~dp0"
start "" http://localhost:8000/realtime_track.html
echo 正在 http://localhost:8000 提供页面，关闭本窗口即停止。
py -3 -m http.server 8000 2>nul
if errorlevel 1 python -m http.server 8000
