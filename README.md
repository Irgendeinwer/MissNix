<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/docs/banner-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="assets/docs/banner.svg" />
    <img src="assets/docs/banner.svg" alt="MissNix — local music release radar with the Deadpan Radar Watchman mark" width="520" />
  </picture>
  <div>
    <a href="https://github.com/Irgendeinwer/MissNix/actions/workflows/ci.yml"><img alt="CI status" src="https://img.shields.io/github/actions/workflow/status/Irgendeinwer/MissNix/ci.yml?style=flat-square&amp;label=CI&amp;labelColor=1F1C19&amp;color=332E29" /></a>
    <a href="https://github.com/Irgendeinwer/MissNix/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/Irgendeinwer/MissNix?include_prereleases&amp;style=flat-square&amp;label=Release&amp;labelColor=1F1C19&amp;color=E9B143" /></a>
    <a href="flake.nix"><img alt="Nix flake" src="https://img.shields.io/badge/Nix-Flake-332E29?style=flat-square&amp;labelColor=1F1C19&amp;color=332E29" /></a>
    <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/License-MIT-332E29?style=flat-square&amp;labelColor=1F1C19&amp;color=332E29" /></a>
  </div>
  <br />
  <p>
    <strong>MissNix</strong> scans your music folders and checks <strong>Deezer</strong> and&nbsp;<strong>MusicBrainz</strong><br />
    for new and upcoming releases by the artists in your library.<br />
    No accounts, subscriptions, or API&nbsp;keys&nbsp;required.
    <br /><br />
    <a href="assets/docs/screenshots/radar.png"><img src="assets/docs/screenshots/radar.png" alt="Release Radar with its cover grid and release details inspector" width="100%" /></a>
  </p>
</div>

---

## Features

- **Local folder sync:** Watches your music directories (`FLAC`, `MP3`, `Opus`, `Ogg`, `M4A`, `WAV`, `AIFF`, `WavPack`), keeps your artist list up to date, and hides albums you already own on disk.
- **Artist tag cleanup:** Splits collaboration credits into individual artists without breaking names like `Tyler, The Creator`, `Black Country, New Road`, or `AC/DC`. You can also mute or hide any artist in one click.
- **Release radar:** Shows new, unread, and upcoming releases in a cover grid with search and filters for albums, EPs, and singles.
- **30-second track previews:** Play track previews from the release drawer or docked mini-player without leaving the app.
- **Themes and scaling:** Choose dark or light mode, 7 built-in palettes, or a custom `#RRGGBB` accent seed. Accent and swatch lightness are adjusted for readability; the settings offer `90%`–`200%` UI scaling.
- **Headless CLI:** Run scans, check for new drops, emit JSON status output, and send desktop notifications from a terminal or systemd timer.

---

## Screenshots

The Release Radar is shown above. Expand the other views below; each screenshot links to the full-size image.

<details>
<summary>More screenshots: Artists and Settings</summary>

**Tracked Artists**

[![Tracked Artists list with an artist details inspector](assets/docs/screenshots/artists.png)](assets/docs/screenshots/artists.png)

**Library & Preferences**

[![Library and Preferences settings for appearance and artist discovery](assets/docs/screenshots/settings.png)](assets/docs/screenshots/settings.png)

</details>

---

## Install & Run

### Prebuilt Linux & Windows Downloads

Grab the latest Linux `.AppImage` / `.tar.gz` or Windows `.zip` archive from [**Releases**](https://github.com/Irgendeinwer/MissNix/releases):

```bash
chmod +x missnix-v*-linux-x86_64.AppImage
./missnix-v*-linux-x86_64.AppImage
```

On Windows (`x86_64`), extract `missnix-v*-windows-x86_64.zip` and run `missnix.exe`.

### Nix / NixOS

Run directly without installing:

```bash
nix run github:Irgendeinwer/MissNix
```

Or add MissNix to your `flake.nix`:

```nix
{
  inputs.missnix = {
    url = "github:Irgendeinwer/MissNix";
    inputs.nixpkgs.follows = "nixpkgs";
  };
}
```

Then install it in your **NixOS** configuration via `environment.systemPackages` or the NixOS module:

```nix
{ inputs, pkgs, ... }:
{
  environment.systemPackages = [
    inputs.missnix.packages.${pkgs.stdenv.hostPlatform.system}.default
  ];

  # Or using the NixOS module instead:
  # imports = [ inputs.missnix.nixosModules.default ];
  # programs.missnix.enable = true;
}
```

Or in **Home Manager** (with optional scheduled checks and desktop notifications):

```nix
{ inputs, ... }:
{
  imports = [ inputs.missnix.homeModules.default ];

  programs.missnix = {
    enable = true;
    musicDirs = [ "/home/alice/Music" ];
    defaultAccentHex = "#E9B143";
    timer.enable = true;
  };
}
```

### Build from Source

```bash
cargo run --release
```

---

## Command-Line Options

Running `missnix` with no flags launches the desktop app. Pass flags to run headlessly or override startup settings:

```text
missnix [OPTIONS]

  --scan <FOLDER>   Add and scan a local music folder
  --accept-empty-folders  Confirm previously indexed folders are intentionally empty (with --scan)
  --check           Check tracked artists for new releases
  --notify          Send a desktop notification when --check finds new drops
  --status          Print tracked artist and unread release counts
  --json            Emit structured JSON output in headless mode
  --scale <PCT>     Set interface scale percentage (75..250, e.g. 125 or 150)
  --db <FILE>       Use a custom database file path
  -h, --help        Show help
  -V, --version     Show version
```

---

## Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `/` | Focus the search bar in Release Radar or Tracked Artists |
| `Space` | Play or pause the active 30-second track preview |
| `Esc` | Close the inspector, expanded navigation, or Add Artist bar |
| `Ctrl + R` | Check all tracked artists for new releases |
| `Ctrl + =` / `Ctrl + -` | Increase or decrease interface scale |
| `Ctrl + 0` | Reset interface scale to `100%` |

---

## Contributing & Architecture

See [CONTRIBUTING.md](CONTRIBUTING.md) to get started. [AGENTS.md](AGENTS.md) covers the architecture, project-specific guidelines, and checks.

## License

Released under the [MIT License](LICENSE).
