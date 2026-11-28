# Roadmap

These milestones are public planning proposals, not promises or claims that the listed work is complete. Scope and order may change as the project develops. Check the [issue tracker](https://github.com/Rockstar-Dev-Tamil/NexKore/issues) for current proposals and known defects.

| Milestone | Focus | Status |
| --- | --- | --- |
| v0.1.0 | Core desktop workforce foundation, local task data, manager workflow, and initial deliverables | In progress |
| v0.2.0 | Runtime reliability, clearer provider capability support, and provider integration coverage | Planned |
| v0.3.0 | Carefully scoped worker tools with explicit permissions and audit records | Planned |
| v0.4.0 | More capable workflow orchestration, recovery, and cross-task coordination | Planned |
| v0.5.0 | Stronger security boundaries, process isolation, and safer tool execution | Planned |
| v1.0.0 | Production-readiness review, stable behavior, release validation, and support policy | Future |

## Current limitations

- AI workers generate files from model responses; they cannot edit the local project, browse, execute shell commands, or run tests.
- The Python worker runs under the same operating-system account as the desktop app; OS sandboxing and cancellation are not implemented.
- Provider support varies by endpoint and model. Connection testing confirms a response, not complete feature compatibility.
- The project is pre-release. Database schema, workflows, and user-facing behavior may change.

## How to propose work

Search existing issues first. Use the feature request form to explain the user problem, expected outcome, alternatives, and security or privacy implications. Large changes should be discussed before implementation.
