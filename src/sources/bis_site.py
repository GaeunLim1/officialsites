"""BIS 웹사이트(bis.gov) 뉴스/보도자료 수집.

bis.gov는 Next.js 사이트라 /news-updates 페이지 HTML 안의 __NEXT_DATA__ JSON에
보도자료 목록(pressReleaseTeasers)이 구조화되어 들어 있다. HTML 마크업이 아니라
이 JSON을 읽으므로 디자인이 바뀌어도 비교적 덜 깨진다. 구조가 바뀌면 예외를
던져서 워크플로가 실패로 표시되게 한다(조용히 0건 반환하지 않음).
"""
import html
import json
import re
import urllib.request

BASE = "https://www.bis.gov"
PAGE = f"{BASE}/news-updates"
LIMIT = 30  # 최신 N건만 본다


def _text(raw_html):
    text = re.sub(r"<[^>]+>", " ", raw_html or "")
    text = html.unescape(text).replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    # 보도자료 서두의 'WASHINGTON, D.C. – ' 같은 dateline 제거
    return re.sub(r"^WASHINGTON,?\s*D\.?\s*C\.?\s*[–-]\s*", "", text)


def fetch(limit=LIMIT):
    req = urllib.request.Request(PAGE, headers={"User-Agent": "Mozilla/5.0 (notice-watcher)"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        page = resp.read().decode("utf-8", "replace")

    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        raise RuntimeError("bis.gov: __NEXT_DATA__ not found (site structure changed?)")
    teasers = json.loads(m.group(1))["props"]["pageProps"]["pressReleaseTeasers"]

    items = []
    for t in teasers:
        published = (t.get("publishedOn") or {}).get("time")
        if not published or not t.get("path"):
            continue
        topics = [x.get("name") for x in (t.get("newsUpdatesTopic") or []) if x.get("name")]
        items.append(
            {
                "id": f"bis:{t['uuid']}",
                "source": "BIS Website",
                "title": t["title"],
                "type": "/".join(topics) or "News",
                "date": published[:10],
                "url": BASE + t["path"],
                "summary": _text((t.get("body") or {}).get("processed")),
                "_sort": published,
            }
        )
    if not items:
        raise RuntimeError("bis.gov: no press releases parsed (site structure changed?)")
    items.sort(key=lambda i: i["_sort"], reverse=True)
    for i in items:
        del i["_sort"]
    return items[:limit]
