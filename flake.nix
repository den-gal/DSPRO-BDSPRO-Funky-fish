{
  description = "NebulaStream binaries used by bdspro, built from a pinned commit";

  # The rev and cargoDeps.hash below change together.
  inputs.nebulastream.url = "github:nebulastream/nebulastream/be6e6cf0bc1da8a5112e4f27b6ab49808883a702";

  outputs =
    { self, nebulastream, ... }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forEachSystem = f: nebulastream.inputs.nixpkgs.lib.genAttrs systems f;
    in
    {
      packages = forEachSystem (
        system:
        let
          pkgs = nebulastream.inputs.nixpkgs.legacyPackages.${system};
        in
        {
          default = nebulastream.packages.${system}.default.overrideAttrs (old: {
            pname = "nes-binaries";

            # Upstream runs cargo from CMake and vendors nothing, which cannot work without network.
            cargoDeps = pkgs.rustPlatform.fetchCargoVendor {
              src = nebulastream.outPath;
              name = "nebulastream-${nebulastream.shortRev}-cargo-vendor";
              hash = "sha256-p1zjxRIvUsl953Tv6Win2euLqAAmVEOz4+9sKIaCR3c=";
            };
            nativeBuildInputs = old.nativeBuildInputs ++ [ pkgs.rustPlatform.cargoSetupHook ];

            # CMake generates a standalone cargo workspace per executable. It copies the root Cargo.lock
            # but not the root [patch.crates-io], so cargo asks crates.io for the crates that the lock
            # and the vendored set only know as git forks. Carry the section over.
            postPatch = (old.postPatch or "") + ''
              sed -n '/^\[patch\.crates-io\]/,$p' Cargo.toml > cargo-patch-section.toml
              test -s cargo-patch-section.toml
              substituteInPlace cmake/RustLibCollection.cmake --replace-fail \
                'file(MAKE_DIRECTORY "''${umbrella_dir}/src")' \
                'file(READ "''${PROJECT_SOURCE_DIR}/cargo-patch-section.toml" _nes_cargo_patch)
                 file(APPEND "''${umbrella_dir}/Cargo.toml" "\n''${_nes_cargo_patch}")
                 file(MAKE_DIRECTORY "''${umbrella_dir}/src")'
            '';

            # A later -D wins over upstream's NES_ENABLES_TESTS=ON.
            # Besides the tests this drops the ChecksumSink plugin, which upstream registers only with tests on.
            cmakeFlags = old.cmakeFlags ++ [ "-DNES_ENABLES_TESTS=OFF" ];
            ninjaFlags = [
              "nes-repl"
              "nes-single-node-worker"
            ];

            # Upstream's install step looks for nes-repl at a path that no longer exists and skips it silently.
            installPhase = ''
              runHook preInstall
              install -Dm755 nes-frontend/repl/nes-repl $out/bin/nes-repl
              install -Dm755 nes-single-node-worker/nes-single-node-worker $out/bin/nes-single-node-worker
              runHook postInstall
            '';
          });
        }
      );

      devShells = forEachSystem (
        system:
        let
          pkgs = nebulastream.inputs.nixpkgs.legacyPackages.${system};
          nes = self.packages.${system}.default;
        in
        {
          # No compiler on purpose: the Python environment is uv's, the shell only supplies the tools.
          default = pkgs.mkShellNoCC {
            packages = [
              pkgs.uv
              pkgs.just
              nes
            ];
            # settings.py lets the process environment win over .env, so inside the shell the
            # binaries always belong to the pinned commit.
            NES_REPL_PATH = "${nes}/bin/nes-repl";
            NES_SINGLE_NODE_WORKER_PATH = "${nes}/bin/nes-single-node-worker";
            # Sync only when the environment is missing: a plain sync on every entry
            # would remove optional groups (analysis) somebody installed on purpose.
            shellHook = ''
              [ -d .venv ] || uv sync
              source .venv/bin/activate
            '';
          };
        }
      );
    };
}
