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

            # DECODE_JPEG, our function plugin, turns a camera frame into the pixels a model reads.
            # It lives here as a patch because upstream has no image decoding.
            patches = (old.patches or [ ]) ++ [ ./nes/patches/decode-jpeg-function.patch ];
            buildInputs = old.buildInputs ++ [ pkgs.libjpeg ];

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
          # The page of factory_io.camera.viewer imports three.js from here, so it also works
          # on the factory network, which has no Internet.
          threeJs = pkgs.fetchzip {
            url = "https://registry.npmjs.org/three/-/three-0.170.0.tgz";
            hash = "sha256-m7NO2HuRKEA+XRi10SLYCRCZ9jgpI4PRY14EomAV/vc=";
          };
          # The model of nes/queries/dev/cam_classify.sql, at a fixed revision.
          # The big files are in Git LFS, hence fetchLFS.
          camModel = pkgs.fetchgit {
            name = "mobilenet-v3-small";
            url = "https://huggingface.co/Dimitre/mobilenet_v3_small";
            rev = "e8d5673c1ba9c9efced1284827e582e51c0caec0";
            fetchLFS = true;
            hash = "sha256-oFPlrs1Km/AGvyJUAmTsYOFQMVrcxM3gdq+I2xqInOQ=";
          };
          # NES calls a bare "ovc" to convert a model. It must be the converter of the OpenVINO
          # version NES links, and that version has no wheel for the Python of this project,
          # so uv runs it with a Python of its own. The first call downloads it.
          ovc = pkgs.writeShellScriptBin "ovc" ''
            exec ${pkgs.uv}/bin/uv tool run --python 3.12 --from openvino==2025.3.0 ovc "$@"
          '';
        in
        {
          # No compiler on purpose: the Python environment is uv's, the shell only supplies the tools.
          default = pkgs.mkShellNoCC {
            packages = [
              pkgs.uv
              pkgs.just
              # tests/js/ runs the scripts of the factory page without a browser.
              pkgs.nodejs
              # factory_models/ is in Git LFS (.gitattributes); `just fetch-models` fetches it.
              pkgs.git-lfs
              # The simulation at home: factory_io.sim.local_broker runs mosquitto, mqttui shows what is on it.
              pkgs.mosquitto
              pkgs.mqttui
              nes
              ovc
            ];
            # settings.py lets the process environment win over .env, so inside the shell the
            # binaries always belong to the pinned commit.
            NES_REPL_PATH = "${nes}/bin/nes-repl";
            NES_SINGLE_NODE_WORKER_PATH = "${nes}/bin/nes-single-node-worker";
            THREE_JS_DIR = "${threeJs}";
            CAM_MODEL_PATH = "${camModel}";
            # Naming the build inputs here makes the direnv profile a GC root for them. Without it
            # nix-collect-garbage keeps one protobuf output and the next NES build fails (NixOS/nix#16485).
            NES_BUILD_INPUTS = "${nes.inputDerivation}";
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
