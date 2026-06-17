#!/usr/bin/env python3
"""Post the trending-linux-packages announcement to Bluesky and Mastodon."""

import os
import sys
import logging

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("post")

CREDS_FILE = "/home/user/documents/video-projects/credentials/credentials.env"

CODE_REPO = "https://git.disroot.org/hirrolot19/trending-linux-packages"
DATA_REPO = "https://git.disroot.org/hirrolot19/trending-linux-packages-data"


def load_creds(path):
    creds = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            creds[k.strip()] = v.strip().strip('"').strip("'")
    return creds


def post_bluesky(creds):
    handle = creds.get("BSKY_HANDLE")
    app_pass = creds.get("BSKY_APP_PASSWORD")
    if not handle or not app_pass:
        log.warning("  Skipping Bluesky — no credentials")
        return

    try:
        from atproto import Client
        client = Client()
        client.login(handle, app_pass)
    except Exception as e:
        log.error(f"  Bluesky auth failed: {e}")
        return

    text = (
        "Built a tool that tracks which Linux packages are actually trending "
        "(from ~30K pkgstats submissions, linear regression over 6mo).\n\n"
        "Top right now: firefox +1.57, hyprland +1.44, kitty +1.42 pts/mo.\n"
        f"{CODE_REPO}"
    )

    if len(text) > 300:
        text = (
            "Built a tool that tracks which Linux packages are actually trending "
            "from ~30K pkgstats submissions.\n\n"
            "Top: firefox +1.57, hyprland +1.44, kitty +1.42 pts/mo.\n"
            f"Data: {DATA_REPO}"
        )

    try:
        post = client.send_post(text=text)
        log.info(f"  ✅ Bluesky: {post.uri}")
    except Exception as e:
        log.error(f"  ❌ Bluesky failed: {e}")


def post_mastodon(creds):
    import requests

    instance = creds.get("MASTODON_INSTANCE", "").rstrip("/")
    token = creds.get("MASTODON_ACCESS_TOKEN", "")
    if not instance or not token:
        log.warning("  Skipping Mastodon — no credentials")
        return

    text = (
        "I built a tool that tracks which Linux packages are trending "
        "from ~30K pkgstats submissions (6mo linear regression).\n\n"
        "Current top 5 (pts/mo):\n"
        "  firefox +1.57, clang +1.53, vim +1.50,\n"
        "  hyprland +1.44, kitty +1.42\n\n"
        "9 categories, 173 packages, auto-updated every 6h.\n"
        f"Code: {CODE_REPO}\n"
        f"Data: {DATA_REPO}"
    )

    headers = {"Authorization": f"Bearer {token}"}
    try:
        r = requests.post(
            f"{instance}/api/v1/statuses",
            headers=headers,
            json={"status": text, "visibility": "public", "language": "en"},
            timeout=15,
        )
        if r.ok:
            status_url = r.json().get("url", r.json().get("uri", "?"))
            log.info(f"  ✅ Mastodon: {status_url}")
        else:
            log.error(f"  ❌ Mastodon failed: {r.status_code} {r.text[:200]}")
    except Exception as e:
        log.error(f"  ❌ Mastodon request failed: {e}")


def main():
    if not os.path.exists(CREDS_FILE):
        log.error(f"Credentials not found: {CREDS_FILE}")
        sys.exit(1)

    creds = load_creds(CREDS_FILE)
    log.info("--- Trending Linux Packages announcement ---")

    log.info("[Bluesky]")
    post_bluesky(creds)

    log.info("[Mastodon]")
    post_mastodon(creds)

    log.info("Done.")


if __name__ == "__main__":
    main()
