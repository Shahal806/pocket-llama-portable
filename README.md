# Pocket Llama for Windows

Run Qwen2.5 1.5B on a Windows x64 PC from a USB drive or a regular folder. This repository contains the launcher and instructions. The model is hosted on Hugging Face, not included in the GitHub ZIP.

1. Download this repository using **Code → Download ZIP**, then extract it.
2. Download the Windows **CPU x64** build from [llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases) and extract it into a folder on your USB drive or PC. Keep the executable and DLLs together.
3. Download the [Pocket Llama Qwen2.5 1.5B GGUF](https://huggingface.co/sharah/pocket-llama-qwen25-1.5b/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf?download=true) (1.12 GB) from [our Hugging Face model page](https://huggingface.co/sharah/pocket-llama-qwen25-1.5b). No account or token is required. It matches [Qwen’s official file](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/main/qwen2.5-1.5b-instruct-q4_k_m.gguf). Put the GGUF and `Start Local AI.cmd` beside `llama-server.exe` in that folder.
4. Double-click `Start Local AI.cmd`. Once the model is listening, open [the local chat](http://127.0.0.1:8080) and send a test message.
5. Press Ctrl+C in the launcher window before ejecting the USB.

You only need the internet for the downloads. To verify offline operation, disconnect after setup and send a new test prompt. The launcher listens only on your own PC. Don’t enter passwords or other secrets; the browser may retain chat history.

See [Troubleshooting](docs/troubleshooting.md) if anything fails.

## Optional: full Qwen4-35B-A3B

This is a separate setup for people who want to run Qwen4-35B-A3B. It does not replace the Qwen2.5 1.5B download or use `Start Local AI.cmd`.

- [Full model files on Hugging Face](https://huggingface.co/buckets/sharah/Qwen4-35B-A3B-bucket): 59 files, about 114 GB total. The weights are split across Safetensors files, not a single GGUF. The files stay on Hugging Face and are not included in this GitHub ZIP.
- [Qwen’s official model card and Quickstart](https://huggingface.co/Qwen/Qwen4-35B-A3B#quickstart): choose a supported runtime and check its memory and storage requirements before downloading. Having 114 GB free on disk does not tell you whether the model will run comfortably.
- If you already use [Strata](https://www.stratat.com/en/releases/v0.2.30), its **Qwen4-35B-A3B Compact** build is a separate, smaller download. Start with that if Strata says it fits your hardware.
