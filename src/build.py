#!/usr/bin/env python3
"""src/draws.json으로 사이트 전체 페이지를 만든다.

index.html, draw/(회차별), stats/(통계), 소개·개인정보·문의, sitemap.xml.
당첨 확률을 높여 준다는 표현은 절대 쓰지 않는다.
"""
import datetime as dt
import html
import json
import os
import re
import struct
import zlib
from math import comb
from urllib.parse import quote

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
GENERATED = set()
CHANGED_URLS = set()
OLD_LASTMOD = {}
_sm_path = os.path.join(ROOT, "sitemap.xml")
if os.path.exists(_sm_path):
    for _u, _d in re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", open(_sm_path, encoding="utf-8").read()):
        OLD_LASTMOD[_u] = _d


def write_if_changed(full, out, url=None):
    old = None
    if os.path.exists(full):
        old = open(full, encoding="utf-8", newline="").read().replace("\r\n", "\n")
    if url and old != out:
        CHANGED_URLS.add(url)
    open(full, "w", encoding="utf-8", newline="\n").write(out)

AD_CSS = '.ad-slot{margin:24px 0;padding:12px;border-radius:14px;background:var(--panel);border:1px solid var(--line);text-align:center}.ad-slot:empty{display:none!important}'
# 광고는 홈·돌림판·통계·스피또에만 둔다. 회차·명당·안내 글·소개/약관/문의·404에는 광고 코드를 넣지 않는다.
# 글이 짧은 아래 5쪽도 광고 코드를 넣지 않는다 (2026-12-30 클로드 점검).
NO_ADS = {
    'stats/odd-even.html',
    'stats/number-range.html',
    'stats/sum.html',
    'stats/consecutive.html',
    'speetto/500.html',
}
def has_ads(path):
    return path not in NO_ADS and path.startswith(('play/', 'stats/', 'speetto/'))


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
.nav{display:flex;gap:6px 10px;align-items:center;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;padding-block:14px}.nav::-webkit-scrollbar{display:none}
.nav a{color:#fff;text-decoration:none;font-weight:700;font-size:14.5px;padding:6px 9px;border-radius:999px;white-space:nowrap;flex:none;transition:background .15s,color .15s}.nav a:hover{background:rgba(255,255,255,.14)}
.nav a.on{background:rgba(255,210,63,.2);color:#ffd23f}
.theme-btn{cursor:pointer;display:inline-flex;align-items:center;gap:5px;min-height:34px;padding:0 12px;border-radius:999px;border:1px solid rgba(255,255,255,.22);background:rgba(255,255,255,.08);color:#fff;font:inherit;font-size:13px;font-weight:700;white-space:nowrap;flex:none}
.theme-btn:hover{background:rgba(255,255,255,.18)}
.brand{font-family:"Black Han Sans",sans-serif;font-size:26px;font-weight:400!important;margin-right:auto;display:flex;align-items:center;gap:8px;padding-left:0!important;white-space:nowrap;flex:none}
.brand i{width:24px;height:24px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#fff 0 18%,#fbc400 19%)}
.crumb{display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:13.5px;color:var(--mute);margin:18px 0 4px}
.crumb a{text-decoration:none}.crumb a:hover{color:var(--acc);text-decoration:underline}
h1,h2{font-family:"Black Han Sans","Noto Sans KR",sans-serif;font-weight:400;line-height:1.15;word-break:keep-all}
h1{font-size:clamp(30px,5vw,44px);margin:10px 0 8px}h2{font-size:24px;margin:36px 0 10px}
main{padding-bottom:56px}.mute{color:var(--mute)}.small{font-size:14px}
.in p{word-break:keep-all}
.box{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px 20px;margin:16px 0}
.bs{display:inline-flex;gap:6px;align-items:center;flex-wrap:wrap}.bs i{font-style:normal;color:var(--mute);font-weight:900}
.b{display:inline-grid;place-items:center;width:48px;height:48px;border-radius:50%;color:#fff;font-weight:900;font-size:19px;text-shadow:0 1px 3px rgba(0,0,0,.55),0 0 2px rgba(0,0,0,.35);background:radial-gradient(circle at 30% 25%,rgba(255,255,255,.75) 0 7%,transparent 8%),var(--c);box-shadow:inset 0 -3px 6px rgba(0,0,0,.2)}
.b.s{width:30px;height:30px;font-size:13px}
/* 동행복권 로또 6/45 공식 공 색상 */
.y{--c:#fbc400}.bl{--c:#69c8f2}.r{--c:#ff7272}.g{--c:#aaaaaa}.gr{--c:#b0d840}
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
#playResult{overflow-x:auto;-webkit-overflow-scrolling:touch}
@media(max-width:700px){.scroll table,#playResult table{min-width:640px}}
table{border-collapse:collapse;width:100%;font-size:15px}
th,td{padding:10px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
th{color:var(--mute);font-weight:500;font-size:14px}td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
tbody tr:hover{background:light-dark(rgba(17,27,72,.025),rgba(255,255,255,.03))}
.bar{height:12px;background:var(--chip);border-radius:6px;overflow:hidden;min-width:60px}.bar i{display:block;height:100%;background:light-dark(#162463,#60a5fa);border-radius:6px}
.bar.t i{background:#ffb400}
.pn{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;margin:28px 0}
.btn{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:12px;background:var(--chip);text-decoration:none;font-weight:700;transition:transform .1s,filter .15s,background .15s}
button.btn{border:0;cursor:pointer;font:inherit;color:var(--ink)}
.btn:hover{filter:brightness(.96)}
.btn.p{background:#ffd23f;color:#3a0a0d}
.btn.p:hover{filter:brightness(1.04)}
button.btn:active{transform:translateY(1px)}
#playResult{margin-top:14px}#rndResult{color:var(--acc)}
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
.warn{background:#111b48;color:#e9e2d7;border:1px solid rgba(255,255,255,.1);border-radius:16px;padding:16px 20px;margin-top:32px;font-size:15px}
footer{background:#0f0d0b;color:#a79e92;font-size:14px;padding:24px 0}footer a{color:#a79e92}
@media(max-width:600px){header{position:static}.nav{gap:4px 6px;padding-block:10px;flex-wrap:wrap;overflow:visible}.nav a:not(.brand){font-size:13.5px;padding:5px 8px;white-space:nowrap}.brand{font-size:22px}.box{padding:15px 14px}.b{width:40px;height:40px;font-size:16px}.b.s{width:26px;height:26px;font-size:11px}table{font-size:14px}}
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
    is404 = path == "404.html"
    if not is404:
        urls.append((url, prio))
    GENERATED.add(path)
    crumbs = build_crumbs(path, url, title, h1)
    ld = "" if is404 else build_ld(crumbs, faq)
    ads = has_ads(path)
    on_cls = lambda p: ' class="on"' if path.startswith(p) else ""
    out = f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">{NAVER}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{'' if is404 else f'<link rel="canonical" href="{url}">'}
{'<meta name="robots" content="noindex, nofollow">' if is404 else ''}
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">{'' if is404 else f'<meta property="og:url" content="{url}">'}<meta property="og:type" content="website"><meta property="og:site_name" content="럭키볼"><meta property="og:image" content="{SITE}/og.png"><meta name="twitter:card" content="summary_large_image">{ld}
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Black+Han+Sans&family=Noto+Sans+KR:wght@400;500;700;900&display=swap" rel="stylesheet">
{'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-1072332630095582" crossorigin="anonymous"></script>' if ads else ''}
<style>{CSS}{AD_CSS if ads else ''}</style></head><body>
<header><div class="in nav"><a class="brand" href="{up or './'}"><i></i>럭키볼</a><a href="{up}">번호 뽑기</a><a href="{up}draw/"{on_cls("draw/")}>회차별 당첨번호</a><a href="{up}stats/"{on_cls("stats/")}>통계</a><a href="{up}store/"{on_cls("store/")}>로또 명당</a><a href="{up}speetto/"{on_cls("speetto/")}>스피또 현황</a><a href="{up}play/"{on_cls("play/")}>돌림판</a><a href="{up}guide/"{on_cls("guide/")}>안내 글</a><button class="theme-btn" id="themeBtn" type="button" aria-label="화면 테마 바꾸기">테마</button></div></header>
<main class="in">
{crumb_html(crumbs)}
{f'<h1>{esc(h1)}</h1>' if h1 else ''}
{body}
{'<div class="ad-slot" data-slot="lb-sub-mid" aria-label="광고 영역"></div>' if ads else ''}
{faq_html(faq) if faq else ''}
<div class="warn">{"이 페이지는 동행복권 공식 발행내역을 바탕으로 한 참고용 현황 정리이며, 복권 구매를 권유하거나 당첨을 예측하지 않습니다." if path.startswith("speetto/") else "로또 6/45의 모든 번호 조합은 1등 확률이 8,145,060분의 1로 똑같습니다. 과거 기록과 통계는 다음 추첨을 예측하지 못합니다."} 복권은 만 19세 이상, 여윳돈으로 즐기세요. 도박 문제 상담: 한국도박문제예방치유원 1336 (24시간, 무료)</div>
</main>
<footer><div class="in"><p><a href="{up}about.html">소개</a> · <a href="{up}privacy.html">개인정보처리방침</a> · <a href="{up}terms.html">이용약관</a> · <a href="{up}contact.html">문의</a> · <a href="{up}draw/">회차별 당첨번호</a> · <a href="{up}stats/">통계</a> · <a href="{up}store/">로또 명당</a> · <a href="{up}speetto/">스피또 현황</a> · <a href="{up}play/">돌림판</a> · <a href="{up}guide/">안내 글</a></p><p>당첨번호 출처: 동행복권 공식 추첨 결과 (1회~{N}회, {date(LAST['d'])} 추첨까지). 럭키볼은 동행복권과 관련 없는 개인 운영 정보 사이트입니다.</p></div></footer>
<script>{{const r=document.documentElement,b=document.getElementById('themeBtn'),a=t=>{{if(t)r.dataset.theme=t;else delete r.dataset.theme;const d=t==='dark'||(!t&&matchMedia('(prefers-color-scheme:dark)').matches);if(b)b.textContent=d?'☀ 밝게':'☾ 어둡게'}};try{{a(localStorage.getItem('lb-theme'))}}catch(e){{a(null)}}if(b)b.onclick=()=>{{const d=r.dataset.theme==='dark'||(!r.dataset.theme&&matchMedia('(prefers-color-scheme:dark)').matches),n=d?'light':'dark';try{{localStorage.setItem('lb-theme',n)}}catch(e){{}}a(n)}}}}</script>
</body></html>
"""
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full) or ROOT, exist_ok=True)
    write_if_changed(full, out, None if is404 else url)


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


# 폐점 판매점만 남은 시·군·구는 페이지를 만들지 않으므로 링크도 걸지 않는다.
VALID_SG = {(s["sd"], s["sg"]) for s in SHOP.values() if s["wins"] and s.get("status") != "폐점" and s["sd"] in SIDO_SLUG and s["sg"]}


def shop_href(s, up):
    if (s["sd"], s["sg"]) in VALID_SG:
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
def draw_commentary(i, d):
    """회차 숫자로만 만든 고유 해설 2~3문단. 예측·확률 향상 표현은 쓰지 않는다."""
    n, w, b = d["n"], d["w"], d["b"]
    total = sum(w)
    odd = sum(x % 2 for x in w)
    cons = [f"{x}와 {x + 1}" for x in w if x + 1 in w]
    ends = [x % 10 for x in w]
    dup_ends = sorted({e for e in ends if ends.count(e) > 1})
    sec = [sum(a <= x <= z for x in w) for a, z in SECT]
    filled = sum(1 for c in sec if c)
    r1 = d["r"][0]
    if total >= 160:
        sum_txt = f"합계 {total}은 이론 평균 138보다 큰 쪽으로, 큰 번호가 여럿 포함된 조합입니다"
    elif total <= 116:
        sum_txt = f"합계 {total}은 이론 평균 138보다 작은 쪽으로, 작은 번호가 여럿 포함된 조합입니다"
    else:
        sum_txt = f"합계 {total}은 이론 평균 138과 가까운 가운데 범위에 있습니다"
    cons_txt = (f"연속번호는 {' , '.join(cons)}로 {len(cons)}쌍이 나왔습니다" if cons
                else "연속번호는 한 쌍도 나오지 않았습니다")
    end_txt = (f"끝자리는 {', '.join(map(str, ends))}이며, 같은 끝자리 {', '.join(map(str, dup_ends))}가 반복됐습니다"
               if dup_ends else f"끝자리는 {', '.join(map(str, ends))}로 모두 서로 다릅니다")
    p1 = (f"<p>제{n}회 번호 {', '.join(map(str, w))}의 {sum_txt}. 홀수는 {odd}개, 짝수는 {6 - odd}개였고, "
          f"가장 작은 번호는 {w[0]}, 가장 큰 번호는 {w[-1]}로 두 수의 차이는 {w[-1] - w[0]}입니다. "
          f"번호대별로는 1~10번 {sec[0]}개, 11~20번 {sec[1]}개, 21~30번 {sec[2]}개, 31~40번 {sec[3]}개, 41~45번 {sec[4]}개로, "
          f"다섯 번호대 중 {filled}개 구간에 번호가 들어갔습니다.</p>")
    prev = D[i - 1] if i else None
    carry = sorted(set(w) & set(prev["w"])) if prev else []
    if prev:
        carry_txt = (f"직전 제{n - 1}회와 겹친 번호는 {', '.join(map(str, carry))}로 {len(carry)}개였습니다"
                     if carry else f"직전 제{n - 1}회 번호와 겹친 번호는 없었습니다")
    else:
        carry_txt = "첫 회차라 직전 회차와 비교할 기록은 없습니다"
    p2 = (f"<p>{cons_txt}. {end_txt}. 보너스 번호는 {b}였으며, {carry_txt}. "
          f"이런 모양은 그 회차 기록을 설명할 뿐이며, 어떤 번호 조합을 골라도 1등 확률은 8,145,060분의 1로 같습니다.</p>")
    if r1[0]:
        p3 = (f"<p>이 회차 1등은 {r1[0]:,}명으로 1인당 {won(r1[1])}({eok(r1[1])})을 받았습니다. "
              f"2등은 {d['r'][1][0]:,}명, 3등은 {d['r'][2][0]:,}명이었고, 총 판매금액은 {won(d['s'])}({eok(d['s'])})였습니다.</p>" if d["s"] else
              f"<p>이 회차 1등은 {r1[0]:,}명으로 1인당 {won(r1[1])}({eok(r1[1])})을 받았습니다.</p>")
    else:
        p3 = (f"<p>이 회차에는 1등 당첨자가 없어 당첨금이 다음 회차로 이월됐습니다. "
              f"2등은 {d['r'][1][0]:,}명으로 1인당 {won(d['r'][1][1])}을 받았습니다.</p>")
    extra = ""
    if n == 1:
        extra = ("<p>제1회는 2002년 12월 7일에 추첨한 로또 6/45의 첫 회차입니다. 1등이 나오지 않아 이월이 됐고, "
                 "이 회차부터 쌓인 기록이 지금의 역대 통계의 출발점이 됐습니다.</p>")
    elif n == 1000:
        extra = ("<p>제1000회는 2022년 1월 29일 추첨으로, 네 자리 회차에 들어선 첫 회차입니다. "
                 f"1등 {r1[0]:,}명이 1인당 {eok(r1[1])}을 나눠 받은 기록으로 남아 있습니다.</p>")
    elif i + 1 == N:
        extra = (f"<p>제{n}회는 이 페이지에 반영된 가장 최근 회차입니다. 다음 추첨 결과는 동행복권 공식 사이트에서 먼저 확인해 주세요. "
                 "럭키볼은 공식 결과를 반영해 회차 페이지를 갱신합니다.</p>")
    return p1 + p2 + p3 + extra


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
{draw_commentary(i, d)}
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
        f"<p>제{hi}회부터 제{lo}회까지 {len(chunk)}개 회차입니다 (전체 {N}회 중 {pi + 1}/{npages}쪽). 회차를 누르면 등수별 당첨금과 번호 분석을 볼 수 있어요.</p>" + ("<p>내 복권과 맞춰 보는 순서는 <a href='../guide/check-howto/'>로또 번호 확인법 안내 글</a>, 추첨과 판매 마감 시간은 <a href='../guide/draw-time/'>추첨 시간 안내 글</a>을 보세요.</p>" if pi == 0 else "") + f"<div class='box scroll'><table><thead><tr><th>회차</th><th>추첨일</th><th>당첨번호 + 보너스</th><th class='num'>1등 1인당</th></tr></thead><tbody>{rows}</tbody></table></div>{nav}",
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
    + "</div><p>통계 숫자를 어떻게 읽어야 하는지, 왜 예측이 될 수 없는지는 <a href='../guide/stats-howto/'>로또 통계 보는 법 안내 글</a>에 정리했어요. 확률 자체가 궁금하면 <a href='../guide/probability/'>로또 1등 확률 안내 글</a>도 함께 보세요.</p>",
    h1="로또 통계 모음",
    prio="0.8",
    faq=STATS_FAQ,
)

# ---------- 로또 명당(1등 배출 판매점) ----------
SG_COUNT = 0
if SHOP:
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
    body = (f"<p>동행복권이 공개한 제{FROM}회~제{TO}회 로또 1등 기록으로 만든 전국 1등 배출 판매점 순위입니다. 지역을 고르면 시·군·구별 명당을 볼 수 있어요.</p>"
            + (f"<p class='small mute'>자료 기준: 제{TO}회까지 반영됐습니다. 최신 제{N}회 1등 판매점은 아직 반영 전일 수 있으며, 확인 후 갱신합니다.</p>" if TO < N else "")
            + f"<h2>지역별 로또 명당</h2><div class='cards'>{cards}</div>"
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
         body + "<p>순위를 어떻게 읽어야 하는지, 명당에서 사도 확률이 같은 이유는 <a href='../guide/store-howto/'>로또 명당 보는 법 안내 글</a>에 정리했어요.</p>", h1="로또 명당 · 1등 판매점 순위", prio="0.9", faq=STORE_FAQ)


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
        f"<p>동행복권이 공개한 즉석식 복권 발행내역을 바탕으로 <b>스피또 2000 · 스피또 1000 · 스피또 500</b>의 판매점 입고율(출고율)과 남은 1·2·3등 당첨 매수를 정리했습니다.</p><p class='small mute'>자료 기준일: {esc(sp_updated)} 확인. 그 이후 판매가 진행되면 출고율과 남은 수량이 달라질 수 있으니, 최신 발행내역은 동행복권 공식 사이트에서 확인해 주세요.</p>"
        f"<h2>현재 판매 중인 스피또 현황</h2><div class='sp-grid'>{''.join(live_cards)}</div>"
        f"<h2>상품별 회차 전체 보기</h2><div class='cards'>{''.join(type_cards)}</div>"
        "<p class='small mute' style='margin-top:14px'>출처: 동행복권 공식 즉석식 복권 발행내역. 입고율과 잔여 수량은 참고용 현황 정보이며 당첨 확률을 예측하거나 구매를 권유하지 않습니다.</p>"
        "<p>출고율과 남은 당첨 수량이 뜻하는 것과 뜻하지 않는 것은 <a href='../guide/speetto-howto/'>스피또 출고율 안내 글</a>에 정리했어요.</p>"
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
PLAY_BODY = '<p>점심 메뉴, 발표 순서, 팀 나누기처럼 정하기 애매한 일을 운에 맡겨 보세요. 이름이나 메뉴를 한 줄에 하나씩 넣으면 돌림판·사다리·제비뽑기로 바로 정할 수 있어요. 입력한 내용은 내 기기 안에서만 쓰이고 저장되지 않아요.</p>\n<div class="box">\n<label for="playNames"><b>항목 입력</b> (한 줄에 하나씩)</label>\n<textarea id="playNames" rows="6" style="width:100%;margin:8px 0;padding:12px;border-radius:12px;border:1px solid var(--line);background:var(--bg);color:var(--ink);font:inherit">짜장면\n짬뽕\n돈까스\n김치찌개\n샐러드\n햄버거</textarea>\n<div style="display:flex;gap:8px;flex-wrap:wrap;margin:10px 0">\n<button type="button" class="btn p" id="btnWheel">돌림판 돌리기</button>\n<button type="button" class="btn" id="btnLadder">사다리타기</button>\n<button type="button" class="btn" id="btnLots">제비뽑기</button>\n<button type="button" class="btn" id="btnOrder">순서 정하기</button>\n<button type="button" class="btn" id="btnTeam">팀 나누기</button>\n</div>\n<p id="playDesc" style="margin:6px 0 12px">돌림판: 항목을 한 줄에 하나씩 넣고 돌림판 돌리기를 누르면 판이 돌다가 멈춘 칸이 결과예요.</p>\n<div id="wheelBox" style="text-align:center"><canvas id="wheel" width="320" height="320" style="max-width:100%;height:auto" aria-label="돌림판"></canvas></div>\n<div id="playResult" aria-live="polite" style="margin-top:14px"></div>\n</div>\n<div class="box">\n<h2>랜덤 숫자 · 주사위</h2>\n<p>숫자 범위에서 하나를 뽑거나 주사위를 굴려 보세요.</p>\n<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:end">\n<label>최소 <input id="rndMin" type="number" value="1" style="width:90px;padding:10px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink)"></label>\n<label>최대 <input id="rndMax" type="number" value="100" style="width:90px;padding:10px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--ink)"></label>\n<button type="button" class="btn p" id="btnRandom">숫자 뽑기</button>\n<button type="button" class="btn" id="btnDice">주사위 굴리기</button>\n</div>\n<div id="rndResult" aria-live="polite" style="margin-top:12px;font-size:22px;font-weight:800"></div>\n</div>\n<h2>이렇게 써요</h2>\n<p>돌림판은 항목이 같은 크기로 나뉘어 어느 항목이 나올 확률도 똑같아요. 사다리타기는 위쪽 이름과 아래쪽 결과를 무작위로 이어 주고, 제비뽑기는 항목 중 하나를 뽑아요. 순서 정하기는 전체 순서를 섞고, 팀 나누기는 두 팀으로 번갈아 나눠요.</p>\n<p>내기나 돈이 걸린 결정에는 쓰지 마세요. 가볍게 정하는 재미용 도구예요. 사용법이 더 궁금하면 <a href="../guide/play-howto/">돌림판·사다리·제비뽑기 사용법 안내 글</a>을 보세요.</p>\n<script>\n(function(){\nconst $=id=>document.getElementById(id);\nconst esc=s=>String(s).replace(/&/g,\'&amp;\').replace(/</g,\'&lt;\').replace(/>/g,\'&gt;\');\nconst items=()=>$(\'playNames\').value.split(\'\\n\').map(s=>s.trim()).filter(Boolean);\nconst shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};\nconst COLORS=[\'#d8232a\',\'#f59e0b\',\'#ffd23f\',\'#22c55e\',\'#3b82f6\',\'#8b5cf6\',\'#ec4899\',\'#14b8a6\'];\nlet angle=0,spinning=false;\nfunction drawWheel(list,rot){\n const cv=$(\'wheel\'),ctx=cv.getContext(\'2d\'),cx=160,cy=160,r=150;\n ctx.clearRect(0,0,320,320);\n const n=Math.max(list.length,1),step=Math.PI*2/n;\n for(let i=0;i<n;i++){\n  ctx.beginPath();ctx.moveTo(cx,cy);\n  ctx.arc(cx,cy,r,rot+i*step,rot+(i+1)*step);ctx.closePath();\n  ctx.fillStyle=COLORS[i%COLORS.length];ctx.fill();\n  ctx.save();ctx.translate(cx,cy);ctx.rotate(rot+(i+0.5)*step);\n  ctx.fillStyle=\'#fff\';ctx.font=\'bold 15px sans-serif\';ctx.textAlign=\'right\';\n  ctx.fillText(String(list[i]||\'\').slice(0,10),r-12,5);ctx.restore();\n }\n ctx.beginPath();ctx.moveTo(cx-12,4);ctx.lineTo(cx+12,4);ctx.lineTo(cx,30);ctx.closePath();\n ctx.fillStyle=\'#111b48\';ctx.fill();\n ctx.beginPath();ctx.arc(cx,cy,26,0,Math.PI*2);ctx.fillStyle=\'#fff\';ctx.fill();\n}\nfunction need(list,min){if(list.length<min){$(\'playResult\').innerHTML=\'<p>항목을 \'+min+\'개 이상 넣어 주세요.</p>\';return false}return true}\nfunction showWheel(v){$(\'wheelBox\').style.display=v?\'\':\'none\'}\nfunction setMode(btn,desc){[\'btnWheel\',\'btnLadder\',\'btnLots\',\'btnOrder\',\'btnTeam\'].forEach(function(id){document.getElementById(id).classList.toggle(\'p\',id===btn)});$(\'playDesc\').textContent=desc}\ndrawWheel(items(),0);\n$(\'playNames\').addEventListener(\'input\',()=>drawWheel(items(),angle));\n$(\'btnWheel\').onclick=()=>{showWheel(true);setMode(\'btnWheel\',\'돌림판: 항목을 한 줄에 하나씩 넣고 돌림판 돌리기를 누르면 판이 돌다가 멈춘 칸이 결과예요.\');\n const list=items();if(!need(list,2)||spinning)return;spinning=true;\n const win=Math.floor(Math.random()*list.length),step=Math.PI*2/list.length;\n const TAU=Math.PI*2,desired=(((-Math.PI/2-(win+0.5)*step)%TAU)+TAU)%TAU,current=((angle%TAU)+TAU)%TAU,delta=((desired-current)%TAU+TAU)%TAU;const target=angle+delta+TAU*6;\n const start=angle,t0=performance.now(),dur=3200;\n const tick=t=>{const p=Math.min((t-t0)/dur,1),e=1-Math.pow(1-p,3);\n  angle=start+(target-start)*e;drawWheel(list,angle);\n  if(p<1)requestAnimationFrame(tick);\n  else{spinning=false;$(\'playResult\').innerHTML=\'<p style="font-size:24px;font-weight:800">결과: \'+esc(list[win])+\'</p>\'}};\n requestAnimationFrame(tick);\n};\n$(\'btnLadder\').onclick=()=>{showWheel(false);setMode(\'btnLadder\',\'사다리타기: 이름을 한 줄에 하나씩 넣고 누르면 사다리가 그려져요. 위 이름에서 선을 따라 내려가면 아래 번호가 결과예요.\');\n const list=items();if(!need(list,2))return;\n const n=list.length,res=shuffle(list.map((_,i)=>i+1));\n const W=Math.max(320,n*64),H=340,top=44,bot=H-44,xs=list.map((_,i)=>40+i*(W-80)/Math.max(n-1,1));\n const rungs=[];for(let r=0;r<7;r++){const y=top+30+r*(bot-top-60)/6;let used={};for(let i=0;i<n-1;i++){if(Math.random()<0.45&&!used[i]&&!used[i+1]){rungs.push([i,y]);used[i]=1;used[i+1]=1}}}\n const dest=list.map((_,i)=>{let c=i;rungs.slice().sort((a,b)=>a[1]-b[1]).forEach(function(rg){const a=rg[0];if(c===a)c=a+1;else if(c===a+1)c=a});return c});\n $(\'playResult\').innerHTML=\'<h3>사다리타기</h3><div style="overflow-x:auto;text-align:center"><canvas id="ladderCv" width="\'+W+\'" height="\'+H+\'" style="max-width:100%;height:auto"></canvas></div><table><thead><tr><th>이름</th><th>결과 번호</th></tr></thead><tbody>\'+list.map((name,i)=>\'<tr><td>\'+esc(name)+\'</td><td>\'+res[dest[i]]+\'번</td></tr>\').join(\'\')+\'</tbody></table>\';\n const ctx=$(\'ladderCv\').getContext(\'2d\');ctx.lineWidth=3;ctx.font=\'bold 14px sans-serif\';ctx.textAlign=\'center\';\n const ink=getComputedStyle(document.documentElement).getPropertyValue(\'--ink\')||\'#fff\';\n xs.forEach((x,i)=>{ctx.strokeStyle=\'#888\';ctx.beginPath();ctx.moveTo(x,top);ctx.lineTo(x,bot);ctx.stroke();ctx.fillStyle=ink;ctx.fillText(String(list[i]).slice(0,6),x,top-14);ctx.fillText(res[i]+\'번\',x,bot+24)});\n ctx.strokeStyle=\'#f59e0b\';rungs.forEach(function(rg){ctx.beginPath();ctx.moveTo(xs[rg[0]],rg[1]);ctx.lineTo(xs[rg[0]+1],rg[1]);ctx.stroke()});\n};\n$(\'btnLots\').onclick=()=>{showWheel(false);setMode(\'btnLots\',\'제비뽑기: 항목을 한 줄에 하나씩 넣고 누르면 그중 하나가 뽑혀요.\');\n const list=items();if(!need(list,2))return;\n const win=list[Math.floor(Math.random()*list.length)];\n $(\'playResult\').innerHTML=\'<p style="font-size:24px;font-weight:800">뽑힌 제비: \'+esc(win)+\'</p>\';\n};\n$(\'btnOrder\').onclick=()=>{showWheel(false);setMode(\'btnOrder\',\'순서 정하기: 항목을 한 줄에 하나씩 넣고 누르면 전체 순서가 무작위로 섞여요.\');\n const list=items();if(!need(list,2))return;\n $(\'playResult\').innerHTML=\'<h3>순서</h3><ol>\'+shuffle(list).map(n=>\'<li>\'+esc(n)+\'</li>\').join(\'\')+\'</ol>\';\n};\n$(\'btnTeam\').onclick=()=>{showWheel(false);setMode(\'btnTeam\',\'팀 나누기: 이름을 한 줄에 하나씩 넣고 누르면 두 팀으로 번갈아 나눠져요.\');\n const list=shuffle(items());if(!need(list,2))return;\n const a=list.filter((_,i)=>i%2===0),b=list.filter((_,i)=>i%2===1);\n $(\'playResult\').innerHTML=\'<h3>팀 나누기</h3><p><b>A팀:</b> \'+a.map(esc).join(\', \')+\'</p><p><b>B팀:</b> \'+b.map(esc).join(\', \')+\'</p>\';\n};\n$(\'btnRandom\').onclick=()=>{\n let lo=parseInt($(\'rndMin\').value,10),hi=parseInt($(\'rndMax\').value,10);\n if(isNaN(lo)||isNaN(hi)){$(\'rndResult\').textContent=\'숫자를 넣어 주세요.\';return}\n if(lo>hi)[lo,hi]=[hi,lo];\n $(\'rndResult\').textContent=lo+Math.floor(Math.random()*(hi-lo+1));\n};\n$(\'btnDice\').onclick=()=>{$(\'rndResult\').textContent=\'주사위: \'+(1+Math.floor(Math.random()*6))};\n})();\n</script>\n'
page("play/index.html", "돌림판·사다리타기·제비뽑기 | 럭키볼",
     "이름이나 메뉴를 넣고 돌림판, 사다리타기, 제비뽑기, 순서 정하기, 팀 나누기를 바로 해 보세요. 랜덤 숫자 뽑기와 주사위 굴리기도 있어요.",
     PLAY_BODY, h1="돌림판 · 사다리타기 · 제비뽑기", prio="0.9",
     faq=[("돌림판 결과는 공평한가요?", "네. 항목이 같은 크기로 나뉘어 어느 항목이 나올 확률도 똑같아요. 같은 이름을 두 번 넣으면 그 항목 확률이 두 배가 되니 한 번씩만 넣어 주세요."),
          ("입력한 이름이 저장되나요?", "아니요. 입력한 내용은 내 기기 브라우저 안에서만 쓰이고 서버로 전송되거나 저장되지 않아요.")])

GUIDES = [('play-howto', '돌림판·사다리·제비뽑기 사용법', '이름이나 메뉴를 넣고 돌림판, 사다리타기, 제비뽑기, 순서 정하기, 팀 나누기를 공평하게 쓰는 방법입니다.', '\n<p>점심 메뉴를 고르거나 발표 순서를 정할 때, 모두가 납득할 만한 방법이 마땅치 않을 때가 있습니다. 이럴 때 돌림판·사다리타기·제비뽑기처럼 결과를 무작위로 정하는 도구를 쓰면, 누가 골랐는지가 아니라 운으로 정해졌다는 점에서 다툼이 줄어듭니다. 럭키볼의 <a href="../../play/">돌림판 묶음</a>은 이름이나 메뉴를 한 줄에 하나씩 입력하면 바로 사용할 수 있고, 입력한 내용은 서버로 전송되지 않고 내 기기의 브라우저 안에서만 처리됩니다. 회원가입도, 설치도 필요 없습니다.</p>\n<h2>돌림판은 이렇게 써요</h2>\n<p>입력 칸에 항목을 한 줄에 하나씩 적으면 돌림판이 항목 수만큼 같은 크기의 칸으로 나뉩니다. \'돌림판 돌리기\' 버튼을 누르면 판이 몇 바퀴 돌다가 멈추고, 화살표가 가리키는 칸이 결과로 표시됩니다. 모든 칸의 크기가 같으므로 어느 항목이 나올 확률도 똑같습니다. 예를 들어 메뉴 여섯 개를 넣으면 각 메뉴가 나올 확률은 6분의 1씩입니다. 다만 같은 이름을 두 번 입력하면 그 항목의 칸이 두 개가 되어 나올 확률이 두 배로 늘어납니다. 공평하게 하고 싶다면 항목마다 한 번씩만 입력하세요. 반대로 특정 항목에 가중치를 주고 싶을 때는 일부러 두 번 넣는 방법도 있지만, 그 경우에는 참여자 모두에게 미리 알리는 것이 좋습니다.</p>\n<h2>사다리타기·제비뽑기·순서 정하기·팀 나누기</h2>\n<p>사다리타기는 입력한 이름마다 결과 번호를 무작위로 배정합니다. 청소 당번이나 자리 배치처럼 사람과 결과를 일대일로 연결할 때 편리합니다. 제비뽑기는 항목 중 하나만 뽑으므로, 대표 한 명이나 경품 당첨자 한 명을 정할 때 알맞습니다. 순서 정하기는 전체 항목의 순서를 무작위로 섞어 발표 순서나 게임 순서를 한 번에 정해 줍니다. 팀 나누기는 섞인 순서를 기준으로 두 팀에 번갈아 배정하므로, 인원이 홀수여도 두 팀의 인원 차이가 한 명을 넘지 않습니다.</p>\n<p>도구마다 결과를 정하는 방식은 다르지만 공통점이 있습니다. 입력한 항목이 각각 같은 확률로 선택된다는 점입니다. 그래서 결과를 두고 \'왜 하필 나냐\'고 따지기보다, 정해진 결과를 그대로 받아들이기로 미리 약속하는 것이 중요합니다. 결과가 마음에 들지 않는다고 다시 돌리면 무작위 도구를 쓰는 의미가 사라집니다. 다시 돌릴 수 있는 조건이 필요하다면 시작 전에 정해 두세요.</p>\n<h2>항목 수와 보기 좋게 쓰는 요령</h2>\n<p>돌림판은 항목이 많을수록 칸이 좁아져 글자가 작게 보입니다. 휴대폰 화면에서는 열두 개 안쪽이 보기 좋고, 그보다 많으면 사다리타기나 순서 정하기처럼 목록으로 결과를 보여 주는 방식이 낫습니다. 이름이 길면 앞부분만 보여 줄 수 있으니, 이름 뒤에 괄호로 구분을 붙이기보다 짧게 줄여 입력하는 편이 좋습니다. 빈 줄은 자동으로 무시되므로 줄 사이에 빈칸이 있어도 괜찮습니다.</p>\n<p>아래쪽에는 랜덤 숫자 뽑기와 주사위 굴리기도 있습니다. 최소값과 최대값을 정하면 그 범위 안의 정수 하나를 무작위로 뽑아 주고, 주사위는 1부터 6까지 중 하나를 보여 줍니다. 보드게임에서 주사위가 없을 때나, 번호를 정해 추첨할 때 쓸 수 있습니다.</p>\n<h2>쓰지 말아야 할 곳</h2>\n<p>이 도구는 가볍게 정하는 재미용입니다. 돈이 걸린 내기, 재산이나 권리가 걸린 결정, 법적 효력이 필요한 추첨에는 쓰지 마세요. 결과는 화면에만 표시되고 기록으로 남지 않으므로, 나중에 증명이 필요한 자리에도 맞지 않습니다. 로또 번호를 뽑는 용도로도 이 도구 대신 럭키볼 홈의 번호 뽑기를 쓰는 편이 낫습니다. 어느 쪽이든 확률은 같고, 재미로 즐기는 것이 목적입니다.</p>\n<p><a href="../../play/">→ 돌림판·사다리·제비뽑기 바로 쓰기</a></p>\n\n<h2>모임에서 쓸 때의 순서</h2>\n<p>여러 사람이 함께 쓸 때는 입력 항목을 화면으로 보여 주고, 모두가 항목이 빠지지 않았는지 확인한 뒤에 돌리는 것이 좋습니다. 결과에 이의를 제기할 수 있는 지점은 대부분 입력 단계에서 생깁니다. 이름이 빠졌거나 같은 이름이 두 번 들어간 경우입니다. 돌리기 전에 목록을 함께 읽어 확인하면, 결과가 나온 뒤에 다시 하자는 이야기가 줄어듭니다. 결과 화면을 사진으로 찍어 공유하면 나중에 순서나 팀 구성을 다시 확인할 때도 편리합니다.</p>\n<h2>결과를 기록해 두는 법</h2><p>발표 순서나 팀 구성을 정한 뒤에는 결과 화면을 사진으로 찍어 공유하면, 나중에 순서가 헷갈릴 때 다시 확인할 수 있습니다. 입력 항목이 많은 모임에서는 항목 목록을 미리 적어 두고 복사해 붙여 넣으면 오타를 줄일 수 있습니다. 이름이 비슷한 사람이 있으면 성까지 적어 구분하세요. 도구는 입력된 항목을 그대로 사용하므로, 구분이 안 되는 이름이 두 개 있으면 결과도 구분되지 않습니다.</p>'), ('check-howto', '로또 번호 확인법, 회차부터 맞춰 보기', '종이 복권과 온라인 구매 복권의 당첨 여부를 공식 채널로 확인하는 순서와 실수하기 쉬운 지점입니다.', '\n<p>로또 당첨 확인에서 가장 흔한 실수는 번호보다 회차를 잘못 보는 것입니다. 지난주 복권을 이번 주 당첨번호와 맞춰 보거나, 추첨 전에 산 다음 회차 복권을 이미 나온 결과와 비교하면 당연히 맞지 않습니다. 그래서 확인 순서는 언제나 \'내 복권의 회차 확인 → 그 회차의 당첨번호 조회 → 번호 대조\'입니다. 종이 복권에는 회차와 추첨일이 인쇄되어 있고, 온라인으로 산 복권은 동행복권 누리집의 구매 내역에서 회차를 볼 수 있습니다.</p>\n<h2>종이 복권은 QR코드와 직접 대조를 함께</h2>\n<p>종이 복권 앞면에는 당첨 확인용 QR코드가 인쇄되어 있습니다. 휴대폰 기본 카메라나 동행복권 공식 앱으로 이 코드를 비추면 게임별 당첨 여부와 금액이 화면에 표시됩니다. 빠르게 확인할 수 있어 편리하지만, 동행복권은 QR 확인을 보조 수단으로 안내합니다. 당첨금은 실물 복권을 가진 사람에게 지급되므로, 당첨으로 표시되면 복권을 잘 보관하고 공식 당첨번호와 내 번호를 직접 한 번 더 맞춰 보는 것이 안전합니다.</p>\n<p>QR코드가 접히거나 젖어 읽히지 않을 때는 번호를 직접 대조하면 됩니다. 동행복권 누리집에서 해당 회차의 당첨번호 여섯 개와 보너스 번호를 확인하고, 내 복권의 각 게임 줄과 비교합니다. 여섯 개가 모두 같으면 1등, 다섯 개가 같고 나머지 하나가 보너스 번호와 같으면 2등, 다섯 개만 같으면 3등, 네 개가 같으면 4등, 세 개가 같으면 5등입니다. 럭키볼의 <a href="../../draw/">회차별 당첨번호</a> 페이지에서도 지난 회차 번호와 등수별 당첨금을 볼 수 있지만, 최종 확인은 동행복권 공식 사이트에서 하는 것이 기준입니다.</p>\n<h2>온라인으로 산 복권은 구매 내역에서</h2>\n<p>동행복권 누리집에서 산 복권은 실물 용지가 없습니다. 로그인한 뒤 마이페이지의 구매·당첨 내역에서 회차별 결과와 당첨금을 확인할 수 있습니다. 당첨금은 안내에 따라 예치금이나 등록한 계좌로 지급되므로, 종이 복권처럼 은행에 가져갈 필요가 없습니다. 다만 계좌 정보가 바뀌었다면 지급 전에 등록 정보를 확인해 두는 것이 좋습니다.</p>\n<h2>확인할 때 조심할 점</h2>\n<p>첫째, 복권 사진을 다른 사람에게 보내거나 사회관계망에 올리지 마세요. QR코드와 번호가 그대로 노출되면 분쟁의 빌미가 될 수 있습니다. 둘째, 당첨 확인을 미루지 마세요. 당첨금은 지급 개시일로부터 1년 이내에 받아야 하고, 기한이 지나면 청구 권리가 사라져 복권기금으로 들어갑니다. 셋째, 판매점에서 기계로 확인한 뒤에도 복권은 돌려받아 보관하세요. 4등과 5등은 판매점에서 바로 받을 수 있지만, 더 높은 등수는 은행에서 받아야 하므로 실물 복권이 꼭 필요합니다.</p>\n<p>추첨은 매주 토요일 오후 8시 35분경에 진행되고, 당첨번호는 추첨 직후 동행복권 누리집에 공개됩니다. 토요일 밤에 바로 확인하기 어렵다면 일요일에 차분히 맞춰 봐도 늦지 않습니다. 중요한 것은 회차를 정확히 맞추고, 공식 채널로 확인하고, 당첨 복권을 기한 안에 챙기는 세 가지입니다.</p>\n<p class="small mute">출처: 동행복권 로또 6/45 안내와 당첨 확인 안내 (2026-12-27 확인)</p>\n\n<h2>자주 헷갈리는 확인 실수</h2>\n<p>첫째, 보너스 번호를 당첨번호 일곱 개 중 하나로 세는 실수입니다. 등수는 당첨번호 여섯 개 중 몇 개가 맞았는지를 먼저 세고, 다섯 개가 맞았을 때만 보너스 번호를 봅니다. 둘째, 여러 게임을 산 복권에서 한 줄만 확인하고 버리는 실수입니다. 게임마다 번호가 다르므로 모든 줄을 확인해야 합니다. 셋째, 자동 구매 복권을 추첨 전에 버리는 경우입니다. 회차와 추첨일을 확인하고, 추첨이 끝난 뒤에 확인한 복권만 정리하세요. 확인이 끝난 낙첨 복권은 개인정보가 남지 않도록 찢어서 버리는 편이 좋습니다.</p>\n<h2>판매점과 전화로 확인하는 방법</h2><p>휴대폰으로 확인하기 어렵다면 판매점에 복권을 가져가 기계로 확인할 수 있습니다. 이때도 회차가 맞는 복권인지 먼저 살펴보고, 확인이 끝난 뒤 복권을 돌려받았는지 확인하세요. 동행복권 고객센터 전화로도 당첨번호를 안내받을 수 있지만, 최종 대조는 내 복권 번호와 공식 당첨번호를 직접 맞추는 것입니다. 어떤 방법으로 확인하든 기준은 하나입니다. 내 복권의 회차, 그 회차의 공식 당첨번호, 그리고 실물 복권의 보관입니다.</p>'), ('bonus-number', '보너스 번호의 뜻, 2등과 3등을 가르는 한 개', '보너스 번호가 언제 쓰이고 언제 쓰이지 않는지, 2등과 3등의 조건과 확률 차이를 정리했습니다.', '\n<p>로또 6/45 추첨에서는 당첨번호 여섯 개를 뽑은 뒤, 같은 추첨기에서 공 하나를 더 뽑습니다. 이 마지막 공이 보너스 번호입니다. 이름 때문에 \'덤으로 맞는 번호\'처럼 느껴지지만, 실제로는 쓰임이 하나로 정해져 있습니다. 내 번호 여섯 개 중 다섯 개가 당첨번호와 같을 때, 나머지 한 개가 보너스 번호와 같은지를 보는 것입니다. 같으면 2등, 다르면 3등입니다.</p>\n<h2>보너스 번호가 쓰이지 않는 경우</h2>\n<p>여섯 개가 모두 맞은 1등 판정에는 보너스 번호가 들어가지 않습니다. 이미 여섯 개가 다 맞았으므로 더 볼 것이 없습니다. 네 개가 맞은 4등과 세 개가 맞은 5등도 마찬가지입니다. 나머지 번호 중에 보너스 번호가 있어도 등수는 올라가지 않습니다. 예를 들어 당첨번호가 3, 11, 19, 27, 35, 42이고 보너스 번호가 7일 때, 내 번호가 3, 11, 19, 27, 7, 40이면 맞은 개수는 네 개라서 4등입니다. 보너스 번호 7을 맞혔더라도 다섯 개를 맞힌 상태가 아니므로 2등이 되지 않습니다.</p>\n<p>반대로 내 번호가 3, 11, 19, 27, 35, 7이면 당첨번호 다섯 개와 보너스 번호까지 맞혀 2등입니다. 내 번호가 3, 11, 19, 27, 35, 40이면 다섯 개만 맞아 3등입니다. 두 경우의 차이는 마지막 한 개가 보너스 번호인지 아닌지뿐입니다.</p>\n<h2>왜 2등이 3등보다 훨씬 드물까</h2>\n<p>경우의 수로 세어 보면 이유가 분명합니다. 전체 조합은 8,145,060가지입니다. 이 가운데 다섯 개가 맞는 조합은, 맞는 다섯 개를 고르는 여섯 가지 방법에 틀린 한 개를 당첨번호가 아닌 39개 중에서 고르는 경우를 곱한 234가지입니다. 그 234가지 중 틀린 한 개가 보너스 번호인 경우는 여섯 가지뿐이고, 나머지 228가지는 3등입니다. 그래서 2등 확률은 1,357,510분의 1, 3등 확률은 약 35,724분의 1로 큰 차이가 납니다.</p>\n<p>당첨금 배분에서도 이 차이가 반영됩니다. 4등과 5등 고정 당첨금을 먼저 지급하고 남은 금액을 1등 75퍼센트, 2등 12.5퍼센트, 3등 12.5퍼센트로 나누는데, 2등과 3등의 몫이 같아도 당첨자 수가 크게 달라 1인당 금액은 2등이 훨씬 큽니다. 회차마다 2등 당첨자 수가 달라 금액도 함께 흔들리므로, 정확한 금액은 해당 회차 결과를 확인해야 합니다.</p>\n<h2>확인할 때의 요령</h2>\n<p>번호를 맞춰 볼 때는 먼저 당첨번호 여섯 개와 비교해 몇 개가 맞았는지 세고, 다섯 개가 맞았을 때만 보너스 번호를 확인하면 됩니다. 네 개 이하가 맞았다면 보너스 번호는 볼 필요가 없습니다. 럭키볼 회차 페이지에서는 당첨번호 여섯 개 뒤에 더하기 기호와 함께 보너스 번호를 표시하고, 등수별 당첨자 수와 금액을 표로 보여 줍니다. 보너스 번호를 자주 맞히는 번호를 고른다고 확률이 달라지지는 않습니다. 보너스 공도 매회 무작위로 뽑히며, 어떤 조합을 골라도 1등 확률은 8,145,060분의 1로 같습니다.</p>\n<p class="small mute">출처: 동행복권 로또 6/45 소개와 당첨 조건 안내 (2026-12-27 확인)</p>\n\n<h2>보너스 번호 기록은 어떻게 볼까</h2>\n<p>보너스 번호도 회차마다 기록이 쌓입니다. 특정 번호가 보너스로 자주 나왔다는 통계는 있지만, 이는 당첨번호 출현 횟수와 마찬가지로 우연의 범위 안에 있습니다. 보너스 공은 당첨번호 여섯 개를 뽑은 뒤 남은 공 중에서 무작위로 뽑히므로, 지난 회차에 보너스로 나온 번호가 다음 회차에 다시 나올 확률도, 안 나올 확률도 특별하지 않습니다. 보너스 번호를 맞히는 데 유리한 번호 고르기는 없으며, 2등 확률은 어떤 조합을 골라도 1,357,510분의 1로 같습니다.</p>\n<h2>예시로 한 번 더 정리하면</h2><p>당첨번호가 5, 12, 18, 24, 31, 40이고 보너스 번호가 9라고 하겠습니다. 내 번호가 5, 12, 18, 24, 31, 9이면 다섯 개와 보너스까지 맞아 2등입니다. 내 번호가 5, 12, 18, 24, 31, 44이면 다섯 개만 맞아 3등입니다. 내 번호가 5, 12, 18, 24, 9, 44이면 당첨번호 네 개와 보너스 번호를 맞혔지만 4등입니다. 보너스 번호는 다섯 개를 맞힌 사람에게만 의미가 있다는 점을 예시로 기억하면 헷갈리지 않습니다.</p>'), ('prize-tax', '로또 당첨금 세금, 얼마를 떼고 받을까', '당첨금 구간별 세율과 실제 수령액 계산 예시, 신고가 필요한지까지 정리했습니다.', '\n<p>로또 당첨금은 받는 순간 세금을 떼고 입금됩니다. 소득세법에서 복권 당첨금은 기타소득으로 분류되며, 금액 구간에 따라 세율이 다릅니다. 당첨금 200만 원 이하는 비과세라 세금이 없습니다. 그래서 4등 5만 원과 5등 5천 원은 그대로 받습니다. 200만 원을 넘고 3억 원 이하인 구간에는 22퍼센트, 즉 소득세 20퍼센트와 지방소득세 2퍼센트를 합한 비율이 적용됩니다. 3억 원을 넘는 부분에는 33퍼센트, 소득세 30퍼센트와 지방소득세 3퍼센트가 적용됩니다.</p>\n<h2>계산은 구간을 나눠서 합니다</h2>\n<p>중요한 점은 전체 금액에 하나의 세율을 곱하는 것이 아니라, 구간을 나눠 계산한다는 것입니다. 예를 들어 1등 당첨금이 20억 원이라면, 3억 원까지는 22퍼센트인 6,600만 원을 떼고, 나머지 17억 원에는 33퍼센트인 5억 6,100만 원을 떼서, 실제로 받는 돈은 약 13억 7,300만 원입니다. 당첨금이 10억 원이라면 3억 원 구간에서 6,600만 원, 나머지 7억 원에서 2억 3,100만 원을 떼어 약 7억 300만 원을 받습니다.</p>\n<p>당첨자가 여러 명이면 세금은 1인당 당첨금을 기준으로 계산합니다. 같은 회차라도 당첨자 수에 따라 1인당 금액이 달라지므로, 세후 수령액도 함께 달라집니다. 2등과 3등도 같은 기준이 적용됩니다. 3등 당첨금이 200만 원을 넘으면 넘는 금액이 아니라 당첨금 전체를 기준으로 구간 세율이 적용되니, 200만 원을 조금 넘는 경우 실수령액이 오히려 200만 원보다 적어질 수 있습니다. 예를 들어 당첨금이 210만 원이면 22퍼센트인 46만 2천 원을 떼어 163만 8천 원을 받습니다.</p>\n<h2>따로 신고해야 할까</h2>\n<p>복권 당첨금은 지급할 때 세금을 원천징수하므로, 받는 사람이 따로 소득세 신고를 할 필요가 없습니다. 은행에서 당첨금을 받을 때 세금을 뗀 금액이 입금되고, 원천징수 내역이 남습니다. 다만 당첨금을 가족이나 다른 사람에게 나눠 주는 경우에는 증여세 문제가 생길 수 있습니다. 처음부터 공동으로 산 복권이라면 구매 경위를 남겨 두는 것이 좋고, 큰 금액을 나눌 계획이라면 세무 전문가와 먼저 상담하는 편이 안전합니다.</p>\n<p>스피또 같은 즉석복권도 같은 세율 기준이 적용됩니다. 당첨금 200만 원 이하는 비과세, 그 위 구간은 같은 방식으로 세금을 뗍니다. 세율과 기준 금액은 법 개정에 따라 바뀔 수 있으므로, 큰 당첨금을 받게 되면 지급 시점의 동행복권 안내와 은행 안내를 확인하세요. 회차별 당첨금은 <a href="../../draw/">회차별 당첨번호</a> 페이지에서 볼 수 있습니다.</p>\n<p class="small mute">출처: 소득세법, 동행복권 당첨금 지급 안내 (2026-12-27 확인)</p>\n\n<h2>세후 금액을 미리 계산하는 요령</h2>\n<p>당첨금이 3억 원 이하라면 22퍼센트를 떼므로, 당첨금에 0.78을 곱하면 실수령액이 됩니다. 3억 원을 넘으면 3억 원까지의 구간과 넘는 구간을 나눠 계산해야 합니다. 예를 들어 5억 원이면 3억 원 구간에서 6,600만 원, 나머지 2억 원에서 33퍼센트인 6,600만 원을 떼어 약 3억 6,800만 원을 받습니다. 은행에서 안내받는 금액과 다르면 원천징수 내역을 확인하세요. 세율 기준은 법 개정에 따라 달라질 수 있어, 지급 시점의 안내가 최종 기준입니다.</p>\n<h2>공동 구매와 세금</h2><p>여러 사람이 돈을 모아 산 복권이 당첨되면, 세금은 지급받는 사람을 기준으로 원천징수되는 것이 일반적입니다. 이후에 나눠 주는 과정에서 증여세 문제가 생길 수 있으므로, 공동 구매였다면 구매 당시의 기록과 나눌 비율을 남겨 두는 것이 좋습니다. 금액이 크다면 받기 전에 세무 전문가와 상담해, 누가 어떤 방식으로 받는 것이 적절한지 확인하세요. 세금 문제는 당첨 뒤에 서둘러 처리하기보다, 기한 안에서 차분히 준비하는 편이 안전합니다.</p><h2>자주 묻는 세금 질문</h2><p>당첨금을 여러 번 나눠 받을 수 있는지는 지급 방식에 따라 다르므로 은행 안내를 확인하세요. 세금은 지급 시점에 원천징수되므로, 연말정산이나 종합소득세 신고에 따로 넣을 필요가 없습니다. 다만 당첨금으로 부동산을 사거나 다른 소득이 생기면 그 부분은 별도의 세금 문제가 됩니다. 큰 금액일수록 받기 전에 세무 상담을 받는 것이 좋고, 상담 비용보다 잘못 처리했을 때의 비용이 훨씬 큽니다.</p>'), ('claim-howto', '로또 당첨금 받는 방법과 기한', '등수별 지급처, 준비물, 1년이라는 지급 기한과 온라인 구매분의 지급 방식을 정리했습니다.', '\n<p>당첨금을 받는 방법은 등수에 따라 다릅니다. 1등은 NH농협은행 본점에서, 2등과 3등은 NH농협은행 각 지점에서 받습니다. 4등과 5등은 일반 로또 판매점이나 농협은행에서 받을 수 있습니다. 지급은 추첨일 다음 날부터 시작되며, 지급 개시일로부터 1년 이내에 받아야 합니다. 기한이 지나면 당첨금을 청구할 권리가 사라지고, 그 돈은 복권기금으로 들어갑니다. 매년 기한을 넘겨 사라지는 당첨금이 적지 않으니, 확인을 미루지 않는 것이 가장 중요합니다.</p>\n<h2>은행에 갈 때 챙길 것</h2>\n<p>1등부터 3등까지는 당첨 복권 실물과 신분증을 꼭 챙겨 가야 합니다. 당첨금은 복권을 가진 사람에게 지급되므로, 실물이 없으면 사진이나 QR 확인 화면만으로는 받을 수 없습니다. 복권 뒷면에 이름과 연락처를 적어 두면 분실했을 때 본인 것임을 주장하는 데 도움이 됩니다. 다만 적는 과정에서 복권이 훼손되지 않도록 조심하고, 앞면의 번호와 QR코드 부분은 건드리지 마세요.</p>\n<p>은행에서는 복권의 진위와 당첨 여부를 확인한 뒤, 세금을 뗀 금액을 계좌로 입금합니다. 큰 금액은 현금으로 주지 않으므로 입금받을 계좌를 준비해 가는 것이 좋습니다. 1등은 본점에서만 지급하므로, 지방에 사는 경우 이동 계획을 세워야 합니다. 서두를 필요는 없지만 1년 기한 안에만 가면 되니, 차분히 준비해서 방문하세요.</p>\n<h2>판매점에서 받는 4등과 5등</h2>\n<p>4등 5만 원과 5등 5천 원은 판매점에서 현금으로 받거나, 다른 복권으로 바꿀 수 있습니다. 판매점 기계로 당첨을 확인한 뒤에는 복권을 돌려받았는지 확인하세요. 여러 게임 중 일부만 당첨된 복권은 당첨된 게임의 금액을 받고 복권을 돌려받는 방식이 일반적입니다. 아직 추첨하지 않은 회차의 게임이 함께 들어 있는 복권이라면 특히 돌려받아야 합니다.</p>\n<h2>온라인 구매분과 훼손된 복권</h2>\n<p>동행복권 누리집에서 산 복권은 실물이 없으므로, 당첨금이 안내에 따라 예치금이나 등록 계좌로 지급됩니다. 지급 방식과 시점은 동행복권 안내를 확인하세요. 종이 복권이 젖거나 찢어져 번호를 알아보기 어려워지면 지급이 어려울 수 있습니다. 당첨을 확인한 복권은 사진으로 찍어 두고, 원본은 마른 곳에 평평하게 보관하세요. 사진은 본인 확인용으로만 쓰고 다른 사람에게 보내지 않는 것이 좋습니다.</p>\n<p>당첨 확인 자체가 처음이라면 <a href="../check-howto/">로또 번호 확인법</a>을 먼저 보고, 세금이 궁금하면 <a href="../prize-tax/">당첨금 세금 안내</a>를 참고하세요.</p>\n<p class="small mute">출처: 동행복권 당첨금 지급 안내 (2026-12-27 확인)</p>\n\n<h2>기한을 놓치지 않는 습관</h2>\n<p>당첨금 기한을 놓치는 경우는 대부분 복권을 서랍에 넣어 두고 잊는 경우입니다. 복권을 샀다면 추첨일 다음 날 확인하는 습관을 들이고, 당첨 복권은 따로 보관 장소를 정해 두세요. 4등과 5등처럼 작은 금액도 기한이 지나면 받을 수 없습니다. 판매점에서 확인만 하고 금액을 받지 않은 채 복권을 돌려받지 못하는 일도 있으니, 확인 후에는 복권과 금액을 모두 챙겼는지 살펴보세요. 온라인 구매분은 지급 방식이 다르므로 동행복권 안내를 따로 확인해야 합니다.</p>\n<h2>지급처를 방문하기 전에</h2><p>은행 영업시간과 점심시간을 확인하고, 신분증과 당첨 복권, 입금받을 계좌 정보를 챙기세요. 1등은 본점에서만 지급하므로 이동 시간까지 고려해 일정을 잡는 것이 좋습니다. 당첨 복권은 봉투에 넣어 구겨지지 않게 가져가고, 이동 중에는 몸에 지니고 다니세요. 은행에서 확인이 끝나면 세금을 뗀 금액이 계좌로 입금되며, 원천징수 내역을 받을 수 있습니다. 내역은 나중에 필요할 수 있으니 보관해 두세요.</p><h2>판매점 확인 후 복권을 돌려받아야 하는 이유</h2><p>여러 게임이 들어 있는 복권은 당첨된 게임과 그렇지 않은 게임이 섞여 있습니다. 판매점에서 5등 금액을 받았더라도, 아직 추첨하지 않은 게임이 남아 있다면 복권을 돌려받아야 합니다. 확인 기계에 넣은 복권이 어떻게 처리되는지 눈으로 확인하고, 금액과 복권을 모두 챙긴 뒤에 자리를 뜨세요. 작은 금액이라도 기한과 보관의 원칙은 같습니다.</p><p>당첨 확인 방법 자체가 궁금하면 <a href="../check-howto/">번호 확인법 안내</a>를, 당첨 뒤 순서를 정리하고 싶으면 <a href="../winner-checklist/">당첨 후 체크리스트</a>를 함께 보세요.</p>'), ('winner-checklist', '당첨 후 체크리스트, 서두르지 말고 순서대로', '당첨을 확인한 뒤 복권 보관, 기한 확인, 지급처 방문까지 순서대로 정리한 점검 목록입니다.', '\n<p>큰 당첨을 확인하면 누구나 마음이 급해집니다. 하지만 당첨금은 지급 개시일로부터 1년 안에만 받으면 되므로, 당일 바로 은행에 달려갈 필요는 없습니다. 오히려 급하게 움직이다가 복권을 잃어버리거나, 확인되지 않은 소문을 퍼뜨리는 쪽이 위험합니다. 아래 순서를 차분히 따라가면 됩니다.</p>\n<h2>1. 다시 확인하고 복권을 지키기</h2>\n<p>먼저 동행복권 공식 사이트에서 회차와 당첨번호를 다시 확인하고, 내 복권 번호와 한 줄씩 대조합니다. QR 확인 결과만 믿지 말고 직접 맞춰 보는 것이 기준입니다. 확인이 끝나면 복권 뒷면에 이름과 연락처를 적고, 앞뒤를 사진으로 찍어 본인만 볼 수 있는 곳에 보관합니다. 원본은 젖지 않는 곳에 평평하게 넣어 두고, 사진은 다른 사람에게 보내거나 사회관계망에 올리지 마세요. 당첨 사실은 꼭 필요한 사람에게만 알리는 편이 안전합니다.</p>\n<h2>2. 기한과 지급처 확인하기</h2>\n<p>지급은 추첨일 다음 날부터 시작되고 기한은 1년입니다. 달력에 기한을 적어 두면 잊을 일이 없습니다. 1등은 NH농협은행 본점, 2등과 3등은 NH농협은행 각 지점, 4등과 5등은 판매점이나 농협은행에서 받습니다. 온라인으로 산 복권은 동행복권 안내에 따라 예치금이나 등록 계좌로 지급되므로, 등록 계좌가 맞는지 확인하세요.</p>\n<h2>3. 세후 금액을 계산해 두기</h2>\n<p>당첨금 200만 원 이하는 비과세이고, 200만 원 초과 3억 원 이하 구간은 22퍼센트, 3억 원 초과분은 33퍼센트의 세금을 떼고 입금됩니다. 받을 금액을 미리 계산해 두면 은행에서 안내받는 금액과 비교할 수 있습니다. 계산 방법은 <a href="../prize-tax/">당첨금 세금 안내</a>에 예시와 함께 정리해 두었습니다. 세금은 지급할 때 이미 떼므로 따로 신고할 필요는 없습니다.</p>\n<h2>4. 나눌 계획이 있다면 먼저 상담하기</h2>\n<p>당첨금을 가족이나 지인과 나눌 계획이라면, 돈을 옮기기 전에 세무 전문가와 상담하세요. 공동 구매였다면 구매 경위를 보여 줄 기록을 모아 두는 것이 좋고, 단순히 나눠 주는 경우에는 증여세 문제가 생길 수 있습니다. 큰돈이 생겼다는 소식이 알려지면 투자 권유나 대출 권유가 몰릴 수 있으니, 모르는 제안은 일단 거절하고 시간을 두는 편이 낫습니다.</p>\n<h2>5. 은행 방문과 그 이후</h2>\n<p>신분증과 당첨 복권, 입금받을 계좌를 준비해 지급처를 방문합니다. 입금이 확인되면 원천징수 내역을 보관해 두세요. 그다음은 서두르지 말고, 빚이 있다면 정리하고, 나머지는 일정 기간 나눠서 쓰는 계획을 세우는 것이 좋습니다. 당첨은 운이었을 뿐이며, 다음 복권에서 확률이 달라지지는 않습니다. 복권은 만 19세 이상, 여윳돈으로 즐기는 것이 원칙입니다.</p>\n<p class="small mute">출처: 동행복권 당첨금 지급 안내, 소득세법 (2026-12-27 확인)</p>\n\n<h2>하지 말아야 할 것들</h2>\n<p>당첨 소식을 사회관계망에 올리거나, 복권 사진을 공유하거나, 확인되지 않은 투자 제안에 응하는 것은 피하세요. 큰돈을 빌려 달라는 연락이나 고수익을 약속하는 제안은 당첨 소식이 알려진 뒤에 몰리는 경우가 많습니다. 은행 직원을 사칭하는 연락도 조심해야 합니다. 당첨금 지급은 본인이 지급처를 방문해 진행하는 것이 원칙이며, 전화로 계좌 비밀번호나 인증번호를 묻는 경우는 사기입니다. 의심스러운 연락은 끊고 공식 고객센터로 직접 확인하세요.</p>\n<h2>돈을 쓰기 전에 정할 것</h2><p>당첨금을 받으면 먼저 생활비와 비상금을 분리하고, 갚을 빚이 있다면 정리 순서를 정하세요. 나머지는 한 번에 쓰지 말고 기간을 나눠 계획을 세우는 편이 좋습니다. 가족과 나눌 금액, 기부할 금액이 있다면 세금 문제를 먼저 확인한 뒤에 실행하세요. 큰 결정은 당첨 직후의 들뜬 상태에서 내리기보다, 몇 주가 지난 뒤에 다시 검토하는 것이 안전합니다. 당첨은 한 번의 운이며, 생활의 기본은 그대로 유지하는 것이 중요합니다.</p><h2>가족에게 알릴 때</h2><p>당첨 사실을 가족에게 알릴 때도 금액과 계획을 함께 이야기하는 편이 좋습니다. 소문만 퍼지고 계획이 없으면 각자 기대가 커지기 쉽습니다. 나눌 금액이 있다면 세금 문제를 먼저 확인하고, 문서로 남길 필요가 있는 약속은 전문가의 도움을 받아 정리하세요. 당첨은 기쁜 일이지만, 돈의 사용 순서를 정하는 일은 차분할수록 잘 됩니다.</p>'), ('stats-howto', '로또 통계 보는 법, 숫자가 말해 주지 않는 것', '출현 횟수, 홀짝, 합계 통계를 읽는 방법과 통계가 예측이 될 수 없는 이유입니다.', '\n<p>럭키볼 통계 페이지는 1회부터 최신 회차까지 실제로 나온 당첨번호를 센 기록입니다. 번호별 출현 횟수, 홀수와 짝수의 비율, 번호 합계의 분포, 연속번호와 이월수, 역대 1등 당첨금 순위를 볼 수 있습니다. 이런 통계는 역대 추첨이 어땠는지 살펴보는 재미가 있고, 숫자가 무작위로 뽑힐 때 어떤 모습이 되는지 이해하는 데도 도움이 됩니다. 다만 통계를 읽을 때 꼭 기억해야 할 점이 있습니다. 과거 기록은 다음 추첨에 아무런 영향을 주지 않는다는 것입니다.</p>\n<h2>출현 횟수는 평균 근처에 몰리는 게 정상입니다</h2>\n<p>1회부터 1,256회까지 당첨번호는 회차마다 여섯 개씩, 모두 7,536개의 공이 뽑혔습니다. 번호 45개가 똑같은 확률로 뽑힌다면 번호마다 평균 약 167회씩 나오는 것이 정상입니다. 실제로 가장 많이 나온 번호와 가장 적게 나온 번호 사이에는 차이가 있지만, 이는 동전을 여러 번 던지면 앞면과 뒷면 횟수가 정확히 반반으로 맞지 않는 것과 같은 우연의 차이입니다. 많이 나온 번호가 다음에도 잘 나온다는 뜻도, 적게 나온 번호가 이제 나올 때가 됐다는 뜻도 아닙니다.</p>\n<h2>홀짝과 합계도 이론값과 비교해서 보세요</h2>\n<p>1부터 45까지 홀수는 23개, 짝수는 22개입니다. 그래서 여섯 개를 무작위로 뽑으면 홀수 세 개와 짝수 세 개, 또는 네 개와 두 개 조합이 가장 자주 나오는 것이 수학적으로 자연스럽습니다. 번호 합계도 마찬가지입니다. 여섯 번호의 합은 이론상 21부터 255까지 가능하지만, 가운데 값인 138 근처를 만드는 조합의 수가 원래 많아서 실제 기록도 그 근처에 몰립니다. 럭키볼 통계 페이지에서는 실제 기록과 이론값을 막대로 나란히 보여 주므로, 두 막대가 비슷하다는 것 자체가 추첨이 고르게 무작위로 이루어지고 있다는 증거로 읽을 수 있습니다.</p>\n<h2>연속번호와 이월수는 생각보다 흔합니다</h2>\n<p>12와 13처럼 붙은 번호가 함께 나오는 연속번호는 드문 일이 아닙니다. 무작위로 여섯 개를 뽑으면 절반가량의 회차에서 연속번호가 하나 이상 나옵니다. 지난 회차 번호가 다음 회차에 다시 나오는 이월수도 마찬가지입니다. 직전 회차의 여섯 번호 중 하나 이상이 다시 나올 확률은 60퍼센트에 가깝습니다. 그래서 연속번호나 이월수가 나왔다고 해서 특별한 회차인 것은 아니며, 그런 패턴을 골라 산다고 확률이 달라지지도 않습니다.</p>\n<h2>통계는 구경하는 용도로</h2>\n<p>로또 6/45의 모든 번호 조합은 1등 확률이 8,145,060분의 1로 똑같습니다. 통계로 번호를 고르든, 생일 숫자를 고르든, 무작위로 뽑든 확률은 같습니다. 다만 많은 사람이 고르는 조합, 예를 들어 1부터 31 사이의 날짜 숫자만으로 만든 조합은 당첨됐을 때 상금을 나눌 사람이 많을 수 있습니다. 확률이 아니라 나눌 가능성을 줄이고 싶다면 그런 조합을 피하는 정도의 참고는 됩니다. <a href="../../stats/">통계 페이지</a>에서 기록을 직접 확인해 보세요.</p>\n<p class="small mute">자료: 동행복권 공식 추첨 결과 1회부터 최신 회차까지의 집계</p>\n<h2>통계를 볼 때의 질문법</h2><p>통계 페이지를 볼 때는 \'이 숫자가 이론값과 얼마나 다른가\'를 묻는 것이 좋습니다. 실제 기록이 이론값 근처에 있다면 추첨이 무작위로 잘 이루어지고 있다는 뜻입니다. 반대로 특정 번호의 출현 횟수가 평균보다 많거나 적은 것은, 표본이 쌓이는 과정에서 생기는 자연스러운 흔들림입니다. 회차가 더 쌓일수록 비율은 이론값에 가까워지는 경향이 있지만, 그 경향이 다음 한 번의 결과를 보장하지는 않습니다. 통계는 기록을 이해하는 도구이지, 미래를 맞히는 도구가 아닙니다.</p><h2>합계와 구간 통계 읽는 법</h2><p>번호 합계가 가운데에 몰리는 것은 조합의 수 때문입니다. 합이 138 근처인 조합은 만드는 방법이 많고, 합이 21이나 255에 가까운 조합은 만드는 방법이 적습니다. 그래서 합계 분포가 종 모양으로 나타나는 것은 당연합니다. 구간별 출현도 마찬가지입니다. 41부터 45까지의 구간은 번호가 다섯 개뿐이라 다른 구간의 절반 정도만 나오는 것이 정상입니다. 이런 구조를 알고 보면, 통계표의 숫자가 이상해 보일 때 이유를 스스로 설명할 수 있습니다.</p>'), ('probability', '로또 1등 확률 814만 분의 1, 무슨 뜻일까', '8,145,060분의 1이라는 숫자가 얼마나 작은지, 등수별 확률과 함께 감으로 이해하는 글입니다.', '\n<p>로또 6/45는 1부터 45까지의 숫자 중 여섯 개를 고르는 방식입니다. 고를 수 있는 조합의 수는 45개 중 여섯 개를 순서 없이 고르는 경우의 수로, 계산하면 8,145,060가지입니다. 그중 1등 조합은 단 하나뿐이므로 1등 확률은 8,145,060분의 1입니다. 어떤 번호를 골라도, 어떤 방식으로 골라도 이 확률은 바뀌지 않습니다. 자동이든 수동이든, 통계로 고르든 생일 숫자로 고르든 마찬가지입니다.</p>\n<h2>감으로 바꿔 보면</h2>\n<p>매주 한 장씩 산다고 가정해 보겠습니다. 평균적으로 1등이 한 번 나오려면 814만 주, 즉 15만 년 넘게 사야 하는 수준입니다. 물론 평균은 평균일 뿐입니다. 첫 장에 당첨되는 사람도 있고, 평생 사도 안 되는 사람도 있습니다. 확률은 개인의 결과를 보장하지 않고, 수많은 사람과 수많은 회차를 모았을 때의 비율을 말할 뿐입니다. 실제로 매주 수천만 장이 팔리기 때문에, 1등 당첨자는 매주 여러 명씩 나옵니다. 개인에게는 극히 드문 일이 전체로 보면 매주 일어나는 셈입니다.</p>\n<h2>등수별 확률도 함께 보세요</h2>\n<p>2등은 다섯 개와 보너스 번호까지 맞춰야 해서 1,357,510분의 1, 3등은 다섯 개 일치로 약 35,724분의 1입니다. 4등은 네 개 일치로 약 733분의 1, 5등은 세 개 일치로 45분의 1입니다. 5등 5천 원은 마흔다섯 장에 한 장꼴로 나오는 셈이라, 자주 산다면 가끔 만나는 것이 정상입니다. 반대로 3등 이상은 평생 한 번 만나기도 어려운 수준입니다. 당첨금을 기대하고 사는 돈이라면, 그 돈은 대부분 돌아오지 않는다고 생각하는 편이 현실적입니다.</p>\n<h2>여러 장 사면 확률은 그만큼만 오릅니다</h2>\n<p>서로 다른 조합으로 열 장을 사면 1등 확률은 814,506분의 1이 됩니다. 열 배가 되긴 하지만 여전히 극히 작습니다. 같은 번호를 열 장 사면 확률은 그대로이고, 당첨됐을 때 몫만 늘어납니다. 금액을 늘리는 것보다, 잃어도 생활에 지장이 없는 범위에서 가볍게 즐기는 것이 중요합니다. 복권은 만 19세 이상만 살 수 있고, 도박 문제 상담은 한국도박문제예방치유원 1336에서 24시간 무료로 받을 수 있습니다.</p>\n<p>확률을 이해하면 통계나 명당 같은 이야기도 차분히 볼 수 있습니다. 과거에 많이 나온 번호, 1등이 자주 나온 판매점 모두 다음 추첨의 확률을 바꾸지 못합니다. 로또는 당첨을 기대하는 투자가 아니라, 토요일 저녁의 작은 재미로 보는 것이 맞습니다.</p>\n<p class="small mute">자료: 조합 계산값과 동행복권 로또 6/45 안내</p>\n<h2>확률과 기대값은 다릅니다</h2><p>로또 한 장의 가격은 1,000원이고, 판매액의 절반가량이 당첨금으로 배분됩니다. 단순히 계산하면 한 장을 살 때 평균적으로 돌아오는 금액은 가격의 절반 수준입니다. 그래서 로또는 돈을 불리는 수단이 될 수 없습니다. 그럼에도 사람들이 사는 이유는, 작은 금액으로 토요일 저녁의 기대감을 즐기기 때문입니다. 그 재미의 값으로 1,000원을 쓰는 것이라면 괜찮지만, 생활비를 줄여 가며 사는 것은 확률로도, 기대값으로도 맞지 않습니다. 예산을 정해 두고 그 안에서만 즐기세요.</p><h2>당첨자가 매주 나오는 이유</h2><p>개인 확률이 극히 작아도, 매주 팔리는 복권의 수가 수천만 장이면 1등 당첨자는 매주 나옵니다. 이는 확률이 높아서가 아니라 시도 횟수가 많기 때문입니다. 뉴스의 당첨자 소식만 보면 당첨이 흔한 일처럼 느껴질 수 있지만, 그 뒤에는 당첨되지 않은 수많은 복권이 있습니다. 이 차이를 이해하면 확률을 과대평가하지 않게 됩니다. 로또는 작은 돈으로 기대감을 사는 재미로만 보는 것이 맞습니다.</p><p>등수별 조건이 궁금하면 <a href="../bonus-number/">보너스 번호 안내</a>를 함께 보세요.</p><p>확률을 숫자로 이해하면 번호를 고르는 방식에 대한 고민도 줄어듭니다. 어떤 방식도 확률을 바꾸지 못하므로, 좋아하는 숫자를 고르든 무작위로 뽑든 결과는 같습니다. 다만 많은 사람이 고르는 조합은 당첨됐을 때 나눌 사람이 많을 수 있어, 그 점만 피하고 싶다면 날짜 숫자만으로 만든 조합이나 연속된 숫자 조합을 피하는 정도의 선택은 할 수 있습니다. 이는 확률이 아니라 몫에 대한 이야기입니다.</p>'), ('draw-time', '로또 추첨 시간과 판매 마감 시간', '토요일 판매 마감과 추첨 방송 시간, 당첨 확인과 지급 시작 시점을 정리했습니다.', '\n<p>로또 6/45는 매주 토요일에 추첨합니다. 해당 회차의 판매는 토요일 오후 8시에 마감되고, 추첨은 오후 8시 35분경에 진행됩니다. 마감 시간이 지난 뒤에 산 복권은 다음 회차 복권이 됩니다. 그래서 토요일 저녁에 복권을 살 때는 용지에 인쇄된 회차와 추첨일을 꼭 확인해야 합니다. 오후 8시를 조금 넘겨 샀다면 그 복권은 다음 주 토요일에 추첨하는 회차입니다.</p>\n<h2>추첨 방송과 결과 공개</h2>\n<p>추첨은 MBC에서 생방송으로 볼 수 있고, 방송 사정에 따라 시작 시각이 조금 달라질 수 있습니다. 당첨번호는 추첨 직후 동행복권 누리집에 공개되며, 뉴스에서도 확인할 수 있습니다. 럭키볼도 토요일 밤에 최신 회차를 반영하지만, 공식 확인은 동행복권 사이트에서 하는 것이 정확합니다. 지난 회차 번호와 당첨금은 <a href="../../draw/">회차별 당첨번호</a> 페이지에서 볼 수 있습니다.</p>\n<h2>판매 시간은 요일마다 다릅니다</h2>\n<p>판매점에서는 보통 매일 아침부터 밤까지 복권을 팔지만, 정확한 영업시간은 판매점마다 다릅니다. 동행복권 누리집에서 사는 온라인 복권도 판매 가능 시간이 정해져 있고, 토요일 오후 8시 마감은 같습니다. 마감 직전에는 접속이 몰릴 수 있으니, 온라인으로 살 계획이라면 여유를 두고 사는 편이 좋습니다. 복권은 만 19세 이상만 구매할 수 있으며, 온라인 구매에도 본인 확인과 구매 한도가 적용됩니다.</p>\n<h2>당첨금 지급은 다음 날부터, 기한은 1년</h2>\n<p>당첨금 지급은 추첨일 다음 날부터 시작됩니다. 토요일 밤에 당첨을 확인했더라도 은행 지급은 월요일 영업일부터 가능한 경우가 많습니다. 지급 기한은 지급 개시일로부터 1년이며, 기한이 지나면 당첨금을 받을 권리가 사라지고 복권기금으로 들어갑니다. 받는 곳은 등수마다 다르므로 <a href="../claim-howto/">당첨금 받는 방법 안내</a>를 참고하세요.</p>\n<p>정리하면 토요일 오후 8시 마감, 오후 8시 35분경 추첨, 결과는 동행복권 누리집에서 확인, 지급은 다음 날부터 1년 이내입니다. 이 네 가지만 기억하면 회차를 헷갈리거나 기한을 놓치는 일을 피할 수 있습니다.</p>\n<p class="small mute">출처: 동행복권 로또 6/45 안내 (2026-12-27 확인)</p>\n<h2>토요일 저녁 일정으로 정리하면</h2><p>토요일 오후 8시에 해당 회차 판매가 마감되고, 오후 8시 35분경 추첨이 진행되며, 결과는 곧바로 동행복권 누리집에 공개됩니다. 당첨 확인은 그날 밤에 해도 되고 일요일에 해도 됩니다. 당첨금 지급은 추첨일 다음 날부터 시작되지만 은행 지급은 영업일을 따릅니다. 기한은 지급 개시일로부터 1년입니다. 이 흐름을 기억하면 마감 직전에 서두르거나, 회차를 헷갈리거나, 기한을 놓치는 일을 대부분 피할 수 있습니다.</p><h2>마감 시간을 놓쳤다면</h2><p>토요일 오후 8시를 넘겨 산 복권은 다음 회차 복권입니다. 그날 밤 추첨 결과와 맞춰 봐도 당연히 맞지 않으므로, 용지의 회차와 추첨일을 확인하고 다음 토요일까지 보관하세요. 반대로 마감 전에 산 복권은 그날 밤 추첨 대상입니다. 온라인 구매는 마감 직전에 접속이 몰릴 수 있어, 여유 있게 사는 편이 좋습니다. 판매점 영업시간은 가게마다 다르므로, 늦은 시간에 살 계획이라면 미리 확인하세요.</p><p>추첨 뒤 확인 순서는 <a href="../check-howto/">번호 확인법 안내</a>에 정리해 두었습니다.</p><p>공휴일이 토요일과 겹쳐도 추첨 일정은 원칙적으로 같습니다. 다만 방송 편성에 따라 추첨 방송 시각이 달라질 수 있으므로, 정확한 결과는 동행복권 누리집 공지를 기준으로 확인하세요. 판매점 휴무는 가게마다 달라, 연휴 기간에는 평소 가던 판매점이 문을 닫을 수 있습니다. 온라인 구매도 판매 가능 시간이 정해져 있어, 마감 시간과 판매 시간을 함께 확인하는 습관이 좋습니다.</p><p>정리하면 마감은 토요일 오후 8시, 추첨은 오후 8시 35분경, 지급은 다음 날부터 1년 이내입니다.</p>'), ('speetto-howto', '스피또 출고율과 남은 당첨, 어떻게 볼까', '즉석복권 스피또의 출고율과 남은 1등 수량이 뜻하는 것과 뜻하지 않는 것을 정리했습니다.', '\n<p>스피또는 긁어서 바로 결과를 확인하는 즉석복권입니다. 스피또 2000, 스피또 1000, 스피또 500 세 종류가 회차별로 발행되며, 회차마다 정해진 수량과 당첨 구성이 있습니다. 동행복권은 회차별 발행내역으로 판매점 입고율과 1등, 2등, 3등의 남은 수량을 공개합니다. 럭키볼 <a href="../../speetto/">스피또 현황 페이지</a>는 이 공식 발행내역을 정리해 보여 줍니다.</p>\n<h2>출고율은 판매점에 나간 비율입니다</h2>\n<p>출고율, 즉 판매점 입고율은 전체 발행 물량 중 판매점으로 공급된 비율입니다. 100퍼센트에 가까울수록 대부분의 물량이 이미 판매점에 나갔다는 뜻입니다. 다만 판매점에 나간 물량이 전부 팔린 것은 아닙니다. 판매점 진열대에 남아 있는 재고도 입고된 물량에 포함되므로, 출고율이 높다고 해서 그만큼 소비자에게 팔렸다는 뜻은 아닙니다. 반대로 출고율이 낮은 회차는 아직 창고에 물량이 남아 있어, 판매가 더 이어질 수 있다는 정도로 읽으면 됩니다.</p>\n<h2>남은 1등 수량은 지급 완료 기준입니다</h2>\n<p>남은 당첨 수량은 당첨자가 당첨금을 실제로 받아 간 뒤에 줄어드는 방식으로 집계됩니다. 그래서 이미 팔린 복권이라도 당첨자가 아직 찾아가지 않았다면 남은 수량에 그대로 남아 있을 수 있습니다. 남은 1등이 있다고 해서 그 복권이 어느 판매점에 있는지, 아직 팔리지 않았는지는 알 수 없습니다. 즉석복권은 인쇄할 때 당첨이 무작위로 섞여 배포되므로, 출고율과 남은 수량을 보고 사도 당첨 확률이 높아지지 않습니다.</p>\n<h2>현황을 보는 올바른 용도</h2>\n<p>스피또 현황은 참고용 정보입니다. 어떤 회차가 아직 판매 중인지, 판매 기한과 지급 기한이 언제까지인지 확인하는 데 쓰는 것이 알맞습니다. 회차마다 판매 종료일과 지급 기한이 정해져 있어, 기한이 지난 복권은 당첨이어도 받을 수 없습니다. 산 복권은 미루지 말고 긁어 확인하고, 당첨 복권은 기한 안에 챙기세요. 당첨금 세금은 로또와 같은 기준으로, 200만 원 이하는 비과세이고 그 위 구간은 세금을 떼고 받습니다.</p>\n<p>스피또도 복권이므로 만 19세 이상만 살 수 있습니다. 남은 1등이 많다는 이유로 평소보다 많이 사는 것은 권하지 않습니다. 현황은 구경하는 정보로, 구매는 여윳돈 범위에서 가볍게 하는 것이 원칙입니다.</p>\n<p class="small mute">출처: 동행복권 공식 즉석식 복권 발행내역 (기준일은 현황 페이지에 표시)</p>\n<h2>회차와 기한을 확인하는 습관</h2><p>스피또는 회차마다 판매 기간과 지급 기한이 다릅니다. 현황 페이지에서 판매 중인 회차와 기한을 확인하고, 산 복권은 그 자리에서 긁어 확인하는 습관이 좋습니다. 긁지 않은 복권을 모아 두면 기한을 넘기기 쉽습니다. 당첨 복권은 금액에 따라 판매점이나 은행에서 받을 수 있으며, 큰 금액은 신분증이 필요합니다. 남은 당첨 수량은 참고 정보일 뿐이므로, 현황을 보고 구매량을 늘리는 것은 권하지 않습니다.</p><h2>스피또 종류별 차이</h2><p>스피또 2000은 한 장 2,000원에 1등 당첨금이 가장 크고, 스피또 1000과 500은 가격과 당첨금 규모가 그만큼 작습니다. 가격이 비싸다고 당첨 확률이 비례해서 높아지는 것은 아니며, 회차마다 당첨 구성과 수량이 정해져 있습니다. 현황 페이지에서는 종류별로 판매 중인 회차와 남은 당첨 수량을 나눠 보여 주므로, 내가 산 복권의 종류와 회차를 먼저 확인하고 비교하세요. 기한이 지난 회차의 복권은 당첨이어도 지급받을 수 없습니다.</p><p>현황 페이지의 기준일도 함께 확인하세요. 발행내역은 동행복권이 공개한 시점의 자료라서, 확인한 날짜 이후에 판매가 진행되면 출고율과 남은 수량이 달라질 수 있습니다. 럭키볼은 기준일을 페이지에 표시하므로, 자료가 얼마나 최근 것인지 보고 판단하면 됩니다. 오래된 기준일의 수치를 현재 상황으로 단정하지 않는 것이 중요합니다. 최신 발행내역은 동행복권 공식 사이트에서 확인할 수 있습니다.</p>'), ('store-howto', '로또 명당 보는 법, 순위가 말해 주지 않는 것', '1등 배출 판매점 순위를 읽는 방법과, 명당에서 사도 확률이 같은 이유를 정리했습니다.', '\n<p>로또 명당은 과거에 1등 당첨 복권을 여러 번 배출한 판매점을 말합니다. 동행복권은 당첨 판매점 조회로 회차별 1등 배출 판매점을 공개하는데, 럭키볼은 이 자료를 모아 전국과 지역별 순위를 보여 줍니다. 공개 자료는 제262회부터 제공되므로, 그 이전 회차의 1등 판매점은 순위에 들어 있지 않습니다. 순위를 볼 때는 이 집계 범위를 먼저 확인하는 것이 좋습니다.</p>\n<h2>명당에서 1등이 자주 나오는 이유</h2>\n<p>가장 큰 이유는 판매량입니다. 사람이 많이 모이는 곳의 판매점은 복권이 훨씬 많이 팔리므로, 1등이 나올 기회 자체가 많습니다. 한 장의 1등 확률이 8,145,060분의 1로 같아도, 백만 장을 파는 가게와 만 장을 파는 가게는 1등이 나올 가능성이 다릅니다. 그래서 명당 순위는 \'운이 좋은 가게\' 순위라기보다 \'많이 팔리는 가게\' 순위에 가깝습니다. 어느 판매점에서 사든 내가 산 한 장의 확률은 똑같습니다.</p>\n<h2>순위를 읽을 때 확인할 것</h2>\n<p>첫째, 폐점한 판매점은 순위에서 제외했는지 확인하세요. 럭키볼은 지금은 문을 닫은 판매점을 순위에서 빼고, 폐점 여부가 확인된 곳은 표시합니다. 그래도 이전이나 상호 변경이 있었을 수 있어, 찾아가기 전에 현재 영업 여부를 확인하는 편이 좋습니다. 둘째, 자동과 수동 구분을 보세요. 1등 배출 기록에는 자동 구매와 수동 구매가 섞여 있으며, 어느 쪽이 유리하다는 뜻은 아닙니다. 셋째, 지역 페이지는 시와 군, 구 단위로 나뉘어 있어 우리 동네 판매점을 찾기 쉽지만, 동네에 명당이 없다고 아쉬워할 필요는 없습니다.</p>\n<h2>명당을 대하는 태도</h2>\n<p>명당에 들르는 것 자체는 재미가 될 수 있습니다. 여행길에 유명한 판매점에서 한 장 사 보는 정도는 가벼운 즐거움입니다. 다만 줄을 서서 평소보다 많이 사거나, 명당이라는 이유로 지출을 늘리는 것은 권하지 않습니다. 확률은 그대로이고, 지출만 늘어납니다. 인터넷으로 산 1등도 적지 않다는 점이, 장소가 확률을 바꾸지 않는다는 증거이기도 합니다.</p>\n<p>럭키볼 <a href="../../store/">로또 명당 페이지</a>에서는 지역별 순위와 최근 회차 1등 판매점을 볼 수 있습니다. 자료 기준 회차는 페이지에 표시되어 있으니, 최신 회차 판매점이 아직 반영되지 않았을 수 있다는 점도 함께 확인하세요.</p>\n<p class="small mute">자료: 동행복권 당첨 판매점 조회 공개 자료</p>\n<h2>지역 순위를 볼 때의 주의점</h2><p>인구가 많은 지역은 판매점도 많고 판매량도 많아 1등 배출 횟수가 자연히 많습니다. 반대로 인구가 적은 지역은 명당으로 꼽히는 판매점이 적을 수 있습니다. 이는 그 지역 복권의 확률이 낮다는 뜻이 아닙니다. 지역 순위는 어디에 많이 팔리는 판매점이 있는지를 보여 주는 자료로 읽는 것이 맞습니다. 우리 동네 판매점에서 사든, 유명한 명당에서 사든, 인터넷으로 사든 한 장의 확률은 8,145,060분의 1로 같습니다.</p><h2>자동과 수동 기록 읽는 법</h2><p>명당 기록에는 자동 구매와 수동 구매가 함께 표시됩니다. 자동 1등이 많다고 해서 자동이 유리한 것은 아닙니다. 자동 구매 비율 자체가 높기 때문에 배출 기록에도 자동이 많이 나타나는 것입니다. 수동으로 고른 번호든 기계가 뽑은 번호든 확률은 같습니다. 기록은 과거에 어떤 방식으로 산 복권이 당첨됐는지를 보여 줄 뿐, 앞으로의 방식을 정해 주지 않습니다.</p><p>지역별 순위는 <a href="../../store/">로또 명당 페이지</a>에서 확인할 수 있습니다.</p><p>판매점 자료의 기준 회차도 확인하세요. 럭키볼 명당 순위는 동행복권 공개 자료를 모아 만든 것으로, 최신 회차의 1등 판매점이 아직 반영되지 않았을 수 있습니다. 페이지에 표시된 집계 범위를 보고, 그 범위 안의 기록으로 이해하면 됩니다. 폐점한 판매점은 순위에서 제외했지만 이전이나 상호 변경은 반영이 늦을 수 있어, 방문 전에는 현재 영업 여부를 따로 확인하는 편이 좋습니다.</p>'), ('lottery-fund', '복권기금은 어디에 쓰일까', '복권 판매액에서 당첨금을 뺀 돈이 복권기금으로 조성되어 공익사업과 법정배분에 쓰이는 구조입니다.', '\n<p>복권을 사면 그 돈은 어디로 갈까요. 판매액의 절반가량은 당첨금으로 돌아가고, 판매점 수수료와 운영비를 뺀 나머지가 복권기금으로 조성됩니다. 복권기금은 복권 및 복권기금법에 따라 복권 사업으로 생긴 재원을 투명하고 효율적으로 관리하고 사용하기 위해 설치된 기금입니다. 당첨금을 기한 안에 찾아가지 않아 소멸한 금액도 복권기금으로 들어갑니다.</p>\n<h2>65퍼센트는 공익사업에</h2>\n<p>복권기금의 65퍼센트는 복권위원회가 선정한 공익사업에 쓰입니다. 대표적인 용도는 임대주택 건설 같은 저소득층 주거 안정 지원과, 장애인, 청소년 등 소외계층을 위한 복지사업입니다. 저소득층 학생을 지원하는 장학사업이나 학교 밖 청소년 지원처럼, 일상에서 만나는 복지 사업의 재원 중 일부가 복권기금인 경우도 있습니다. 어떤 사업을 지원할지는 복권위원회가 선정하고, 사용 내역은 복권위원회 누리집에서 공개됩니다.</p>\n<h2>35퍼센트는 법정배분 기관에</h2>\n<p>나머지 35퍼센트는 법으로 정해진 기관들에 배분됩니다. 과학기술진흥기금, 중소기업 창업과 진흥을 위한 기금, 국민체육진흥, 문화와 예술, 국가유산 보호, 지방자치단체 지원 등이 여기에 속합니다. 배분 비율은 법령으로 정해져 있고, 복권위원회가 자금 수요와 평가 결과를 보고 일정 범위에서 조정할 수 있습니다. 그래서 복권 한 장의 돈은 당첨금만이 아니라 과학, 체육, 문화, 복지 같은 여러 분야로 나뉘어 흘러갑니다.</p>\n<h2>알아 두면 좋은 점</h2>\n<p>복권기금이 공익에 쓰인다는 사실이 당첨 확률을 바꾸지는 않습니다. 로또 한 장의 1등 확률은 8,145,060분의 1로 같고, 기금 용도를 안다고 해서 더 많이 사야 할 이유가 되지도 않습니다. 다만 내가 산 복권의 돈이 어디에 쓰이는지 아는 것은, 결과를 기다리는 재미와 별개로 알아 둘 만한 정보입니다. 연도별 기금 규모와 사업별 사용 내역은 기획재정부 복권위원회 누리집에서 확인할 수 있습니다.</p>\n<p>복권은 만 19세 이상만 살 수 있습니다. 공익에 쓰인다는 이유로 무리해서 사는 것은 권하지 않으며, 여윳돈으로 가볍게 즐기는 범위에서만 의미가 있습니다.</p>\n<p class="small mute">출처: 복권 및 복권기금법, 기획재정부 복권위원회 안내 (2026-12-27 확인)</p>\n<h2>기금 사용 내역은 공개됩니다</h2><p>복권기금이 어디에 얼마만큼 쓰였는지는 복권위원회 누리집에서 확인할 수 있습니다. 공익사업과 법정배분 사업의 내역이 공개되므로, 관심 있는 분야에 기금이 어떻게 쓰이는지 직접 살펴볼 수 있습니다. 당첨금을 찾아가지 않아 소멸한 금액도 기금으로 들어가 공익에 쓰입니다. 다만 이는 기한을 놓쳐도 괜찮다는 뜻이 아닙니다. 당첨금은 1년 기한 안에 받는 것이 원칙이고, 기금 용도는 그와 별개의 정보입니다.</p><h2>복권기금과 당첨금의 관계</h2><p>판매액에서 당첨금과 수수료, 운영비를 뺀 나머지가 기금으로 조성되므로, 판매액이 늘면 당첨금 총액과 기금 규모가 함께 늘어나는 구조입니다. 이월로 당첨금이 커지는 회차에도 기금 조성의 기본 구조는 같습니다. 기금이 공익에 쓰인다는 점은 복권 제도의 한 부분이지만, 개인의 당첨 확률과는 무관합니다. 제도를 이해하는 정보로만 받아들이고, 구매 여부는 여윳돈 범위에서 정하세요.</p><p>당첨금 세금과 지급 방법은 <a href="../prize-tax/">세금 안내</a>와 <a href="../claim-howto/">받는 방법 안내</a>를 참고하세요.</p><p>복권기금 사업은 해마다 선정과 평가를 거칩니다. 같은 분야라도 연도에 따라 지원 사업과 규모가 달라질 수 있으므로, 특정 사업이 계속 지원된다고 단정하기보다 복권위원회 누리집의 연도별 자료를 확인하는 것이 정확합니다. 기금의 큰 구조, 즉 65퍼센트 공익사업과 35퍼센트 법정배분은 법으로 정해져 있지만, 세부 사업은 그 안에서 바뀝니다.</p>')]
page("guide/index.html", "럭키볼 안내 글 | 럭키볼",
     "로또 번호 확인법, 보너스 번호, 당첨금 세금과 받는 방법, 통계와 확률, 명당과 복권기금, 돌림판 사용법을 쉬운 말로 정리한 안내 글 모음입니다.",
     "<p>로또와 럭키볼 도구를 쓸 때 자주 궁금한 점을 쉬운 말로 정리했어요. 공식 안내를 바탕으로 쓰며, 당첨을 예측하거나 확률이 높아진다고 말하지 않습니다.</p><div class='cards'>"
     + "".join(f"<a href='{s}/'><b>{esc(t)}</b><span>{esc(d)}</span></a>" for s, t, d, _b in GUIDES)
     + "</div>",
     h1="럭키볼 안내 글", prio="0.7")
GUIDE_RELATED = {
    "bonus-number": "<p>회차별 당첨번호와 보너스 번호는 <a href='../../draw/'>회차별 당첨번호</a>에서, 맞춰 보는 순서는 <a href='../check-howto/'>로또 번호 확인법 안내 글</a>에서 확인하세요.</p>",
    "probability": "<p>과거 기록을 어떻게 읽어야 하는지는 <a href='../stats-howto/'>로또 통계 보는 법 안내 글</a>과 <a href='../../stats/'>통계 페이지</a>를 함께 보세요.</p>",
}
for _slug, _title, _desc, _body in GUIDES:
    page(f"guide/{_slug}/index.html", f"{_title} | 럭키볼", _desc,
         _body + GUIDE_RELATED.get(_slug, "") + "<p><a href='../'>안내 글 목록</a> · <a href='../../play/'>돌림판·사다리·제비뽑기</a></p>",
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
open(os.path.join(SRC, "enc.txt"), "w", encoding="utf-8", newline="\n").write(enc)
open(os.path.join(SRC, "prize.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(prize, separators=(",", ":")))
tpl = open(os.path.join(SRC, "template.html"), encoding="utf-8").read()
write_if_changed(os.path.join(ROOT, "index.html"),
    tpl.replace("__ENC__", enc)
    .replace("__PRIZE__", json.dumps(prize, separators=(",", ":")))
    .replace("__SG_COUNT__", str(SG_COUNT)),
    SITE + "/")
urls.insert(0, (SITE + "/", "1.0"))

# ---------- 브랜드 404 ----------
page("404.html", "페이지를 찾을 수 없어요 | 럭키볼", "주소가 바뀌었거나 없어진 페이지입니다.",
     "<p>주소가 바뀌었거나 없어진 페이지예요.</p><div class='pn'><a class='btn p' href='./'>럭키볼 홈으로 가기</a><a class='btn' href='draw/'>회차별 당첨번호</a></div>",
     h1="페이지를 찾을 수 없어요", prio="0.1")
# 404는 page()에서 sitemap 목록에 넣지 않는다


# ---------- 파비콘 · og 이미지 (빌드로 생성) ----------
open(os.path.join(ROOT, "favicon.svg"), "w", encoding="utf-8", newline="\n").write(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="14" fill="#111b48"/>'
    '<circle cx="32" cy="32" r="21" fill="#fbc400"/>'
    '<ellipse cx="25" cy="24" rx="7" ry="5" fill="#ffffff" opacity="0.75"/>'
    '<text x="32" y="41" font-family="sans-serif" font-size="24" font-weight="900" fill="#ffffff" text-anchor="middle">7</text></svg>\n')


def write_og_png(path):
    """1200x630 og 이미지를 표준 라이브러리만으로 만든다 (남색 배경 + 컬러 공)."""
    W, H = 1200, 630
    balls = [(300, 315, 150, (251, 196, 0)), (560, 250, 110, (105, 200, 242)),
             (760, 360, 130, (255, 114, 114)), (960, 240, 95, (176, 216, 64)),
             (1010, 450, 70, (170, 170, 170))]
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        base = (17, 27, 72) if y < H // 2 else (11, 18, 48)
        row = bytearray(bytes(base) * W)
        for cx, cy, r, col in balls:
            dy = y - cy
            if abs(dy) > r:
                continue
            dx = int((r * r - dy * dy) ** 0.5)
            x0, x1 = max(0, cx - dx), min(W, cx + dx)
            row[x0 * 3:x1 * 3] = bytes(col) * (x1 - x0)
            # 하이라이트
            hy = y - (cy - r // 3)
            hr = max(8, r // 4)
            if abs(hy) <= hr:
                hdx = int((hr * hr - hy * hy) ** 0.5)
                hx0, hx1 = max(0, cx - r // 3 - hdx), min(W, cx - r // 3 + hdx)
                row[hx0 * 3:hx1 * 3] = bytes((255, 255, 255)) * (hx1 - hx0)
        raw += row
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    open(path, "wb").write(png)


write_og_png(os.path.join(ROOT, "og.png"))

# ---------- 오래된 생성 페이지 정리 (폐점만 남은 지역 등 stub 제거) ----------
GENERATED.add("index.html")
for _dir in ("draw", "store", "guide", "stats", "speetto", "play"):
    _base = os.path.join(ROOT, _dir)
    if not os.path.isdir(_base):
        continue
    for _root, _dirs, _files in os.walk(_base, topdown=False):
        for _f in _files:
            if _f.endswith(".html"):
                _rel = os.path.relpath(os.path.join(_root, _f), ROOT).replace("\\", "/")
                if _rel not in GENERATED:
                    os.remove(os.path.join(_root, _f))
        if _root != _base and not os.listdir(_root):
            os.rmdir(_root)

# ---------- 사이트맵 ----------
today = dt.date.today().isoformat()
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
sm += [f"<url><loc>{u}</loc><lastmod>{today if u in CHANGED_URLS or u not in OLD_LASTMOD else OLD_LASTMOD[u]}</lastmod><priority>{p}</priority></url>" for u, p in urls]
sm.append("</urlset>")
open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8", newline="\n").write("\n".join(sm) + "\n")
open(os.path.join(ROOT, "ads.txt"), "w", encoding="utf-8", newline="\n").write("google.com, pub-1072332630095582, DIRECT, f08c47fec0942fa0\n")
print(f"페이지 {len(urls)}개 생성 (최신 {N}회)")
