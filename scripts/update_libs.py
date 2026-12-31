#!/usr/bin/env python3
"""Check npm for updates to CDN-loaded libraries and update index.html / README.md.

Zero external dependencies (Python standard library only).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

LIBS = [
    {
        "key": "tf",
        "pkg": "@tensorflow/tfjs",
        "display": "TensorFlow.js",
        "dist_path": "dist/tf.min.js",
    },
    {
        "key": "chart",
        "pkg": "chart.js",
        "display": "Chart.js",
        "dist_path": "dist/chart.umd.js",
    },
    {
        "key": "papa",
        "pkg": "papaparse",
        "display": "PapaParse",
        "dist_path": "papaparse.min.js",
    },
]

INDEX_PATH = Path("index.html")
README_PATH = Path("README.md")
EXPECTED_CONFIRM_LIST_COUNT = 3  # Static HTML + I18N.ja + I18N.en
MIN_JS_BYTES = 1024


def parse_semver(ver: str) -> tuple[int, int, int] | None:
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", ver.strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)))


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "auto-lib-updater/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read()
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(f"Failed to fetch {url}: {exc}") from exc


def fetch_latest_version(pkg: str) -> str:
    url = f"https://registry.npmjs.org/{pkg}/latest"
    data = json.loads(fetch_bytes(url).decode("utf-8"))
    version = str(data.get("version", "")).strip()
    if not version:
        raise RuntimeError(f"Empty version returned from {url}")
    return version


def compute_sri_sha384(content: bytes) -> str:
    digest = hashlib.sha384(content).digest()
    return "sha384-" + base64.b64encode(digest).decode("ascii")


def build_summary_markdown(summary: dict) -> str:
    lines = ["## CDN ライブラリ自動更新チェック結果", ""]
    lines.append("| ライブラリ | 現在 | npm 最新 | 判定 | SRI (SHA-384) |")
    lines.append("| :--- | :---: | :---: | :--- | :--- |")
    status_labels = {
        "updated": "更新適用",
        "dry_run_update": "更新あり (dry-run)",
        "up_to_date": "最新",
        "skipped_major": "メジャー更新スキップ",
        "skipped_non_semver": "非SemVerスキップ",
    }
    for item in summary["checked"]:
        label = status_labels.get(item["status"], item["status"])
        sri_cell = f"`{item['sri']}`" if item.get("sri") else "-"
        lines.append(
            f"| {item['display']} (`{item['pkg']}`) | `{item['from']}` | `{item['to']}` | {label} | {sri_cell} |"
        )
    if summary["skipped_major"]:
        lines.append("")
        lines.append(
            "> **Note**: メジャー更新は破壊的変更防止のためデフォルトでスキップされます。"
            "適用する場合は `workflow_dispatch` の `include_major` を有効にして実行してください。"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--include-major",
        action="store_true",
        help="Allow major version bumps (default: patch/minor only).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Check versions and print results without modifying files.",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="Optional path to write a JSON summary of updates.",
    )
    parser.add_argument(
        "--summary-md",
        type=Path,
        default=None,
        help="Optional path to append a Markdown summary (e.g. $GITHUB_STEP_SUMMARY).",
    )
    args = parser.parse_args()

    if not INDEX_PATH.is_file() or not README_PATH.is_file():
        print(f"[ERROR] Run this script from the repository root ({INDEX_PATH}, {README_PATH}).", file=sys.stderr)
        return 1

    html = INDEX_PATH.read_text(encoding="utf-8")
    readme = README_PATH.read_text(encoding="utf-8")

    checked = []
    updates = []
    skipped_major = []

    try:
        for lib in LIBS:
            pkg = lib["pkg"]
            dist_path = lib["dist_path"]
            display = lib["display"]

            url_pattern = re.compile(
                rf"(https://cdn\.jsdelivr\.net/npm/{re.escape(pkg)}@)(\d+\.\d+\.\d+)(/{re.escape(dist_path)})"
            )
            m = url_pattern.search(html)
            if not m:
                print(f"[ERROR] Could not find CDN URL for {pkg} in {INDEX_PATH}", file=sys.stderr)
                return 1

            current_ver = m.group(2)
            latest_ver = fetch_latest_version(pkg)

            cur_t = parse_semver(current_ver)
            lat_t = parse_semver(latest_ver)

            if cur_t is None or lat_t is None:
                print(f"[SKIP] {display}: non-semver version ({current_ver} -> {latest_ver})")
                checked.append(
                    {
                        "display": display,
                        "pkg": pkg,
                        "from": current_ver,
                        "to": latest_ver,
                        "status": "skipped_non_semver",
                        "sri": None,
                    }
                )
                continue

            if lat_t <= cur_t:
                print(f"[OK] {display}: {current_ver} is up to date (latest: {latest_ver})")
                checked.append(
                    {
                        "display": display,
                        "pkg": pkg,
                        "from": current_ver,
                        "to": latest_ver,
                        "status": "up_to_date",
                        "sri": None,
                    }
                )
                continue

            if lat_t[0] > cur_t[0] and not args.include_major:
                print(f"[SKIP MAJOR] {display}: {current_ver} -> {latest_ver} (pass --include-major to apply)")
                entry = {
                    "display": display,
                    "pkg": pkg,
                    "from": current_ver,
                    "to": latest_ver,
                }
                skipped_major.append(entry)
                checked.append({**entry, "status": "skipped_major", "sri": None})
                continue

            new_url = f"https://cdn.jsdelivr.net/npm/{pkg}@{latest_ver}/{dist_path}"
            old_url = f"https://cdn.jsdelivr.net/npm/{pkg}@{current_ver}/{dist_path}"
            print(f"[UPDATE] {display}: {current_ver} -> {latest_ver}")

            if not args.dry_run:
                content = fetch_bytes(new_url)
                if len(content) < MIN_JS_BYTES:
                    print(
                        f"[ERROR] Downloaded {new_url} looks too small ({len(content)} bytes); aborting.",
                        file=sys.stderr,
                    )
                    return 1
                new_sri = compute_sri_sha384(content)
                print(f"  SRI: {new_sri} ({len(content)} bytes)")

                # Update URL + SRI integrity hash in index.html preserving indentation
                block_pattern = re.compile(
                    rf"(url:\s*'){re.escape(old_url)}(',)(\s*\n\s*integrity:\s*')sha384-[A-Za-z0-9+/=]+(')"
                )
                html, count_block = block_pattern.subn(
                    lambda match: f"{match.group(1)}{new_url}{match.group(2)}{match.group(3)}{new_sri}{match.group(4)}",
                    html,
                )
                if count_block != 1:
                    print(
                        f"[ERROR] Expected 1 URL+integrity block for {pkg} in {INDEX_PATH}, got {count_block}",
                        file=sys.stderr,
                    )
                    return 1

                # Update confirmation dialog list items (HTML, I18N.ja, I18N.en)
                old_li = f"<li>{display} (v{current_ver})</li>"
                new_li = f"<li>{display} (v{latest_ver})</li>"
                li_count = html.count(old_li)
                if li_count != EXPECTED_CONFIRM_LIST_COUNT:
                    print(
                        f"[ERROR] Expected {EXPECTED_CONFIRM_LIST_COUNT} occurrences of '{old_li}' in {INDEX_PATH}, "
                        f"got {li_count}",
                        file=sys.stderr,
                    )
                    return 1
                html = html.replace(old_li, new_li)

                # Update offline download URL in README.md
                if old_url not in readme:
                    print(f"[ERROR] Could not find '{old_url}' in {README_PATH}", file=sys.stderr)
                    return 1
                readme = readme.replace(old_url, new_url)

                upd = {
                    "display": display,
                    "pkg": pkg,
                    "from": current_ver,
                    "to": latest_ver,
                    "sri": new_sri,
                }
                updates.append(upd)
                checked.append({**upd, "status": "updated"})
            else:
                upd = {
                    "display": display,
                    "pkg": pkg,
                    "from": current_ver,
                    "to": latest_ver,
                    "sri": "(dry-run)",
                }
                updates.append(upd)
                checked.append({**upd, "status": "dry_run_update"})
    except RuntimeError as err:
        print(f"[ERROR] {err}", file=sys.stderr)
        return 1

    if updates and not args.dry_run:
        INDEX_PATH.write_text(html, encoding="utf-8")
        README_PATH.write_text(readme, encoding="utf-8")
        print(f"Updated {INDEX_PATH} and {README_PATH}.")

    commit_message = ""
    if updates:
        parts = [f"{u['display']} {u['to']}" for u in updates]
        commit_message = f"chore: auto-update CDN libs ({', '.join(parts)})"

    summary = {
        "has_updates": len(updates) > 0,
        "commit_message": commit_message,
        "checked": checked,
        "updates": updates,
        "skipped_major": skipped_major,
    }
    if args.output_json:
        args.output_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.summary_md:
        with args.summary_md.open("a", encoding="utf-8") as fp:
            fp.write(build_summary_markdown(summary))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
