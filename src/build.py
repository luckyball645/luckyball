#!/usr/bin/env python3
"""src/draws.json으로 사이트 전체 페이지를 만든다.

index.html, draw/(회차별), stats/(통계), 소개·개인정보·문의, sitemap.xml.
당첨 확률을 높여 준다는 표현은 절대 쓰지 않는다.
"""
import datetime as dt
import html
import json
import os
from math import comb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
SITE = "https://luckyball645.com"
A = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
NAVER = '<meta name="naver-site-verification" content="0d904a69c90e1ae6cebe5a46494e1b781f6d8ecc" />'

D = json.load(open(os.path.join(SRC, "draws.json"), encoding="utf-8"))
SHP = os.path.join(SRC, "shops.json")
SH = json.load(open(SHP, encoding="utf-8")) if os.path.exists(SHP) else {"done": 0, "shops": {}, "wins": []}
SPP = os.path.join(SRC, "speetto.json")
SP = json.load(open(SPP, encoding="utf-8")) if os.path.exists(SPP) else {"updated": "", "items": {}, "rnkDates": []}
if len(SH["wins"]) < 100:  # 자료가 아직 없으면 명당 페이지는 만들지 않는다
    SH = {"done": 0, "shops": {}, "wins": []}
WINS_BY_DRAW = {}
for _n, _sid, _am in SH["wins"]:
    WINS_BY_DRAW.setdefault(_n, []).append((_sid, _am))
LAST = D[-1]
N = len(D)
urls = []


def esc(s):
    return html.escape(str(s), quote=True)


def won(x):
    return f"{x:,}원"


def eok(x):
    if x >= 1e8:
        return f"{x / 1e8:,.1f}억 원"
    if x >= 1e4:
        return f"{x / 1e4:,.0f}만 원"
    return won(x)


def date(d, dot=True):
    return f"{d[:4]}.{d[4:6]}.{d[6:]}" if dot else f"{d[:4]}년 {int(d[4:6])}월 {int(d[6:])}일"


def cls(n):
    return "y" if n <= 10 else "bl" if n <= 20 else "r" if n <= 30 else "g" if n <= 40 else "gr"


def ball(n, small=False):
    return f'<span class="b {cls(n)}{" s" if small else ""}">{n}</span>'


def balls(d, small=False):
    return '<span class="bs">' + "".join(ball(x, small) for x in d["w"]) + '<i>+</i>' + ball(d["b"], small) + "</span>"


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#f6f5f2,#101218);--panel:light-dark(#fff,#181c26);--ink:light-dark(#141824,#f3f5fa);--mute:light-dark(#5c6375,#9fa8bd);--line:light-dark(#e4e2dc,#2a3040);--chip:light-dark(#f1efe9,#232838);--navy:#111b48;--acc:#d8232a}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:16px/1.7 "Noto Sans KR",system-ui,sans-serif;overflow-x:clip}
a{color:inherit}
header{position:sticky;top:0;z-index:40;background:rgba(17,27,72,.94);backdrop-filter:blur(12px);color:#fff;border-bottom:1px solid rgba(255,255,255,.08)}
.in{max-width:960px;margin:0 auto;padding:0 max(4vw,16px)}
.nav{display:flex;gap:6px 14px;align-items:center;flex-wrap:wrap;padding-block:14px}
.nav a{color:#fff;text-decoration:none;font-weight:700;padding:6px 10px;border-radius:999px;transition:background .15s,color .15s}.nav a:hover{background:rgba(255,255,255,.14)}
.nav a.on{background:rgba(255,210,63,.2);color:#ffd23f}
.theme-btn{cursor:pointer;display:inline-flex;align-items:center;gap:5px;min-height:34px;padding:0 12px;border-radius:999px;border:1px solid rgba(255,255,255,.22);background:rgba(255,255,255,.08);color:#fff;font:inherit;font-size:13px;font-weight:700}
.theme-btn:hover{background:rgba(255,255,255,.18)}
.brand{font-family:"Black Han Sans",sans-serif;font-size:26px;font-weight:400!important;margin-right:auto;display:flex;align-items:center;gap:8px;padding-left:0!important}
.brand i{width:24px;height:24px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#fff 0 18%,#fbc400 19%)}
.crumb{display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:13.5px;color:var(--mute);margin:18px 0 4px}
.crumb a{text-decoration:none}.crumb a:hover{color:var(--acc);text-decoration:underline}
h1,h2{font-family:"Black Han Sans","Noto Sans KR",sans-serif;font-weight:400;line-height:1.15;word-break:keep-all}
h1{font-size:clamp(30px,5vw,44px);margin:10px 0 8px}h2{font-size:24px;margin:36px 0 10px}
main{padding-bottom:56px}.mute{color:var(--mute)}.small{font-size:14px}
.box{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px 20px;margin:16px 0}
.bs{display:inline-flex;gap:6px;align-items:center;flex-wrap:wrap}.bs i{font-style:normal;color:var(--mute);font-weight:900}
.b{display:inline-grid;place-items:center;width:48px;height:48px;border-radius:50%;color:#fff;font-weight:900;font-size:19px;text-shadow:0 1px 3px rgba(0,0,0,.55),0 0 2px rgba(0,0,0,.35);background:radial-gradient(circle at 30% 25%,rgba(255,255,255,.75) 0 7%,transparent 8%),var(--c);box-shadow:inset 0 -3px 6px rgba(0,0,0,.2)}
.b.s{width:30px;height:30px;font-size:13px}
/* 동행복권 로또 6/45 공식 공 색상 */
.y{--c:#fbc400}.bl{--c:#69c8f2}.r{--c:#ff7272}.g{--c:#aaaaaa}.gr{--c:#b0d840}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:15px}
th,td{padding:10px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
th{color:var(--mute);font-weight:500;font-size:14px}td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
tbody tr:hover{background:light-dark(rgba(17,27,72,.025),rgba(255,255,255,.03))}
.bar{height:12px;background:var(--chip);border-radius:6px;overflow:hidden;min-width:60px}.bar i{display:block;height:100%;background:light-dark(#162463,#60a5fa);border-radius:6px}
.bar.t i{background:#ffb400}
.pn{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;margin:28px 0}
.btn{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:12px;background:var(--chip);text-decoration:none;font-weight:700}
.btn.p{background:#ffd23f;color:#3a0a0d}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.facts div{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:12px 14px}
.facts b{display:block;font-family:"Black Han Sans",sans-serif;font-weight:400;font-size:24px}
.facts span{font-size:14px;color:var(--mute)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
.cards a{display:block;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:16px 18px;text-decoration:none;box-shadow:light-dark(0 1px 4px rgba(17,27,72,.05),none);transition:transform .15s,border-color .15s,box-shadow .15s}
.cards a:hover{transform:translateY(-2px);border-color:light-dark(#162463,#60a5fa);box-shadow:light-dark(0 8px 20px rgba(17,27,72,.08),none)}
.cards a b{display:block;font-size:18px}.cards a span{color:var(--mute);font-size:14px}
.faq-list{display:grid;gap:10px;margin-top:12px}
.faq-item{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.faq-item summary{font-weight:700;font-size:15.5px;cursor:pointer;list-style:none;display:flex;justify-content:space-between;align-items:center;gap:10px}
.faq-item summary::-webkit-details-marker{display:none}
.faq-item summary::after{content:"+";font-size:18px;font-weight:700;color:var(--mute);flex:none}
.faq-item[open] summary::after{content:"−";color:var(--acc)}
.faq-item p{margin:10px 0 0;font-size:14.5px;color:var(--mute);line-height:1.65}
.sp-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px;margin:16px 0}
.sp-card{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px 20px;display:flex;flex-direction:column;gap:8px}
.sp-top{display:flex;align-items:center;justify-content:space-between;gap:8px}
.sp-badge{font-size:12.5px;font-weight:700;padding:3px 10px;border-radius:999px;background:var(--chip);color:var(--mute)}
.sp-badge.live{background:#e6f6f4;color:#0f766e}
:root[data-theme=dark] .sp-badge.live{background:#132c29;color:#2dd4bf}
.sp-card h3{margin:2px 0 0;font-size:21px;font-family:"Black Han Sans","Noto Sans KR",sans-serif;font-weight:400}
.sp-meter{display:flex;align-items:center;gap:10px;font-size:14px}
.sp-meter .bar{flex:1;height:10px}
.sp-kv{display:flex;justify-content:space-between;font-size:14.5px;border-top:1px solid var(--line);padding-top:7px}
.sp-kv span{color:var(--mute)}.sp-kv b{font-variant-numeric:tabular-nums}
.ad-slot{margin:24px 0;padding:12px;border-radius:14px;background:var(--panel);border:1px solid var(--line);text-align:center}
.ad-slot:empty{display:none!important}
.warn{background:#111b48;color:#e9e2d7;border:1px solid rgba(255,255,255,.1);border-radius:16px;padding:16px 20px;margin-top:32px;font-size:15px}
footer{background:#0f0d0b;color:#a79e92;font-size:14px;padding:24px 0}footer a{color:#a79e92}
@media(max-width:600px){.nav{gap:4px 8px;padding-block:10px}.nav a:not(.brand){font-size:13.5px;padding:5px 9px;white-space:nowrap}.b{width:40px;height:40px;font-size:16px}.b.s{width:26px;height:26px;font-size:11px}table{font-size:14px}}
"""


def faq_html(items):
    return (
        "<h2>자주 묻는 질문</h2><div class='faq-list'>"
        + "".join(f"<details class='faq-item'{' open' if i == 0 else ''}><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for i, (q, a) in enumerate(items))
        + "</div>"
    )


def build_crumbs(path, url, title, h1):
    crumbs = [{"@type": "ListItem", "position": 1, "name": "럭키볼", "item": SITE + "/"}]
    leaf = h1 or title.split(" | ")[0]
    if path.startswith("draw/"):
        crumbs.append({"@type": "ListItem", "position": 2, "name": "회차별 당첨번호", "item": SITE + "/draw/"})
        if path != "draw/index.html":
            crumbs.append({"@type": "ListItem", "position": 3, "name": leaf, "item": url})
    elif path.startswith("stats/"):
        crumbs.append({"@type": "ListItem", "position": 2, "name": "로또 통계", "item": SITE + "/stats/"})
        if path != "stats/index.html":
            crumbs.append({"@type": "ListItem", "position": 3, "name": leaf, "item": url})
    elif path.startswith("store/"):
        crumbs.append({"@type": "ListItem", "position": 2, "name": "로또 명당", "item": SITE + "/store/"})
        parts = path.split("/")
        if len(parts) == 3:
            sd_slug = parts[1]
            sd_nm = next((a for a, b, _ in SIDO if b == sd_slug), sd_slug)
            crumbs.append({"@type": "ListItem", "position": 3, "name": f"{sd_nm} 로또 명당", "item": f"{SITE}/store/{sd_slug}.html"})
            crumbs.append({"@type": "ListItem", "position": 4, "name": leaf, "item": url})
        elif path != "store/index.html":
            crumbs.append({"@type": "ListItem", "position": 3, "name": leaf, "item": url})
    elif path.startswith("speetto/"):
        crumbs.append({"@type": "ListItem", "position": 2, "name": "스피또 현황", "item": SITE + "/speetto/"})
        if path != "speetto/index.html":
            crumbs.append({"@type": "ListItem", "position": 3, "name": leaf, "item": url})
    else:
        crumbs.append({"@type": "ListItem", "position": 2, "name": leaf, "item": url})
    return crumbs


def crumb_html(crumbs):
    parts = []
    last_i = len(crumbs) - 1
    for i, c in enumerate(crumbs):
        nm = esc(c["name"])
        if i < last_i:
            parts.append(f'<a href="{esc(c["item"])}">{nm}</a>')
        else:
            parts.append(f'<span>{nm}</span>')
    return '<nav class="crumb" aria-label="현재 위치">' + ' › '.join(parts) + '</nav>'


def build_ld(crumbs, faq=None):
    blocks = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs}]
    if faq:
        blocks.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    return "".join(f'\n<script type="application/ld+json">{json.dumps(b, ensure_ascii=False, separators=(",", ":"))}</script>' for b in blocks)


def page(path, title, desc, body, h1=None, prio="0.5", faq=None):
    depth = path.count("/")
    up = "../" * depth
    url = SITE + "/" + (path[:-10] if path.endswith("index.html") else path)
    urls.append((url, prio))
    crumbs = build_crumbs(path, url, title, h1)
    ld = build_ld(crumbs, faq)
    on_cls = lambda p: ' class="on"' if path.startswith(p) else ""
    out = f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">{NAVER}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}"><meta property="og:type" content="website"><meta property="og:site_name" content="럭키볼">{ld}
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Black+Han+Sans&family=Noto+Sans+KR:wght@400;500;700;900&display=swap" rel="stylesheet">
{'' if path.startswith(('draw/','store/')) else '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1072332630095582" crossorigin="anonymous"></script>'}
<style>{CSS}</style></head><body>
<header><div class="in nav"><a class="brand" href="{up or './'}"><i></i>럭키볼</a><a href="{up}">번호 뽑기</a><a href="{up}draw/"{on_cls("draw/")}>회차별 당첨번호</a><a href="{up}stats/"{on_cls("stats/")}>통계</a><a href="{up}store/"{on_cls("store/")}>로또 명당</a><a href="{up}speetto/"{on_cls("speetto/")}>스피또 현황</a><a href="{up}play/"{on_cls("play/")}>돌림판</a><a href="{up}guide/"{on_cls("guide/")}>안내 글</a><button class="theme-btn" id="themeBtn" type="button" aria-label="화면 테마 바꾸기">테마</button></div></header>
<main class="in">
{crumb_html(crumbs)}
{f'<h1>{esc(h1)}</h1>' if h1 else ''}
{body}
<div class="ad-slot" data-slot="lb-sub-mid" aria-label="광고 영역"></div>
{faq_html(faq) if faq else ''}
<div class="warn">{"이 페이지는 동행복권 공식 발행내역을 바탕으로 한 참고용 현황 정리이며, 복권 구매를 권유하거나 당첨을 예측하지 않습니다." if path.startswith("speetto/") else "로또 6/45의 모든 번호 조합은 1등 확률이 8,145,060분의 1로 똑같습니다. 과거 기록과 통계는 다음 추첨을 예측하지 못합니다."} 복권은 만 19세 이상, 여윳돈으로 즐기세요. 도박 문제 상담: 한국도박문제예방치유원 1336 (24시간, 무료)</div>
</main>
<footer><div class="in"><p><a href="{up}about.html">소개</a> · <a href="{up}privacy.html">개인정보처리방침</a> · <a href="{up}terms.html">이용약관</a> · <a href="{up}contact.html">문의</a> · <a href="{up}draw/">회차별 당첨번호</a> · <a href="{up}stats/">통계</a> · <a href="{up}store/">로또 명당</a> · <a href="{up}speetto/">스피또 현황</a></p><p>당첨번호 출처: 동행복권 공식 추첨 결과 (1회~{N}회, {date(LAST['d'])} 추첨까지). 럭키볼은 동행복권과 관련 없는 개인 운영 정보 사이트입니다.</p></div></footer>
<script>{{const r=document.documentElement,b=document.getElementById('themeBtn'),a=t=>{{if(t)r.dataset.theme=t;else delete r.dataset.theme;const d=t==='dark'||(!t&&matchMedia('(prefers-color-scheme:dark)').matches);if(b)b.textContent=d?'☀ 밝게':'☾ 어둡게'}};try{{a(localStorage.getItem('lb-theme'))}}catch(e){{a(null)}}if(b)b.onclick=()=>{{const d=r.dataset.theme==='dark'||(!r.dataset.theme&&matchMedia('(prefers-color-scheme:dark)').matches),n=d?'light':'dark';try{{localStorage.setItem('lb-theme',n)}}catch(e){{}}a(n)}}}}</script>
</body></html>
"""
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full) or ROOT, exist_ok=True)
    open(full, "w", encoding="utf-8").write(out)


# ---------- 공통 계산 ----------
def counts(rows, bonus=False):
    c = [0] * 46
    for d in rows:
        for x in d["w"]:
            c[x] += 1
        if bonus:
            c[d["b"]] += 1
    return c


cum = [[0] * 46]  # cum[i][x] = 1~i회까지 x 출현 수
for d in D:
    row = cum[-1][:]
    for x in d["w"]:
        row[x] += 1
    cum.append(row)

SECT = [(1, 10), (11, 20), (21, 30), (31, 40), (41, 45)]
RANKS = ["1등", "2등", "3등", "4등", "5등"]
COND = ["6개 번호 일치", "5개 + 보너스 번호 일치", "5개 번호 일치", "4개 번호 일치", "3개 번호 일치"]


# ---------- 판매점 공통 ----------
SIDO = [("서울", "seoul", "서울특별시"), ("부산", "busan", "부산광역시"), ("대구", "daegu", "대구광역시"), ("인천", "incheon", "인천광역시"),
        ("광주", "gwangju", "광주광역시"), ("대전", "daejeon", "대전광역시"), ("울산", "ulsan", "울산광역시"), ("세종", "sejong", "세종특별자치시"),
        ("경기", "gyeonggi", "경기도"), ("강원", "gangwon", "강원특별자치도"), ("충북", "chungbuk", "충청북도"), ("충남", "chungnam", "충청남도"),
        ("전북", "jeonbuk", "전북특별자치도"), ("전남", "jeonnam", "전라남도"), ("경북", "gyeongbuk", "경상북도"), ("경남", "gyeongnam", "경상남도"),
        ("제주", "jeju", "제주특별자치도")]
SIDO_ALIAS = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천", "광주광역시": "광주", "대전광역시": "대전",
              "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기", "강원도": "강원", "강원특별자치도": "강원", "충청북도": "충북",
              "충청남도": "충남", "전라북도": "전북", "전북특별자치도": "전북", "전라남도": "전남", "경상북도": "경북", "경상남도": "경남",
              "제주도": "제주", "제주특별자치도": "제주"}
SIDO_SLUG = {a: b for a, b, c in SIDO}
SIDO_FULL = {a: c for a, b, c in SIDO}


def area(addr):
    """주소에서 (시도 약칭, 시군구) 를 뽑는다. 인터넷 판매는 ('인터넷', '')."""
    t = addr.replace(",", " ").split()
    if not t or "dhlottery" in addr or "동행복권" in t[0]:
        return ("인터넷", "")
    if t[0] == "전남광주":  # 2026년 통합 뒤 주소: 구는 옛 광주, 시·군은 옛 전남으로 나눈다
        sg0 = t[1] if len(t) > 1 else ""
        t = ["광주" if sg0.endswith("구") else "전남"] + t[1:]
    sd = SIDO_ALIAS.get(t[0], t[0])
    if sd not in SIDO_SLUG:
        return (None, None)
    if sd == "세종":
        return (sd, "세종시")
    sg = t[1] if len(t) > 1 else ""
    if not sg.endswith(("시", "군", "구")):
        return (sd, None)
    return (sd, sg)


SHOP = {}  # sid -> dict(name, addr, sd, sg, wins=[(n, 자동/수동)])
for _sid, _s in SH["shops"].items():
    _sd, _sg = area(_s["addr"])
    _approx = False
    if _sd is None and _s.get("area"):  # 상세주소만 공개된 판매점: 가장 가까운 판매점의 지역(좌표 기준)
        _sd, _sg = area(" ".join(_s["area"]))
        _approx = True
    SHOP[_sid] = dict(_s, sd=_sd, sg=_sg, approx=_approx, wins=[])
for _n, _sid, _am in SH["wins"]:
    if _sid in SHOP:
        SHOP[_sid]["wins"].append((_n, _am))


def disp_addr(s):
    """전남광주 통합 주소는 옛 광주(구)·전남(시·군)으로 나눠 표시한다."""
    a = (s.get("addr") or "").strip()
    if a.startswith("전남광주 ") and s.get("sd") in ("광주", "전남"):
        a = s["sd"] + a[len("전남광주"):]
    return a


def shop_addr(s):
    """화면에 보여줄 주소. 상세주소만 공개된 곳은 좌표로 정한 지역을 앞에 붙인다."""
    a = disp_addr(s)
    if s.get("approx"):
        base = f"{s['sd']} {s['sg']} 부근" if s["sg"] else f"{s['sd']} 부근"
        return f"{base} · {a}" if a else f"{base} (상세 주소 미공개)"
    return a or "주소 미공개"


def shop_map(s):
    if s["sd"] == "인터넷" or s.get("approx") or not (s.get("addr") or "").strip():
        return ""
    return f" · <a href='https://map.naver.com/p/search/{quote(disp_addr(s))}' rel='nofollow noopener' target='_blank'>지도</a>"


def shop_href(s, up):
    if s["sd"] in SIDO_SLUG and s["sg"]:
        return f"{up}store/{SIDO_SLUG[s['sd']]}/{s['sg']}.html"
    return None


def shop_sec(n):
    lst = WINS_BY_DRAW.get(n)
    if not lst:
        return ""
    rows = ""
    for sid, am in lst:
        s = SHOP.get(sid)
        if not s:
            continue
        h = shop_href(s, "../")
        nm = f"<a href='{h}'>{esc(s['name'])}</a>" if h else esc(s["name"])
        st = "" if s.get("status") in ("정상", "", None) else f" <span class='small' style='color:var(--acc)'>({esc(s['status'])})</span>"
        rows += f"<tr><td><b>{nm}</b>{st}<br><span class='small mute'>{esc(shop_addr(s))}</span></td><td>{esc(am)}</td><td class='num'>{len(s['wins'])}번</td></tr>"
    return f"""<h2>제{n}회 1등 배출 판매점</h2>
<div class="box scroll"><table><thead><tr><th>판매점 · 주소</th><th>구매 방식</th><th class="num">역대 1등</th></tr></thead><tbody>{rows}</tbody></table>
<p class="small mute" style="margin:10px 0 0">출처: 동행복권 당첨 판매점 조회. 판매점이 이전·폐업했을 수 있어요.</p></div>"""


# ---------- 회차별 페이지 ----------
for i, d in enumerate(D):
    n = d["n"]
    w, b = d["w"], d["b"]
    ds = date(d["d"])
    r1 = d["r"][0]
    rows = "".join(
        f"<tr><td><b>{RANKS[k]}</b></td><td>{COND[k]}</td><td class='num'>{(f'{p[0]:,}명' if p[0] else '없음 (이월)') if k == 0 or p[0] else '-'}</td><td class='num'>{won(p[1]) if p[1] else '-'}</td></tr>"
        for k, p in enumerate(d["r"])
    )
    odd = sum(x % 2 for x in w)
    sec = [sum(a <= x <= z for x in w) for a, z in SECT]
    cons = [f"{x}-{x + 1}" for x in w if x + 1 in w]
    prev = D[i - 1] if i else None
    carry = sorted(set(w) & set(prev["w"])) if prev else []
    cumrow = cum[n]
    facts = f"""<div class="facts">
<div><span>번호 합계</span><b>{sum(w)}</b></div>
<div><span>홀수 : 짝수</span><b>{odd} : {6 - odd}</b></div>
<div><span>연속 번호</span><b>{', '.join(cons) if cons else '없음'}</b></div>
<div><span>지난 회차와 겹친 번호</span><b>{', '.join(map(str, carry)) if carry else '없음'}</b></div>
</div>"""
    sec_t = " · ".join(f"{a}~{z}: {c}개" for (a, z), c in zip(SECT, sec))
    cum_t = "".join(f"<tr><td>{ball(x, True)}</td><td class='num'>{cumrow[x]}회</td></tr>" for x in w)
    nav = '<div class="pn">'
    nav += f'<a class="btn" href="{n - 1}.html">← 제{n - 1}회</a>' if n > 1 else "<span></span>"
    nav += f'<a class="btn" href="{n + 1}.html">제{n + 1}회 →</a>' if i + 1 < N else '<a class="btn p" href="../">다음 회차 번호 재미로 뽑아보기</a>'
    nav += "</div>"
    winners = f"1등 당첨자는 {r1[0]:,}명으로 1인당 {won(r1[1])}({eok(r1[1])})을 받았습니다." if r1[0] else "1등 당첨자가 없어 당첨금이 다음 회차로 이월되었습니다."
    body = f"""<p class="mute">{date(d['d'], False)} (토) 추첨</p>
<div class="box">{balls(d)}</div>
<p>로또 6/45 제{n}회 당첨번호는 <b>{', '.join(map(str, w))}</b>, 보너스 번호는 <b>{b}</b>입니다. {winners}</p>
<h2>등수별 당첨 결과</h2>
<div class="box scroll"><table><thead><tr><th>등수</th><th>당첨 조건</th><th class="num">당첨자 수</th><th class="num">1인당 당첨금</th></tr></thead><tbody>{rows}</tbody></table>
{f'<p class="small mute" style="margin:10px 0 0">이 회차 총 판매금액: {won(d["s"])} ({eok(d["s"])})</p>' if d["s"] else ''}</div>
<h2>제{n}회 번호 살펴보기</h2>
{facts}
<p class="small mute">번호대별 개수: {sec_t}</p>
<h2>이 번호들이 1회부터 {n}회까지 나온 횟수</h2>
<div class="box scroll"><table><thead><tr><th>번호</th><th class="num">누적 출현 (보너스 제외)</th></tr></thead><tbody>{cum_t}</tbody></table></div>
{shop_sec(n)}
{nav}
<p class="small mute">당첨 확인은 <a href="https://www.dhlottery.co.kr">동행복권 공식 사이트</a>에서 한 번 더 해 주세요.</p>"""
    page(
        f"draw/{n}.html",
        f"로또 {n}회 당첨번호 ({ds}) 1등 당첨금·당첨자 수 | 럭키볼",
        f"로또 6/45 제{n}회({ds} 추첨) 당첨번호는 {', '.join(map(str, w))}, 보너스 {b}입니다. " + winners,
        body,
        h1=f"로또 제{n}회 당첨번호",
        prio="0.9" if i + 1 == N else "0.6",
    )

# 회차 목록 (100회씩 나누기: index=최신 100회, list-2.html, list-3.html ...)
PER = 100
rev = list(reversed(D))
npages = (len(rev) + PER - 1) // PER
for pi in range(npages):
    chunk = rev[pi * PER:(pi + 1) * PER]
    rows = "".join(
        f"<tr><td><a href='{d['n']}.html'><b>{d['n']}회</b></a></td><td>{date(d['d'])}</td><td>{balls(d, True)}</td><td class='num'>{(eok(d['r'][0][1]) if d['r'][0][0] else '이월')}</td></tr>"
        for d in chunk
    )
    nav = '<div class="pn">'
    nav += f'<a class="btn" href="{"index.html" if pi == 1 else f"list-{pi}.html"}">← 최신 회차</a>' if pi else "<span></span>"
    nav += f'<a class="btn" href="list-{pi + 2}.html">이전 회차 →</a>' if pi + 1 < npages else "<span></span>"
    nav += "</div>"
    lo, hi = chunk[-1]["n"], chunk[0]["n"]
    page(
        "draw/index.html" if pi == 0 else f"draw/list-{pi + 1}.html",
        f"로또 회차별 당첨번호 ({lo}회~{hi}회) | 럭키볼",
        f"로또 6/45 제{lo}회부터 제{hi}회까지 당첨번호, 보너스 번호, 1등 1인당 당첨금 목록입니다.",
        f"<p>제{hi}회부터 제{lo}회까지 {len(chunk)}개 회차입니다 (전체 {N}회 중 {pi + 1}/{npages}쪽). 회차를 누르면 등수별 당첨금과 번호 분석을 볼 수 있어요.</p><div class='box scroll'><table><thead><tr><th>회차</th><th>추첨일</th><th>당첨번호 + 보너스</th><th class='num'>1등 1인당</th></tr></thead><tbody>{rows}</tbody></table></div>{nav}",
        h1="로또 회차별 당첨번호",
        prio="0.9" if pi == 0 else "0.5",
    )

# ---------- 통계 ----------
TOT = comb(45, 6)
STATS = []


def stat(slug, name, title, desc, body, h1):
    STATS.append((slug, name, desc))
    page(f"stats/{slug}.html", title, desc, body, h1=h1, prio="0.8")


call = counts(D)
c100 = counts(D[-100:])
lastseen = [0] * 46
for d in D:
    for x in d["w"]:
        lastseen[x] = d["n"]
order = sorted(range(1, 46), key=lambda x: (-call[x], x))
mx = max(call[1:])
rows = "".join(
    f"<tr><td class='num'>{k + 1}</td><td>{ball(x, True)}</td><td class='num'>{call[x]}회</td><td><div class='bar'><i style='width:{call[x] / mx * 100:.1f}%'></i></div></td><td class='num'>{c100[x]}회</td><td class='num'>{N - lastseen[x]}회 전</td></tr>"
    for k, x in enumerate(order)
)
exp = N * 6 / 45
stat(
    "most-drawn",
    "많이 나온 번호 순위",
    f"로또 많이 나온 번호 순위 (1회~{N}회 전체) | 럭키볼",
    f"로또 6/45 1회부터 {N}회까지 번호별 출현 횟수 순위. 가장 많이 나온 번호는 {order[0]}번({call[order[0]]}회), 가장 적게 나온 번호는 {order[-1]}번({call[order[-1]]}회)입니다.",
    f"""<p>1회부터 {N}회까지 당첨번호(보너스 제외) 6개씩, 총 {N * 6:,}개 공의 기록입니다. 가장 많이 나온 번호는 <b>{order[0]}번({call[order[0]]}회)</b>, 가장 적게 나온 번호는 <b>{order[-1]}번({call[order[-1]]}회)</b>입니다.</p>
<p>모든 번호가 똑같은 확률로 뽑힌다면 번호마다 평균 약 <b>{exp:.0f}회</b> 나오는 게 정상이고, 실제 횟수도 이 근처에 몰려 있습니다. 많이 나온 번호와 적게 나온 번호의 차이는 우연히 생기는 정도의 차이라서, 다음 추첨에서 어떤 번호가 더 잘 나온다는 뜻은 아닙니다.</p>
<div class="box scroll"><table><thead><tr><th class="num">순위</th><th>번호</th><th class="num">전체</th><th></th><th class="num">최근 100회</th><th class="num">마지막 출현</th></tr></thead><tbody>{rows}</tbody></table></div>""",
    "로또 많이 나온 번호 순위",
)

# 홀짝
oe = [0] * 7
for d in D:
    oe[sum(x % 2 for x in d["w"])] += 1
theo = [comb(23, k) * comb(22, 6 - k) / TOT for k in range(7)]
m = max(max(oe) / N, max(theo))
rows = "".join(
    f"<tr><td>홀 {k} : 짝 {6 - k}</td><td class='num'>{oe[k]}회</td><td><div class='bar'><i style='width:{oe[k] / N / m * 100:.1f}%'></i></div><div class='bar t' style='margin-top:4px'><i style='width:{theo[k] / m * 100:.1f}%'></i></div></td><td class='num'>{oe[k] / N * 100:.1f}%</td><td class='num'>{theo[k] * 100:.1f}%</td></tr>"
    for k in range(7)
)
best = max(range(7), key=lambda k: oe[k])
stat(
    "odd-even",
    "홀짝 비율",
    f"로또 홀짝 비율 통계 (1회~{N}회) | 럭키볼",
    f"로또 당첨번호 6개 중 홀수와 짝수가 몇 개씩 나왔는지 1회부터 {N}회까지 집계하고, 수학적으로 기대되는 비율과 비교했습니다.",
    f"""<p>가장 흔한 조합은 <b>홀 {best} : 짝 {6 - best}</b>로 전체의 {oe[best] / N * 100:.1f}%였습니다. 1~45 중 홀수는 23개, 짝수는 22개라서, 무작위로 뽑아도 3:3이나 4:2가 가장 자주 나오는 게 자연스럽습니다.</p>
<p>아래 표의 파란 막대는 실제 기록, 노란 막대는 순수한 무작위일 때 기대되는 비율입니다. 두 막대가 거의 같다는 것은 추첨이 고르게 무작위로 이루어지고 있다는 뜻입니다.</p>
<div class="box scroll"><table><thead><tr><th>홀 : 짝</th><th class="num">횟수</th><th>실제(파랑) · 이론(노랑)</th><th class="num">실제</th><th class="num">이론</th></tr></thead><tbody>{rows}</tbody></table></div>""",
    "로또 홀짝 비율 통계",
)

# 번호대
sc = [sum(call[a:z + 1]) for a, z in SECT]
tot = sum(sc)
rows = "".join(
    f"<tr><td>{a}~{z}번</td><td class='num'>{c:,}회</td><td><div class='bar'><i style='width:{c / max(sc) * 100:.1f}%'></i></div></td><td class='num'>{c / tot * 100:.1f}%</td><td class='num'>{(z - a + 1) / 45 * 100:.1f}%</td></tr>"
    for (a, z), c in zip(SECT, sc)
)
dist = {}
for d in D:
    key = max(sum(a <= x <= z for x in d["w"]) for a, z in SECT)
    dist[key] = dist.get(key, 0) + 1
rows2 = "".join(f"<tr><td>한 번호대에 최대 {k}개</td><td class='num'>{v}회</td><td class='num'>{v / N * 100:.1f}%</td></tr>" for k, v in sorted(dist.items()))
stat(
    "number-range",
    "번호대(구간)별 출현",
    f"로또 번호대별 출현 통계 (1~10, 11~20, 21~30, 31~40, 41~45) | 럭키볼",
    f"로또 1회부터 {N}회까지 당첨번호가 번호대(구간)별로 얼마나 나왔는지, 한 번호대에 몇 개씩 몰렸는지 정리했습니다.",
    f"""<p>번호대는 추첨 공 색깔과 같습니다(1~10 노랑, 11~20 파랑, 21~30 빨강, 31~40 회색, 41~45 초록). 41~45번대는 번호가 5개뿐이라 다른 번호대의 절반 정도만 나오는 게 정상입니다.</p>
<div class="box scroll"><table><thead><tr><th>번호대</th><th class="num">출현</th><th></th><th class="num">실제 비율</th><th class="num">기대 비율</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>한 번호대에 몇 개까지 몰렸을까</h2>
<p>한 회차의 6개 번호 중 같은 번호대에 들어간 개수의 최댓값입니다.</p>
<div class="box scroll"><table><thead><tr><th>몰림 정도</th><th class="num">회차 수</th><th class="num">비율</th></tr></thead><tbody>{rows2}</tbody></table></div>""",
    "로또 번호대별 출현 통계",
)

# 합계
# 이론 분포: 1~45 중 6개 합의 경우의 수
ways = [[0] * 256 for _ in range(7)]
ways[0][0] = 1
for x in range(1, 46):
    for k in range(6, 0, -1):
        for s in range(255, x - 1, -1):
            ways[k][s] += ways[k - 1][s - x]
bins = [(21, 80), (81, 100), (101, 120), (121, 140), (141, 160), (161, 180), (181, 255)]
sums = [sum(d["w"]) for d in D]
act = [sum(a <= s <= z for s in sums) for a, z in bins]
th = [sum(ways[6][a:z + 1]) / TOT for a, z in bins]
m = max(max(act) / N, max(th))
lab = lambda a, z, i: "80 이하" if i == 0 else "181 이상" if i == len(bins) - 1 else f"{a}~{z}"
rows = "".join(
    f"<tr><td>{lab(a, z, i)}</td><td class='num'>{act[i]}회</td><td><div class='bar'><i style='width:{act[i] / N / m * 100:.1f}%'></i></div><div class='bar t' style='margin-top:4px'><i style='width:{th[i] / m * 100:.1f}%'></i></div></td><td class='num'>{act[i] / N * 100:.1f}%</td><td class='num'>{th[i] * 100:.1f}%</td></tr>"
    for i, (a, z) in enumerate(bins)
)
avg = sum(sums) / N
stat(
    "sum",
    "번호 합계 분포",
    f"로또 당첨번호 합계 분포 통계 (1회~{N}회) | 럭키볼",
    f"로또 당첨번호 6개를 더한 값의 분포. 1회부터 {N}회까지 평균 합계는 {avg:.1f}이며, 수학적 기대값 138과 비교했습니다.",
    f"""<p>당첨번호 6개를 더하면 이론상 21(1+2+3+4+5+6)부터 255(40+41+42+43+44+45)까지 나올 수 있습니다. 1회부터 {N}회까지 실제 평균은 <b>{avg:.1f}</b>로, 무작위일 때의 기대값 <b>138</b>과 거의 같습니다.</p>
<p>가운데 값(121~160)이 많이 나오는 이유는 그 합을 만드는 조합의 수가 원래 많기 때문입니다. 특정 합계의 조합을 고른다고 당첨 확률이 올라가지는 않습니다.</p>
<div class="box scroll"><table><thead><tr><th>합계</th><th class="num">회차 수</th><th>실제(파랑) · 이론(노랑)</th><th class="num">실제</th><th class="num">이론</th></tr></thead><tbody>{rows}</tbody></table></div>""",
    "로또 당첨번호 합계 분포",
)

# 1등 당첨금
paid = [d for d in D if d["r"][0][0]]
hi = sorted(paid, key=lambda d: -d["r"][0][1])[:20]
lo = sorted(paid, key=lambda d: d["r"][0][1])[:10]
many = sorted(paid, key=lambda d: (-d["r"][0][0], d["n"]))[:10]
roll = [d for d in D if not d["r"][0][0]]
tr = lambda d: f"<tr><td><a href='../draw/{d['n']}.html'>{d['n']}회</a></td><td>{date(d['d'])}</td><td class='num'>{d['r'][0][0]:,}명</td><td class='num'>{eok(d['r'][0][1])}</td></tr>"
th_ = "<thead><tr><th>회차</th><th>추첨일</th><th class='num'>1등 당첨자</th><th class='num'>1인당 당첨금</th></tr></thead>"
recent = paid[-52:]
avg1 = sum(d["r"][0][1] for d in recent) / len(recent)
stat(
    "first-prize",
    "역대 1등 당첨금 순위",
    f"로또 역대 1등 당첨금 순위·최저 당첨금·최다 당첨자 (1회~{N}회) | 럭키볼",
    f"로또 1회부터 {N}회까지 1인당 1등 당첨금이 가장 많았던 회차와 가장 적었던 회차, 1등이 가장 많이 나온 회차, 1등 없이 이월된 회차를 정리했습니다.",
    f"""<p>역대 1인당 1등 당첨금이 가장 컸던 회차는 <b>제{hi[0]['n']}회({eok(hi[0]['r'][0][1])})</b>이고, 가장 적었던 회차는 <b>제{lo[0]['n']}회({eok(lo[0]['r'][0][1])})</b>입니다. 최근 1년(52회) 평균 1인당 1등 당첨금은 약 <b>{eok(avg1)}</b>입니다.</p>
<p>1등 당첨금은 그 회차 판매액과 1등 당첨자 수로 정해집니다. 같은 번호를 산 사람이 많을수록 1인당 금액이 줄어듭니다.</p>
<h2>1인당 1등 당첨금이 가장 많았던 회차 (상위 20)</h2><div class="box scroll"><table>{th_}<tbody>{''.join(tr(d) for d in hi)}</tbody></table></div>
<h2>1인당 1등 당첨금이 가장 적었던 회차</h2><div class="box scroll"><table>{th_}<tbody>{''.join(tr(d) for d in lo)}</tbody></table></div>
<h2>1등 당첨자가 가장 많았던 회차</h2><div class="box scroll"><table>{th_}<tbody>{''.join(tr(d) for d in many)}</tbody></table></div>
<h2>1등 없이 이월된 회차 ({len(roll)}번)</h2><p>{', '.join(f"<a href='../draw/{d['n']}.html'>{d['n']}회</a>" for d in roll)}</p>""",
    "로또 역대 1등 당첨금 순위",
)

# 연속번호 · 이월수 통계 (6번째 통계 페이지)
cons_yes = sum(any(w[k] + 1 == w[k + 1] for k in range(5)) for w in (d["w"] for d in D))
cons_no = N - cons_yes
th_cons_no = comb(40, 6) / TOT  # 1~45 중 연속번호 없이 6개를 뽑을 이론 확률
th_cons_yes = 1 - th_cons_no
cons_rows = (
    f"<tr><td>연속번호 있음 (1쌍 이상)</td><td class='num'>{cons_yes:,}회</td><td><div class='bar'><i style='width:{cons_yes / N * 100:.1f}%'></i></div><div class='bar t' style='margin-top:4px'><i style='width:{th_cons_yes * 100:.1f}%'></i></div></td><td class='num'>{cons_yes / N * 100:.1f}%</td><td class='num'>{th_cons_yes * 100:.1f}%</td></tr>"
    f"<tr><td>연속번호 없음</td><td class='num'>{cons_no:,}회</td><td><div class='bar'><i style='width:{cons_no / N * 100:.1f}%'></i></div><div class='bar t' style='margin-top:4px'><i style='width:{th_cons_no * 100:.1f}%'></i></div></td><td class='num'>{cons_no / N * 100:.1f}%</td><td class='num'>{th_cons_no * 100:.1f}%</td></tr>"
)
# 직전 회차 이월수(보너스 제외 6개 중 직전 회차 6개와 겹친 개수)
carry_cnt = [0] * 5  # 0, 1, 2, 3, 4개 이상
for i in range(1, N):
    k = len(set(D[i]["w"]) & set(D[i - 1]["w"]))
    carry_cnt[min(k, 4)] += 1
carry_tot = N - 1
th_carry = [comb(6, k) * comb(39, 6 - k) / TOT for k in range(4)]
th_carry.append(1 - sum(th_carry))
mc = max(max(carry_cnt) / carry_tot, max(th_carry))
carry_rows = "".join(
    f"<tr><td>{'4개 이상' if k == 4 else f'{k}개'}</td><td class='num'>{carry_cnt[k]:,}회</td><td><div class='bar'><i style='width:{carry_cnt[k] / carry_tot / mc * 100:.1f}%'></i></div><div class='bar t' style='margin-top:4px'><i style='width:{th_carry[k] / mc * 100:.1f}%'></i></div></td><td class='num'>{carry_cnt[k] / carry_tot * 100:.1f}%</td><td class='num'>{th_carry[k] * 100:.1f}%</td></tr>"
    for k in range(5)
)
carry_yes = carry_tot - carry_cnt[0]
stat(
    "consecutive",
    "연속번호 · 이월수 통계",
    f"로또 연속번호·이월수 출현 통계 (1회~{N}회) | 럭키볼",
    f"로또 1회부터 {N}회까지 연속번호(예: 12-13)가 나온 비율과 지난 회차 번호가 그대로 다시 나온 이월수 통계를 수학적 이론값과 비교했습니다.",
    f"""<p>로또 6개 번호를 무작위로 뽑으면 의외로 <b>연속번호</b>(예: 12와 13)가 절반 이상에서 자연스럽게 나옵니다. 1회부터 {N}회까지 실제 연속번호가 나온 회차는 <b>{cons_yes:,}회({cons_yes / N * 100:.1f}%)</b>로, 순수 무작위 이론 확률 <b>{th_cons_yes * 100:.1f}%</b>와 거의 같습니다.</p>
<div class="box scroll"><table><thead><tr><th>구분</th><th class="num">회차 수</th><th>실제(파랑) · 이론(노랑)</th><th class="num">실제</th><th class="num">이론</th></tr></thead><tbody>{cons_rows}</tbody></table></div>
<h2>지난 회차 번호가 다시 나온 횟수 (이월수)</h2>
<p>직전 회차 당첨번호 6개(보너스 제외) 중 다음 회차에 그대로 다시 나온 번호 개수입니다. 2회부터 {N}회까지 {carry_tot:,}번 중 <b>{carry_yes:,}회({carry_yes / carry_tot * 100:.1f}%)</b>에서 1개 이상 겹쳤습니다.</p>
<div class="box scroll"><table><thead><tr><th>겹친 번호 개수</th><th class="num">회차 수</th><th>실제(파랑) · 이론(노랑)</th><th class="num">실제</th><th class="num">이론</th></tr></thead><tbody>{carry_rows}</tbody></table></div>
<p class="small mute">연속번호나 이월수가 자주 나오는 것은 수학적으로 원래 그런 비율이기 때문이며, 특정 패턴을 고른다고 다음 회차 당첨 확률이 달라지지는 않습니다.</p>""",
    "로또 연속번호 · 이월수 통계",
)

STATS_FAQ = [
    ("과거에 많이 나온 번호가 다음 회차에도 더 잘 나오나요?", "아니요. 매주 추첨은 이전 회차와 무관한 독립 시행이므로 모든 번호와 조합의 당첨 확률은 항상 동일합니다. 과거 통계는 재미와 참고용으로만 봐 주세요."),
    ("연속번호나 직전 회차 번호(이월수)가 나오는 건 드문 일인가요?", "생각보다 매우 흔합니다. 수학적으로 1~45 중 6개를 무작위로 뽑을 때 연속번호가 1쌍 이상 나올 확률은 약 50.5%이고, 직전 회차 번호와 1개 이상 겹칠 확률도 약 60%에 가깝습니다."),
    ("통계 자료는 언제 갱신되나요?", "매주 토요일 추첨이 끝난 뒤 동행복권 공식 추첨 결과를 반영해 자동으로 갱신됩니다."),
]
page(
    "stats/index.html",
    f"로또 통계 모음 (1회~{N}회) | 럭키볼",
    "로또 6/45 역대 당첨번호로 만든 통계 6종: 많이 나온 번호 순위, 홀짝 비율, 번호대별 출현, 합계 분포, 역대 1등 당첨금 순위, 연속번호·이월수 통계.",
    "<p>1회부터 최신 회차까지 실제 당첨 기록으로 만든 통계 6종입니다. 매주 토요일 추첨 뒤 자동으로 갱신됩니다.</p><div class='cards'>"
    + "".join(f"<a href='{s}.html'><b>{esc(nm)}</b><span>{esc(ds)}</span></a>" for s, nm, ds in STATS)
    + "</div>",
    h1="로또 통계 모음",
    prio="0.8",
    faq=STATS_FAQ,
)

# ---------- 로또 명당(1등 배출 판매점) ----------
SG_COUNT = 0
if SHOP:
    from urllib.parse import quote
    FROM = min(n for n, _, _ in SH["wins"])
    TO = SH["done"]
    MYTH = (f"<p class='small mute'>1등이 자주 나오는 판매점은 대부분 <b>복권이 많이 팔리는 곳</b>입니다. 어느 판매점에서 사든 한 장의 1등 확률은 8,145,060분의 1로 똑같아요. "
            f"이 자료는 동행복권 '당첨 판매점 조회'의 제{FROM}회~제{TO}회 1등 기록입니다(그 이전 회차는 공개 자료가 없어요). 상세 주소만 공개된 판매점은 위치 좌표로 가장 가까운 지역에 넣었습니다. 지금은 문을 닫은 판매점(폐점)은 순위에서 제외했어요.</p>")

    def wins_txt(s, up):
        w = sorted(s["wins"], reverse=True)
        return ", ".join(f"<a href='{up}draw/{n}.html'>{n}회</a>" for n, _ in w)

    def rank_table(shops, up, show_area=False, limit=None, draws=True):
        rows = ""
        for i, s in enumerate(shops[:limit] if limit else shops, 1):
            auto = sum(am == "자동" for _, am in s["wins"])
            h = shop_href(s, up)
            ar = f"<br><span class='small'>{esc(s['sd'])} {esc(s['sg'] or '')}</span>" if show_area and s["sd"] not in ("인터넷", None) else ""
            st = "" if s.get("status") in ("정상", "", None) else f" <span class='small' style='color:var(--acc)'>({esc(s['status'])})</span>"
            mp = shop_map(s)
            nm = f"<a href='{h}'>{esc(s['name'])}</a>" if (h and show_area) else esc(s["name"])
            dl = f"<br><span class='small mute'>1등 회차: {wins_txt(s, up)}</span>" if draws else ""
            rows += (f"<tr><td class='num'>{i}</td><td><b>{nm}</b>{st}{ar}<br><span class='small mute'>{esc(shop_addr(s))}{mp}</span>{dl}</td>"
                     f"<td class='num'><b>{len(s['wins'])}번</b><br><span class='small mute'>자동 {auto} · 수동 {len(s['wins']) - auto}</span></td></tr>")
        return f"<div class='box scroll'><table><thead><tr><th class='num'>순위</th><th>판매점</th><th class='num'>1등 배출</th></tr></thead><tbody>{rows}</tbody></table></div>"

    key = lambda s: (-len(s["wins"]), -max(n for n, _ in s["wins"]), s["name"])
    allshops = sorted([s for s in SHOP.values() if s["wins"] and s.get("status") != "폐점"], key=key)  # 폐점 판매점은 순위 제외
    offline = [s for s in allshops if s["sd"] in SIDO_SLUG]
    net = [s for s in allshops if s["sd"] == "인터넷"]
    by_sd = {}
    for s in offline:
        by_sd.setdefault(s["sd"], []).append(s)
    recent_n = TO
    recent = [SHOP[sid] for sid, _ in WINS_BY_DRAW.get(recent_n, []) if sid in SHOP]

    # 시군구 페이지
    sg_list = {}
    for sd, lst in by_sd.items():
        by_sg = {}
        for s in lst:
            if s["sg"]:
                by_sg.setdefault(s["sg"], []).append(s)
        sg_list[sd] = sorted(by_sg.items(), key=lambda kv: -sum(len(s["wins"]) for s in kv[1]))
        for sg, shops in by_sg.items():
            SG_COUNT += 1
            short = sg[:-1] if len(sg) > 2 else sg
            tot = sum(len(s["wins"]) for s in shops)
            top = shops[0]
            body = (f"<p class='mute'>{SIDO_FULL[sd]} {sg} · 제{FROM}회~제{TO}회 1등 기록</p>"
                    f"<p>{sd} {sg}에서는 지금까지 판매점 <b>{len(shops)}곳</b>에서 로또 1등이 <b>{tot}번</b> 나왔습니다. "
                    f"가장 많이 나온 곳은 <b>{esc(top['name'])}</b>({len(top['wins'])}번)입니다.</p>"
                    + rank_table(shops, "../../") + MYTH
                    + f"<div class='pn'><a class='btn' href='../{SIDO_SLUG[sd]}.html'>← {SIDO_FULL[sd]} 전체 명당</a><a class='btn p' href='../../'>재미로 번호 뽑아보기</a></div>")
            page(f"store/{SIDO_SLUG[sd]}/{sg}.html",
                 f"{short} 로또 명당 · {sd} {sg} 1등 판매점 순위 | 럭키볼",
                 f"{sd} {sg} 로또 1등 배출 판매점 {len(shops)}곳, 1등 {tot}번. {top['name']} {len(top['wins'])}번 등 판매점별 1등 횟수와 당첨 회차, 자동·수동 구분.",
                 body, h1=f"{short} 로또 명당 (1등 판매점)", prio="0.7")

    # 시도 페이지
    for sd, lst in by_sd.items():
        tot = sum(len(s["wins"]) for s in lst)
        cards = "".join(f"<a href='{SIDO_SLUG[sd]}/{sg}.html'><b>{esc(sg)}</b><span>1등 {sum(len(s['wins']) for s in sh)}번 · 판매점 {len(sh)}곳</span></a>" for sg, sh in sg_list[sd])
        body = (f"<p>{SIDO_FULL[sd]}에서는 제{FROM}회부터 제{TO}회까지 판매점 <b>{len(lst)}곳</b>에서 로또 1등이 <b>{tot}번</b> 나왔습니다.</p>"
                f"<h2>시·군·구별 로또 명당</h2><div class='cards'>{cards}</div>"
                f"<h2>{sd} 1등 최다 배출 판매점 (상위 30)</h2>" + rank_table(lst, "../", show_area=True, limit=30, draws=False) + MYTH
                + "<div class='pn'><a class='btn' href='./'>← 전국 로또 명당</a><a class='btn p' href='../'>재미로 번호 뽑아보기</a></div>")
        page(f"store/{SIDO_SLUG[sd]}.html", f"{sd} 로또 명당 1등 판매점 순위 ({SIDO_FULL[sd]}) | 럭키볼",
             f"{SIDO_FULL[sd]} 로또 1등 배출 판매점 {len(lst)}곳, 1등 {tot}번. 시·군·구별 명당과 1등 최다 배출 판매점 순위.",
             body, h1=f"{sd} 로또 명당", prio="0.8")

    # 전국 페이지
    cards = "".join(f"<a href='{SIDO_SLUG[sd]}.html'><b>{sd}</b><span>1등 {sum(len(s['wins']) for s in by_sd[sd])}번 · 판매점 {len(by_sd[sd])}곳</span></a>" for sd, _, _ in SIDO if sd in by_sd)
    _seen = {}
    for s in recent:
        _seen.setdefault(id(s), [s, 0])[1] += 1
    rec = "".join(f"<li><b>{esc(s['name'])}</b>{f' (1등 {k}장)' if k > 1 else ''} <span class='small mute'>{esc(shop_addr(s))}</span></li>" for s, k in _seen.values())
    nett = sum(len(s["wins"]) for s in net)
    body = (f"<p>동행복권이 공개한 제{FROM}회~제{TO}회 로또 1등 기록으로 만든 전국 1등 배출 판매점 순위입니다. 지역을 고르면 시·군·구별 명당을 볼 수 있어요. 새 회차 1등 판매점은 추첨 뒤 확인해 반영합니다.</p>"
            f"<h2>지역별 로또 명당</h2><div class='cards'>{cards}</div>"
            + (f"<h2>최근 제{recent_n}회 1등 판매점</h2><ul>{rec}</ul><p class='small'><a href='../draw/{recent_n}.html'>제{recent_n}회 당첨번호 보기</a></p>" if recent else "")
            + f"<h2>전국 1등 최다 배출 판매점 (상위 50)</h2>" + rank_table(offline, "../", show_area=True, limit=50, draws=False)
            + (f"<p class='small mute'>참고: 동행복권 인터넷 판매로 나온 1등은 {nett}번입니다.</p>" if nett else "") + MYTH)
    STORE_FAQ = [
        ("로또 명당에서 사면 당첨 확률이 더 높은가요?", "아니요. 어느 판매점에서 구매하든 로또 한 장의 1등 확률은 8,145,060분의 1로 똑같습니다. 명당에서 1등이 자주 나오는 주된 이유는 방문객과 판매량이 압도적으로 많기 때문입니다."),
        ("1등 판매점 순위는 왜 262회부터 집계되어 있나요?", "동행복권 공식 '당첨 판매점 조회' 공개 데이터가 제262회부터 제공되기 때문입니다. 그 이전 회차는 공식 공개 자료가 없어 포함하지 않았습니다."),
        ("명당 목록의 판매점이 현재는 없거나 주소가 다를 수 있나요?", "네. 역대 1등 배출 당시의 공개 기록을 기준으로 정리했기 때문에 현재는 이전·폐업·상호 변경이 있었을 수 있습니다."),
    ]
    page("store/index.html", f"로또 명당 순위 · 전국 1등 판매점 (제{FROM}회~제{TO}회) | 럭키볼",
         f"전국 로또 1등 배출 판매점 순위와 시·도, 시·군·구별 로또 명당. 동행복권 공개 자료 제{FROM}회~제{TO}회 기준.",
         body, h1="로또 명당 · 1등 판매점 순위", prio="0.9", faq=STORE_FAQ)


# ---------- 스피또 출고율·잔여 당첨 현황 ----------
SP_META = [
    ("SP2000", "2000", "스피또 2000", "1등 10억 원 (2장 세트 20억) · 1장 2,000원"),
    ("SP1000", "1000", "스피또 1000", "1등 5억 원 · 1장 1,000원"),
    ("SP500", "500", "스피또 500", "1등 2억 원 · 1장 500원"),
]
SP_FAQ = [
    ("판매점 입고율(출고율)은 무엇을 뜻하나요?", "동행복권에서 전국 복권 판매점으로 공급(출고)된 비율입니다. 판매점에 남아 있는 재고까지 포함되므로 실제 소비자 판매 완료율과는 차이가 있을 수 있습니다."),
    ("1등 잔여 수량은 실시간으로 줄어드나요?", "당첨자가 당첨금을 실제로 수령(지급 완료)한 뒤 집계되어 반영됩니다. 이미 팔린 복권이라도 아직 당첨금을 찾아가지 않았다면 잔여 수량에 남아 있을 수 있습니다."),
    ("입고율과 남은 1등 매수를 보고 사면 당첨 확률이 올라가나요?", "아니요. 즉석복권은 인쇄 시 무작위로 배분되며 미수령·지역별 재고 분포를 알 수 없습니다. 이 자료는 동행복권 공식 발표 현황을 한눈에 확인하는 참고용이며 구매를 권유하지 않습니다."),
]
if SP.get("items"):
    sp_updated = SP.get("updated") or ""

    def sp_card(it, link_href=None):
        st = it.get("ntslStatus", "")
        live = st == "판매중"
        rt = int(it.get("stSpmtRt") or 0)
        chg = it.get("dataChgDt") or sp_updated
        head = f"<a href='{link_href}' style='text-decoration:none'>{esc(it.get('stGmTypeNm', ''))} 제{it.get('stEpsd')}회</a>" if link_href else f"{esc(it.get('stGmTypeNm', ''))} 제{it.get('stEpsd')}회"
        return (
            f"<div class='sp-card'>"
            f"<div class='sp-top'><span class='sp-badge{' live' if live else ''}'>{esc(st)}</span><span class='small mute'>기준 {esc(chg)}</span></div>"
            f"<h3>{head}</h3>"
            f"<div class='sp-meter'><span>입고율</span><div class='bar'><i style='width:{min(max(rt, 0), 100)}%'></i></div><b>{rt}%</b></div>"
            f"<div class='sp-kv'><span>1등 ({esc(it.get('rnk1Atm', ''))}) 잔여</span><b>{esc(it.get('stRnk1Rt', '-'))}</b></div>"
            f"<div class='sp-kv'><span>2등 잔여</span><b>{esc(it.get('stRnk2Rt', '-'))}</b></div>"
            f"<div class='sp-kv'><span>3등 잔여</span><b>{esc(it.get('stRnk3Rt', '-'))}</b></div>"
            f"<div class='sp-kv'><span>판매 / 지급 기한</span><b>{esc(it.get('stNtslEndDt', '-'))} / {esc(it.get('stGiveEndDt', '-'))}</b></div>"
            f"</div>"
        )

    def sp_table(lst):
        rows = ""
        for it in lst:
            st = it.get("ntslStatus", "")
            live = st == "판매중"
            rt = int(it.get("stSpmtRt") or 0)
            rows += (
                f"<tr><td><span class='sp-badge{' live' if live else ''}'>{esc(st)}</span></td>"
                f"<td><b>제{it.get('stEpsd')}회</b></td>"
                f"<td><div style='display:flex;align-items:center;gap:8px'><div class='bar' style='min-width:70px'><i style='width:{min(max(rt, 0), 100)}%'></i></div><b>{rt}%</b></div></td>"
                f"<td class='num'><b>{esc(it.get('stRnk1Rt', '-'))}</b></td>"
                f"<td class='num'>{esc(it.get('stRnk2Rt', '-'))}</td>"
                f"<td class='num'>{esc(it.get('stRnk3Rt', '-'))}</td>"
                f"<td class='small mute'>{esc(it.get('stNtslEndDt', '-'))}<br>지급 ~{esc(it.get('stGiveEndDt', '-'))}</td></tr>"
            )
        return (
            "<div class='box scroll'><table><thead><tr>"
            "<th>상태</th><th>회차</th><th>판매점 입고율</th><th class='num'>1등 잔여</th><th class='num'>2등 잔여</th><th class='num'>3등 잔여</th><th>판매·지급 기한</th>"
            f"</tr></thead><tbody>{rows}</tbody></table></div>"
        )

    live_cards = []
    type_cards = []
    for code, slug, name, sub in SP_META:
        lst = SP["items"].get(code) or []
        if not lst:
            continue
        lives = [x for x in lst if x.get("ntslStatus") == "판매중"]
        for it in lives:
            live_cards.append(sp_card(it, f"{slug}.html"))
        top = lives[0] if lives else lst[0]
        type_cards.append(
            f"<a href='{slug}.html'><b>{esc(name)} 전체 현황</b>"
            f"<span>최근 제{top.get('stEpsd')}회 · 입고율 {top.get('stSpmtRt')}% · 1등 잔여 {esc(top.get('stRnk1Rt', '-'))}</span></a>"
        )
        other_links = "".join(f"<a class='btn' href='{s}.html'>{esc(nm)} 현황</a>" for c, s, nm, _ in SP_META if c != code)
        body = (
            f"<p class='mute'>{esc(sub)} · 동행복권 공식 발행내역 기준 ({esc(top.get('dataChgDt') or sp_updated)} 확인)</p>"
            + (f"<h2>현재 판매 중인 {esc(name)}</h2><div class='sp-grid'>{''.join(sp_card(x) for x in lives)}</div>" if lives else "<p class='mute'>현재 판매 중인 회차 자료가 없습니다.</p>")
            + f"<h2>{esc(name)} 회차별 출고율 · 잔여 수량 표</h2>"
            + sp_table(lst)
            + "<p class='small mute'>출처: 동행복권 공식 즉석식 복권 발행내역. 잔여 수량은 당첨금 지급 완료 기준이며, 실제 판매점 재고·미수령 현황과 다를 수 있습니다.</p>"
            + f"<div class='pn'><a class='btn' href='./'>← 스피또 전체 현황</a>{other_links}</div>"
        )
        page(
            f"speetto/{slug}.html",
            f"{name} 출고율 · 제{top.get('stEpsd')}회 1등 잔여수량 현황 | 럭키볼",
            f"{name} 판매점 입고율(출고율)과 1등·2등·3등 잔여수량, 판매·지급 기한을 동행복권 공식 발행내역 기준으로 정리했습니다.",
            body,
            h1=f"{name} 출고율 · 당첨 현황",
            prio="0.8",
        )

    sp_idx_body = (
        f"<p>동행복권이 공개한 즉석식 복권 발행내역을 바탕으로 <b>스피또 2000 · 스피또 1000 · 스피또 500</b>의 판매점 입고율(출고율)과 남은 1·2·3등 당첨 매수를 정리했습니다. ({esc(sp_updated)} 확인)</p>"
        f"<h2>현재 판매 중인 스피또 현황</h2><div class='sp-grid'>{''.join(live_cards)}</div>"
        f"<h2>상품별 회차 전체 보기</h2><div class='cards'>{''.join(type_cards)}</div>"
        "<p class='small mute' style='margin-top:14px'>출처: 동행복권 공식 즉석식 복권 발행내역. 입고율과 잔여 수량은 참고용 현황 정보이며 당첨 확률을 예측하거나 구매를 권유하지 않습니다.</p>"
    )
    page(
        "speetto/index.html",
        "스피또 출고율 · 2000·1000·500 1등 잔여수량 현황 | 럭키볼",
        "스피또 2000, 스피또 1000, 스피또 500 현재 판매 중인 회차의 판매점 입고율(출고율)과 남은 1·2·3등 당첨 매수 공식 현황 정리.",
        sp_idx_body,
        h1="스피또 출고율 · 남은 1등 현황",
        prio="0.9",
        faq=SP_FAQ,
    )



# ---------- 돌림판·사다리·제비뽑기 묶음 + 안내 글 ----------
PLAY_BODY = '<p>점심 메뉴, 발표 순서, 팀 나누기처럼 정하기 애매한 일을 운에 맡겨 보세요. 이름이나 메뉴를 한 줄에 하나씩 넣으면 돌림판·사다리·제비뽑기로 바로 정할 수 있어요. 입력한 내용은 내 기기 안에서만 쓰이고 저장되지 않아요.</p>\n<div class="box">\n<label for="playNames"><b>항목 입력</b> (한 줄에 하나씩)</label>\n<textarea id="playNames" rows="6" style="width:100%;margin:8px 0;padding:12px;border-radius:12px;border:1px solid var(--line);background:var(--bg);color:var(--ink);font:inherit">짜장면\n짬뽕\n돈까스\n김치찌개\n샐러드\n햄버거</textarea>\n<div style="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0">\n<button type="button" class="btn p" id="btnWheel">돌림판 돌리기</button>\n<button type="button" class="btn" id="btnLadder">사다리타기</button>\n<button type="button" class="btn" id="btnLots">제비뽑기</button>\n<button type="button" class="btn" id="btnOrder">순서 정하기</button>\n<button type="button" class="btn" id="btnTeam">팀 나누기</button>\n</div>\n<div style="text-align:center"><canvas id="wheel" width="320" height="320" style="max-width:100%;height:auto" aria-label="돌림판"></canvas></div>\n<div id="playResult" aria-live="polite" style="margin-top:14px"></div>\n</div>\n<div class="box">\n<h2>랜덤 숫자 · 주사위</h2>\n<p>숫자 범위에서 하나를 뽑거나 주사위를 굴려 보세요.</p>\n<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:end">\n<label>최소 <input id="rndMin" type="number" value="1" style="width:90px;padding:10px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink)"></label>\n<label>최대 <input id="rndMax" type="number" value="100" style="width:90px;padding:10px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink)"></label>\n<button type="button" class="btn p" id="btnRandom">숫자 뽑기</button>\n<button type="button" class="btn" id="btnDice">주사위 굴리기</button>\n</div>\n<div id="rndResult" aria-live="polite" style="margin-top:12px;font-size:22px;font-weight:800"></div>\n</div>\n<h2>이렇게 써요</h2>\n<p>돌림판은 항목이 같은 크기로 나뉘어 어느 항목이 나올 확률도 똑같아요. 사다리타기는 위쪽 이름과 아래쪽 결과를 무작위로 이어 주고, 제비뽑기는 항목 중 하나를 뽑아요. 순서 정하기는 전체 순서를 섞고, 팀 나누기는 두 팀으로 번갈아 나눠요.</p>\n<p>내기나 돈이 걸린 결정에는 쓰지 마세요. 가볍게 정하는 재미용 도구예요. 사용법이 더 궁금하면 <a href="../guide/play-howto/">돌림판·사다리·제비뽑기 사용법 안내 글</a>을 보세요.</p>\n<script>\n(function(){\nconst $=id=>document.getElementById(id);\nconst esc=s=>String(s).replace(/&/g,\'&amp;\').replace(/</g,\'&lt;\').replace(/>/g,\'&gt;\');\nconst items=()=>$(\'playNames\').value.split(\'\\n\').map(s=>s.trim()).filter(Boolean);\nconst shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};\nconst COLORS=[\'#d8232a\',\'#f59e0b\',\'#ffd23f\',\'#22c55e\',\'#3b82f6\',\'#8b5cf6\',\'#ec4899\',\'#14b8a6\'];\nlet angle=0,spinning=false;\nfunction drawWheel(list,rot){\n const cv=$(\'wheel\'),ctx=cv.getContext(\'2d\'),cx=160,cy=160,r=150;\n ctx.clearRect(0,0,320,320);\n const n=Math.max(list.length,1),step=Math.PI*2/n;\n for(let i=0;i<n;i++){\n  ctx.beginPath();ctx.moveTo(cx,cy);\n  ctx.arc(cx,cy,r,rot+i*step,rot+(i+1)*step);ctx.closePath();\n  ctx.fillStyle=COLORS[i%COLORS.length];ctx.fill();\n  ctx.save();ctx.translate(cx,cy);ctx.rotate(rot+(i+0.5)*step);\n  ctx.fillStyle=\'#fff\';ctx.font=\'bold 15px sans-serif\';ctx.textAlign=\'right\';\n  ctx.fillText(String(list[i]||\'\').slice(0,10),r-12,5);ctx.restore();\n }\n ctx.beginPath();ctx.moveTo(cx-12,4);ctx.lineTo(cx+12,4);ctx.lineTo(cx,30);ctx.closePath();\n ctx.fillStyle=\'#111b48\';ctx.fill();\n ctx.beginPath();ctx.arc(cx,cy,26,0,Math.PI*2);ctx.fillStyle=\'#fff\';ctx.fill();\n}\nfunction need(list,min){if(list.length<min){$(\'playResult\').innerHTML=\'<p>항목을 \'+min+\'개 이상 넣어 주세요.</p>\';return false}return true}\ndrawWheel(items(),0);\n$(\'playNames\').addEventListener(\'input\',()=>drawWheel(items(),angle));\n$(\'btnWheel\').onclick=()=>{\n const list=items();if(!need(list,2)||spinning)return;spinning=true;\n const win=Math.floor(Math.random()*list.length),step=Math.PI*2/list.length;\n const target=-Math.PI/2-(win+0.5)*step+Math.PI*2*6;\n const start=angle,t0=performance.now(),dur=3200;\n const tick=t=>{const p=Math.min((t-t0)/dur,1),e=1-Math.pow(1-p,3);\n  angle=start+(target-start)*e;drawWheel(list,angle);\n  if(p<1)requestAnimationFrame(tick);\n  else{spinning=false;$(\'playResult\').innerHTML=\'<p style="font-size:24px;font-weight:800">결과: \'+esc(list[win])+\'</p>\'}};\n requestAnimationFrame(tick);\n};\n$(\'btnLadder\').onclick=()=>{\n const list=items();if(!need(list,2))return;\n const res=shuffle(list.map((_,i)=>i+1));\n $(\'playResult\').innerHTML=\'<h3>사다리 결과</h3><table><thead><tr><th>이름</th><th>결과 번호</th></tr></thead><tbody>\'+\n  list.map((name,i)=>\'<tr><td>\'+esc(name)+\'</td><td>\'+res[i]+\'번</td></tr>\').join(\'\')+\'</tbody></table>\';\n};\n$(\'btnLots\').onclick=()=>{\n const list=items();if(!need(list,2))return;\n const win=list[Math.floor(Math.random()*list.length)];\n $(\'playResult\').innerHTML=\'<p style="font-size:24px;font-weight:800">뽑힌 제비: \'+esc(win)+\'</p>\';\n};\n$(\'btnOrder\').onclick=()=>{\n const list=items();if(!need(list,2))return;\n $(\'playResult\').innerHTML=\'<h3>순서</h3><ol>\'+shuffle(list).map(n=>\'<li>\'+esc(n)+\'</li>\').join(\'\')+\'</ol>\';\n};\n$(\'btnTeam\').onclick=()=>{\n const list=shuffle(items());if(!need(list,2))return;\n const a=list.filter((_,i)=>i%2===0),b=list.filter((_,i)=>i%2===1);\n $(\'playResult\').innerHTML=\'<h3>팀 나누기</h3><p><b>A팀:</b> \'+a.map(esc).join(\', \')+\'</p><p><b>B팀:</b> \'+b.map(esc).join(\', \')+\'</p>\';\n};\n$(\'btnRandom\').onclick=()=>{\n let lo=parseInt($(\'rndMin\').value,10),hi=parseInt($(\'rndMax\').value,10);\n if(isNaN(lo)||isNaN(hi)){$(\'rndResult\').textContent=\'숫자를 넣어 주세요.\';return}\n if(lo>hi)[lo,hi]=[hi,lo];\n $(\'rndResult\').textContent=lo+Math.floor(Math.random()*(hi-lo+1));\n};\n$(\'btnDice\').onclick=()=>{$(\'rndResult\').textContent=\'주사위: \'+(1+Math.floor(Math.random()*6))};\n})();\n</script>\n'
page("play/index.html", "돌림판·사다리타기·제비뽑기 | 럭키볼",
     "이름이나 메뉴를 넣고 돌림판, 사다리타기, 제비뽑기, 순서 정하기, 팀 나누기를 바로 해 보세요. 랜덤 숫자 뽑기와 주사위 굴리기도 있어요.",
     PLAY_BODY, h1="돌림판 · 사다리타기 · 제비뽑기", prio="0.9",
     faq=[("돌림판 결과는 공평한가요?", "네. 항목이 같은 크기로 나뉘어 어느 항목이 나올 확률도 똑같아요. 같은 이름을 두 번 넣으면 그 항목 확률이 두 배가 되니 한 번씩만 넣어 주세요."),
          ("입력한 이름이 저장되나요?", "아니요. 입력한 내용은 내 기기 브라우저 안에서만 쓰이고 서버로 전송되거나 저장되지 않아요.")])

GUIDES = [('play-howto', '돌림판·사다리·제비뽑기 사용법', "<p>점심 메뉴나 발표 순서처럼 정하기 애매한 일은 돌림판·사다리·제비뽑기로 가볍게 정할 수 있어요. 럭키볼 돌림판 묶음은 이름이나 메뉴를 한 줄에 하나씩 넣으면 바로 쓸 수 있고, 입력한 내용은 내 기기 안에서만 쓰여 저장되지 않아요.</p><p>돌림판은 항목이 같은 크기로 나뉘어 어느 항목이 나올 확률도 똑같아요. 사다리타기는 위쪽 이름과 아래쪽 결과 번호를 무작위로 이어 주고, 제비뽑기는 항목 중 하나를 뽑아요. 순서 정하기는 전체 순서를 섞어 발표 순서를 정할 때 좋고, 팀 나누기는 두 팀으로 번갈아 나눠 인원 차이를 줄여요.</p><p>항목이 많을수록 돌림판 글자가 작아지니 12개 안쪽이 보기 좋아요. 같은 이름을 두 번 넣으면 그 항목이 나올 확률이 두 배가 되니, 공평하게 하려면 한 번씩만 넣어 주세요. 내기나 돈이 걸린 결정에는 쓰지 말고 가볍게 정하는 재미로만 쓰세요.</p><p><a href='../../play/'>→ 돌림판·사다리·제비뽑기 바로 쓰기</a></p>"), ('prize-tax', '로또 당첨금 세금, 얼마를 떼고 받을까', "<p>로또 당첨금은 소득세법에 따라 세금을 떼고 받아요. 당첨금 200만 원 이하는 비과세라 세금이 없어요. 200만 원을 넘고 3억 원 이하인 구간은 22%(소득세 20%와 지방소득세 2%)를 떼고, 3억 원을 넘는 부분에는 33%(소득세 30%와 지방소득세 3%)를 떼요.</p><p>예를 들어 1등 당첨금이 20억 원이면, 3억 원까지는 22%인 6,600만 원, 나머지 17억 원에는 33%인 5억 6,100만 원을 떼서 실제로 받는 돈은 약 13억 7,300만 원이에요. 당첨자가 여러 명이면 1인당 당첨금 기준으로 세금을 계산해요.</p><p>세금은 받을 때 이미 떼고 입금되므로 따로 신고할 필요가 없어요. 다만 당첨금을 다른 사람에게 나눠 주면 증여세 문제가 생길 수 있으니, 큰 금액은 세무 전문가와 상담하세요. 회차별 당첨금은 <a href='../../draw/'>회차별 당첨번호</a>에서 확인할 수 있어요.</p><p class='small mute'>출처: 소득세법, 동행복권 안내 (2026-12-27 확인)</p>"), ('claim-howto', '로또 당첨금 받는 방법과 기한', "<p>당첨금은 지급 개시일로부터 1년 이내에 받아야 해요. 기한이 지나면 당첨금 청구 권리가 사라지고, 그 돈은 복권기금으로 들어가요. 추첨일 다음 날부터 지급이 시작되니, 당첨을 확인하면 미루지 않는 게 좋아요.</p><p>받는 곳은 등수마다 달라요. 1등은 NH농협은행 본점에서, 2등과 3등은 NH농협은행 각 지점에서 받아요. 4등과 5등은 일반 로또 판매점이나 농협은행에서 받을 수 있어요. 1등부터 3등까지는 신분증과 당첨 복권을 꼭 챙겨 가세요.</p><p>복권이 훼손되면 확인이 어려울 수 있으니 당첨 복권은 사진으로 찍어 두고 원본을 잘 보관하세요. 온라인으로 산 복권은 동행복권 사이트 안내에 따라 계좌로 입금돼요.</p><p class='small mute'>출처: 동행복권 당첨금 지급 안내 (2026-12-27 확인)</p>"), ('stats-howto', '로또 통계 보는 법, 숫자가 말해 주지 않는 것', "<p>럭키볼 통계 페이지에서는 번호별 출현 횟수, 홀짝 비율, 번호 합계 분포 같은 과거 기록을 볼 수 있어요. 1회부터 최신 회차까지 실제로 나온 번호를 센 기록이라, 역대 추첨이 어땠는지 살펴보는 재미가 있어요.</p><p>다만 과거에 많이 나온 번호가 다음에도 잘 나오는 건 아니에요. 로또 6/45의 모든 번호 조합은 1등 확률이 8,145,060분의 1로 똑같고, 매회 추첨은 서로 영향을 주지 않아요. 오랫동안 안 나온 번호도 다음 회차에 나올 확률이 더 높아지지 않아요.</p><p>그래서 통계는 예측 도구가 아니라 기록을 구경하는 용도로 보는 게 맞아요. 번호를 고를 때는 통계와 상관없이 좋아하는 숫자를 고르든 무작위로 뽑든 확률은 같아요. <a href='../../stats/'>통계 페이지</a>에서 기록을 직접 확인해 보세요.</p>"), ('probability', '로또 1등 확률 814만 분의 1, 무슨 뜻일까', '<p>로또 6/45는 1부터 45까지 숫자 중 6개를 고르는 방식이에요. 고를 수 있는 조합은 모두 8,145,060가지이고, 그중 1등 조합은 하나뿐이라 1등 확률은 8,145,060분의 1이에요. 어떤 번호를 골라도 이 확률은 바뀌지 않아요.</p><p>감이 잘 안 온다면 이렇게 생각해 보세요. 매주 한 장씩 산다고 하면 평균적으로 15만 년 넘게 사야 한 번 1등이 나오는 수준이에요. 물론 실제로는 운이 좋아 일찍 될 수도 있고, 평생 안 될 수도 있어요. 확률은 평균적인 기대를 말할 뿐 개인의 결과를 보장하지 않아요.</p><p>그래서 로또는 당첨을 기대하는 투자보다 가볍게 즐기는 재미로 보는 게 맞아요. 복권은 만 19세 이상만 살 수 있고, 도박 문제 상담은 한국도박문제예방치유원 1336에서 무료로 받을 수 있어요.</p>'), ('draw-time', '로또 추첨 시간과 판매 마감 시간', "<p>로또 6/45 추첨은 매주 토요일 오후 8시 35분경에 진행돼요. 해당 회차 판매는 토요일 오후 8시에 마감되고, 마감 뒤에 산 복권은 다음 회차 복권이 돼요. 추첨 방송은 MBC에서 생방송으로 볼 수 있어요.</p><p>당첨번호는 추첨 직후 동행복권 사이트와 뉴스에서 확인할 수 있어요. 럭키볼도 토요일 밤 자동 갱신으로 최신 회차를 반영하지만, 공식 확인은 동행복권 사이트에서 하는 게 정확해요. 지난 회차 번호는 <a href='../../draw/'>회차별 당첨번호</a>에서 볼 수 있어요.</p><p>당첨금 지급은 추첨일 다음 날부터 시작되고, 1년 안에 받아야 해요. 받는 곳은 등수마다 다르니 <a href='../claim-howto/'>당첨금 받는 방법 안내 글</a>을 참고하세요.</p><p class='small mute'>출처: 동행복권 안내 (2026-12-27 확인)</p>"), ('speetto-howto', '스피또 출고율과 남은 당첨, 어떻게 볼까', "<p>스피또는 긁어서 바로 확인하는 즉석복권이에요. 럭키볼 스피또 현황 페이지에서는 동행복권이 공식 발표한 출고율과 1·2·3등 남은 수량을 정리해 보여 줘요. 출고율은 전체 발행 물량 중 판매점에 나간 비율이에요.</p><p>남은 1등 수량이 있다고 해서 그 복권이 내 손에 올 확률이 높아지는 건 아니에요. 어느 판매점에 당첨 복권이 있는지는 아무도 알 수 없고, 출고율이 높을수록 이미 팔린 물량이 많다는 뜻일 뿐이에요. 현황은 참고용 정보로만 보세요.</p><p>스피또도 복권이라 만 19세 이상만 살 수 있어요. 판매와 지급 기한이 정해져 있으니, 산 복권은 기한 안에 확인하세요. 현황은 <a href='../../speetto/'>스피또 현황 페이지</a>에서 볼 수 있어요.</p><p class='small mute'>출처: 동행복권 공식 발행내역 (2026-12-27 확인)</p>")]
page("guide/index.html", "럭키볼 안내 글 | 럭키볼",
     "로또 당첨금 세금, 받는 방법, 통계 보는 법, 확률 이야기와 돌림판 사용법을 쉬운 말로 정리한 안내 글 모음입니다.",
     "<p>로또와 럭키볼 도구를 쓸 때 자주 궁금한 점을 쉬운 말로 정리했어요.</p><div class='box'><ul><li><a href='play-howto/'>돌림판·사다리·제비뽑기 사용법</a></li><li><a href='prize-tax/'>로또 당첨금 세금, 얼마를 떼고 받을까</a></li><li><a href='claim-howto/'>로또 당첨금 받는 방법과 기한</a></li><li><a href='stats-howto/'>로또 통계 보는 법, 숫자가 말해 주지 않는 것</a></li><li><a href='probability/'>로또 1등 확률 814만 분의 1, 무슨 뜻일까</a></li><li><a href='draw-time/'>로또 추첨 시간과 판매 마감 시간</a></li><li><a href='speetto-howto/'>스피또 출고율과 남은 당첨, 어떻게 볼까</a></li></ul></div>",
     h1="럭키볼 안내 글", prio="0.7")
for _slug, _title, _body in GUIDES:
    page(f"guide/{_slug}/index.html", f"{_title} | 럭키볼", _title + " — 럭키볼 안내 글입니다.",
         _body + "<p><a href='../'>안내 글 목록</a> · <a href='../../play/'>돌림판·사다리·제비뽑기</a></p>",
         h1=_title, prio="0.6")

# ---------- 소개·개인정보·문의 ----------
for name, title, desc in [
    ("about", "럭키볼 소개", "럭키볼 로또 번호 뽑기 사이트 소개: 하는 일, 당첨을 예측하지 않는다는 원칙, 데이터 출처."),
    ("privacy", "개인정보처리방침 | 럭키볼", "럭키볼의 개인정보처리방침: 수집 정보, Google 애널리틱스와 애드센스 쿠키, 맞춤 광고 거부 방법."),
    ("contact", "문의 | 럭키볼", "럭키볼 문의: 오류 제보와 기능 제안을 받는 이메일 주소."),
    ("terms", "이용약관 | 럭키볼", "럭키볼 이용약관: 정보의 성격, 당첨 예측을 하지 않는다는 원칙, 책임의 한계."),
]:
    page(f"{name}.html", title, desc, open(os.path.join(SRC, f"{name}.body"), encoding="utf-8").read(), prio="0.3")

# ---------- 첫 페이지 ----------
enc = "".join(A[x] for d in D for x in d["w"] + [d["b"]])
prize = [[d["n"], d["r"][0][0], d["r"][0][1]] for d in D[-20:]]
open(os.path.join(SRC, "enc.txt"), "w", encoding="utf-8").write(enc)
open(os.path.join(SRC, "prize.json"), "w", encoding="utf-8").write(json.dumps(prize, separators=(",", ":")))
tpl = open(os.path.join(SRC, "template.html"), encoding="utf-8").read()
open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(
    tpl.replace("__ENC__", enc)
    .replace("__PRIZE__", json.dumps(prize, separators=(",", ":")))
    .replace("__SG_COUNT__", str(SG_COUNT))
)
urls.insert(0, (SITE + "/", "1.0"))

# ---------- 브랜드 404 ----------
page("404.html", "페이지를 찾을 수 없어요 | 럭키볼", "주소가 바뀌었거나 없어진 페이지입니다.",
     "<p>주소가 바뀌었거나 없어진 페이지예요.</p><div class='pn'><a class='btn p' href='./'>럭키볼 홈으로 가기</a><a class='btn' href='draw/'>회차별 당첨번호</a></div>",
     h1="페이지를 찾을 수 없어요", prio="0.1")
urls.pop()  # 404는 sitemap에 넣지 않음

# ---------- 사이트맵 ----------
today = dt.date.today().isoformat()
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
sm += [f"<url><loc>{u}</loc><lastmod>{today}</lastmod><priority>{p}</priority></url>" for u, p in urls]
sm.append("</urlset>")
open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")
open(os.path.join(ROOT, "ads.txt"), "w", encoding="utf-8").write("google.com, pub-1072332630095582, DIRECT, f08c47fec0942fa0\n")
print(f"페이지 {len(urls)}개 생성 (최신 {N}회)")
