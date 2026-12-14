@echo off
rem Starts ComfyUI (free local AI images/video) on http://127.0.0.1:8188 . Keep this window open.
for /d %%D in ("%~dp0..\..\ComfyUI\ComfyUI_windows_portable*") do (
  cd /d "%%D"
  "%%D\python_embeded\python.exe" -s ComfyUI\main.py --windows-standalone-build --listen 127.0.0.1 --port 8188
  goto :eof
)
echo ComfyUI folder not found next to the Video Engine folder.
pause
