# Trending Linux Packages

Auto-updated trending Linux packages by category, ranked by popularity growth.

**Data:** [trending-linux-packages-data](https://git.disroot.org/hirrolot19/trending-linux-packages-data)

**Source:** [pkgstats.archlinux.de](https://pkgstats.archlinux.de/) API

## What This Does

Fetches monthly popularity data for Linux packages in curated categories (Browsers,
Editors, Terminal Emulators, Window Managers, etc.) from the pkgstats API, calculates
6-month linear regression slopes, and ranks packages by trend.

## Latest Trends (2026-06-15)

| Category | #1 | Slope | #2 | Slope | #3 | Slope |
|----------|------|-------|------|-------|------|-------|
| Browsers | `firefox` | +1.57 | `zen-browser-bin` | +0.57 | `brave-bin` | +0.44 |
| Desktop Environments | `plasma-workspace` | +0.95 | `cosmic-session` | +0.07 | `sugar` | -0.00 |
| Editors | `vim` | +1.50 | `neovim` | +1.30 | `gnome-text-editor` | +1.00 |
| File Managers | `dolphin` | +0.96 | `nemo` | +0.88 | `thunar` | +0.72 |
| IM Clients | `discord` | +0.60 | `telegram-desktop` | +0.33 | `signal-desktop` | +0.25 |
| Shells | `zsh` | +0.60 | `fish` | +0.57 | `bash` | +0.05 |
| System Languages | `clang` | +1.52 | `gcc` | +0.82 | `rust` | +0.77 |
| Terminal Emulators | `kitty` | +1.42 | `foot` | +1.29 | `konsole` | +0.83 |
| Window Managers | `hyprland` | +1.44 | `niri` | +0.57 | `labwc` | +0.13 |

*Slope = percentage points gained per month (linear regression, 6mo window)*

## Files

- `src/collector.py` — Main collector that fetches data and computes trends
- `scripts/push_data.sh` — Script to push generated data to the data repo
- `TRENDING.md` / `trending.json` — (in data repo) Latest results

## Usage

```bash
# Run the collector
OUTPUT_DIR=./data python src/collector.py
```
