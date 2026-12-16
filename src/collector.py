#!/usr/bin/env python3
"""Collect trending Linux package data from pkgstats.archlinux.de API.

Uses AppStream XML data (/usr/share/swcatalog/xml/) to categorize packages
by application type, plus extra curated categories for packages that AppStream
doesn't cover (window managers, shells, terminal emulators, etc.).
Fetches 6-month popularity trends via linear regression.
"""

import gzip
import json
import math
import os
import statistics
import time
import urllib.error
import urllib.request
from collections import OrderedDict, defaultdict
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

# ── Recommendation config (overridable via env vars) ─────────────────────────
TOP_N = int(os.environ.get("TOP_N", "0"))  # 0 = all packages
POPULARITY_WEIGHT = float(os.environ.get("POPULARITY_WEIGHT", "1.0"))
SLOPE_WEIGHT = float(os.environ.get("SLOPE_WEIGHT", "1.0"))
# Score = POPULARITY_WEIGHT * pop_percentile + SLOPE_WEIGHT * slope_percentile
# Higher = more recommended. Both metrics are 0-100 percentiles, so
# weights are directly comparable (e.g. 1:1 = equal importance).

# ── AppStream data paths ─────────────────────────────────────────────────────
APPS_DIR = "/usr/share/swcatalog/xml"

# Map AppStream categories -> display group names (Pamac-style)
CATEGORY_GROUP_MAP = {
    "AudioVideo": "Audio & Video", "Audio": "Audio & Video",
    "Video": "Audio & Video", "Midi": "Audio & Video",
    "Mixer": "Audio & Video", "Sequencer": "Audio & Video",
    "Tuner": "Audio & Video", "TV": "Audio & Video",
    "AudioVideoEditing": "Audio & Video", "DiscBurning": "Audio & Video",
    "Player": "Audio & Video", "Recorder": "Audio & Video",
    "Music": "Audio & Video",
    "Graphics": "Graphics & Photo", "2DGraphics": "Graphics & Photo",
    "3DGraphics": "Graphics & Photo", "Scanning": "Graphics & Photo",
    "OCR": "Graphics & Photo", "Photography": "Graphics & Photo",
    "Publishing": "Graphics & Photo", "VectorGraphics": "Graphics & Photo",
    "ImageProcessing": "Graphics & Photo", "RasterGraphics": "Graphics & Photo",
    "Office": "Productivity", "WordProcessor": "Productivity",
    "Spreadsheet": "Productivity", "Presentation": "Productivity",
    "Finance": "Productivity", "Accounting": "Productivity",
    "ProjectManagement": "Productivity", "Database": "Productivity",
    "ContactManagement": "Productivity", "Calendar": "Productivity",
    "Calculator": "Productivity", "FlowChart": "Productivity",
    "PIM": "Productivity", "Dictionary": "Productivity",
    "Chart": "Productivity",
    "Network": "Communication & News", "Chat": "Communication & News",
    "Communication": "Communication & News", "Email": "Communication & News",
    "Feed": "Communication & News", "FileTransfer": "Communication & News",
    "InstantMessaging": "Communication & News",
    "IRCClient": "Communication & News", "News": "Communication & News",
    "Telephony": "Communication & News",
    "VideoConference": "Communication & News",
    "WebBrowser": "Communication & News", "Web": "Communication & News",
    "Education": "Education & Science", "Science": "Education & Science",
    "Art": "Education & Science", "Construction": "Education & Science",
    "Languages": "Education & Science", "Literature": "Education & Science",
    "Astronomy": "Education & Science", "Biology": "Education & Science",
    "Chemistry": "Education & Science", "Physics": "Education & Science",
    "Geology": "Education & Science", "Geography": "Education & Science",
    "Electronics": "Education & Science", "Engineering": "Education & Science",
    "MedicalSoftware": "Education & Science",
    "NumericalAnalysis": "Education & Science",
    "ComputerScience": "Education & Science",
    "DataVisualization": "Education & Science", "Math": "Education & Science",
    "Core": "Education & Science", "Building": "Education & Science",
    "Sports": "Education & Science",
    "Game": "Games", "ActionGame": "Games", "AdventureGame": "Games",
    "Amusement": "Games", "ArcadeGame": "Games", "BlocksGame": "Games",
    "BoardGame": "Games", "CardGame": "Games", "ChildrensGame": "Games",
    "Emulator": "Games", "LogicGame": "Games", "RacingGame": "Games",
    "RolePlaying": "Games", "Simulation": "Games", "SportsGame": "Games",
    "StrategyGame": "Games",
    "Utility": "Utilities", "Accessibility": "Utilities",
    "AccessibilitySettings": "Utilities", "Archiving": "Utilities",
    "Compression": "Utilities", "Clock": "Utilities",
    "FileTools": "Utilities", "FileManager": "Utilities",
    "Filesystem": "Utilities", "Monitor": "Utilities",
    "System": "Utilities", "SystemSettings": "Utilities",
    "Settings": "Utilities", "Security": "Utilities",
    "TextTools": "Utilities", "TerminalEmulator": "Utilities",
    "Appearance": "Utilities", "Screenshot": "Utilities",
    "Printing": "Utilities", "PackageManager": "Utilities",
    "HardwareSettings": "Utilities", "PowerManagement": "Utilities",
    "RemoteAccess": "Utilities", "DesktopSettings": "Utilities",
    "Theme": "Utilities", "Wallpaper": "Utilities",
    "Development": "Development", "Debugger": "Development",
    "IDE": "Development", "GUIDesigner": "Development",
    "Profiling": "Development", "RevisionControl": "Development",
    "WebDevelopment": "Development", "Building": "Development",
    "Documentation": "Development", "Java": "Development",
    "Python": "Development", "Haskell": "Development",
    "GNOME": "Development", "GTK": "Development",
    "Qt": "Development", "KDE": "Development",
    "ConsoleOnly": "Development",
    "Featured": "Featured",
    "DesktopEnvironment": "Desktop Environments",
    "Desktop": "Desktop Environments",
    "WindowManager": "Window Managers",
    "Shell": "Shells",
}

# Extra curated categories for packages AppStream doesn't cover well
EXTRA_CATEGORIES = OrderedDict([
    ("Browsers", [
        "brave-bin", "chromium", "epiphany", "falkon", "firefox",
        "firefox-developer-edition", "google-chrome", "konqueror",
        "opera", "qutebrowser", "vivaldi", "zen-browser-bin",
    ]),
    ("Terminal Emulators", [
        "alacritty", "contour", "foot", "ghostty", "gnome-console",
        "gnome-terminal", "kitty", "konsole", "lxterminal", "mate-terminal",
        "ptyxis", "rio", "rxvt-unicode", "terminator", "wezterm",
        "xfce4-terminal", "xterm", "yakuake",
    ]),
    ("Window Managers", [
        "awesome", "blackbox", "bspwm", "cage", "ctwm", "cwm", "dwm",
        "fluxbox", "fvwm3", "herbstluftwm", "hyprland", "i3-wm", "icewm",
        "jwm", "labwc", "mangowc", "niri", "notion", "openbox", "pekwm",
        "qtile", "ratpoison", "river", "spectrwm", "stumpwm", "sway",
        "wayfire", "weston", "windowmaker", "xmonad", "xorg-twm",
    ]),
    ("Desktop Environments", [
        "budgie-desktop", "cinnamon", "cosmic-session", "cutefish-core",
        "deepin-session", "enlightenment", "gnome-session", "lxde-common",
        "lxqt-session", "mate-session-manager", "plasma-workspace",
        "sugar", "ukui-session-manager", "xfce4-session",
    ]),
    ("Shells", [
        "bash", "dash", "dunesh", "elvish", "fish", "nushell", "oil",
        "tcsh", "xonsh", "zsh",
    ]),
    ("Editors", [
        "code", "e3", "ed", "emacs", "geany", "gedit", "gnome-text-editor",
        "gobby", "helix", "kakoune", "kate", "leafpad", "micro", "mousepad",
        "nano", "neovim", "notepadqq", "orbiton", "orbiton-nano", "scite",
        "vi", "vim", "vis", "xed", "zed",
    ]),
    ("File Managers", [
        "caja", "dolphin", "konqueror", "mc", "nautilus", "nemo",
        "pcmanfm", "thunar",
    ]),
    ("Instant Messaging", [
        "caprine", "chatty", "deltachat-desktop", "dino", "discord",
        "element-desktop", "finch", "fractal", "gajim", "gomuks",
        "hexchat", "irssi", "jami-qt", "kaidan", "konversation", "kopete",
        "kvirc", "mcabber", "neochat", "nheko", "pidgin", "polari",
        "pork", "profanity", "psi", "senpai", "signal-desktop",
        "telegram-desktop", "tiny", "toxic", "utox", "weechat",
        "wire-desktop",
    ]),
    ("System Languages", [
        "clang", "gcc", "ghc", "go", "nim", "ocaml", "rust", "rustup",
        "vala", "zig",
    ]),
])

# Output order for AppStream groups
GROUP_ORDER = [
    "Audio & Video", "Graphics & Photo", "Productivity",
    "Communication & News", "Education & Science", "Games",
    "Utilities", "Development",
]


# ── AppStream Parsing ─────────────────────────────────────────────────────────

def parse_appstream():
    """Parse AppStream XML files and return OrderedDict of {group: [pkgnames]}."""
    group_pkgs = defaultdict(set)  # group -> set of pkgnames

    for fname in os.listdir(APPS_DIR):
        if not fname.endswith(".xml.gz"):
            continue
        path = os.path.join(APPS_DIR, fname)
        with gzip.open(path, "rt", encoding="utf-8") as f:
            try:
                tree = ET.parse(f)
            except ET.ParseError:
                continue
            root = tree.getroot()
            for comp in root.findall("component"):
                comp_type = comp.get("type", "")
                if comp_type not in ("desktop-application", "console-application"):
                    continue
                pkgname_el = comp.find("pkgname")
                if pkgname_el is None or not pkgname_el.text:
                    continue
                pkgname = pkgname_el.text.strip()
                if not pkgname:
                    continue
                cats_el = comp.find("categories")
                if cats_el is None:
                    continue
                for cat_el in cats_el.findall("category"):
                    if cat_el.text:
                        group = CATEGORY_GROUP_MAP.get(cat_el.text, "Utilities")
                        group_pkgs[group].add(pkgname)

    # Merge extra curated categories (dedup across all groups)
    all_appstream_pkgs = set()
    for pkgs in group_pkgs.values():
        all_appstream_pkgs.update(pkgs)

    for group_name, pkg_list in EXTRA_CATEGORIES.items():
        for pkg in pkg_list:
            if pkg not in all_appstream_pkgs:
                group_pkgs[group_name].add(pkg)

    # Build ordered output
    result = OrderedDict()
    seen = set()
    for g in GROUP_ORDER:
        if g in group_pkgs:
            result[g] = sorted(group_pkgs[g])
            seen.add(g)
    # Add extra categories after AppStream groups
    for g in EXTRA_CATEGORIES:
        if g in group_pkgs and g not in seen:
            result[g] = sorted(group_pkgs[g])
            seen.add(g)
    # Any remaining
    for g in sorted(group_pkgs.keys()):
        if g not in seen:
            result[g] = sorted(group_pkgs[g])

    return result


# ── pkgstats API helpers ──────────────────────────────────────────────────────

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
                url, headers={"User-Agent": "trending-linux-packages/2.0"}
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


def _t95(df):
    """Two-sided 95% t critical value for small samples; 1.96 above df=30."""
    table = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447,
             7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 15: 2.131, 20: 2.086,
             30: 2.042}
    if df >= 30:
        return 1.96
    return table[df] if df in table else table[max(k for k in table if k < df)]


def compute_slope(series):
    """Compute linear regression slope from monthly popularity data."""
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
    # R-squared says how much of the variance the line fits; it says nothing
    # about how precisely the slope is known. The slope standard error is the
    # uncertainty. n >= 4 means df = n-2 >= 2, so the residual-variance
    # denominator is safe here.
    slope_se = math.sqrt((ss_res / (n - 2)) / den)
    ci_half = _t95(n - 2) * slope_se
    return {
        "slope": round(slope, 4),
        "slope_se": round(slope_se, 4),
        "slope_ci95": round(ci_half, 4),
        "slope_interval": [round(slope - ci_half, 4), round(slope + ci_half, 4)],
        "r_squared": round(r_squared, 4),
        "first_pop": pops[0],
        "last_pop": pops[-1],
        "points": len(pops),
        "series": [{"month": s["startMonth"], "pop": s.get("popularity", 0)} for s in series],
    }


def impact_score(entry):
    """Rank growth by significance and reach, not by raw slope.

    A slope is only evidence of growth when its 95% interval excludes zero.
    Among those, a percentage-point move in a package used by 10% of machines
    matters more than the same move in one used by 0.01%. The score is
    slope * last_population, in percentage-points-per-month times percent.
    """
    lo, hi = entry.get("slope_interval", [entry["slope"], entry["slope"]])
    if lo <= 0 <= hi:
        return 0.0
    return entry["slope"] * max(0.0, entry.get("last_pop", 0) or 0)


def sort_by_impact(rows):
    """Descending impact, deterministic name tie-break."""
    return sorted(rows, key=lambda r: (-impact_score(r), r["package"]))


def build_group_data(pkg_names, group_name, start_month, end_month):
    """Build trending data for one group."""
    results = []
    total = len(pkg_names)
    for idx, pkg in enumerate(pkg_names):
        if (idx + 1) % 50 == 0 or idx == 0:
            print(f"    [{idx+1}/{total}] {pkg}", flush=True)
        series = fetch_series(pkg, start_month, end_month)
        if series is None or len(series) < 2:
            continue
        trend = compute_slope(series)
        if trend is None:
            continue
        results.append({"package": pkg, **trend})
        time.sleep(0.3)
    return sort_by_impact(results)


def dated_snapshot_path(out_dir, end_month):
    """A stable per-month path for a generated report; never the live TRENDING.md."""
    stamp = str(end_month)
    if len(stamp) == 6 and stamp.isdigit():
        stamp = f"{stamp[:4]}-{stamp[4:]}"
    return os.path.join(out_dir, "snapshots", f"TRENDING-{stamp}.md")


def write_report(md, out_dir, end_month):
    """Write the live report and keep a dated copy so the trend has its own history."""
    live = os.path.join(out_dir, "TRENDING.md")
    with open(live, "w") as f:
        f.write(md)
    snapshot = dated_snapshot_path(out_dir, end_month)
    os.makedirs(os.path.dirname(snapshot), exist_ok=True)
    with open(snapshot, "w") as f:
        f.write(md)
    return live, snapshot


# ── Output formatting ─────────────────────────────────────────────────────────

def format_markdown(all_data, end_month, overall_trending=None):
    """Generate markdown output."""
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    nl = chr(10)
    lines = [
        "# Trending Linux Packages",
        "",
        "Auto-updated from [pkgstats.archlinux.de](https://pkgstats.archlinux.de/) API.",
        "Categories from [AppStream](https://www.freedesktop.org/wiki/Distributions/AppStream/) metadata + curated lists.",
        f"Last updated: {now_str}",
        f"Time range: 6 months ending {end_month}",
        "",
        "Ranked by **popularity growth slope** - how fast a package is gaining users.",
        "Slope = percentage point change per month (linear regression).",
        "",
        "Method: OLS regression over >=4 monthly pkgstats popularity points; ± is a two-sided 95% confidence interval.",
        "Impact = slope x current population when the 95% interval excludes zero; otherwise 0.",
        "Limit: pkgstats is opt-in - shares describe Arch Linux systems running pkgstats, not all Arch installs; absence is not evidence of no use.",
        "",
        "---",
        "",
    ]
    if overall_trending:
        lines.append("## Overall Trending (Top 30)")
        lines.append("")
        lines.append("| # | Package | Category | Current Pop. | 6mo Ago Pop. | Slope ±95% CI | Impact | R-squared |")
        lines.append("|---|---------|----------|-------------|-------------|---------------|--------|-----------|")
        for i, pkg in enumerate(overall_trending[:30], 1):
            slope_str = f"{pkg['slope']:+.4f} ± {pkg['slope_ci95']:.4f}"
            lines.append(
                f"| {i} | `{pkg['package']}` | {pkg['category']} "
                f"| {pkg['last_pop']}% | {pkg['first_pop']}% "
                f"| {slope_str} | {impact_score(pkg):.4f} | {pkg['r_squared']} |"
            )
        lines.append("")
        lines.append("---")
        lines.append("")
    for group_name, group_data in all_data:
        if not group_data:
            continue
        pkg_count = len(group_data)
        lines.append(f"## {group_name} ({pkg_count} packages)")
        lines.append("")
        lines.append("| # | Package | Current Pop. | 6mo Ago Pop. | Slope ±95% CI | Impact | R-squared |")
        lines.append("|---|---------|-------------|-------------|---------------|--------|-----------|")
        for i, pkg in enumerate(group_data, 1):
            slope_str = f"{pkg['slope']:+.4f} ± {pkg['slope_ci95']:.4f}"
            lines.append(
                f"| {i} | `{pkg['package']}` | {pkg['last_pop']}% | "
                f"{pkg['first_pop']}% | {slope_str} | {impact_score(pkg):.4f} | {pkg['r_squared']} |"
            )
        lines.append("")
    lines.append("---")
    lines.append(
        "*Generated by "
        "[trending-linux-packages](https://git.disroot.org/hirrolot19/trending-linux-packages)*"
    )
    return nl.join(lines)


def format_json(all_data, overall_trending=None):
    """Generate JSON output."""
    output = OrderedDict()
    if overall_trending:
        output["_overall"] = overall_trending[:50]
    for group_name, group_data in all_data:
        output[group_name] = group_data
    return json.dumps(output, indent=2)


def main():
    out_dir = os.environ.get("OUTPUT_DIR", ".")

    print("=== Parsing AppStream data ===", flush=True)
    groups = parse_appstream()
    total_pkgs = sum(len(v) for v in groups.values())
    print(f"Found {len(groups)} groups, {total_pkgs} total packages", flush=True)
    for g, pkgs in groups.items():
        print(f"  {g}: {len(pkgs)} packages", flush=True)

    start_m, end_m = compute_months_back(6)
    print(f"=== Time range: {start_m} to {end_m} ===", flush=True)

    all_data = OrderedDict()
    for group_name, pkg_names in groups.items():
        pkg_list = sorted(pkg_names)
        print(f"Processing: {group_name} ({len(pkg_list)} packages)...", flush=True)
        data = build_group_data(pkg_list, group_name, start_m, end_m)
        all_data[group_name] = data
        print(f"  -> {len(data)} packages with sufficient data", flush=True)

    # Build overall trending (dedup by package name, keep highest slope)
    seen_pkgs = set()
    overall = []
    for group_name, group_data in all_data.items():
        for entry in group_data:
            if entry["package"] not in seen_pkgs:
                seen_pkgs.add(entry["package"])
                overall.append({**entry, "category": group_name})
    overall = sort_by_impact(overall)
    print(f"Overall trending: {len(overall)} packages across all categories", flush=True)

    # Build recommended list using percentile-ranked scores
    def percentile_rank(values, key):
        """Return percentile (0-100) of each item's key value."""
        sorted_vals = sorted(values, key=key)
        n = len(sorted_vals)
        ranks = {}
        for i, v in enumerate(sorted_vals):
            pct = i / (n - 1) * 100 if n > 1 else 100
            # Use package name as stable identifier
            ident = v["package"]
            ranks[ident] = round(pct, 1)
        return ranks

    pop_percentiles = percentile_rank(overall, key=lambda r: r["last_pop"])
    slope_percentiles = percentile_rank(overall, key=lambda r: r["slope"])

    for pkg in overall:
        pkg["pop_percentile"] = pop_percentiles[pkg["package"]]
        pkg["slope_percentile"] = slope_percentiles[pkg["package"]]
        pkg["recommended_score"] = round(
            pop_percentiles[pkg["package"]] * POPULARITY_WEIGHT
            + slope_percentiles[pkg["package"]] * SLOPE_WEIGHT,
            1,
        )
    recommended = sorted(overall, key=lambda r: r["recommended_score"], reverse=True)
    top_n = min(TOP_N, len(recommended))
    recommended = recommended[:top_n]

    # Write outputs
    os.makedirs(out_dir, exist_ok=True)

    md = format_markdown(all_data.items(), end_m, overall_trending=overall)
    md_path, snapshot_path = write_report(md, out_dir, end_m)
    print(f"  {os.path.basename(snapshot_path)} (dated snapshot)", flush=True)

    js = format_json(all_data.items(), overall_trending=overall)
    js_path = os.path.join(out_dir, "trending.json")
    with open(js_path, "w") as f:
        f.write(js)

    # Build recommended list (sorted by score, all packages)
    recommended = sorted(overall, key=lambda r: r["recommended_score"], reverse=True)
    if TOP_N > 0:
        recommended = recommended[:TOP_N]

    # Write recommended.txt — all packages sorted by score, one per line
    rec_txt_path = os.path.join(out_dir, "recommended.txt")
    with open(rec_txt_path, "w") as f:
        for pkg in recommended:
            f.write(pkg["package"] + chr(10))
    print(f"  recommended.txt ({len(recommended)} packages)", flush=True)

    # Write recommended.json — full details with scores
    rec_json_path = os.path.join(out_dir, "recommended.json")
    with open(rec_json_path, "w") as f:
        json.dump(recommended, f, indent=2)
    print(f"  recommended.json ({len(json.dumps(recommended))} chars)", flush=True)

    # Also generate a README.md for the data repo with the overall top 10
    readme_lines = [
        "# Trending Linux Packages — Data",
        "",
        "Auto-updated trending Linux packages by category from "
        "[pkgstats.archlinux.de](https://pkgstats.archlinux.de/).",
        "",
        "## Top 10 Trending Overall",
        "",
        "| # | Package | Category | Slope | Current |",
        "|---|---------|----------|-------|---------|",
    ]
    for i, pkg in enumerate(overall[:10], 1):
        readme_lines.append(
            f"| {i} | `{pkg['package']}` | {pkg['category']} "
            f"| {pkg['slope']:+.4f} | {pkg['last_pop']}% |"
        )
    readme_lines.extend([
        "",
        f"*Last updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}*",
        "",
        "## Popular Installation Picks",
        "",
        f"[`recommended.txt`](recommended.txt) — All {len(recommended)} packages sorted by score.",
        f"One per line, pipe through `head` to pick your top N:",
        "",
        "```bash",
        "# Install top 100",
        f"curl -sfL https://git.disroot.org/hirrolot19/trending-linux-packages-data/raw/branch/main/recommended.txt |",
        "  head -100 | sudo pacman -S --needed -",
        "",
        "# Or top 50",
        f"curl -sfL https://git.disroot.org/hirrolot19/trending-linux-packages-data/raw/branch/main/recommended.txt |",
        "  head -50 | sudo pacman -S --needed -",
        "```",
        "",
        f"[`recommended.json`](recommended.json) — Same list with full metrics.",
        "",
        "### Score formula",
        "",
        "```",
        f"score = pop_percentile * {POPULARITY_WEIGHT} + slope_percentile * {SLOPE_WEIGHT}",
        "```",
        "",
        "Both `pop_percentile` and `slope_percentile` are 0-100 ranks (100 = best)",
        "computed across all ~1300 packages. Default weights 1:1 give equal importance",
        "to how widely used a package is vs how fast it's growing.",
        "",
        "Tweak the limit and weights by running with env vars:",
        "```bash",
        "TOP_N=50 POPULARITY_WEIGHT=0.5 SLOPE_WEIGHT=2 python3 src/collector.py",
        "```",
        "",
        "## Files",
        "",
        "- `TRENDING.md` — Full per-category tables with all packages",
        "- `trending.json` — Full machine-readable data",
        "- `recommended.txt` — Top N packages by combined score (one per line)",
        "- `recommended.json` — Same list with full metrics",
        "",
        "## Format (trending.json)",
        "",
        "```json",
        '{"_overall": [{"package": "hyprland", "slope": 1.44, "category": "Window Managers", ...}],',
        ' "Audio & Video": [...],',
        ' "Games": [...],',
        "  ...",
        "}",
        "```",
        "",
        "**slope** = percentage points gain/loss per month (linear regression).",
        "Packages ranked by slope descending within each category.",
        "",
    ])
    readme_path = os.path.join(out_dir, "README.md")
    with open(readme_path, "w") as f:
        f.write(chr(10).join(readme_lines))

    print(f"Done. Output in {out_dir}/", flush=True)
    print(f"  README.md ({sum(len(l)+1 for l in readme_lines)} chars)")
    print(f"  TRENDING.md ({len(md)} chars)")
    print(f"  trending.json ({len(js)} chars)")


if __name__ == "__main__":
    main()
