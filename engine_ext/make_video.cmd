@echo off
rem Make a video. Example:  make_video.cmd "why the Burj Khalifa is so tall"
rem Needs Voice Studio open and start_voicestudio_bridge.cmd running.
"%~dp0..\.venv\Scripts\python.exe" "%~dp0make_video.py" %*
