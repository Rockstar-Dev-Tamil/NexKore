# Security Policy

NexKore is pre-release software. It has not received a formal security audit and should not be treated as production-ready.

## Reporting a vulnerability

Please report suspected vulnerabilities privately using [GitHub's private vulnerability reporting form](https://github.com/Rockstar-Dev-Tamil/NexKore/security/advisories/new) when it is available. If that option is unavailable, contact the maintainer through the [GitHub profile](https://github.com/Rockstar-Dev-Tamil). Do not create a public issue for an undisclosed vulnerability.

Include the affected version or commit, the impact, reproduction steps, and any mitigations you know. Please redact credentials, personal data, and unrelated machine details. Do not attach API keys, tokens, database files, or unredacted runtime logs.

There is no guaranteed response or remediation time. The maintainer will acknowledge reports as soon as reasonably possible and coordinate disclosure with the reporter.

## Supported versions

Only the latest public source on the `main` branch is considered for security fixes. No release version is currently designated stable.

## Security boundaries

Provider credentials are intended to be stored using the operating system credential store. The Python worker currently has no browser, shell, source-code editing, or arbitrary filesystem tools. It runs with the same operating-system user rights as the desktop application; NexKore does not yet provide OS-level process sandboxing. See [architecture and limitations](docs/ARCHITECTURE.md).
