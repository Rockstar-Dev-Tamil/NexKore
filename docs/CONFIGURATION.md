# Configuration

## Providers

In **Settings**, add a provider with its API format, label, base URL, model, and whether it needs a key. Save it, then use **Test connection**. Remote endpoints must use HTTPS; HTTP is accepted only for loopback hosts.

Supported API formats:

- **OpenAI-compatible:** OpenAI, NVIDIA NIM, Ollama, LM Studio, and compatible endpoints.
- **Anthropic:** Claude Messages API.
- **Gemini:** Google Gemini `generateContent` API.

For Ollama, start Ollama separately and configure its OpenAI-compatible endpoint, commonly `http://localhost:11434/v1`. Use a model installed in your Ollama instance.

## Assigning providers to employees

In **Employees**, select a worker and choose a saved provider. A blank selection uses the default provider. An optional model override changes the model name for that employee while retaining the chosen provider's API format and endpoint. Alex's own profile controls the provider used to plan work.

Tasks can be planned for one or two specialists. Paired work uses the first worker for the draft and the second for a handoff review. Each worker uses their own provider selection. Messages and replies are stored in the local task history.

## Credentials and local data

API keys are sent from the UI through local IPC to the OS credential-store backend. On Windows, this is Windows Credential Manager. Keys are not stored in SQLite, included in prompts, or written to logs. If the secure credential backend is unavailable, NexKore refuses to save a key.

The database and generated deliverables live in the NexKore application data directory. See [architecture](ARCHITECTURE.md) for process boundaries and limitations.

## Final deliverables

Alex's plan labels which assignments create final files. The Deliverables screen shows completed project outputs explicitly marked final, in these formats:

- `.docx` Word documents
- `.xlsx` spreadsheets
- `.zip` packages containing plain HTML, CSS, and JavaScript source

Planning, research, QA, and review outputs remain associated with their tasks and are not automatically presented as final project files.
