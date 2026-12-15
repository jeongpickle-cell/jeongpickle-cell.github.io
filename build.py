#!/usr/bin/env python3
"""EV 브리핑 / EV Briefing — 정적 사이트 빌드 스크립트 (한국어 + 영어).

content/posts/*.html       : 한국어 글  <!--meta {json} meta--> + 본문 HTML
content/posts/en/*.html    : 영어판 글 (같은 slug, 영어 제목·요약·태그·본문)
content/pages/*.html       : 한국어 고정 페이지 (소개, 개인정보처리방침)
content/pages/en/*.html    : 영어 고정 페이지
content/site.json          : 사이트 설정과 카테고리(한/영 이름·설명)

출력:
  한국어 — index.html, posts/<slug>/, categories/, categories/<slug>/, about/, privacy/,
           feed.xml, sitemap.xml, 404.html, .nojekyll
  영어   — en/index.html, en/posts/<slug>/, en/categories/, en/categories/<slug>/,
           en/about/, en/privacy/, en/feed.xml
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
POSTS_SRC = CONTENT / "posts"
POSTS_EN_SRC = POSTS_SRC / "en"
PAGES_SRC = CONTENT / "pages"
PAGES_EN_SRC = PAGES_SRC / "en"
SITE = json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))

SITE_URL = SITE["url"].rstrip("/")
SITE_NAME = SITE["name"]
AUTHOR = SITE["author"]
CATEGORIES = {c["slug"]: c for c in SITE["categories"]}
LANGS = ("ko", "en")
WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]
MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

META_RE = re.compile(r"^\s*<!--meta\s*(\{.*?\})\s*meta-->", re.S)


def asset_ver(name: str) -> str:
    """에셋 캐시 무효화용 짧은 해시."""
    p = ROOT / "assets" / name
    return hashlib.sha1(p.read_bytes()).hexdigest()[:8] if p.exists() else "0"


CSS_VER = asset_ver("style.css")

# ---------------------------------------------------------------- UI 문구
UI: dict[str, dict] = {
    "ko": {
        "html_lang": "ko",
        "locale": "ko_KR",
        "locale_alt": "en_US",
        "in_language": "ko-KR",
        "site_name": SITE_NAME,
        "tagline": SITE["tagline"],
        "description": SITE["description"],
        "nav_home": "홈",
        "nav_cats": "카테고리",
        "nav_about": "소개",
        "nav_privacy": "개인정보처리방침",
        "nav_aria": "주요 메뉴",
        "foot_aria": "바닥글 메뉴",
        "skip": "본문 바로가기",
        "since": "2026년 12월부터 기록 중",
        "copyright": f"© 2026 {SITE_NAME}. 인용한 자료의 저작권은 각 출처에 있습니다.",
        "read_min": "{n}분",
        "read_min_long": "{n}분 분량",
        "read_more": "읽기 →",
        "related": "이어서 읽기",
        "post_note": "이 글은 공개된 보도·발표 자료를 바탕으로 정리했으며, 작성 시점 이후 내용이 바뀔 수 있습니다. 투자 판단의 근거로 삼기 전에 원문을 확인하세요.",
        "latest": "오늘의 브리핑",
        "past": "지난 글",
        "cats": "카테고리",
        "home_title": f"{SITE_NAME} | {SITE['tagline']} — 세계 전기차 뉴스·트렌드",
        "hero_kicker": "매일 아침 업데이트",
        "hero_h1": "세계 전기차 소식,<br>하루에 하나씩 정리합니다",
        "hero_tags": ["글로벌 판매", "정책·규제", "배터리", "신차", "로보택시"],
        "cats_title": f"카테고리 | {SITE_NAME}",
        "cats_h1": "카테고리",
        "cats_sub": "세계 전기차 소식을 주제별로 모았습니다.",
        "cats_desc": "세계 전기차 뉴스를 시장·판매, 정책·규제, 기술·배터리, 신차·브랜드, 데일리 브리핑으로 나눠 정리합니다.",
        "count": "{n}편",
        "empty": "아직 글이 없습니다.",
        "cat_kicker": "카테고리",
        "cat_title": "{name} 글 모음",
        "cat_back": "← 전체 카테고리",
        "lang_switch_aria": "언어 선택",
        "lang_label": "한국어",
        "lang_other": "English",
        "lang_other_aria": "영어판으로 보기",
        "not_translated": "이 글의 영어판은 아직 없습니다.",
        "e404_title": f"페이지를 찾을 수 없습니다 | {SITE_NAME}",
        "e404_head": "페이지를 찾을 수 없습니다",
        "e404_body": "주소가 바뀌었거나 글을 내렸을 수 있습니다.",
        "e404_btn": "홈으로 돌아가기",
        "feed_title": f"{SITE_NAME} — {SITE['tagline']}",
        "feed_lang": "ko",
    },
    "en": {
        "html_lang": "en",
        "locale": "en_US",
        "locale_alt": "ko_KR",
        "in_language": "en-US",
        "site_name": SITE.get("name_en", "EV Briefing"),
        "tagline": SITE.get("tagline_en", "World EV news, one story a day"),
        "description": SITE.get("description_en", ""),
        "nav_home": "Home",
        "nav_cats": "Topics",
        "nav_about": "About",
        "nav_privacy": "Privacy",
        "nav_aria": "Main menu",
        "foot_aria": "Footer menu",
        "skip": "Skip to content",
        "since": "Publishing daily since December 2026",
        "copyright": f"© 2026 {SITE.get('name_en', 'EV Briefing')}. Quoted material remains the property of its respective sources.",
        "read_min": "{n} min",
        "read_min_long": "{n} min read",
        "read_more": "Read →",
        "related": "Read next",
        "post_note": "This article summarizes public reporting and company announcements; details may change after publication. Check the original sources before making any decision.",
        "latest": "Today's briefing",
        "past": "Earlier posts",
        "cats": "Topics",
        "home_title": f"{SITE.get('name_en', 'EV Briefing')} | Daily world EV news — sales, policy, batteries",
        "hero_kicker": "Updated every morning",
        "hero_h1": "The world's EV news,<br>one story at a time",
        "hero_tags": ["Global sales", "Policy", "Batteries", "New models", "Robotaxis"],
        "cats_title": f"Topics | {SITE.get('name_en', 'EV Briefing')}",
        "cats_h1": "Topics",
        "cats_sub": "World EV news, grouped by subject.",
        "cats_desc": "World EV news grouped into market and sales, policy and regulation, technology and batteries, new models and brands, and the daily briefing.",
        "count": "{n}",
        "empty": "No posts yet.",
        "cat_kicker": "Topic",
        "cat_title": "{name} — all posts",
        "cat_back": "← All topics",
        "lang_switch_aria": "Language",
        "lang_label": "English",
        "lang_other": "한국어",
        "lang_other_aria": "한국어판으로 보기",
        "not_translated": "This post has no Korean version.",
        "e404_title": f"Page not found | {SITE.get('name_en', 'EV Briefing')}",
        "e404_head": "Page not found",
        "e404_body": "The address may have changed or the post may have been removed.",
        "e404_btn": "Back to home",
        "feed_title": f"{SITE.get('name_en', 'EV Briefing')} — {SITE.get('tagline_en', 'World EV news')}",
        "feed_lang": "en",
    },
}


def t(lang: str, key: str, **fmt) -> str:
    val = UI[lang][key]
    return val.format(**fmt) if fmt else val


def cat_name(cat: dict, lang: str) -> str:
    return cat["name"] if lang == "ko" else cat.get("name_en", cat["name"])


def cat_desc(cat: dict, lang: str) -> str:
    return cat["desc"] if lang == "ko" else cat.get("desc_en", cat["desc"])


def count_label(lang: str, n: int) -> str:
    """글 수 표기. 한국어 '3편', 영어 '1 post'/'3 posts'."""
    if lang == "ko":
        return f"{n}편"
    return f"{n} post" if n == 1 else f"{n} posts"


# ---------------------------------------------------------------- 경로 도우미
def url_for(path: str) -> str:
    """절대 URL (path는 / 로 시작)."""
    return SITE_URL + path


def L(lang: str, path: str) -> str:
    """언어별 내부 경로. path는 한국어 기준('/posts/x/')."""
    if lang == "ko":
        return path
    return "/en" + path


def home_path(lang: str) -> str:
    return "/" if lang == "ko" else "/en/"


# ---------------------------------------------------------------- 날짜
def ko_date(d: dt.date) -> str:
    return f"{d.year}년 {d.month}월 {d.day}일 ({WEEKDAYS[d.weekday()]})"


def en_date(d: dt.date) -> str:
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def fmt_date(lang: str, d: dt.date) -> str:
    return ko_date(d) if lang == "ko" else en_date(d)


def fmt_date_short(lang: str, d: dt.date) -> str:
    if lang == "ko":
        return f"{d.month}월 {d.day}일"
    return f"{MONTHS_SHORT[d.month - 1]} {d.day}"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


# ---------------------------------------------------------------- 소스 읽기
def parse_source(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    m = META_RE.match(raw)
    if not m:
        raise SystemExit(f"메타데이터 없음: {path}")
    meta = json.loads(m.group(1))
    body = raw[m.end():].strip()
    meta.setdefault("slug", path.stem)
    meta["body"] = body
    meta["_path"] = path
    return meta


def load_posts() -> list[dict]:
    posts: list[dict] = []
    by_slug: dict[str, dict] = {}
    for path in sorted(POSTS_SRC.glob("*.html")):
        src = parse_source(path)
        cat = src.get("category", "daily")
        if cat not in CATEGORIES:
            raise SystemExit(f"알 수 없는 카테고리 '{cat}' ({src['slug']})")
        post = {
            "slug": src["slug"],
            "date": src["date"],
            "date_obj": dt.date.fromisoformat(src["date"]),
            "time": src.get("time", "07:00"),
            "category": cat,
            "readtime": src.get("readtime"),
            "ko": {
                "title": src["title"],
                "summary": src.get("summary", ""),
                "tags": src.get("tags") or [],
                "body": src["body"],
                "readtime": src.get("readtime"),
            },
            "en": None,
        }
        if post["slug"] in by_slug:
            raise SystemExit(f"slug 중복: {post['slug']}")
        posts.append(post)
        by_slug[post["slug"]] = post

    if POSTS_EN_SRC.exists():
        for path in sorted(POSTS_EN_SRC.glob("*.html")):
            src = parse_source(path)
            slug = src["slug"]
            if slug not in by_slug:
                raise SystemExit(
                    f"영어판 글이 한국어 원문 없이 존재합니다: {path.name} (slug={slug})"
                )
            post = by_slug[slug]
            for key in ("date", "category"):
                if key in src and src[key] != post[key]:
                    raise SystemExit(
                        f"영어판 메타의 {key}가 한국어 원문과 다릅니다: {path.name}"
                    )
            post["en"] = {
                "title": src["title"],
                "summary": src.get("summary", ""),
                "tags": src.get("tags") or [],
                "body": src["body"],
                "readtime": src.get("readtime", post.get("readtime")),
            }

    posts.sort(key=lambda p: (p["date_obj"], p["time"]), reverse=True)
    return posts


# ---------------------------------------------------------------- 레이아웃
def layout(
    *,
    lang: str,
    title: str,
    description: str,
    path: str,
    body: str,
    nav: str,
    alts: dict[str, str],
    og_type: str = "website",
    published: str | None = None,
    modified: str | None = None,
    jsonld: str = "",
    head_extra: str = "",
) -> str:
    """공통 레이아웃. alts = {언어: 그 언어판 경로} (없는 언어는 키 없음)."""
    ui = UI[lang]
    other = "en" if lang == "ko" else "ko"

    def nav_item(href: str, label: str, key: str) -> str:
        cls = ' class="on"' if key == nav else ""
        aria = ' aria-current="page"' if key == nav else ""
        return f'<a href="{href}"{cls}{aria}>{label}</a>'

    nav_html = "".join(
        [
            nav_item(home_path(lang), t(lang, "nav_home"), "home"),
            nav_item(L(lang, "/categories/"), t(lang, "nav_cats"), "categories"),
            nav_item(L(lang, "/about/"), t(lang, "nav_about"), "about"),
            nav_item(L(lang, "/privacy/"), t(lang, "nav_privacy"), "privacy"),
        ]
    )

    # hreflang: 존재하는 언어판만, x-default는 한국어판(없으면 영어판)
    alt_lines = []
    for code in LANGS:
        if code in alts:
            alt_lines.append(
                f'<link rel="alternate" hreflang="{code}" href="{url_for(alts[code])}">'
            )
    default_lang = "ko" if "ko" in alts else "en"
    alt_lines.append(
        f'<link rel="alternate" hreflang="x-default" href="{url_for(alts[default_lang])}">'
    )
    alt_html = "\n".join(alt_lines)

    # 언어 전환 대상: 반대 언어판이 있으면 그 글, 없으면 그 언어 홈
    if other in alts:
        other_href, other_missing = alts[other], False
    else:
        other_href, other_missing = home_path(other), True
    switch_html = f"""<div class="lang-switch" role="group" aria-label="{esc(t(lang, 'lang_switch_aria'))}">
      <span class="lang-cur" aria-current="true">{esc(t(lang, 'lang_label'))}</span>
      <a class="lang-alt" href="{other_href}" hreflang="{other}" lang="{other}" title="{esc(t(lang, 'lang_other_aria'))}">{esc(t(lang, 'lang_other'))}</a>
    </div>"""

    pub_meta = ""
    if published:
        pub_meta += f'\n  <meta property="article:published_time" content="{published}">'
    if modified:
        pub_meta += f'\n  <meta property="article:modified_time" content="{modified}">'
    og_image = f"{SITE_URL}/assets/og-cover.png"

    return f"""<!doctype html>
<html lang="{ui['html_lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="author" content="{esc(AUTHOR)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{url_for(path)}">
{alt_html}
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(ui['site_name'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{url_for(path)}">
<meta property="og:image" content="{og_image}">
<meta property="og:locale" content="{ui['locale']}">
<meta property="og:locale:alternate" content="{ui['locale_alt']}">{pub_meta}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="theme-color" content="#0b5fd0">
<link rel="alternate" type="application/rss+xml" hreflang="ko" title="{esc(SITE_NAME)}" href="/feed.xml">
<link rel="alternate" type="application/rss+xml" hreflang="en" title="{esc(SITE.get('name_en', 'EV Briefing'))}" href="/en/feed.xml">
<link rel="stylesheet" href="/assets/style.css?v={CSS_VER}">{head_extra}
{jsonld}
</head>
<body class="lang-{lang}">
<a class="skip" href="#main">{esc(t(lang, 'skip'))}</a>
<header class="site-head">
  <div class="wrap head-inner">
    <a class="brand" href="{home_path(lang)}">
      <span class="brand-mark" aria-hidden="true"><span></span></span>
      <span class="brand-text"><strong>{esc(ui['site_name'])}</strong><small>{esc(ui['tagline'])}</small></span>
    </a>
    <div class="head-tools">
      <nav class="main-nav" aria-label="{esc(t(lang, 'nav_aria'))}">{nav_html}</nav>
      {switch_html}
    </div>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-foot">
  <div class="wrap foot-inner">
    <div class="foot-brand">
      <strong>{esc(ui['site_name'])}</strong>
      <p>{esc(ui['tagline'])} · {esc(t(lang, 'since'))}</p>
    </div>
    <nav class="foot-nav" aria-label="{esc(t(lang, 'foot_aria'))}">
      <a href="{L(lang, '/about/')}">{esc(t(lang, 'nav_about'))}</a>
      <a href="{L(lang, '/privacy/')}">{esc(t(lang, 'nav_privacy'))}</a>
      <a href="{L(lang, '/feed.xml')}">RSS</a>
      <a href="/sitemap.xml">{esc('사이트맵' if lang == 'ko' else 'Sitemap')}</a>
      <a href="{home_path('en' if lang == 'ko' else 'ko')}" hreflang="{other}" lang="{other}">{esc('English' if lang == 'ko' else '한국어')}</a>
    </nav>
    <p class="copy">{esc(t(lang, 'copyright'))}</p>
  </div>
</footer>
</body>
</html>
"""


# ---------------------------------------------------------------- 카드·글
def post_card(lang: str, p: dict, *, big: bool = False) -> str:
    cat = CATEGORIES[p["category"]]
    tr = p[lang]
    cls = "card card-big" if big else "card"
    readtime = tr.get("readtime") or p.get("readtime")
    read = (
        f'<span class="dot">·</span><span>{esc(t(lang, "read_min", n=readtime))}</span>'
        if readtime
        else ""
    )
    return f"""<article class="{cls}">
  <a class="card-link" href="{L(lang, f"/posts/{p['slug']}/")}">
    <div class="card-meta"><span class="chip">{esc(cat_name(cat, lang))}</span><time datetime="{p['date']}">{esc(fmt_date(lang, p['date_obj']))}</time>{read}</div>
    <h3>{esc(tr['title'])}</h3>
    <p class="card-summary">{esc(tr.get('summary', ''))}</p>
    <span class="card-more">{esc(t(lang, 'read_more'))}</span>
  </a>
</article>"""


def render_post(lang: str, p: dict, posts: list[dict]) -> str:
    cat = CATEGORIES[p["category"]]
    tr = p[lang]
    other = "en" if lang == "ko" else "ko"
    alts = {lang: L(lang, f"/posts/{p['slug']}/")}
    if p.get(other):
        alts[other] = L(other, f"/posts/{p['slug']}/")

    pool = [q for q in posts if q["slug"] != p["slug"] and q.get(lang)]
    related = [q for q in pool if q["category"] == p["category"]][:3]
    if len(related) < 3:
        related += [q for q in pool if q not in related][: 3 - len(related)]
    rel_html = ""
    if related:
        rel_html = (
            f'<section class="related">\n<h2>{esc(t(lang, "related"))}</h2>\n<div class="cards">\n'
            + "\n".join(post_card(lang, q) for q in related)
            + "\n</div>\n</section>\n"
        )

    tags = tr.get("tags") or []
    tag_html = (
        '<ul class="tags">' + "".join(f"<li>{esc(tg)}</li>" for tg in tags) + "</ul>"
        if tags
        else ""
    )
    published = f"{p['date']}T{p['time']}:00+09:00"

    # 반대 언어판이 없을 때: 글 상단에 이유를 남긴다.
    lang_note = ""
    if other not in alts:
        lang_note = (
            f'<p class="lang-note muted">{esc(t(lang, "not_translated"))} '
            f'<a href="{home_path(other)}" hreflang="{other}" lang="{other}">{esc(t(lang, "lang_other"))}</a></p>'
        )

    readtime = tr.get("readtime") or p.get("readtime")
    read_meta = (
        f'<span class="dot">·</span><span>{esc(t(lang, "read_min_long", n=readtime))}</span>'
        if readtime
        else ""
    )

    jsonld = f"""<script type="application/ld+json">
{json.dumps({
    "@context": "https://schema.org",
    "@type": "BlogPosting",
    "headline": tr["title"],
    "description": tr.get("summary", ""),
    "datePublished": published,
    "dateModified": published,
    "inLanguage": UI[lang]["in_language"],
    "articleSection": cat_name(cat, lang),
    "keywords": ", ".join(tags),
    "author": {"@type": "Person", "name": AUTHOR},
    "publisher": {"@type": "Organization", "name": UI[lang]["site_name"]},
    "mainEntityOfPage": {"@type": "WebPage", "@id": url_for(L(lang, f"/posts/{p['slug']}/"))},
    "isPartOf": {"@type": "Blog", "name": UI[lang]["site_name"], "@id": url_for(home_path(lang))},
}, ensure_ascii=False, indent=2)}
</script>"""

    body = f"""<div class="wrap">
<article class="post">
  <header class="post-head">
    <div class="card-meta"><a class="chip" href="{L(lang, f"/categories/{cat['slug']}/")}">{esc(cat_name(cat, lang))}</a><time datetime="{p['date']}">{esc(fmt_date(lang, p['date_obj']))}</time>{read_meta}</div>
    {lang_note}
    <h1>{esc(tr['title'])}</h1>
    <p class="lede">{esc(tr.get('summary', ''))}</p>
  </header>
  <div class="post-body">
{tr['body']}
  </div>
  {tag_html}
  <div class="post-foot">
    <p class="note">{esc(t(lang, 'post_note'))}</p>
  </div>
</article>
{rel_html}
</div>
"""
    return layout(
        lang=lang,
        title=f"{tr['title']} | {UI[lang]['site_name']}",
        description=tr.get("summary", ""),
        path=L(lang, f"/posts/{p['slug']}/"),
        body=body,
        nav="home",
        alts=alts,
        og_type="article",
        published=published,
        modified=published,
        jsonld=jsonld,
    )


def render_index(lang: str, posts: list[dict]) -> str:
    ui = UI[lang]
    cat_cards = "\n".join(
        f"""<a class="cat-card" href="{L(lang, f"/categories/{c['slug']}/")}">
  <strong>{esc(cat_name(c, lang))}</strong>
  <span>{esc(count_label(lang, len([p for p in posts if p['category'] == c['slug']])))}</span>
  <p>{esc(cat_desc(c, lang))}</p>
</a>"""
        for c in SITE["categories"]
    )
    hero_tags = "".join(f"<span>{esc(x)}</span>" for x in ui["hero_tags"])

    if posts:
        lead, rest = posts[0], posts[1:]
        rest_html = (
            '<div class="cards">\n' + "\n".join(post_card(lang, p) for p in rest) + "\n</div>"
            if rest
            else ""
        )
        past_section = (
            f'<section class="list">\n  <h2 class="sec-title">{esc(t(lang, "past"))}</h2>\n  '
            + rest_html
            + "\n</section>"
            if rest_html
            else ""
        )
        latest_section = f"""<section class="latest">
  <h2 class="sec-title">{esc(t(lang, 'latest'))}</h2>
  {post_card(lang, lead, big=True)}
</section>"""
    else:
        past_section = ""
        latest_section = f'<p class="muted">{esc(t(lang, "empty"))}</p>'

    jsonld = f"""<script type="application/ld+json">
{json.dumps({
    "@context": "https://schema.org",
    "@type": "Blog",
    "name": ui["site_name"],
    "description": ui["description"],
    "url": url_for(home_path(lang)),
    "inLanguage": ui["in_language"],
    "author": {"@type": "Person", "name": AUTHOR},
}, ensure_ascii=False, indent=2)}
</script>"""

    body = f"""<div class="wrap">
<section class="hero">
  <p class="kicker">{esc(t(lang, 'hero_kicker'))}</p>
  <h1>{t(lang, 'hero_h1')}</h1>
  <p class="hero-sub">{esc(ui['description'])}</p>
  <div class="hero-tags">{hero_tags}</div>
</section>

{latest_section}

{past_section}

<section class="cats">
  <h2 class="sec-title">{esc(t(lang, 'cats'))}</h2>
  <div class="cat-grid">
{cat_cards}
  </div>
</section>
</div>
"""
    return layout(
        lang=lang,
        title=ui["home_title"],
        description=ui["description"],
        path=home_path(lang),
        body=body,
        nav="home",
        alts={"ko": "/", "en": "/en/"},
        jsonld=jsonld,
    )


def render_categories(lang: str, posts: list[dict]) -> str:
    blocks = []
    for c in SITE["categories"]:
        items = [p for p in posts if p["category"] == c["slug"]]
        lis = "".join(
            f'<li><a href="{L(lang, f"/posts/{p["slug"]}/")}">{esc(p[lang]["title"])}</a>'
            f'<time datetime="{p["date"]}">{esc(fmt_date_short(lang, p["date_obj"]))}</time></li>'
            for p in items
        )
        blocks.append(
            f"""<section class="cat-block" id="{c['slug']}">
  <h2><a href="{L(lang, f"/categories/{c['slug']}/")}">{esc(cat_name(c, lang))}</a> <small>{esc(count_label(lang, len(items)))}</small></h2>
  <p class="muted">{esc(cat_desc(c, lang))}</p>
  <ul class="plain-list">{lis or f'<li class="muted">{esc(t(lang, "empty"))}</li>'}</ul>
</section>"""
        )
    body = f"""<div class="wrap narrow">
<header class="page-head">
  <h1>{esc(t(lang, 'cats_h1'))}</h1>
  <p class="muted">{esc(t(lang, 'cats_sub'))}</p>
</header>
{chr(10).join(blocks)}
</div>
"""
    return layout(
        lang=lang,
        title=t(lang, "cats_title"),
        description=t(lang, "cats_desc"),
        path=L(lang, "/categories/"),
        body=body,
        nav="categories",
        alts={"ko": "/categories/", "en": "/en/categories/"},
    )


def render_category(lang: str, cat: dict, items: list[dict]) -> str:
    cards = (
        "\n".join(post_card(lang, p) for p in items)
        or f'<p class="muted">{esc(t(lang, "empty"))}</p>'
    )
    body = f"""<div class="wrap">
<header class="page-head">
  <p class="kicker">{esc(t(lang, 'cat_kicker'))}</p>
  <h1>{esc(cat_name(cat, lang))}</h1>
  <p class="muted">{esc(cat_desc(cat, lang))}</p>
</header>
<div class="cards">
{cards}
</div>
<p class="back"><a href="{L(lang, '/categories/')}">{esc(t(lang, 'cat_back'))}</a></p>
</div>
"""
    return layout(
        lang=lang,
        title=f"{t(lang, 'cat_title', name=cat_name(cat, lang))} | {UI[lang]['site_name']}",
        description=cat_desc(cat, lang),
        path=L(lang, f"/categories/{cat['slug']}/"),
        body=body,
        nav="categories",
        alts={
            "ko": f"/categories/{cat['slug']}/",
            "en": f"/en/categories/{cat['slug']}/",
        },
    )


def render_page(lang: str, src: Path) -> tuple[str, str, str]:
    """고정 페이지. (경로, HTML, lastmod 날짜) 반환."""
    page = parse_source(src)
    stem = src.stem
    path = home_path(lang) if stem == "index" else L(lang, f"/{stem}/")
    alts = {"ko": f"/{stem}/", "en": f"/en/{stem}/"}
    body = f'<div class="wrap narrow">\n{page["body"]}\n</div>\n'
    out = layout(
        lang=lang,
        title=page["title_full"] if page.get("title_full") else f"{page['title']} | {UI[lang]['site_name']}",
        description=page.get("summary", UI[lang]["description"]),
        path=path,
        body=body,
        nav=page.get("nav", ""),
        alts=alts,
    )
    return path, out, page.get("date", SITE["start_date"])


def write(rel: str, text: str) -> None:
    dest = ROOT / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- sitemap / feed
def sitemap_entry(path: str, date: str, freq: str, pri: str, alts: dict[str, str]) -> str:
    lines = [
        "  <url>",
        f"    <loc>{url_for(path)}</loc>",
        f"    <lastmod>{date}</lastmod>",
        f"    <changefreq>{freq}</changefreq>",
        f"    <priority>{pri}</priority>",
    ]
    for code in LANGS:
        if code in alts:
            lines.append(
                f'    <xhtml:link rel="alternate" hreflang="{code}" href="{url_for(alts[code])}"/>'
            )
    default_lang = "ko" if "ko" in alts else "en"
    lines.append(
        f'    <xhtml:link rel="alternate" hreflang="x-default" href="{url_for(alts[default_lang])}"/>'
    )
    lines.append("  </url>")
    return "\n".join(lines)


def render_feed(lang: str, posts: list[dict]) -> str:
    items = []
    for p in posts[:20]:
        tr = p[lang]
        link = url_for(L(lang, f"/posts/{p['slug']}/"))
        items.append(
            f"""    <item>
      <title>{esc(tr['title'])}</title>
      <link>{link}</link>
      <guid isPermaLink="true">{link}</guid>
      <pubDate>{dt.datetime.fromisoformat(p['date'] + 'T' + p['time'] + ':00').strftime('%a, %d %b %Y %H:%M:%S +0900')}</pubDate>
      <category>{esc(cat_name(CATEGORIES[p['category']], lang))}</category>
      <description>{esc(tr.get('summary', ''))}</description>
    </item>"""
        )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{esc(t(lang, 'feed_title'))}</title>
    <link>{url_for(home_path(lang))}</link>
    <atom:link href="{url_for(L(lang, '/feed.xml'))}" rel="self" type="application/rss+xml"/>
    <description>{esc(UI[lang]['description'])}</description>
    <language>{UI[lang]['feed_lang']}</language>
    <lastBuildDate>{dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%a, %d %b %Y %H:%M:%S +0900')}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""


# ---------------------------------------------------------------- main
def main() -> None:
    posts = load_posts()
    en_posts = [p for p in posts if p.get("en")]
    latest_date = posts[0]["date"] if posts else SITE["start_date"]

    # 생성물 정리
    for d in ("posts", "categories", "about", "privacy", "en"):
        shutil.rmtree(ROOT / d, ignore_errors=True)

    # 홈
    write("index.html", render_index("ko", posts))
    write("en/index.html", render_index("en", en_posts))

    # 글
    for p in posts:
        write(f"posts/{p['slug']}/index.html", render_post("ko", p, posts))
        if p.get("en"):
            write(f"en/posts/{p['slug']}/index.html", render_post("en", p, en_posts))

    # 카테고리
    for lang, lst in (("ko", posts), ("en", en_posts)):
        write(f"{'en/' if lang == 'en' else ''}categories/index.html", render_categories(lang, lst))
        for c in SITE["categories"]:
            items = [p for p in lst if p["category"] == c["slug"]]
            write(
                f"{'en/' if lang == 'en' else ''}categories/{c['slug']}/index.html",
                render_category(lang, c, items),
            )

    # 고정 페이지
    page_paths: list[tuple[str, str]] = []
    for lang, src_dir in (("ko", PAGES_SRC), ("en", PAGES_EN_SRC)):
        for src in sorted(src_dir.glob("*.html")):
            path, out, date = render_page(lang, src)
            write(f"{path.strip('/')}/index.html", out)
            page_paths.append((path, date))

    # sitemap
    entries = []
    home_alts = {"ko": "/", "en": "/en/"}
    entries.append(sitemap_entry("/", latest_date, "daily", "1.0", home_alts))
    entries.append(sitemap_entry("/en/", latest_date, "daily", "1.0", home_alts))
    cats_alts = {"ko": "/categories/", "en": "/en/categories/"}
    entries.append(sitemap_entry("/categories/", latest_date, "weekly", "0.6", cats_alts))
    entries.append(sitemap_entry("/en/categories/", latest_date, "weekly", "0.6", cats_alts))
    for c in SITE["categories"]:
        alts = {"ko": f"/categories/{c['slug']}/", "en": f"/en/categories/{c['slug']}/"}
        entries.append(sitemap_entry(f"/categories/{c['slug']}/", latest_date, "weekly", "0.6", alts))
        entries.append(sitemap_entry(f"/en/categories/{c['slug']}/", latest_date, "weekly", "0.6", alts))

    # 고정 페이지 쌍 (about, privacy …)
    page_dates = dict(page_paths)
    stems_ko = {p.stem for p in PAGES_SRC.glob("*.html")}
    stems_en = {p.stem for p in PAGES_EN_SRC.glob("*.html")} if PAGES_EN_SRC.exists() else set()
    for stem in sorted(stems_ko | stems_en):
        alts = {}
        if stem in stems_ko:
            alts["ko"] = f"/{stem}/"
        if stem in stems_en:
            alts["en"] = f"/en/{stem}/"
        date = (
            page_dates.get(alts.get("ko", ""))
            or page_dates.get(alts.get("en", ""))
            or SITE["start_date"]
        )
        for p in alts.values():
            entries.append(sitemap_entry(p, date, "yearly", "0.4", alts))

    for p in posts:
        alts = {"ko": f"/posts/{p['slug']}/"}
        if p.get("en"):
            alts["en"] = f"/en/posts/{p['slug']}/"
        entries.append(sitemap_entry(f"/posts/{p['slug']}/", p["date"], "monthly", "0.9", alts))
        if p.get("en"):
            entries.append(
                sitemap_entry(f"/en/posts/{p['slug']}/", p["date"], "monthly", "0.9", alts)
            )

    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
    write("sitemap.xml", sitemap)

    # RSS (한국어·영어)
    write("feed.xml", render_feed("ko", posts))
    write("en/feed.xml", render_feed("en", en_posts))

    # 정적 파일
    write(".nojekyll", "")
    write(
        "robots.txt",
        f"""User-agent: *
Allow: /
Disallow: /404.html

Sitemap: {SITE_URL}/sitemap.xml
""",
    )
    write(
        "404.html",
        f"""<!doctype html>
<html lang="ko">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(t('ko', 'e404_title'))}</title>
<meta name="robots" content="noindex">
<link rel="stylesheet" href="/assets/style.css?v={CSS_VER}"></head>
<body><main id="main"><div class="wrap narrow" style="padding:96px 20px;text-align:center">
<p class="kicker">404</p>
<h1>{esc(t('ko', 'e404_head'))}</h1>
<p class="muted">{esc(t('ko', 'e404_body'))}</p>
<p style="margin-top:28px"><a class="btn" href="/">{esc(t('ko', 'e404_btn'))}</a></p>
<hr style="margin:40px auto;max-width:220px;border:0;border-top:1px solid #e5e9f0">
<p class="kicker">404</p>
<h2 style="font-size:1.2rem">{esc(t('en', 'e404_head'))}</h2>
<p class="muted">{esc(t('en', 'e404_body'))}</p>
<p style="margin-top:28px"><a class="btn" href="/en/" hreflang="en" lang="en">{esc(t('en', 'e404_btn'))}</a></p>
</div></main></body></html>
""",
    )

    print(
        f"빌드 완료: 글 {len(posts)}편(영어판 {len(en_posts)}편), "
        f"페이지 {len(page_paths)}개, URL {len(entries)}개"
    )


if __name__ == "__main__":
    main()
