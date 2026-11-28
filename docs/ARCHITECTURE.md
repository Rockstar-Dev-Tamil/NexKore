# Architecture

## Component boundaries

- **React UI (`apps/desktop/src`)** renders the desktop experience and submits explicit user actions through typed Tauri commands. It owns only view state. It cannot assign a task status directly.
- **Office scene (`packages/office-3d`)** owns procedural Three.js geometry and camera controls. It receives employee profiles and selection callbacks; it has no persistence or network dependency.
- **Shared contracts (`packages/contracts`)** defines task states, permitted transitions, event names, workflow-plan types, provider status, employees, tasks and artifacts.
- **Rust core (`apps/desktop/src-tauri`)** owns lifecycle, SQLite migrations and repository commands. It seeds organization data and creates drafts. `runtime_request` starts an optional Python worker for one bounded request, passes the app database/output paths as environment, writes one JSONL request to stdin, reads one response from stdout, and never logs the payload. The worker source is bundled as a Tauri resource.
- **SQLite (`migrations`)** is local. Migration 0001 defines organizations, departments, employees, projects, tasks/dependencies, messages, artifacts, agent runs, approvals, settings and audit events. Migration 0002 adds task parent links and workflow-plan records. The native core records applied migration versions in `schema_migrations`.
- **Python runtime (`backend`)** handles provider calls and the manager/specialist workflow. It uses the same SQLite file as a backend repository, and receives only a validated method payload. The worker accepts a fixed method allowlist and does not expose arbitrary shell or filesystem methods.

## Data flow

```text
React action → typed Tauri command → Rust process boundary → Python JSONL worker
                                                        ├── repository → local SQLite
                                                        ├── provider adapter → configured endpoint
                                                        └── artifact writer → app-data/artifacts
```

The Python worker is optional. The desktop remains available without Python or credentials; AI actions return a clear runtime error until configured. Provider configuration stores only label, endpoint, model and whether authentication is required. API credentials go to the OS keyring and the backend refuses keyrings below the secure-backend threshold. The OpenAI-compatible adapter accepts HTTPS remote endpoints and HTTP only for loopback hosts. Errors omit response bodies and authorization headers.

## Manager-to-specialist flow

1. A CEO-created task starts as `draft` and emits `task_created`.
2. An explicit **Ask Alex to plan** action sends the task and permitted specialist profiles to the configured model. The planner has no tools. Its JSON is validated: 1–4 items, bounded text, allowed specialist IDs, valid priorities, unique dependencies pointing only to earlier items.
3. The plan and pending approval are persisted. No subtasks exist until the CEO approves. Rejecting a plan leaves the parent task in `draft`.
4. Approval transactionally transitions the parent `draft → queued → assigned → running`, creates child assignments `draft → queued → assigned`, stores dependency links and audit events.
5. An explicit **Run specialist** action reserves an `agent_runs` row, checks dependencies, and sends a bounded role-specific prompt to the provider. The specialist has no tools and returns reviewable Markdown. The only worker filesystem write is a uniquely named file under app-data/artifacts.
6. The task moves to `needs_review`. The CEO can inspect the file, request a revision with feedback, or approve it. The parent is completed only when all specialist tasks are approved. One retry is allowed after a failed run.

Transitions are enforced in the Python backend repository as well as described in TypeScript. The UI has no generic status setter. The Rust task creation command only creates drafts; future Rust execution commands must preserve the same validation boundary.

## Provider adapter

`backend/providers/openai_compatible.py` provides chat completions and JSON-object mode for compatible providers such as local inference endpoints. It does not claim universal feature support, tool calling, streaming, vision, or capability discovery. Request deadlines and response sizes are bounded. It sends JSON requests with a bearer credential only when the provider requires one. The keyring implementation uses the selected OS backend and has no plaintext fallback.

## Local IPC contract v1

One JSON object per line over child stdin/stdout. Requests are `{id, method, payload}`. Responses are `{id, ok, result}` or `{id, ok:false, error:{code,message}}`. Stdout is protocol-only; worker diagnostics contain only exception class and go to stderr. Supported methods are provider configure/status/test, manager plan/resolve-plan, task execute/review/retry, artifact read, task list, and activity list.

## Security boundaries and limitations

The current generation flow creates review files only. The worker has no browser, shell, source-file, or test tools. Assignment content is untrusted data in prompts; JSON is validated and model output is never executed. Credentials do not enter logs, SQLite or provider-error text. Activity payloads omit user prompts and generated content. Human approval is required before delegation and before task completion.

The child process currently runs with the same Windows user rights as NexKore. There is not yet OS sandboxing, cancellation, a long-lived supervisor, explicit task budgets beyond request/output limits, or arbitrary tool permission grants. Add those controls before introducing filesystem, web, code or shell tools.
