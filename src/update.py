#!/usr/bin/env python3
"""동행복권 공식 결과에서 로또 회차 데이터를 받아 src/draws.json을 채운다.

처음 실행하면 1회부터 전부 받고, 그다음부터는 새 회차만 받는다.
받은 데이터가 이상하면 오류로 끝나서 사이트를 망가뜨리지 않는다.
"""
import datetime as dt
import json
import os
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
API = "https://www.dhlottery.co.kr/lt645/selectPstLt645InfoNew.do?srchDir=center&srchLtEpsd={}"
FIRST = dt.date(2002, 12, 7)
DRAWS = os.path.join(SRC, "draws.json")


def fetch(epsd):
    req = urllib.request.Request(
        API.format(max(1, epsd)),
        headers={
            "User-Agent": "Mozilla/5.0 (luckyball site updater)",
            "Referer": "https://www.dhlottery.co.kr/lt645/result",
            "Accept": "application/json",
        },
    )
    last = None
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))["data"]["list"]
        except Exception as e:
            last = e
            time.sleep(5 * (attempt + 1))
    raise SystemExit(f"동행복권 응답을 받지 못했습니다: {last}")


def convert(it):
    n = it["ltEpsd"]
    w = [it[f"tm{i}WnNo"] for i in range(1, 7)]
    b = it["bnsWnNo"]
    nums = w + [b]
    if sorted(w) != w or len(set(nums)) != 7 or not all(1 <= x <= 45 for x in nums):
        raise SystemExit(f"{n}회 번호가 이상합니다: {nums}")
    want = (FIRST + dt.timedelta(weeks=n - 1)).strftime("%Y%m%d")
    if it.get("ltRflYmd") and it["ltRflYmd"] != want:
        raise SystemExit(f"{n}회 추첨일이 예상({want})과 다릅니다: {it['ltRflYmd']}")
    return {
        "n": n,
        "d": want,
        "w": w,
        "b": b,
        "r": [[it.get(f"rnk{k}WnNope") or 0, it.get(f"rnk{k}WnAmt") or 0] for k in range(1, 6)],
        "s": it.get("wholEpsdSumNtslAmt") or 0,
    }


def main():
    draws = json.load(open(DRAWS)) if os.path.exists(DRAWS) else []
    have = len(draws)
    # 오늘 날짜로 최신 회차를 어림한 뒤, 그 근처를 받아 실제 최신 회차를 찾는다
    guess = (dt.date.today() - FIRST).days // 7 + 1
    first = fetch(guess) + fetch(have + 1)
    latest = max(it["ltEpsd"] for it in first)
    got = {it["ltEpsd"]: it for it in first}
    e = latest
    while any(n not in got for n in range(have + 1, latest + 1)):
        for it in fetch(e):
            got[it["ltEpsd"]] = it
        e -= 8
        time.sleep(1)
        if e < -10:
            break
    new = [convert(got[n]) for n in range(have + 1, latest + 1)]
    if not new:
        print(f"새 회차 없음 (현재 {have}회까지)")
        return
    draws += new
    json.dump(draws, open(DRAWS, "w", newline="\n"), ensure_ascii=False, separators=(",", ":"))
    print(f"{have + 1}~{latest}회 추가 완료")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", newline="\n") as f:
            f.write(f"latest={latest}\nchanged=1\n")


if __name__ == "__main__":
    main()
