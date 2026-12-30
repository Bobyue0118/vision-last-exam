#!/usr/bin/env python3
"""Sync README.md & README_zh.md Open-Source Contributors from merged PRs.

Fetches merged PRs targeting `main` and `v0.2`, excludes bots and internal core
maintainers/reviewers already credited under Project Leads / Core Contributors,
and updates only the region bounded by:
  <!-- OPEN_SOURCE_CONTRIBUTORS:START --> ... <!-- OPEN_SOURCE_CONTRIBUTORS:END -->

Usage:
  python3 .github/scripts/sync_contributors.py --dry-run
  python3 .github/scripts/sync_contributors.py
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPO = "vision-last-exam/vision-last-exam"
TARGET_BRANCHES = ("main", "v0.2-candidates", "v0.2")

START_MARKER = "<!-- OPEN_SOURCE_CONTRIBUTORS:START -->"
END_MARKER = "<!-- OPEN_SOURCE_CONTRIBUTORS:END -->"
MARKER_RE = re.compile(
    re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
    re.DOTALL,
)

# Project leads & internal core reviewers already credited outside Open-Source Contributors.
CORE_EXCLUSIONS = {
    "yihdu",
    "tongxuluo",
    "bijiaxihh",
    "wangrongsheng",
    "1ke-ji",
    "ciwei6107563",
    "joeyyhu",
    "qiming-zhu",
    "hongxing-pan",
    "lijm48",
    "rosierao",
    "satsuki2486441738",
}

BOT_EXCLUSIONS = {
    "github-actions",
    "github-actions[bot]",
    "dependabot",
    "dependabot[bot]",
    "renovate",
    "renovate[bot]",
}


def is_excluded_handle(login: str) -> bool:
    low = login.strip().lower()
    if not low:
        return True
    if low.endswith("[bot]") or low in BOT_EXCLUSIONS or low in CORE_EXCLUSIONS:
        return True
    return False


def collect_contributors(merged_prs: list[dict]) -> list[str]:
    """Return sorted unique external contributor handles from merged PR records."""
    by_lower: dict[str, str] = {}
    for pr in merged_prs:
        if not pr.get("merged_at"):
            continue
        user = pr.get("user") or {}
        login = (user.get("login") or "").strip()
        if not login or user.get("type") == "Bot" or is_excluded_handle(login):
            continue
        by_lower.setdefault(login.lower(), login)
    return sorted(by_lower.values(), key=lambda s: s.lower())


def format_contributors(handles: list[str], sep: str) -> str:
    return sep.join(f"[@{h}](https://github.com/{h})" for h in handles)


def update_readme_text(text: str, handles: list[str], sep: str) -> str:
    if START_MARKER not in text or END_MARKER not in text:
        raise ValueError(f"Missing {START_MARKER} / {END_MARKER} markers")
    replacement = f"{START_MARKER}{format_contributors(handles, sep)}{END_MARKER}"
    updated, count = MARKER_RE.subn(replacement, text, count=1)
    if count != 1:
        raise ValueError("Failed to replace contributor marker block")
    return updated


def fetch_merged_prs(repo: str, token: str | None, branches: tuple[str, ...] = TARGET_BRANCHES) -> list[dict]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "vle-sync-contributors",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    merged: list[dict] = []
    for branch in branches:
        base_q = urllib.parse.quote(branch, safe="")
        for page in range(1, 20):
            url = (
                f"https://api.github.com/repos/{repo}/pulls"
                f"?state=closed&base={base_q}&per_page=100&page={page}"
            )
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                batch = json.loads(resp.read().decode("utf-8"))
            if not isinstance(batch, list) or not batch:
                break
            merged.extend(pr for pr in batch if pr.get("merged_at"))
            if len(batch) < 100:
                break
    return merged


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync Open-Source Contributors in README.md and README_zh.md.")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", DEFAULT_REPO))
    ap.add_argument("--dry-run", action="store_true", help="Print resolved handles without editing files")
    ap.add_argument("--check", action="store_true", help="Exit nonzero if README files are out of sync")
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    prs = fetch_merged_prs(args.repo, token)
    handles = collect_contributors(prs)
    print(f"Found {len(handles)} open-source contributor(s): {', '.join('@' + h for h in handles)}")

    targets = [
        (REPO_ROOT / "README.md", ", "),
        (REPO_ROOT / "README_zh.md", "、"),
    ]
    changed = False
    for path, sep in targets:
        old = path.read_text(encoding="utf-8")
        new = update_readme_text(old, handles, sep)
        if new != old:
            changed = True
            if args.dry_run or args.check:
                print(f"[DIFF] {path.name} would be updated")
            else:
                path.write_text(new, encoding="utf-8")
                print(f"[UPDATED] {path.name}")
        else:
            print(f"[OK] {path.name} already up to date")

    if args.check and changed:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
