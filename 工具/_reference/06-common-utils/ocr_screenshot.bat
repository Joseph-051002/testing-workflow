@echo off
rem ============================================================
rem  OCR 截图文字提取 —— 快捷入口
rem  用法: 把一张或多张截图直接拖到这个 bat 上，松开即可。
rem  识别结果会显示出来，并自动复制到剪贴板（直接 Ctrl+V 粘贴给 AI）。
rem ============================================================
chcp 65001 >nul
set PYTHONUTF8=1
python "%~dp0ocr_screenshot.py" --clip %*
echo.
pause
