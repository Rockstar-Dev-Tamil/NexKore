# Roadmap

## Milestone 1 — Desktop foundation
Tauri/React shell, local migrations and seed, task contracts, procedural office and local-first screens.

## Milestone 2 — First real AI manager and specialist workflow (implemented)
A configured OpenAI-compatible endpoint powers Alex's bounded plan and specialist Markdown generation. The CEO approves plans, reviews outputs and may request one revision/retry. Provider secrets use the OS keyring; tasks, artifacts and event history persist locally. No external research or command tools are exposed yet.

## Milestone 3 — Safe real tools
Add narrowly scoped filesystem and research adapters, capability manifests, allowed workspace roots, permission review, cancellation, time/token budgets, retries, prompt-injection tests, audit redaction and deterministic integration tests. Do not add arbitrary model-generated shell commands. Gate each consequential tool behind explicit authorization.

## Milestone 4 — Runtime supervision and recoverability
Replace process-per-request startup with a supervised worker lifecycle, heartbeats, cancellation, clean shutdown/restart, streaming events and stale-run recovery. Verify resource paths, Python detection and the Windows installer on a Rust/MSVC build host.

## Milestone 5 — Provider breadth and office polish
Add provider-specific adapters behind capability-aware interfaces, streaming, capability display, model health checks, advanced task summaries, accessibility refinements and richer employee animation.
