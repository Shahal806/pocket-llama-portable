# Troubleshooting

- **Could not open GGUF:** check that the file is next to the executable and that its name matches exactly. In Command Prompt, use double quotes around paths, not single quotes.
- **Browser says it cannot connect:** keep the launcher window open and wait for the listening message before opening the local URL.
- **Port already in use:** close any previous llama-server window, or change the port in both your launcher and bookmark.
- **Long prompts cut off or perform poorly:** start a new chat and use smaller passages. The configured context is 2,048 tokens including chat history, instructions, and the reply.
