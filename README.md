# Trending Linux Packages

Auto-updated trending Linux packages by category, ranked by popularity growth.

**Data:** [trending-linux-packages-data](https://git.disroot.org/hirrolot19/trending-linux-packages-data)

**Source:** [pkgstats.archlinux.de](https://pkgstats.archlinux.de/) API

## What This Does

Fetches monthly popularity data for Linux packages in curated categories (Browsers,
Editors, Terminal Emulators, Window Managers, etc.) from the pkgstats API, calculates
6-month linear regression slopes, and ranks packages by trend.

## Latest Trends (2026-06-15)

| # | Package | Category | Slope | Current |
|---|---------|----------|-------|---------|
| 1 | `firefox` | Browsers | +1.57 | 71.4% |
| 2 | `clang` | System Languages | +1.53 | 77.3% |
| 3 | `vim` | Editors | +1.50 | 69.7% |
| 4 | `hyprland` | Window Managers | +1.44 | 21.8% |
| 5 | `kitty` | Terminal Emulators | +1.42 | 32.9% |
| 6 | `neovim` | Editors | +1.30 | 45.4% |
| 7 | `foot` | Terminal Emulators | +1.29 | 16.8% |
| 8 | `dolphin` | File Managers | +0.97 | 44.2% |
| 9 | `plasma-workspace` | Desktop Environments | +0.95 | 43.8% |
| 10 | `nemo` | File Managers | +0.88 | 11.9% |

*Slope = percentage points gained per month (linear regression, 6mo window)

Full results by category: [`trending.json`](https://git.disroot.org/hirrolot19/trending-linux-packages-data/src/branch/main/trending.json) | [`TRENDING.md`](https://git.disroot.org/hirrolot19/trending-linux-packages-data/src/branch/main/TRENDING.md)*

## Files

- `src/collector.py` — Main collector that fetches data and computes trends
- `scripts/push_data.sh` — Script to push generated data to the data repo
- `TRENDING.md` / `trending.json` — (in data repo) Latest results

## Usage

```bash
# Run the collector
OUTPUT_DIR=./data python src/collector.py
```
