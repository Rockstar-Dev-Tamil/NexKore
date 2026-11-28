## Summary

<!-- What changed and why? -->

## Verification

- [ ] `npm test`
- [ ] `npm run typecheck`
- [ ] `npm run build`
- [ ] `python -m pytest backend/tests -v` (if backend changes)
- [ ] `cargo check --manifest-path apps/desktop/src-tauri/Cargo.toml --locked` (if Rust changes)
- [ ] Any checks not run are identified below.

Checks not run and reason:

## Safety and compatibility

- [ ] No secrets, local databases, or private logs are included.
- [ ] Documentation, migrations, and changelog are updated where needed.
- [ ] Security and permission changes are described.

## UI evidence

<!-- Add screenshots for user-visible changes when useful. -->
