# Trending Linux Packages

Auto-updated trending Linux packages by category, ranked by popularity growth.

**Data:** [trending-linux-packages-data](https://git.disroot.org/hirrolot19/trending-linux-packages-data)

**Source:** [pkgstats.archlinux.de](https://pkgstats.archlinux.de/) API

## What This Does

Fetches monthly popularity data for Linux packages in curated categories (Browsers,
Editors, Terminal Emulators, Window Managers, etc.) from the pkgstats API, calculates
6-month linear regression slopes, and ranks packages by trend.

## Categories

| Category | Packages |
|----------|----------|
| Browsers | firefox, chromium, brave-bin, zen-browser-bin, ... |
| Desktop Environments | GNOME, KDE Plasma, Xfce, Cosmic, ... |
| Editors | vim, neovim, VS Code, Zed, Helix, ... |
| File Managers | Dolphin, Nautilus, Thunar, Nemo, ... |
| Instant Messaging | Discord, Telegram, Signal, Element, ... |
| Shells | bash, zsh, fish, nushell, ... |
| System Languages | Go, Rust, Zig, Nim, ... |
| Terminal Emulators | Kitty, Alacritty, Foot, Ghostty, ... |
| Window Managers | Hyprland, Sway, i3, ... |

## Files

- `src/collector.py` — Main collector that fetches data and computes trends
- `scripts/push_data.sh` — Script to push generated data to the data repo
- `TRENDING.md` / `trending.json` — (in data repo) Latest results

## Usage

```bash
# Run the collector
OUTPUT_DIR=./data python src/collector.py
```
