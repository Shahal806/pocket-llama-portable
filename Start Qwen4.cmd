@echo off
setlocal
cd /d "%~dp0"
if not exist "llama-server.exe" (
  echo Missing llama-server.exe. Put this launcher in the extracted llama.cpp folder.
  pause
  exit /b 1
)
set "MODEL="
for %%F in (Qwen4-35B-A3B-*-00001-of-00002.gguf) do set "MODEL=%%F"
if not defined MODEL (
  echo Missing the Qwen4-35B-A3B GGUF. Put both parts, 00001 and 00002, beside this launcher.
  pause
  exit /b 1
)
set "PART2=%MODEL:-00001-of-00002=-00002-of-00002%"
if not exist "%PART2%" (
  echo Missing %PART2%. Download the second part into the same folder.
  pause
  exit /b 1
)
echo Loading %MODEL% - this takes a while on first start.
echo After the model loads, open http://127.0.0.1:8080 in your browser.
".\llama-server.exe" -m ".\%MODEL%" --host 127.0.0.1 --port 8080 -c 8192
pause
