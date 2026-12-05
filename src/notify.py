"""알림 전송. 설정된 채널 모두로 보낸다.

- GitHub Issue: Actions 안에서 GITHUB_TOKEN/GITHUB_REPOSITORY가 있으면 이슈 생성
  (GitHub 앱 Inbox/푸시로 알림). 담당자(assignee)는 NOTIFY_ASSIGNEE, 없으면 레포 소유자.
- 텔레그램: TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID가 있으면 전송.
- 설정된 채널이 없거나 --dry-run이면 stdout에 출력.
"""
import html
import json
import os
import re
import sys
import traceback
import urllib.request


def _post(url, payload, headers):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "notice-watcher/1.0", **headers},
    )
    return urllib.request.urlopen(req, timeout=30).read()


def _clip(text, n=400):
    return text if len(text) <= n else text[:n] + "…"


def format_text(item):
    lines = [
        f"<b>[{html.escape(item['source'], quote=False)}] {html.escape(item['type'], quote=False)}</b> · {item['date']}",
        html.escape(item["title"], quote=False),
    ]
    if item["summary"]:
        lines.append(html.escape(_clip(item["summary"]), quote=False))
    lines.append(item["url"])
    return "\n".join(lines)


def _telegram(item):
    _post(
        f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage",
        {
            "chat_id": os.environ["TELEGRAM_CHAT_ID"],
            "text": format_text(item),
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
        {},
    )


def _github_issue(item):
    repo = os.environ["GITHUB_REPOSITORY"]
    assignee = os.environ.get("NOTIFY_ASSIGNEE") or repo.split("/")[0]
    title = f"[{item['source']}] {item['title']}"
    body = "\n\n".join(
        p
        for p in [
            # 폰 푸시/받은 편지함 미리보기에는 이슈 제목이 안 나오고 본문 앞부분만 보인다.
            # 그래서 본문 첫 줄을 공고 제목으로 하고, 마크다운 서식은 쓰지 않는다.
            item["title"],
            f"{item['source']} · {item['type']} · {item['date']}",
            _clip(item["summary"], 1500),
            item["url"],
            f"<sub>id: `{item['id']}`</sub>",
        ]
        if p
    )
    label = re.sub(r"[^a-z0-9]+", "-", item["source"].lower()).strip("-")
    _post(
        f"https://api.github.com/repos/{repo}/issues",
        {"title": title[:250], "body": body, "labels": [label], "assignees": [assignee]},
        {
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )


def _channels():
    chans = []
    if os.environ.get("GITHUB_TOKEN") and os.environ.get("GITHUB_REPOSITORY"):
        chans.append(("github-issue", _github_issue))
    if os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"):
        chans.append(("telegram", _telegram))
    return chans


def send(item, dry_run=False):
    """알림을 보내고, 처리 완료 여부를 반환한다(재시도 불필요하면 True).

    한 채널이 실패해도 나머지 채널은 계속 보낸다. 하나라도 성공하면 True.
    모든 채널이 실패하면 False → 호출 측이 '미전송'으로 두고 다음 실행에 재시도한다.
    """
    chans = _channels()
    if dry_run or not chans:
        print(format_text(item), end="\n\n")
        return True
    ok = False
    for name, fn in chans:
        try:
            fn(item)
            ok = True
        except Exception:
            print(f"notify via {name} failed for {item['id']}", file=sys.stderr)
            traceback.print_exc()
    return ok
