"""Update the RECENT_ACTIVITY section in README.md using public GitHub API data."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

START = "<!-- RECENT_ACTIVITY:START -->"
END = "<!-- RECENT_ACTIVITY:END -->"


def _get_json(url: str, token: str | None = None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "shikharagrawal17-profile-updater",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_activity_markdown(username: str, token: str | None = None) -> str:
    user = _get_json(f"https://api.github.com/users/{username}", token)
    events = _get_json(f"https://api.github.com/users/{username}/events/public?per_page=30", token)
    public_repos = user.get("public_repos", 0)

    lines: list[str] = [
        f"- **Public Repositories:** `{public_repos}`",
    ]
    seen_repos: set[str] = set()
    push_count = 0

    for ev in events:
        if ev.get("type") != "PushEvent":
            continue
        repo_name = (ev.get("repo") or {}).get("name", "")
        if not repo_name or repo_name in seen_repos:
            continue
        commits = (ev.get("payload") or {}).get("commits") or []
        msg = ""
        if commits:
            msg = (commits[-1].get("message") or "").splitlines()[0].strip()
        if len(msg) > 72:
            msg = msg[:69] + "..."
        date_str = (ev.get("created_at") or "")[:10]
        short_repo = repo_name.split("/")[-1]
        if msg:
            lines.append(f"- `{date_str}` · Pushed to [**{short_repo}**](https://github.com/{repo_name}) — *{msg}*")
        else:
            lines.append(f"- `{date_str}` · Pushed to [**{short_repo}**](https://github.com/{repo_name})")
        seen_repos.add(repo_name)
        push_count += 1
        if push_count >= 4:
            break

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines.append(f"- <sub>Auto-updated daily via GitHub Actions · Last synced: `{now_utc}`</sub>")
    return "\n".join(lines)


def main() -> None:
    username = os.environ.get("GITHUB_USERNAME", "shikharagrawal17")
    token = os.environ.get("GITHUB_TOKEN") or None
    readme_path = Path("README.md")
    text = readme_path.read_text(encoding="utf-8")

    pattern = re.compile(rf"{re.escape(START)}.*?{re.escape(END)}", re.DOTALL)
    if not pattern.search(text):
        raise SystemExit(f"Markers {START} / {END} not found in README.md")

    body = build_activity_markdown(username, token)
    updated = pattern.sub(f"{START}\n{body}\n{END}", text, count=1)
    if updated != text:
        readme_path.write_text(updated, encoding="utf-8")
        print("Updated README.md recent activity.")
    else:
        print("No changes to README.md.")


if __name__ == "__main__":
    main()
