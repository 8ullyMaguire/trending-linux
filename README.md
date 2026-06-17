# Trending Linux Packages

Auto-updated trending Linux packages by category, ranked by popularity growth.

**Data repo:** [trending-linux-packages-data](https://git.disroot.org/hirrolot19/trending-linux-packages-data)
**Source API:** [pkgstats.archlinux.de](https://pkgstats.archlinux.de/)
**Categories:** [AppStream](https://www.freedesktop.org/wiki/Distributions/AppStream/) metadata + curated lists for Window Managers, Shells, etc.

## How It Works

1. Parses AppStream XML data from Manjaro/Arch repos to get ALL application packages
   (desktop-application + console-application types) mapped to Pamac-style categories
2. Adds curated categories for packages AppStream doesn't cover (WM, shells, terminals)
3. Fetches 6 months of monthly popularity data from pkgstats API for each package
4. Computes linear regression slope (pts/mo) for each
5. Ranks by slope within each category and overall

## Coverage

| Category | Packages | Source |
|----------|----------|--------|
| Audio & Video | 198 | AppStream |
| Graphics & Photo | 120 | AppStream |
| Productivity | 120 | AppStream |
| Communication & News | 132 | AppStream |
| Education & Science | 106 | AppStream |
| Games | 158 | AppStream |
| Utilities | 502 | AppStream |
| Development | 174 | AppStream |
| Browsers | 4 | Curated (after dedup) |
| Window Managers | 31 | Curated |
| Desktop Environments | 14 | Curated |
| Shells | 10 | Curated |
| Editors | 11 | Curated (after dedup) |
| File Managers | 2 | Curated (after dedup) |
| Instant Messaging | 14 | Curated (after dedup) |
| System Languages | 10 | Curated |
| **Total** | **~1600** | |

## Files

- `src/collector.py` — Main collector script
- `scripts/push_data.sh` — Push generated data to data repo

## Usage

```bash
OUTPUT_DIR=./data python3 src/collector.py
```
