# Contributing

Thanks for helping improve NexKore. The project is pre-release, so check the [roadmap](docs/ROADMAP.md) and open an issue before starting a large change.

## Before you start

1. Search existing issues and pull requests to avoid duplicate work.
2. For a substantial change, open an issue describing the problem and proposed approach.
3. Keep pull requests focused and explain user-visible behavior, tradeoffs, and limitations.
4. Do not include API keys, personal data, local databases, logs, build outputs, or generated artifacts.

## Local setup

Install Node.js 20+, Rust with the MSVC target, Visual Studio Build Tools with the C++ workload, and Python 3.11+ for AI workflow development. Then run:

```powershell
npm ci
python -m pip install -r backend/requirements-dev.txt
```

For details, see [installation](docs/INSTALLATION.md), [configuration](docs/CONFIGURATION.md), and [architecture](docs/ARCHITECTURE.md).

## Checks

Run the relevant checks before opening a pull request:

```powershell
npm test
npm run typecheck
npm run build
python -m pytest backend/tests -v
cargo check --manifest-path apps/desktop/src-tauri/Cargo.toml --locked
```

If you cannot run a check, say so in the pull request and include the reason. Do not describe planned checks as completed checks.

## Pull requests

- Link the related issue when there is one.
- Describe what changed and how reviewers can verify it.
- Update documentation, tests, migrations, and changelog as appropriate.
- Call out database migration or security-sensitive changes.
- For UI changes, include a screenshot or short recording when useful.
- Keep commits free of secrets and user data.

By submitting a contribution, you agree that it will be distributed under the repository's [MIT License](LICENSE).
