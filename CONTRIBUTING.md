# Contributing

Issues, documentation, and code contributions are welcome. See [AGENTS.md](AGENTS.md) for the architecture, project-specific guidelines, and full test instructions.

## Before you start

Search the existing issues and pull requests for related work. For a larger change, open an issue to discuss the approach before starting.

Use the bug report or feature request template when opening an issue. For bugs, include enough detail to reproduce the problem. Remove private information from logs and screenshots.

## Development

With Nix and flakes enabled, run these commands from the repository root:

```sh
nix develop
cargo run
```

Without Nix, use a recent stable Rust toolchain with `rustfmt` and `clippy`. The [CI workflow](.github/workflows/ci.yml) lists the Linux build dependencies. The Rust checks are shared with release builds in [`.github/actions/verify-cargo`](.github/actions/verify-cargo/action.yml): run `cargo fetch --locked`, then `cargo fmt --all -- --check`, `cargo clippy --workspace --all-targets --locked -- -D warnings`, `cargo test --workspace --locked`, and `cargo build --workspace --locked`.

## Pull requests

Keep changes focused. Explain what changed and why, and link any related issues. Add or update tests and documentation when needed. For UI changes, include screenshots if they help explain the change.

Run the checks relevant to your change; [AGENTS.md](AGENTS.md) lists the commands, including UI tests. In the pull request, say what you ran and note any relevant checks you could not run.
