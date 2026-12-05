"""중국 상무부(MOFCOM, mofcom.gov.cn) 공고/발표 수집.

목록 페이지는 빈 껍데기이고 실제 목록은 AJAX(/api-gateway/jpaas-publish-server/...)로
채워진다. 그래서 (1) 칼럼 페이지에서 queryData를 읽고 (2) 그 값으로 API를 호출해
돌려받은 HTML 조각을 파싱한다. 페이지 ID를 코드에 박지 않으므로 ID가 바뀌어도 따라간다.

수집 칼럼:
- 政策发布  /zwgk/zcfb/       商务部公告, 수출통제·반덤핑·반제재 결정 등
- 新闻发言人谈话 /xwfb/xwfyrth/  대변인 문답(수출통제·제재에 대한 입장 발표가 자주 올라옴)

구조가 바뀌어 파싱이 0건이면 예외를 던진다(조용히 알림이 끊기지 않게).
"""
import html
import json
import re
import time
import urllib.parse
import urllib.request

BASE = "https://www.mofcom.gov.cn"
API = BASE + "/api-gateway/jpaas-publish-server/front/page/build/unit"
UA = "Mozilla/5.0 (notice-watcher)"

COLUMNS = [
    ("/zwgk/zcfb/index.html", "政策发布"),
    ("/xwfb/xwfyrth/index.html", "新闻发言人谈话"),
]


def _get(url, tries=3):
    last = None
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        except Exception as e:  # 해외 IP 지연/일시 차단 대비 재시도
            last = e
            time.sleep(2 * (n + 1))
    raise last


def _attr(tag, name):
    m = re.search(rf'\b{name}="([^"]*)"', tag)
    return html.unescape(m.group(1)) if m else None


def _column(path, label):
    page = _get(BASE + path)
    m = re.search(r'queryData="(\{[^"]*\})"', page)
    if not m:
        raise RuntimeError(f"mofcom {label}: queryData not found (site structure changed?)")
    query = json.loads(m.group(1).replace("'", '"'))
    frag = json.loads(_get(API + "?" + urllib.parse.urlencode(query)))["data"]["html"]

    items = []
    for li in re.findall(r"<li>(.*?)</li>", frag, re.S):
        a = re.search(r"<a\b[^>]*>", li)
        d = re.search(r"\[(\d{4}-\d{2}-\d{2})\]", li)
        if not (a and d):
            continue
        href, title = _attr(a.group(0), "href"), _attr(a.group(0), "title")
        art = re.search(r"art_([0-9a-f]+)\.html", href or "")
        if not (href and title and art):
            continue
        items.append(
            {
                "id": f"cn:{art.group(1)}",
                "source": "China MOFCOM",
                "title": re.sub(r"\s+", " ", title).strip(),
                "type": label,
                "date": d.group(1),
                "url": urllib.parse.urljoin(BASE, href),
                "summary": "",
            }
        )
    if not items:
        raise RuntimeError(f"mofcom {label}: no items parsed (site structure changed?)")
    return items


def fetch():
    items, seen = [], set()
    for path, label in COLUMNS:
        for it in _column(path, label):
            if it["id"] not in seen:  # 같은 글이 두 칼럼에 나올 수 있음
                seen.add(it["id"])
                items.append(it)
    return items
