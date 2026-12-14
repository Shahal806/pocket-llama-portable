@echo off
setlocal
cd /d "%~dp0"
if not exist "llama-server.exe" (
  echo Missing llama-server.exe. Put this launcher in the extracted llama.cpp folder.
  pause
  exit /b 1
)
if not exist "qwen2.5-1.5b-instruct-q4_k_m.gguf" (
  echo Missing qwen2.5-1.5b-instruct-q4_k_m.gguf. Put the model beside this launcher.
  pause
  exit /b 1
)
echo After the model loads, open http://127.0.0.1:8080 in your browser.
".\llama-server.exe" -m ".\qwen2.5-1.5b-instruct-q4_k_m.gguf" --host 127.0.0.1 --port 8080 -c 2048
pause
