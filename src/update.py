#!/usr/bin/env python3
"""동행복권 공식 결과에서 새 로또 회차를 받아 src/enc.txt, src/prize.json을 갱신하고 index.html을 다시 만든다.

변경이 없으면 아무 것도 바꾸지 않는다. 받은 데이터가 이상하면 오류로 끝나서 사이트를 망가뜨리지 않는다.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
A = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
API = "https://www.dhlottery.co.kr/lt645/selectPstLt645InfoNew.do?srchDir=center&srchLtEpsd={}"
FIRST = dt.date(2002, 12, 7)


def fetch(epsd):
    req = urllib.request.Request(
        API.format(epsd),
        headers={
            "User-Agent": "Mozilla/5.0 (luckyball site updater)",
            "Referer": "https://www.dhlottery.co.kr/lt645/result",
            "Accept": "application/json",
        },
    )
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read().decode("utf-8")
            return json.loads(body)["data"]["list"]
        except Exception as e:  # 네트워크 오류나 JSON 아님
            last = e
            time.sleep(5 * (attempt + 1))
    raise SystemExit(f"동행복권 응답을 받지 못했습니다: {last}")


def main():
    enc_p = os.path.join(SRC, "enc.txt")
    prize_p = os.path.join(SRC, "prize.json")
    enc = open(enc_p).read().strip()
    have = len(enc) // 7
    prize = json.load(open(prize_p))

    items = {it["ltEpsd"]: it for it in fetch(have + 1)}
    new = []
    n = have + 1
    while n in items:
        it = items[n]
        w = [it[f"tm{i}WnNo"] for i in range(1, 7)]
        b = it["bnsWnNo"]
        nums = w + [b]
        if sorted(w) != w or len(set(nums)) != 7 or not all(1 <= x <= 45 for x in nums):
            raise SystemExit(f"{n}회 번호가 이상합니다: {nums}")
        want = FIRST + dt.timedelta(weeks=n - 1)
        if it.get("ltRflYmd") and it["ltRflYmd"] != want.strftime("%Y%m%d"):
            raise SystemExit(f"{n}회 추첨일이 예상({want})과 다릅니다: {it['ltRflYmd']}")
        new.append(nums)
        prize.append([n, it["rnk1WnNope"], it["rnk1WnAmt"]])
        n += 1

    if not new:
        print(f"새 회차 없음 (현재 {have}회까지)")
        return

    enc += "".join(A[x] for nums in new for x in nums)
    prize = sorted({p[0]: p for p in prize}.values())[-20:]
    open(enc_p, "w").write(enc)
    open(prize_p, "w").write(json.dumps(prize, separators=(",", ":")))

    tpl = open(os.path.join(SRC, "template.html")).read()
    html = tpl.replace("__ENC__", enc).replace("__PRIZE__", json.dumps(prize, separators=(",", ":")))
    open(os.path.join(ROOT, "index.html"), "w").write(html)
    print(f"{have + 1}~{n - 1}회 추가 완료")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"latest={n - 1}\n")


if __name__ == "__main__":
    main()
