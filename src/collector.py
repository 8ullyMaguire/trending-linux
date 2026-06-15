#!/usr/bin/env python3
"""Collect trending Linux package data from pkgstats.archlinux.de API.

Calculates 6-month popularity trends using linear regression (least-squares slope)
for each package in defined categories. Outputs categorized markdown + JSON.
"""

import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from collections import OrderedDict
from datetime import datetime, timezone

# Categories (mirrors pkgstats.archlinux.de fun categories)
CATEGORIES = [
    {
        "name": "Browsers",
        "packages": [
            "angelfish", "brave-bin", "chromium", "dillo", "elinks", "eolie",
            "epiphany", "falkon", "firefox", "firefox-developer-edition",
            "google-chrome", "helium-browser-bin", "konqueror", "links", "lynx",
            "netsurf", "nyxt", "opera", "qutebrowser", "torbrowser-launcher",
            "vimb", "vivaldi", "w3m", "zen-browser-bin",
        ],
    },
    {
        "name": "Desktop Environments",
        "packages": [
            "budgie-desktop", "cinnamon", "cosmic-session", "cutefish-core",
            "deepin-session", "enlightenment", "gnome-session", "lxde-common",
            "lxqt-session", "mate-session-manager", "plasma-workspace",
            "sugar", "ukui-session-manager", "xfce4-session",
        ],
    },
    {
        "name": "Editors",
        "packages": [
            "code", "e3", "ed", "emacs", "geany", "gedit", "gnome-text-editor",
            "gobby", "helix", "kakoune", "kate", "leafpad", "micro", "mousepad",
            "nano", "neovim", "notepadqq", "orbiton", "orbiton-nano", "scite",
            "vi", "vim", "vis", "xed", "zed",
        ],
    },
    {
        "name": "File Managers",
        "packages": [
            "caja", "dolphin", "konqueror", "mc", "nautilus", "nemo",
            "pcmanfm", "thunar",
        ],
    },
    {
        "name": "Instant Messaging Clients",
        "packages": [
            "caprine", "chatty", "deltachat-desktop", "dino", "discord",
            "element-desktop", "finch", "fractal", "gajim", "gomuks",
            "hexchat", "irssi", "jami-qt", "kaidan", "konversation", "kopete",
            "kvirc", "mcabber", "neochat", "nheko", "pidgin", "polari",
            "pork", "profanity", "psi", "senpai", "signal-desktop",
            "telegram-desktop", "tiny", "toxic", "utox", "weechat",
            "wire-desktop",
        ],
    },
    {
        "name": "Shells",
        "packages": [
            "bash", "dash", "dunesh", "elvish", "fish", "nushell", "oil",
            "tcsh", "xonsh", "zsh",
        ],
    },
    {
        "name": "System Languages",
        "packages": [
            "clang", "gcc", "ghc", "go", "nim", "ocaml", "rust", "rustup",
            "vala", "zig",
        ],
    },
    {
        "name": "Terminal Emulators",
        "packages": [
            "alacritty", "contour", "foot", "ghostty", "gnome-console",
            "gnome-terminal", "kitty", "konsole", "lxterminal", "mate-terminal",
            "ptyxis", "rio", "rxvt-unicode", "terminator", "wezterm",
            "xfce4-terminal", "xterm", "yakuake",
        ],
    },
    {
        "name": "Window Managers",
        "packages": [
            "awesome", "blackbox", "bspwm", "cage", "ctwm", "cwm", "dwm",
            "fluxbox", "fvwm3", "herbstluftwm", "hyprland", "i3-wm", "icewm",
            "jwm", "labwc", "mangowc", "niri", "notion", "openbox", "pekwm",
            "qtile", "ratpoison", "river", "spectrwm", "stumpwm", "sway",
            "wayfire", "weston", "windowmaker", "xmonad", "xorg-twm",
        ],
    },
]


def compute_months_back(n=6):
    """Return (start_month, end_month) in Ym format for last n months."""
    now = datetime.now(timezone.utc)
    end_month = now.year * 100 + now.month
    start = now.month - n
    start_year = now.year
    while start <= 0:
        start += 12
        start_year -= 1
    start_month = start_year * 100 + start
    return start_month, end_month


def fetch_series(pkg, start_month, end_month, retries=3):
    """Fetch monthly popularity series for a package."""
    url = (
        "https://pkgstats.archlinux.de/api/packages/"
        + pkg
        + "/series?startMonth="
        + str(start_month)
        + "&endMonth="
        + str(end_month)
    )
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "trending-linux-packages/1.0"}
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read())
            return data.get("packagePopularities", [])
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            return None
        except Exception:
            if attempt < retries - 1:
                time.sleep(3)
                continue
            return None
    return None


def compute_slope(series):
    """Compute linear regression slope from monthly popularity data.

    Returns dict with slope, r_squared, first_pop, last_pop, points, series.
    """
    pops = [s.get("popularity", 0) for s in series if s.get("popularity") is not None]
    if len(pops) < 4:
        return None

    n = len(pops)
    x_vals = list(range(n))
    y_vals = pops

    mean_x = statistics.mean(x_vals)
    mean_y = statistics.mean(y_vals)

    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(x_vals, y_vals))
    den = sum((x - mean_x) ** 2 for x in x_vals)

    if den == 0:
        return None

    slope = num / den

    y_pred = [mean_y + slope * (x - mean_x) for x in x_vals]
    ss_res = sum((y - yp) ** 2 for y, yp in zip(y_vals, y_pred))
    ss_tot = sum((y - mean_y) ** 2 for y in y_vals)
    r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

    return {
        "slope": round(slope, 4),
        "r_squared": round(r_squared, 4),
        "first_pop": pops[0],
        "last_pop": pops[-1],
        "points": len(pops),
        "series": [
            {"month": s["startMonth"], "pop": s.get("popularity", 0)}
            for s in series
        ],
    }


def build_category_data(cat, start_month, end_month):
    """Build trending data for one category."""
    results = []
    for pkg in cat["packages"]:
        series = fetch_series(pkg, start_month, end_month)
        if series is None or len(series) < 2:
            continue
        trend = compute_slope(series)
        if trend is None:
            continue
        results.append(
            {
                "package": pkg,
                **trend,
            }
        )
        time.sleep(0.5)  # Rate limit courtesy

    results.sort(key=lambda r: r["slope"], reverse=True)
    return results


def format_markdown(all_data, end_month, overall_trending=None):
    """Generate README-like markdown output."""
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    nl = chr(10)
    lines = [
        "# Trending Linux Packages",
        "",
        "Auto-updated from [pkgstats.archlinux.de](https://pkgstats.archlinux.de/) API.",
        f"Last updated: {now_str}",
        f"Time range: 6 months ending {end_month}",
        "",
        "Ranked by **popularity growth slope** - how fast a package is gaining users.",
        "Slope = percentage point change per month (linear regression).",
        "",
        "---",
        "",
    ]

    # Overall trending section (across all categories)
    if overall_trending:
        lines.append("## Overall Trending")
        lines.append("")
        lines.append("| Rank | Package | Category | Current Pop. | 6mo Ago Pop. | Slope (pts/mo) | R-squared |")
        lines.append("|------|---------|----------|-------------|-------------|----------------|-----------|")
        for i, pkg in enumerate(overall_trending[:20], 1):
            slope_str = f"{pkg['slope']:+.4f}"
            lines.append(
                f"| {i} | `{pkg['package']}` | {pkg['category']} | {pkg['last_pop']}% | "
                f"{pkg['first_pop']}% | {slope_str} | {pkg['r_squared']} |"
            )
        lines.append("")
        lines.append("---")
        lines.append("")

    for cat_name, cat_data in all_data:
        if not cat_data:
            continue
        lines.append(f"## {cat_name}")
        lines.append("")
        lines.append("| Rank | Package | Current Pop. | 6mo Ago Pop. | Slope (pts/mo) | R-squared |")
        lines.append("|------|---------|-------------|-------------|----------------|-----------|")
        for i, pkg in enumerate(cat_data, 1):
            slope_str = f"{pkg['slope']:+.4f}"
            lines.append(
                f"| {i} | `{pkg['package']}` | {pkg['last_pop']}% | "
                f"{pkg['first_pop']}% | {slope_str} | {pkg['r_squared']} |"
            )
        lines.append("")

    lines.append("---")
    lines.append(
        "*Generated by "
        "[trending-linux-packages](https://git.disroot.org/hirrolot19/trending-linux-packages)*"
    )
    return nl.join(lines)


def format_json(all_data, overall_trending=None):
    """Generate JSON output with full data."""
    output = OrderedDict()
    if overall_trending:
        output["_overall"] = overall_trending[:50]
    for cat_name, cat_data in all_data:
        output[cat_name] = cat_data
    return json.dumps(output, indent=2)


def main():
    out_dir = os.environ.get("OUTPUT_DIR", ".")
    os.makedirs(out_dir, exist_ok=True)

    start_m, end_m = compute_months_back(6)
    print(f"Time range: {start_m} to {end_m}", flush=True)

    all_data = OrderedDict()
    for cat in CATEGORIES:
        print(f"Processing: {cat['name']} ({len(cat['packages'])} packages)...", flush=True)
        data = build_category_data(cat, start_m, end_m)
        all_data[cat["name"]] = data
        print(f"  -> {len(data)} packages with sufficient data", flush=True)

    # Build overall trending (merge all categories, tag with category name)
    overall = []
    for cat in CATEGORIES:
        cat_data = all_data.get(cat["name"], [])
        for entry in cat_data:
            overall.append({**entry, "category": cat["name"]})
    overall.sort(key=lambda r: r["slope"], reverse=True)
    print(f"Overall trending: {len(overall)} packages across all categories", flush=True)

    # Write markdown
    md = format_markdown(all_data.items(), end_m, overall_trending=overall)
    md_path = os.path.join(out_dir, "TRENDING.md")
    with open(md_path, "w") as f:
        f.write(md)

    # Write JSON
    js = format_json(all_data.items(), overall_trending=overall)
    js_path = os.path.join(out_dir, "trending.json")
    with open(js_path, "w") as f:
        f.write(js)

    print(f"Done. Output in {out_dir}/", flush=True)
    print(f"  TRENDING.md ({len(md)} chars)")
    print(f"  trending.json ({len(js)} chars)")


if __name__ == "__main__":
    main()
