#!/usr/bin/env python3
"""동행복권 '당첨 판매점 조회'에서 로또 1등 배출 판매점을 모아 src/shops.json에 저장한다.

이미 받은 회차는 건너뛰고, 새 회차만 받는다. 중간에 접속이 끊기면 받은 데까지 저장한다.
"""
import json, os, sys, time, urllib.request, datetime as dt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "shops.json")
API = "https://www.dhlottery.co.kr/wnprchsplcsrch/selectLtWnShp.do?srchWnShpRnk=1&srchLtEpsd={}&srchShpLctn="
FIRST = dt.date(2002, 12, 7)


def fetch(n):
    req = urllib.request.Request(API.format(n), headers={
        "User-Agent": "Mozilla/5.0 (luckyball site updater)",
        "Referer": "https://www.dhlottery.co.kr/wnprchsplcsrch/home",
        "X-Requested-With": "XMLHttpRequest", "Accept": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))["data"]["list"]
        except Exception as e:
            last = e
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(last)


def main():
    db = json.load(open(OUT)) if os.path.exists(OUT) else {"done": 0, "shops": {}, "wins": []}
    latest = (dt.date.today() - FIRST).days // 7 + 1
    if dt.datetime.utcnow().weekday() == 5 and dt.datetime.utcnow().hour < 12:
        latest -= 1
    start = db["done"] + 1
    for n in range(start, latest + 1):
        try:
            lst = fetch(n)
        except Exception as e:
            print(f"{n}회에서 멈춤: {e}")
            break
        for x in lst:
            sid = str(x["ltShpId"])
            db["shops"][sid] = {"name": x["shpNm"], "addr": (x.get("shpAddr") or "").strip(),
                                "region": x.get("region") or "", "lat": x.get("shpLat"),
                                "lng": x.get("shpLot"), "status": x.get("status") or ""}
            db["wins"].append([n, sid, x.get("atmtPsvYnTxt") or ""])
        db["done"] = n
        time.sleep(0.3)
    json.dump(db, open(OUT, "w", newline="\n"), ensure_ascii=False, separators=(",", ":"))
    print(f"{db['done']}회까지, 판매점 {len(db['shops'])}곳, 1등 기록 {len(db['wins'])}건")


if __name__ == "__main__":
    main()
