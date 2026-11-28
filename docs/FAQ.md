# FAQ and troubleshooting

## `cargo metadata` cannot be found

Install Rust with rustup, then open a new terminal so `cargo` is on `PATH`. Check with `cargo --version`.

## `link.exe` is missing

Install Visual Studio Build Tools and select **Desktop development with C++**. Start NexKore from a Developer PowerShell or Developer Command Prompt so the MSVC linker is available.

## Port 1420 is already in use

Another Vite process may still be running. Close the terminal that started it, or stop that process before starting `npm run dev` again.

## The Python worker is unavailable

Python 3.11+ is required for AI workflows. Install it and the optional runtime dependencies with `python -m pip install -r backend/requirements-runtime.txt`. The desktop UI can still launch without Python, but AI actions will report the runtime problem.

## Provider credentials cannot be saved

Install the runtime requirements and make sure Windows Credential Manager is available. NexKore has no plaintext credential fallback. Verify the credential status in **Settings** and test the provider after saving.

## A provider returns HTTP 404

Check the API format, base URL, and model name. NVIDIA NIM, Ollama, and LM Studio commonly use the OpenAI-compatible format. Claude and Gemini must use their corresponding native formats. Some providers expose models or routes that are not compatible with the chosen API shape.

## An assignment is blocked or a worker times out

Open **Communications** to read Alex's escalation. Check the provider connection and model availability. Workers currently cannot inspect or modify local project files, browse, or execute tests, so assignments requiring those capabilities cannot be completed as real machine actions.

## The Deliverables screen is empty

Only completed project work explicitly marked as final in Alex's plan is shown there, and only `.docx`, `.xlsx`, and web-source `.zip` files are included. Older tasks are not guessed as final based on their names.

## Where are the local database and files?

NexKore stores its SQLite database and generated artifacts in the operating system's application data directory. The app can display the exact runtime log path in **Settings**; review logs before sharing and redact private information.
