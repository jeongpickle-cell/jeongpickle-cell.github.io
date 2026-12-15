#!/usr/bin/env python3
"""EV 브리핑 — 정적 사이트 빌드 스크립트.

content/posts/*.html  : <!--meta {json} meta--> + 본문 HTML
content/pages/*.html  : 같은 형식의 고정 페이지 (소개, 개인정보처리방침)
content/site.json     : 사이트 설정과 카테고리

출력: index.html, posts/<slug>/index.html, categories/<slug>/index.html,
      categories.html, about/, privacy/, sitemap.xml, feed.xml, 404.html, .nojekyll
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
PAGES_SRC = CONTENT / "pages"
SITE = json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))

SITE_URL = SITE["url"].rstrip("/")
SITE_NAME = SITE["name"]
AUTHOR = SITE["author"]
CATEGORIES = {c["slug"]: c for c in SITE["categories"]}
WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]


def asset_ver(name: str) -> str:
    """에셋 캐시 무효화용 짧은 해시."""
    p = ROOT / "assets" / name
    return hashlib.sha1(p.read_bytes()).hexdigest()[:8] if p.exists() else "0"


CSS_VER = asset_ver("style.css")

META_RE = re.compile(r"^\s*<!--meta\s*(\{.*?\})\s*meta-->", re.S)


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
    posts = [parse_source(p) for p in sorted(POSTS_SRC.glob("*.html"))]
    for p in posts:
        p["date_obj"] = dt.date.fromisoformat(p["date"])
        cat = p.get("category", "daily")
        if cat not in CATEGORIES:
            raise SystemExit(f"알 수 없는 카테고리 '{cat}' ({p['slug']})")
    posts.sort(key=lambda p: (p["date_obj"], p.get("time", "00:00")), reverse=True)
    return posts


def ko_date(d: dt.date) -> str:
    return f"{d.year}년 {d.month}월 {d.day}일 ({WEEKDAYS[d.weekday()]})"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def url_for(path: str) -> str:
    return SITE_URL + path


def layout(
    *,
    title: str,
    description: str,
    path: str,
    body: str,
    nav: str,
    og_type: str = "website",
    published: str | None = None,
    modified: str | None = None,
    jsonld: str = "",
    head_extra: str = "",
) -> str:
    """공통 레이아웃."""

    def nav_item(href: str, label: str, key: str) -> str:
        cls = ' class="on"' if key == nav else ""
        aria = ' aria-current="page"' if key == nav else ""
        return f'<a href="{href}"{cls}{aria}>{label}</a>'

    nav_html = "".join(
        [
            nav_item("/", "홈", "home"),
            nav_item("/categories/", "카테고리", "categories"),
            nav_item("/about/", "소개", "about"),
            nav_item("/privacy/", "개인정보처리방침", "privacy"),
        ]
    )
    pub_meta = ""
    if published:
        pub_meta += f'\n  <meta property="article:published_time" content="{published}">'
    if modified:
        pub_meta += f'\n  <meta property="article:modified_time" content="{modified}">'
    og_image = f"{SITE_URL}/assets/og-cover.png"

    return f"""<!doctype html>
<html lang="{SITE['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="author" content="{esc(AUTHOR)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<link rel="canonical" href="{url_for(path)}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(SITE_NAME)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{url_for(path)}">
<meta property="og:image" content="{og_image}">
<meta property="og:locale" content="{SITE['locale']}">{pub_meta}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="theme-color" content="#0b5fd0">
<link rel="alternate" type="application/rss+xml" title="{esc(SITE_NAME)}" href="/feed.xml">
<link rel="stylesheet" href="/assets/style.css?v={CSS_VER}">{head_extra}
{jsonld}
</head>
<body>
<a class="skip" href="#main">본문 바로가기</a>
<header class="site-head">
  <div class="wrap head-inner">
    <a class="brand" href="/">
      <span class="brand-mark" aria-hidden="true"><span></span></span>
      <span class="brand-text"><strong>{esc(SITE_NAME)}</strong><small>{esc(SITE['tagline'])}</small></span>
    </a>
    <nav class="main-nav" aria-label="주요 메뉴">{nav_html}</nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-foot">
  <div class="wrap foot-inner">
    <div class="foot-brand">
      <strong>{esc(SITE_NAME)}</strong>
      <p>{esc(SITE['tagline'])} · 2026년 12월부터 기록 중</p>
    </div>
    <nav class="foot-nav" aria-label="바닥글 메뉴">
      <a href="/about/">소개</a>
      <a href="/privacy/">개인정보처리방침</a>
      <a href="/feed.xml">RSS</a>
      <a href="/sitemap.xml">사이트맵</a>
    </nav>
    <p class="copy">© 2026 {esc(SITE_NAME)}. 인용한 자료의 저작권은 각 출처에 있습니다.</p>
  </div>
</footer>
</body>
</html>
"""


def post_card(p: dict, *, big: bool = False) -> str:
    cat = CATEGORIES[p["category"]]
    cls = "card card-big" if big else "card"
    read = f'<span class="dot">·</span><span>{p.get("readtime", 5)}분</span>' if p.get("readtime") else ""
    return f"""<article class="{cls}">
  <a class="card-link" href="/posts/{p['slug']}/">
    <div class="card-meta"><span class="chip">{esc(cat['name'])}</span><time datetime="{p['date']}">{ko_date(p['date_obj'])}</time>{read}</div>
    <h3>{esc(p['title'])}</h3>
    <p class="card-summary">{esc(p.get('summary', ''))}</p>
    <span class="card-more">읽기 →</span>
  </a>
</article>"""


def render_post(p: dict, posts: list[dict]) -> str:
    cat = CATEGORIES[p["category"]]
    related = [q for q in posts if q["slug"] != p["slug"] and q["category"] == p["category"]][:3]
    if len(related) < 3:
        related += [q for q in posts if q["slug"] != p["slug"] and q not in related][: 3 - len(related)]
    rel_html = ""
    if related:
        rel_html = (
            '<section class="related">\n<h2>이어서 읽기</h2>\n<div class="cards">\n'
            + "\n".join(post_card(q) for q in related)
            + "\n</div>\n</section>\n"
        )
    tags = p.get("tags") or []
    tag_html = ""
    if tags:
        tag_html = '<ul class="tags">' + "".join(f"<li>{esc(t)}</li>" for t in tags) + "</ul>"
    published = f"{p['date']}T{p.get('time', '07:00')}:00+09:00"
    jsonld = f"""<script type="application/ld+json">
{json.dumps({
    "@context": "https://schema.org",
    "@type": "BlogPosting",
    "headline": p["title"],
    "description": p.get("summary", ""),
    "datePublished": published,
    "dateModified": published,
    "inLanguage": "ko-KR",
    "articleSection": cat["name"],
    "keywords": ", ".join(tags),
    "author": {"@type": "Person", "name": AUTHOR},
    "publisher": {"@type": "Organization", "name": SITE_NAME},
    "mainEntityOfPage": {"@type": "WebPage", "@id": url_for(f"/posts/{p['slug']}/")},
    "isPartOf": {"@type": "Blog", "name": SITE_NAME, "@id": f"{SITE_URL}/"},
}, ensure_ascii=False, indent=2)}
</script>"""

    body = f"""<div class="wrap">
<article class="post">
  <header class="post-head">
    <div class="card-meta"><a class="chip" href="/categories/{cat['slug']}/">{esc(cat['name'])}</a><time datetime="{p['date']}">{ko_date(p['date_obj'])}</time>{f'<span class="dot">·</span><span>{p.get("readtime", 5)}분 분량</span>' if p.get('readtime') else ''}</div>
    <h1>{esc(p['title'])}</h1>
    <p class="lede">{esc(p.get('summary', ''))}</p>
  </header>
  <div class="post-body">
{p['body']}
  </div>
  {tag_html}
  <div class="post-foot">
    <p class="note">이 글은 공개된 보도·발표 자료를 바탕으로 정리했으며, 작성 시점 이후 내용이 바뀔 수 있습니다. 투자 판단의 근거로 삼기 전에 원문을 확인하세요.</p>
  </div>
</article>
{rel_html}
</div>
"""
    return layout(
        title=f"{p['title']} | {SITE_NAME}",
        description=p.get("summary", ""),
        path=f"/posts/{p['slug']}/",
        body=body,
        nav="home",
        og_type="article",
        published=published,
        modified=published,
        jsonld=jsonld,
    )


def render_index(posts: list[dict]) -> str:
    if not posts:
        raise SystemExit("글이 없습니다")
    lead, rest = posts[0], posts[1:]
    cat_cards = "\n".join(
        f"""<a class="cat-card" href="/categories/{c['slug']}/">
  <strong>{esc(c['name'])}</strong>
  <span>{len([p for p in posts if p['category'] == c['slug']])}편</span>
  <p>{esc(c['desc'])}</p>
</a>"""
        for c in SITE["categories"]
    )
    rest_html = (
        '<div class="cards">\n' + "\n".join(post_card(p) for p in rest) + "\n</div>"
        if rest
        else ""
    )
    past_section = (
        '<section class="list">\n  <h2 class="sec-title">지난 글</h2>\n  ' + rest_html + "\n</section>"
        if rest_html
        else ""
    )
    jsonld = f"""<script type="application/ld+json">
{json.dumps({
    "@context": "https://schema.org",
    "@type": "Blog",
    "name": SITE_NAME,
    "description": SITE["description"],
    "url": SITE_URL + "/",
    "inLanguage": "ko-KR",
    "author": {"@type": "Person", "name": AUTHOR},
}, ensure_ascii=False, indent=2)}
</script>"""
    body = f"""<div class="wrap">
<section class="hero">
  <p class="kicker">매일 아침 업데이트</p>
  <h1>세계 전기차 소식,<br>하루에 하나씩 정리합니다</h1>
  <p class="hero-sub">{esc(SITE['description'])}</p>
  <div class="hero-tags"><span>글로벌 판매</span><span>정책·규제</span><span>배터리</span><span>신차</span><span>로보택시</span></div>
</section>

<section class="latest">
  <h2 class="sec-title">오늘의 브리핑</h2>
  {post_card(lead, big=True)}
</section>

{past_section}

<section class="cats">
  <h2 class="sec-title">카테고리</h2>
  <div class="cat-grid">
{cat_cards}
  </div>
</section>
</div>
"""
    return layout(
        title=f"{SITE_NAME} | {SITE['tagline']} — 세계 전기차 뉴스·트렌드",
        description=SITE["description"],
        path="/",
        body=body,
        nav="home",
        jsonld=jsonld,
    )


def render_categories(posts: list[dict]) -> str:
    blocks = []
    for c in SITE["categories"]:
        items = [p for p in posts if p["category"] == c["slug"]]
        lis = "".join(
            f'<li><a href="/posts/{p["slug"]}/">{esc(p["title"])}</a>'
            f'<time datetime="{p["date"]}">{p["date_obj"].month}월 {p["date_obj"].day}일</time></li>'
            for p in items
        )
        blocks.append(
            f"""<section class="cat-block" id="{c['slug']}">
  <h2><a href="/categories/{c['slug']}/">{esc(c['name'])}</a> <small>{len(items)}편</small></h2>
  <p class="muted">{esc(c['desc'])}</p>
  <ul class="plain-list">{lis or '<li class="muted">아직 글이 없습니다.</li>'}</ul>
</section>"""
        )
    body = f"""<div class="wrap narrow">
<header class="page-head">
  <h1>카테고리</h1>
  <p class="muted">세계 전기차 소식을 주제별로 모았습니다.</p>
</header>
{chr(10).join(blocks)}
</div>
"""
    return layout(
        title=f"카테고리 | {SITE_NAME}",
        description="세계 전기차 뉴스를 시장·판매, 정책·규제, 기술·배터리, 신차·브랜드, 데일리 브리핑으로 나눠 정리합니다.",
        path="/categories/",
        body=body,
        nav="categories",
    )


def render_category(cat: dict, items: list[dict]) -> str:
    cards = "\n".join(post_card(p) for p in items) or '<p class="muted">아직 글이 없습니다.</p>'
    body = f"""<div class="wrap">
<header class="page-head">
  <p class="kicker">카테고리</p>
  <h1>{esc(cat['name'])}</h1>
  <p class="muted">{esc(cat['desc'])}</p>
</header>
<div class="cards">
{cards}
</div>
<p class="back"><a href="/categories/">← 전체 카테고리</a></p>
</div>
"""
    return layout(
        title=f"{cat['name']} 글 모음 | {SITE_NAME}",
        description=cat["desc"],
        path=f"/categories/{cat['slug']}/",
        body=body,
        nav="categories",
    )


def render_page(src: Path) -> tuple[str, str]:
    page = parse_source(src)
    path = page["path"]
    body = f'<div class="wrap narrow">\n{page["body"]}\n</div>\n'
    out = layout(
        title=page["title_full"] if page.get("title_full") else f"{page['title']} | {SITE_NAME}",
        description=page.get("summary", SITE["description"]),
        path=path,
        body=body,
        nav=page.get("nav", ""),
    )
    return path.strip("/").replace("/", "_") or "index", out


def write(rel: str, text: str) -> None:
    dest = ROOT / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")


def main() -> None:
    posts = load_posts()

    # 생성물 정리
    for d in ("posts", "categories", "about", "privacy"):
        shutil.rmtree(ROOT / d, ignore_errors=True)

    write("index.html", render_index(posts))
    for p in posts:
        write(f"posts/{p['slug']}/index.html", render_post(p, posts))
    write("categories/index.html", render_categories(posts))
    for c in SITE["categories"]:
        items = [p for p in posts if p["category"] == c["slug"]]
        write(f"categories/{c['slug']}/index.html", render_category(c, items))

    page_paths = []
    for src in sorted(PAGES_SRC.glob("*.html")):
        page = parse_source(src)
        path = page["path"]
        page_paths.append((path, page.get("date", SITE["start_date"])))
        body = f'<div class="wrap narrow">\n{page["body"]}\n</div>\n'
        write(
            f"{path.strip('/')}/index.html",
            layout(
                title=page["title_full"] if page.get("title_full") else f"{page['title']} | {SITE_NAME}",
                description=page.get("summary", SITE["description"]),
                path=path,
                body=body,
                nav=page.get("nav", ""),
            ),
        )

    # sitemap
    urls = [("/", posts[0]["date"] if posts else SITE["start_date"], "daily", "1.0")]
    urls.append(("/categories/", posts[0]["date"] if posts else SITE["start_date"], "weekly", "0.6"))
    for c in SITE["categories"]:
        urls.append((f"/categories/{c['slug']}/", posts[0]["date"] if posts else SITE["start_date"], "weekly", "0.6"))
    for path, date in page_paths:
        urls.append((path, date, "yearly", "0.4"))
    for p in posts:
        urls.append((f"/posts/{p['slug']}/", p["date"], "monthly", "0.9"))
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, date, freq, pri in urls:
        sm.append(
            f"  <url><loc>{url_for(path)}</loc><lastmod>{date}</lastmod>"
            f"<changefreq>{freq}</changefreq><priority>{pri}</priority></url>"
        )
    sm.append("</urlset>")
    write("sitemap.xml", "\n".join(sm) + "\n")

    # RSS
    items = []
    for p in posts[:20]:
        items.append(
            f"""    <item>
      <title>{esc(p['title'])}</title>
      <link>{url_for(f'/posts/{p["slug"]}/')}</link>
      <guid isPermaLink="true">{url_for(f'/posts/{p["slug"]}/')}</guid>
      <pubDate>{dt.datetime.fromisoformat(p['date'] + 'T' + p.get('time', '07:00') + ':00').strftime('%a, %d %b %Y %H:%M:%S +0900')}</pubDate>
      <category>{esc(CATEGORIES[p['category']]['name'])}</category>
      <description>{esc(p.get('summary', ''))}</description>
    </item>"""
        )
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{esc(SITE_NAME)} — {esc(SITE['tagline'])}</title>
    <link>{SITE_URL}/</link>
    <atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml"/>
    <description>{esc(SITE['description'])}</description>
    <language>ko</language>
    <lastBuildDate>{dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%a, %d %b %Y %H:%M:%S +0900')}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""
    write("feed.xml", feed)

    # 정적 파일
    write(".nojekyll", "")
    for name, text in {
        "robots.txt": f"""User-agent: *
Allow: /
Disallow: /404.html

Sitemap: {SITE_URL}/sitemap.xml
""",
        "404.html": f"""<!doctype html>
<html lang="ko">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>페이지를 찾을 수 없습니다 | {SITE_NAME}</title>
<meta name="robots" content="noindex">
<link rel="stylesheet" href="/assets/style.css?v={CSS_VER}"></head>
<body><main id="main"><div class="wrap narrow" style="padding:96px 20px;text-align:center">
<p class="kicker">404</p>
<h1>페이지를 찾을 수 없습니다</h1>
<p class="muted">주소가 바뀌었거나 글을 내렸을 수 있습니다.</p>
<p style="margin-top:28px"><a class="btn" href="/">홈으로 돌아가기</a></p>
</div></main></body></html>
""",
    }.items():
        write(name, text)

    print(f"빌드 완료: 글 {len(posts)}편, 페이지 {len(page_paths)}개, URL {len(urls)}개")


if __name__ == "__main__":
    main()
