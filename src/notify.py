"""알림 전송. TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID가 있으면 텔레그램, 없으면 stdout."""
import html
import json
import os
import urllib.request


def format_item(item):
    summary = item["summary"]
    if len(summary) > 400:
        summary = summary[:400] + "…"
    lines = [
        f"<b>[{html.escape(item['source'], quote=False)}] {html.escape(item['type'], quote=False)}</b> · {item['date']}",
        html.escape(item["title"], quote=False),
    ]
    if summary:
        lines.append(html.escape(summary, quote=False))
    lines.append(item["url"])
    return "\n".join(lines)


def send(item, dry_run=False):
    text = format_item(item)
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    if dry_run or not (token and chat):
        print(text, end="\n\n")
        return
    body = json.dumps(
        {"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    ).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    urllib.request.urlopen(req, timeout=30).read()
