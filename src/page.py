import sys
head='''<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="naver-site-verification" content="0d904a69c90e1ae6cebe5a46494e1b781f6d8ecc" /><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="claude:search" content="{search}">
<link href="https://fonts.googleapis.com/css2?family=Black+Han+Sans&family=Noto+Sans+KR:wght@400;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#f4f1ec,#141210);--panel:light-dark(#fff,#1f1c19);--ink:light-dark(#16130f,#f3efe8);--mute:light-dark(#625b52,#b2a99d);--line:light-dark(#e3ddd4,#36312b)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}html,body{{margin:0}}
body{{background:var(--bg);color:var(--ink);font:16px/1.75 "Noto Sans KR",system-ui,sans-serif}}
header{{background:#22306e;color:#fff}}
.in{{max-width:820px;margin:0 auto;padding:0 max(5vw,16px)}}
.nav{{display:flex;gap:14px;align-items:center;flex-wrap:wrap;padding-block:14px}}
.nav a{{color:#fff;text-decoration:none;font-weight:700}}
.brand{{font-family:"Black Han Sans",sans-serif;font-size:26px;font-weight:400!important;margin-right:auto}}
h1,h2{{font-family:"Black Han Sans","Noto Sans KR",sans-serif;font-weight:400;line-height:1.15}}
h1{{font-size:clamp(32px,5vw,44px);margin:36px 0 8px}}h2{{font-size:22px;margin:32px 0 6px}}
main{{padding-bottom:48px}}.mute{{color:var(--mute)}}
.box{{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px 20px;margin:16px 0}}
footer{{background:#0f0d0b;color:#a79e92;font-size:14px;padding:24px 0}}footer a{{color:#a79e92}}
</style></head><body>
<header><div class="in nav"><a class="brand" href="index.html">럭키볼</a><a href="index.html">번호 뽑기</a><a href="about.html">소개</a><a href="contact.html">문의</a></div></header>
<main class="in">
'''
foot='''</main>
<footer><div class="in"><p><a href="about.html">소개</a> · <a href="privacy.html">개인정보처리방침</a> · <a href="contact.html">문의</a></p><p>럭키볼은 동행복권과 관련 없는 개인 운영 정보 사이트입니다.</p></div></footer>
</body></html>
'''
title,search,body,out=sys.argv[1],sys.argv[2],open(sys.argv[3]).read(),sys.argv[4]
open(out, 'w', newline='\n').write(head.format(title=title,search=search)+body+foot)
