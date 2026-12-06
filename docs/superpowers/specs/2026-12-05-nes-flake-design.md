# NES binaries from a pinned flake: design

Approved by Van Hoa on 2026-12-05 (approach, design and the `be6e6cf` pin).

## Intent

bdspro needs two NebulaStream binaries, `nes-repl` and
`nes-single-node-worker`. Today `.env` points at a hand-made
`cmake-build-rel` in a separate clone. A `flake.nix` in this repo should
build exactly these two, in Release, from a pinned nebulastream commit, so
that anyone gets the same binaries with `nix build` and no clone.

## Goals

- `nix build` at the repo root yields `result/bin/nes-repl` and
  `result/bin/nes-single-node-worker`.
- nebulastream is pinned by commit in `flake.nix`; all transitive inputs are
  pinned by `flake.lock`.
- Only the two targets are compiled; tests and systest are not.

## Non-goals

- A dev shell for hacking on NES (upstream's `nix develop` does that).
- A Python/uv dev shell for bdspro.
- Changing `settings.py`: it keeps reading the two paths from `.env`.

## Anti-goals

- Copying upstream's `flake.nix` or `.nix/` into this repo.
- Any build step that needs network inside the sandbox or `--impure`.

## Constraints found in upstream (at `be6e6cf`, unchanged at `711523e`)

- `packages.default` is Release but builds all targets with
  `-DNES_ENABLES_TESTS=ON`.
- Its `installPhase` looks for `nes-frontend/nes-frontend`; the real binary
  is `nes-frontend/repl/nes-repl`, so `nes-repl` is never installed.
- No cargo vendoring, although CMake (Corrosion) runs cargo. A sandboxed
  build cannot download crates.
- Supported systems: `x86_64-linux`, `aarch64-linux`.

## Approaches

1. **Thin override of upstream's package (picked).** nebulastream is a flake
   input; `packages.default.overrideAttrs` narrows the targets, turns tests
   off, adds vendored crates and replaces the install step. About 40 lines,
   and upstream's dependency wiring (MLIR, nautilus, folly, grpc, ...) is
   reused as is.
2. Vendor upstream's 988-line flake and `.nix/` here. Full control, but a
   fork to maintain on every pin bump.
3. Take the source with `flake = false` and write our own derivation. Redoes
   the dependency wiring that approach 1 gets for free.

Picked 1 because it is the only one whose maintenance cost on a pin bump is
"change the rev".

## Design

- `inputs.nebulastream.url =
  "github:nebulastream/nebulastream/be6e6cf0bc1da8a5112e4f27b6ab49808883a702"`.
- `pkgs` comes from `nebulastream.inputs.nixpkgs`, so there is one nixpkgs.
- `packages.<system>.default =
  nebulastream.packages.<system>.default.overrideAttrs` with:
  - `cmakeFlags` + `-DNES_ENABLES_TESTS=OFF` (a later `-D` wins)
  - `ninjaFlags = [ "nes-repl" "nes-single-node-worker" ]`
  - `cargoDeps` built from upstream's `Cargo.lock`, plus
    `rustPlatform.cargoSetupHook`
  - an `installPhase` installing the two binaries and failing if either is
    missing
- `.env.example` and `nes/README.md` point at `result/bin/...`.
- `result` goes into `.gitignore`.

## Left to the builder

- `importCargoLock` vs `fetchCargoVendor` for the crates (git dependencies
  in `Cargo.lock` decide this).
- How to make CMake-driven cargo find the vendored crates if the setup hook
  alone is not enough (more than one `Cargo.lock`, `CARGO_HOME`, ...).
- Whether tests-off configures cleanly with `NES_USE_SYSTEM_DEPS=ON`; if
  not, keep tests on and rely on `ninjaFlags` alone.
- Whether the upstream `cxxbridgeCmd` version matches at this rev.

## Done when

`nix build` succeeds from a clean checkout, both binaries print `--help`,
and `uv run python -m harness.nes_capture --label flake_check --duration 10`
runs against them with no `nes-repl:` error lines. The last check subscribes
to the broker in `.env`; it publishes nothing to the factory.
