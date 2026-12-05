"""미국 상무부 산하 기관 공고를 Federal Register 공개 API로 수집한다."""
import json
import urllib.parse
import urllib.request

API = "https://www.federalregister.gov/api/v1/documents.json"
FIELDS = ["document_number", "title", "type", "publication_date", "html_url", "abstract", "agency_names"]

# 감시할 기관(slug). ITA(international-trade-administration)는 반덤핑/상계관세
# 공고가 매우 많아 기본값에서 제외했다. 필요하면 추가한다.
AGENCIES = ["industry-and-security-bureau"]


def fetch(per_page=50, agencies=AGENCIES):
    params = [("conditions[agencies][]", a) for a in agencies]
    params += [("fields[]", f) for f in FIELDS]
    params += [("order", "newest"), ("per_page", str(per_page))]
    url = f"{API}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "notice-watcher/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    return [
        {
            "id": f"us:{d['document_number']}",
            "source": "US Commerce (BIS)",
            "title": d["title"],
            "type": d["type"],
            "date": d["publication_date"],
            "url": d["html_url"],
            "summary": d.get("abstract") or "",
        }
        for d in data["results"]
    ]
