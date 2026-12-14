{
  description = "A desktop release radar for your local music library — scan your folders, track favorite artists, and miss nothing";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs =
    { self, nixpkgs }:
    let
      inherit (nixpkgs) lib;

      cargoMeta = builtins.fromTOML (builtins.readFile ./Cargo.toml);
      pkgVersion = cargoMeta.workspace.package.version or cargoMeta.package.version;

      supportedSystems = [
        "x86_64-linux"
        "aarch64-linux"
        "aarch64-darwin"
      ];

      forAllSystems = lib.genAttrs supportedSystems;

      mkMissnix =
        {
          lib,
          stdenv,
          rustPlatform,
          makeDesktopItem,
          copyDesktopItems,
          cmake,
          pkg-config,
          makeBinaryWrapper,
          aws-lc,
          sqlite,
          expat,
          fontconfig,
          freetype,
          zlib,
          libGL,
          vulkan-loader,
          wayland,
          libxkbcommon,
          libx11,
          libxcb,
          libxcursor,
          libxi,
          libxrandr,
          libxxf86vm,
          libpulseaudio,
          alsa-lib,
          libnotify,
          xdg-utils,
          zenity,
        }:
        let
          runtimeGuiLibs = [
            expat
            fontconfig
            freetype
            zlib
          ]
          ++ lib.optionals stdenv.hostPlatform.isLinux [
            libGL
            vulkan-loader
            wayland
            libxkbcommon
            libx11
            libxcb
            libxcursor
            libxi
            libxrandr
            libxxf86vm
            libpulseaudio
            alsa-lib
          ];

          desktopItem = makeDesktopItem {
            name = "missnix";
            desktopName = "MissNix";
            genericName = "Music Release Radar";
            comment = "Scan your local music folders, track favorite artists, and miss nothing";
            exec = "missnix";
            icon = "missnix";
            terminal = false;
            categories = [
              "AudioVideo"
              "Audio"
              "Music"
            ];
            keywords = [
              "music"
              "releases"
              "albums"
              "deezer"
              "musicbrainz"
            ];
          };
        in
        rustPlatform.buildRustPackage {
          pname = "missnix";
          version = pkgVersion;

          src = lib.fileset.toSource {
            root = ./.;
            fileset = lib.fileset.unions [
              ./Cargo.toml
              ./Cargo.lock
              ./build.rs
              ./src
              ./ui
              ./crates
              ./assets/icons
              ./assets/missnix.svg
            ];
          };

          cargoLock = {
            lockFile = ./Cargo.lock;
          };

          nativeBuildInputs = [
            cmake
            pkg-config
            makeBinaryWrapper
          ]
          ++ lib.optionals stdenv.hostPlatform.isLinux [
            copyDesktopItems
          ];

          dontUseCmakeConfigure = true;

          buildInputs = runtimeGuiLibs ++ [
            aws-lc
            sqlite
          ];

          desktopItems = lib.optionals stdenv.hostPlatform.isLinux [
            desktopItem
          ];

          cargoTestFlags = [
            "--package"
            "missnix-core"
          ];

          postInstall = lib.optionalString stdenv.hostPlatform.isLinux ''
            install -Dm644 assets/missnix.svg \
              $out/share/icons/hicolor/scalable/apps/missnix.svg

            wrapProgram $out/bin/missnix \
              --suffix PATH : "${
                lib.makeBinPath [
                  libnotify
                  xdg-utils
                  zenity
                ]
              }"
          '';

          postFixup = lib.optionalString stdenv.hostPlatform.isLinux ''
            patchelf --add-rpath "${lib.makeLibraryPath runtimeGuiLibs}" $out/bin/.missnix-wrapped
          '';

          passthru = {
            inherit runtimeGuiLibs;
          };

          meta = {
            description = "Desktop release radar for your local music library — scan your folders, track favorite artists, and miss nothing";
            homepage = "https://github.com/Irgendeinwer/MissNix";
            license = lib.licenses.mit;
            mainProgram = "missnix";
            platforms = supportedSystems;
          };
        };
    in
    {
      overlays.default = final: _prev: {
        missnix = final.callPackage mkMissnix { };
      };

      nixosModules = {
        missnix = import ./nix/nixos-module.nix self;
        default = self.nixosModules.missnix;
      };

      homeModules = {
        missnix = import ./nix/hm-module.nix self;
        default = self.homeModules.missnix;
      };

      packages = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          missnix = pkgs.callPackage mkMissnix { };
        in
        {
          inherit missnix;
          default = missnix;
        }
      );

      apps = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          app = {
            type = "app";
            program = lib.getExe self.packages.${system}.default;
            meta = {
              description = "Desktop release radar for your local music library";
            };
          };
          bumpVersion = pkgs.writeShellApplication {
            name = "missnix-bump-version";
            runtimeInputs = [ pkgs.python3 ];
            text = ''
              export MISSNIX_ROOT="$PWD"
              exec python3 ${./scripts/bump_version.py} "$@"
            '';
          };
        in
        {
          missnix = app;
          default = app;
          bump-version = {
            type = "app";
            program = lib.getExe bumpVersion;
            meta.description = "Bump MissNix workspace and lockfile versions";
          };
        }
      );

      checks = forAllSystems (system: {
        missnix = self.packages.${system}.default;
      });

      formatter = forAllSystems (system: nixpkgs.legacyPackages.${system}.nixfmt-tree);

      devShells = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          inherit (pkgs) stdenv;
          missnixPkg = self.packages.${system}.default;
        in
        {
          default = pkgs.mkShell {
            inputsFrom = [ missnixPkg ];

            packages = [
              pkgs.rustc
              pkgs.cargo
              pkgs.clippy
              pkgs.rustfmt
              pkgs.rust-analyzer
              pkgs.slint-lsp
              pkgs.sqlite
            ]
            ++ lib.optionals stdenv.hostPlatform.isLinux [
              pkgs.libnotify
              pkgs.zenity
              pkgs.xdg-utils
            ];

            env = {
              RUST_SRC_PATH = "${pkgs.rustPlatform.rustLibSrc}";
            };

            shellHook = lib.optionalString stdenv.hostPlatform.isLinux ''
              export LD_LIBRARY_PATH="${lib.makeLibraryPath missnixPkg.passthru.runtimeGuiLibs}''${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
            '';
          };
        }
      );
    };
}
