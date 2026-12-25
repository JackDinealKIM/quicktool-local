# 퀵툴즈 로컬 — `local.quicktool.kr` → `quicktool.kr/local/` 이전(리다이렉트) 저장소

2026-12-25 단일 도메인 통합으로 퀵툴즈 로컬 사이트가 **`https://quicktool.kr/local/`** 하위 경로로 합쳐졌습니다.
(호스팅: `JackDinealKIM/daily-tools` 저장소의 `local/` 폴더 · GitHub Pages `quicktool.kr`)

이 저장소(`JackDinealKIM/quicktool-local`, `CNAME` = `local.quicktool.kr`)는 이제 **기존 주소를 새 주소로 넘기는 리다이렉트 전용**입니다.

- 각 기존 URL(`index.html`, `{city}/index.html`, `{city}/gift-card/index.html` …)은 같은 경로의
  `https://quicktool.kr/local/...` 로 이동하는 안내 페이지(`<meta http-equiv="refresh">` + JS `location.replace` + `<link rel="canonical">`)입니다.
- 원본 소스·빌드 결과는 **`_src/`** 에 그대로 보존했습니다. (GitHub Pages Jekyll은 `_`로 시작하는 폴더를 게시하지 않아 서비스에 영향이 없습니다.)
- `data/news.json`, `scripts/` 도 `_src/` 안에 있습니다.

## 새 소식 반영·재빌드 (매일 12:00 루틴)

```bash
cd /workspace/qlocal/quicktool-local/_src
python3 scripts/build.py \
  --csv "/workspace/qlocal/work/src26/지역화폐 가맹점 현황_20260519.csv" \
  --out /workspace/deploy/daily-tools/local
# → 생성 파일은 deploy/daily-tools/local 에 직접 쓰인다 (data/public 도 자동 복사)

cd /workspace/deploy/daily-tools
git add -A && git commit -m "news: YYYY-MM-DD local news update" && git push origin main
```

- 정적 자산(assets·파비콘·site.webmanifest)은 처음 한 번 `_src/` 에서 `deploy/daily-tools/local/` 로 복사해 두었고, 이후 바뀌면 `_src/assets` → `local/assets` 로 복사합니다.
- IndexNow: `python3 /workspace/deploy/daily-tools/scripts/ping_indexnow.py --sitemap-file /workspace/deploy/daily-tools/local/sitemap.xml`
  (키 파일은 루트 `https://quicktool.kr/212581e5f248ce05fee1743f68af8782.txt`)
- 루트 `robots.txt`(daily-tools)에 `Sitemap: https://quicktool.kr/local/sitemap.xml` 이 추가되어 있습니다.
