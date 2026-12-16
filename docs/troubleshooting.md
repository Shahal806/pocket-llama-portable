# Troubleshooting

- **Could not open GGUF:** check that the file is next to the executable and that its name matches exactly. In Command Prompt, use double quotes around paths, not single quotes.
- **Browser says it cannot connect:** keep the launcher window open and wait for the listening message before opening the local URL.
- **Port already in use:** close any previous llama-server window, or change the port in both your launcher and bookmark.
- **Long prompts cut off or perform poorly:** start a new chat and use smaller passages. The configured context is 2,048 tokens including chat history, instructions, and the reply.

## Desktop ZIP

- Windows x64 is required. Use **Extract all** before opening the app. A missing DLL or runtime often means only the executable was copied.
- Model verification reads 1.12 GB at startup. Wait for the Local status. If verification fails, compare the archive hash with the release manifest and extract again.
- The desktop app uses a temporary loopback port and 4,096 tokens, with up to 512 generated tokens. The 2,048-token limit above applies to Start Local AI.cmd.
- For a quick offline test, paste “Reference: the museum code is BIRCH42. What is the museum code? Reply with only the code.” The expected answer is BIRCH42.
