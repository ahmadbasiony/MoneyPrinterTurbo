@echo off
rem Starts the local Kokoro voice server (uses Clip Studio's model files). Keep this window open while making videos.
set "CS=%~dp0..\..\Clip Studio"
"%CS%\.venv\Scripts\python.exe" "%~dp0kokoro_server.py" --model "%CS%\models\kokoro-v1.0.onnx" --voices "%CS%\models\voices-v1.0.bin"
pause
