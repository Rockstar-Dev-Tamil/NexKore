# NexKore

NexKore is a local-first AI workforce desktop. Alex is the CEO's single point of contact: he plans work, delegates it to one or two specialists, coordinates handoffs, runs and reviews the assignments, and records blockers in Communications. Workflow state is persisted in local SQLite.

Each employee can use a separately configured OpenAI-compatible provider (including OpenAI, NVIDIA NIM, Ollama, and LM Studio), Anthropic Claude, or Google Gemini. Paired specialists use their own providers for a stored handoff and review. Provider calls happen when you explicitly start work or test a connection. Workers currently have no web, shell, source-file, or test tools; their outputs are generated files and they must not claim external research, code changes, or tests they did not perform.

## Windows prerequisites

- Windows 10/11 with WebView2 Runtime (normally present on supported Windows installations).
- Node.js 20+ and npm 10+.
- Rust stable with the MSVC toolchain (`rustup default stable-x86_64-pc-windows-msvc`) and Visual Studio Build Tools C++ workload to run or build the Tauri desktop shell.
- Python 3.11+ is optional for the desktop shell and required for AI workflows.

Normal desktop use does not require administrator privileges.

## Setup and launch

```powershell
npm install
npm run dev
```

For browser-only UI development, without native storage or AI workflow commands:

```powershell
npm run dev:web
```

The first desktop launch creates the local SQLite database and employee profiles. Create a draft in **Tasks** and choose **Start with Alex**. Alex plans and runs the assignments automatically; he records any blocker in **Communications**. Final `.docx`, `.xlsx`, and web-source `.zip` files appear in **Deliverables** only after the parent work completes and the assignment is explicitly marked final in Alex's plan. Planning, research, QA, and review files are not listed as final deliverables.

## Configure an AI provider

Python 3.11+ is needed for AI workflow commands. For an endpoint that uses an API key, install the optional credential-store package:

```powershell
python -m pip install -r backend/requirements-runtime.txt
```

Local endpoints without credentials do not need the keyring package. In **Settings**, add provider profiles and configure the provider type, base URL, model name, and API-key requirement. Then choose the provider per employee in **Employees**. Ollama uses its OpenAI-compatible API at `http://localhost:11434/v1`; NexKore does not install or start Ollama. Remote endpoints must use HTTPS. Use **Save provider**, then **Test connection** to make a real, explicit model request.

API credentials go through local IPC into the OS credential-store backend (Windows Credential Manager on Windows). NexKore does not save them to SQLite, the frontend after save, or logs. If no secure credential-store backend is available, NexKore refuses to store the key. Provider label, API format, endpoint, model, and key-required flag are stored in SQLite.

## Checks and release build

```powershell
npm test
npm run typecheck
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -v
npm run build
npm run tauri -- build
```

A successful Tauri build produces a Windows installer under `apps/desktop/src-tauri/target/release/bundle`. Rust/MSVC are required for native development and release builds. The Python runtime files are bundled with the app, but Python and the optional keyring package remain user-installed prerequisites for AI workflows; the UI still launches without them.

## Local data and execution boundary

SQLite lives in the Tauri application data directory (`NexKore/nexkore.sqlite3`). Versioned migrations are applied by the native layer and the worker uses the same local database for workflow records. Generated deliverables are in the app's `artifacts` directory. Task records include one or two worker IDs and an explicit final-deliverable flag; old records are not guessed from their titles. Activity events record task creation, plan approval, assignments, run status, handoffs, artifact creation, and review decisions; they omit credentials.

The Python worker is spawned for one JSONL request at a time. It has no shell, web, or arbitrary filesystem tools. Its only writes are generated artifacts under the app's local artifacts directory. Model output is treated as untrusted text or a validated, bounded plan: assignments use one or two enabled workers, identify final files explicitly, and use backward-only dependencies. Alex automatically approves and runs the bounded plan after you start it; blockers are escalated to the CEO through Communications. Provider calls have bounded time and output limits, with at most one explicit retry after a failed run.

## Implemented / incomplete / deferred

- Implemented: desktop shell and office UI; local SQLite schema through migration 0004; employee-specific provider selection; OpenAI-compatible, Anthropic, and Gemini request adapters; secure keyring interface with no plaintext fallback; manager planning with validated structured output; one- or two-worker assignments with stored handoffs and paired review; automatic manager execution and blocker escalation; explicit final file flags; generated `.docx`, `.xlsx`, and web-source `.zip` files; activity feed; provider settings; JSONL worker contract.
- Incomplete: providers and packaging have not been verified against live endpoints or a Windows release build in this session. Workers cannot edit the project checkout, browse, execute commands, or run tests. Worker process isolation relies on the current user account and dedicated app-data output directory; OS sandboxing and cancellation are not yet implemented.
- Deferred: web research, local source-code tools, shell or test execution, task cancellation, streaming, approval policy for consequential actions, installer validation, advanced NPC animation, and model-generated parent summaries.

## Project layout

- `apps/desktop`: React + Vite UI and Tauri 2 Rust core.
- `packages/contracts`: shared employee, task, event, provider, and workflow plan contracts.
- `packages/office-3d`: reusable isometric office scene.
- `packages/ui`: shared primitives.
- `backend`: optional Python worker, provider adapter, and orchestrator.
- `migrations`: versioned SQLite migrations.
- `docs`: architecture and roadmap.
