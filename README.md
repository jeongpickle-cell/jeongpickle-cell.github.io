# EV 브리핑 — 세계 전기차 뉴스 블로그

매일 하나씩 세계 전기차(EV) 소식을 정리하는 블로그입니다.
👉 https://jeongpickle-cell.github.io

## 구성

- `content/posts/*.html` — 글 원본. 파일 맨 위 `<!--meta {json} meta-->` 블록에 제목·날짜·카테고리·요약·태그를 적고, 그 아래에 본문 HTML을 씁니다.
- `content/pages/*.html` — 소개, 개인정보처리방침 같은 고정 페이지.
- `content/site.json` — 사이트 이름, 소개, 카테고리 정의.
- `build.py` — 위 원본으로 `index.html`, `posts/<slug>/index.html`, `categories/`, `sitemap.xml`, `feed.xml`을 만듭니다.
- `assets/` — 스타일시트, 파비콘, 공유 이미지.

## 빌드

```bash
python3 build.py
```

생성물(`index.html`, `posts/`, `categories/`, `about/`, `privacy/`, `sitemap.xml`, `feed.xml`)은 커밋합니다.
`.nojekyll` 파일이 있어 GitHub Pages가 빌드 없이 정적 파일을 그대로 제공합니다.

## 새 글 추가

1. `content/posts/YYYY-MM-DD-slug.html` 파일을 만들고 메타 블록과 본문을 작성
2. `python3 build.py`
3. 커밋 후 `main` 브랜치에 push → 1~2분 안에 배포

## 라이선스

글의 저작권은 블로그 운영자에게 있습니다. 인용한 자료의 저작권은 각 출처에 있습니다.
