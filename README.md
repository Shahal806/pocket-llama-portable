# Pocket Llama for Windows

Run Qwen2.5 1.5B on a Windows x64 PC from a USB drive or a regular folder. This repository contains the launcher and instructions. Download the runtime and model separately from their publishers.

1. Download this repository using **Code → Download ZIP**, then extract it.
2. Download the Windows **CPU x64** build from [llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases) and extract it into a folder on your USB drive or PC. Keep the executable and DLLs together.
3. Download [Qwen’s official `qwen2.5-1.5b-instruct-q4_k_m.gguf`](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf) (about 1.12 GB). Put the GGUF and `Start Local AI.cmd` beside `llama-server.exe` in that folder.
4. Double-click `Start Local AI.cmd`. Once the model is listening, open [the local chat](http://127.0.0.1:8080) and send a test message.
5. Press Ctrl+C in the launcher window before ejecting the USB.

You only need the internet for the downloads. To verify offline operation, disconnect after setup and send a new test prompt. The launcher listens only on your own PC. Don’t enter passwords or other secrets; the browser may retain chat history.

See [Troubleshooting](docs/troubleshooting.md) if anything fails.

## Optional: full Qwen4-35B-A3B

This is a separate setup for people who want to run Qwen4-35B-A3B. It does not replace the Qwen2.5 1.5B download or use `Start Local AI.cmd`. There are two ways to run it: a quantized GGUF with llama.cpp, or the full Safetensors files with another runtime.

- [Full model files on Hugging Face](https://huggingface.co/buckets/sharah/Qwen4-35B-A3B-bucket): 59 files, about 114 GB total. The weights are split across Safetensors files, not a single GGUF. The files stay on Hugging Face and are not included in this GitHub ZIP.
- [Qwen’s official model card and Quickstart](https://huggingface.co/Qwen/Qwen4-35B-A3B#quickstart): choose a supported runtime and check its memory and storage requirements before downloading. Having 114 GB free on disk does not tell you whether the model will run comfortably.
- If you already use [Strata](https://www.stratat.com/en/releases/v0.2.30), its **Qwen4-35B-A3B Compact** build is a separate, smaller download. Start with that if Strata says it fits your hardware.

### Quantized GGUF with llama.cpp

Unsloth publishes quantized GGUF builds of Qwen4-35B-A3B that run with the same llama.cpp download as above. Each build comes in two parts; download both into the llama.cpp folder.

| Build | Part 1 | Part 2 | Total download |
|---|---|---|---|
| [UD-IQ2_M](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-IQ2_M) | 15.1 GB | 11.5 GB | about 27 GB |
| [UD-Q3_K_XL](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-Q3_K_XL) | 19.4 GB | 11.5 GB | about 31 GB |
| [UD-Q4_K_XL](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/UD-Q4_K_XL) | 24.7 GB | 11.5 GB | about 36 GB |

Smaller builds fit on smaller drives and load faster; larger ones answer better. Check memory needs in [Unsloth's Qwen4 guide](https://unsloth.ai/docs/models/qwen4) before downloading.

1. Use a recent llama.cpp release. If the server reports an unknown model architecture, your build is too old for Qwen4.
2. Put both GGUF parts and `Start Qwen4.cmd` beside `llama-server.exe`.
3. Double-click `Start Qwen4.cmd`, wait for the listening message, then open [the local chat](http://127.0.0.1:8080).

`Start Qwen4.cmd` checks that both parts are present and starts the server with an 8,192-token context. A USB 3 drive or internal SSD is strongly recommended at these sizes.
