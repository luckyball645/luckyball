#!/usr/bin/env python3
"""동행복권 공식 스피또 발행내역 API에서 스피또 2000·1000·500 현황을 받아 src/speetto.json에 저장.

동행복권 접속 예절: 요청 간격 최소 3.5초 이상 유지.
"""
import datetime as dt
import http.cookiejar
import json
import os
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(SRC, "speetto.json")
BASE = "https://www.dhlottery.co.kr"
TYPES = [("SP2000", "st2000"), ("SP1000", "st1000"), ("SP500", "st500")]


def fetch_all():
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [
        ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"),
        ("Accept-Language", "ko-KR,ko;q=0.9"),
    ]
    # 세션 쿠키 확보 (1회)
    opener.open(f"{BASE}/st/pblcnDsctn?stGmTypeCd=st2000", timeout=20).read()

    items = {}
    rnk_dates = []
    for code, slug in TYPES:
        time.sleep(3.5)
        q = urllib.parse.urlencode({
            "gdsType": code,
            "gdsPrice": "",
            "gdsStatus": "",
            "pageNum": 1,
            "recordCountPerPage": 20,
        })
        req = urllib.request.Request(
            f"{BASE}/st/selectPblcnDsctn.do?{q}",
            headers={
                "Referer": f"{BASE}/st/pblcnDsctn?stGmTypeCd={slug}",
                "Accept": "application/json, text/javascript, */*; q=0.01",
                "X-Requested-With": "XMLHttpRequest",
            },
        )
        raw = opener.open(req, timeout=20).read().decode("utf-8")
        obj = json.loads(raw)
        data = obj.get("data") or {}
        lst = data.get("list") or []
        if data.get("stRnkDate"):
            rnk_dates = data["stRnkDate"]
        print(f"  {code}: {len(lst)}건 (total={data.get('total')})")
        items[code] = lst

    total_got = sum(len(v) for v in items.values())
    if total_got < 3:
        raise SystemExit(f"스피또 데이터가 너무 적어 저장하지 않음 ({total_got}건)")

    # 기준일 맵핑
    date_map = {}
    for d in rnk_dates:
        key = f"{d.get('stGmTypeCd')}:{d.get('ltEpsd')}:{d.get('wnSqNo')}"
        date_map[key] = d.get("stRnkBaseDt") or d.get("baseDt") or d.get("crtrYmd") or str(d)

    out = {
        "updated": dt.date.today().isoformat(),
        "items": items,
        "rnkDates": rnk_dates,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
    print(f"저장 완료: {OUT} (총 {total_got}건)")


if __name__ == "__main__":
    fetch_all()
