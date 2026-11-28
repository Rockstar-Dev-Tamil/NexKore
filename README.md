# NexKore

> An open-source, local-first AI workforce desktop. Coordinate a manager and specialist agents, run bounded workflows, and produce deliverables using the AI providers you choose.

[![CI](https://github.com/Rockstar-Dev-Tamil/NexKore/actions/workflows/ci.yml/badge.svg)](https://github.com/Rockstar-Dev-Tamil/NexKore/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Status: Pre-release](https://img.shields.io/badge/status-pre--release-orange.svg)](docs/ROADMAP.md)

NexKore is in active development and is not production-ready. The desktop app combines a 3D office view with a local task workflow. Alex is the CEO's single point of contact: he plans and coordinates work, delegates to one or two specialists, records handoffs and blockers, and produces final files.

## What it does today

- Stores tasks, communication, artifacts, and activity in a local SQLite database.
- Lets you configure OpenAI-compatible endpoints, including OpenAI, NVIDIA NIM, Ollama, and LM Studio, plus native Anthropic and Gemini APIs.
- Lets each employee select a provider and model.
- Runs bounded plans and worker handoffs through the configured models.
- Generates `.docx`, `.xlsx`, and web-source `.zip` deliverables.
- Stores API credentials through the operating system credential store; credentials are not written to SQLite or runtime logs.

Workers currently cannot browse the web, edit your local source checkout, execute shell commands, or run tests. Generated content must not be treated as verified code or research. See [known limitations and milestones](docs/ROADMAP.md).

## Quick start

On Windows, install Node.js 20+, Rust with the MSVC toolchain, and Visual Studio Build Tools with the C++ workload. Then run:

```powershell
npm install
npm run dev
```

The first command installs workspace dependencies. The second runs the Tauri desktop app. For browser-only UI development, use `npm run dev:web`; native storage and AI workflow commands require the desktop shell.

See the [installation guide](docs/INSTALLATION.md), [configuration guide](docs/CONFIGURATION.md), and [FAQ](docs/FAQ.md) for details.

## AI provider setup

Python 3.11+ is needed for AI workflow commands. To enable secure API-key storage, install the optional runtime dependency:

```powershell
python -m pip install -r backend/requirements-runtime.txt
```

Add providers in **Settings**, then select a provider for each employee in **Employees**. Ollama must be installed and running separately. Remote endpoints must use HTTPS. See [provider configuration](docs/CONFIGURATION.md).

## Documentation

- [Installation](docs/INSTALLATION.md)
- [Configuration](docs/CONFIGURATION.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Roadmap and limitations](docs/ROADMAP.md)
- [FAQ and troubleshooting](docs/FAQ.md)
- [Security policy](SECURITY.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## Development checks

```powershell
npm ci
npm test
npm run typecheck
npm run build
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -v
cargo check --manifest-path apps/desktop/src-tauri/Cargo.toml --locked
```

GitHub Actions runs the JavaScript, Python, and Rust checks on pushes and pull requests. Windows release builds are attached to draft prereleases created from `v*` tags; review and publish those drafts manually.

## Project status

NexKore is pre-release software under active development. APIs, local database schema, workflows, and installer behavior may change. Read the [roadmap](docs/ROADMAP.md) before relying on a feature or planning an integration.

## Community

Use [GitHub Issues](https://github.com/Rockstar-Dev-Tamil/NexKore/issues) for reproducible bugs and feature proposals. Please do not post credentials, private data, or vulnerability details in public issues. Read the [security policy](SECURITY.md) for private reporting.

Contributions are welcome under the [MIT License](LICENSE). Please read the [contribution guide](CONTRIBUTING.md) and [Code of Conduct](CODE_OF_CONDUCT.md).
