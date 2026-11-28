# Architecture

## Components

- **React UI (`apps/desktop/src`)** renders screens, collects settings, and invokes typed Tauri commands. It does not directly update task state or read local workspace files.
- **3D office (`packages/office-3d`)** renders the room, employees, work state, and recent conversations. It has no persistence or provider access.
- **Shared contracts (`packages/contracts`)** defines task, employee, provider, workflow, and message data shared by frontend packages.
- **Tauri/Rust core (`apps/desktop/src-tauri`)** owns the desktop lifecycle, local database initialization, migrations, and native IPC. Runtime requests spawn the Python worker from the development checkout or packaged resources.
- **Python runtime (`backend`)** handles the method allowlist, SQLite repository, provider adapters, manager orchestration, and bounded artifact generation.
- **SQLite (`migrations`)** stores tasks, workflow plans, agent runs, provider settings, communication, artifacts, and activity events. Migrations are versioned through `0004_multi_provider_delivery.sql`.

## Runtime flow

```text
React UI
  └─ Tauri command / runtime_request
       ├─ Rust native layer ── local SQLite
       └─ one-request Python worker
            ├─ manager and specialist orchestration
            ├─ selected provider API
            ├─ local SQLite repository
            └─ app-data/artifacts output directory
```

The Python process accepts one bounded JSONL request and returns one response. Standard output is protocol-only. Diagnostics go to the runtime log without prompts, provider response bodies, or credentials.

## Workflow and communication

1. The CEO creates a draft assignment and starts it with Alex.
2. Alex asks the configured model for a bounded plan. The backend validates worker IDs, assignment count, priority, dependency indexes, and explicit final-deliverable flags.
3. Alex stores the plan, assigns each task to one or two enabled specialists, and processes assignments in dependency order.
4. For a paired assignment, the first worker drafts the output. The second worker reviews that draft using its own provider configuration. The handoff and reply are stored in team communication, and the first worker incorporates the review.
5. Alex records blockers or handoffs in Communications and automatically reviews successful bounded outputs. The parent task completes when all child assignments finish.
6. Only completed project files explicitly marked final and in the supported final formats appear in Deliverables.

Planning, generation, and coworker replies are model output and are not independently verified. Workers currently have no tools to browse, modify the user's local source checkout, execute commands, or run tests.

## Provider adapters

Provider profiles are stored in local settings. Employees may select a profile and optional model override; workers without a selection use the default. The adapter supports:

- OpenAI-compatible chat completions for OpenAI, NVIDIA NIM, Ollama, LM Studio, and compatible endpoints.
- Anthropic Messages API.
- Gemini `generateContent` API.

The adapter bounds time, response size, and generated output. Remote endpoints must use HTTPS; HTTP is accepted for loopback hosts. Provider-specific capabilities differ, and a successful connection test does not imply support for every feature.

## Credential and process boundaries

API keys travel through local IPC and are stored through the OS credential-store backend. They are not stored in SQLite, passed into task prompts, or logged. There is no plaintext fallback.

The worker's supported filesystem output is restricted by application logic to the app-data artifacts directory. It has no shell, web, source-editing, or arbitrary filesystem methods. However, the Python child runs with the same operating-system account rights as NexKore. OS-level sandboxing, cancellation, and long-running process supervision are not yet implemented.

## Database and artifact behavior

Migration 0004 adds `worker_ids_json` and `is_final_deliverable` to tasks and provider selection to agent profiles. Older task records are not inferred to be final from their titles. The app generates `.docx`, `.xlsx`, and web-source `.zip` files in the managed artifact directory and records their MIME types and paths in SQLite.
