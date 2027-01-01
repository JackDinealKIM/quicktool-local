> **2027-01-01 변경 — 가맹점 CSV 디렉터리 제거**
> 검색 색인 어뷰징(대량 생성·Doorway) 리스크로 가맹점 CSV 기반 페이지(`/{city}/gift-card/`, `/{city}/gift-card/{category}/`, `data/{city}/*.json`, `assets/js/gift-card.js`)를 빌드·배포에서 제거했습니다.
> 이제 사이트는 시·군별 **지역화폐 안내(인센티브·한도·사용 제한·문의처)**, **새 소식**, **생활 공공데이터 6종**, **실시간 공공데이터 허브 10곳**으로 구성됩니다. `build.py`의 `--csv` 인자는 호환용으로만 남아 있고 쓰지 않습니다.
> (아래 본문의 가맹점 지도·업종 페이지·CSV 설명은 제거 전 기록입니다.)

# 퀵툴즈 로컬 (quicktool.kr/local) — 원본 소스 보존

> 2026-12-25 `https://quicktool.kr/local/` 로 통합되기 전 소스·빌드 결과를 그대로 보존한 폴더입니다. 실제 배포 위치는 `JackDinealKIM/daily-tools` 저장소의 `local/` 입니다.

경기도 **31개 시·군**의 **지역화폐 가맹점**을 동네·업종·지도로 찾아보는 정적 사이트입니다.
모든 페이지는 경기도 공공데이터(경기데이터드림 「지역화폐 가맹점 현황」)를 직접 내려받아 생성합니다.

- 라이브: https://quicktool.kr/local/ (GitHub Pages, `JackDinealKIM/daily-tools` → `local/`)
- 이전 주소: https://local.quicktool.kr (이 저장소 · `/local/` 로 리다이렉트)
- 같은 팀 사이트: https://quicktool.kr (퀵툴즈 — 무료 계산기·이미지 도구)
- 문의: longsnake.kr@gmail.com

## 구성

```
/                              허브 (31개 시·군 · 권역별 타일 · 가맹점 많은 시·군 · 검색 · 내 단골 · 최신 소식 · 업종별 통계 · FAQ)
/regions/                      전체 지역 허브 (31개 시·군 권역별 카드 · 시·군/지역화폐 이름 검색)
/news/                         새 소식 통합 허브 (최신순 · 소식별 상세 링크·공유 버튼)
/{city}/news/                  도시별 새 소식 (소식이 있는 시·군에만 생성: 구리·남양주·하남)
/{city}/news/{id}/             소식 개별 상세 페이지 (정적 HTML · og:type=article · NewsArticle JSON-LD · [링크 공유하기])
/{city}/rss.xml                도시별 RSS 2.0 (그 도시 소식만)
/calculator/                   경기 31개 시·군 지역화폐 인센티브 절약 계산기 (2026년 12월 기준 프리셋 31개, 직접 수정 가능)
/privacy/                      개인정보 처리방침 (단골 localStorage·위치 미전송·공공데이터 출처·오류 제보 이메일)
/{city}/                       시·군 안내 (동네별·업종별 가맹점 수, 혜택·사용 제한·문의처·공식 링크, FAQ)
/{city}/gift-card/             실시간 검색·필터 · Leaflet+OpenStreetMap 지도 (클러스터링 · 내 주변 거리순 · ☆ 단골 저장 · [공유] · ?store= 딥링크)
/{city}/gift-card/{category}/  업종별 정적 페이지 (동네별 분포·대표 가게·가게 목록·업종별 이용 팁·맞춤 FAQ·ItemList JSON-LD)
/{city}/events/                이번 주 행사·공연·전시 (공식 일정을 확인한 구리·남양주·하남만)
/data/news.json                새 소식 단일 데이터 파일 (수기·정기 루틴이 항목만 추가)
/data/{city}/manifest.json     시·군 메타 (업종·동네·건수·좌표 중심)
/data/{city}/all.json          전체 가맹점 경량 배열 JSON (각 행 7번째 값 = 딥링크용 10자리 store id)
/data/{city}/dong-{i}.json     동별 분할 JSON (동네 파라미터로 진입할 때만 로드)
/data/source.json              데이터 출처·시·군별 제외 건수·분류별 건수
sitemap.xml / rss.xml / robots.txt / llms.txt / llms-full.txt
llms-full.txt                  AI 엔진용 전체 요약 (31개 시·군 인센티브·최신 소식 요약·주요 허브 링크)
rss.xml                        살아있는 글(새 소식·공지·행사) 전용 RSS 2.0 — 정적 업종·시·지도 페이지는 수록하지 않음
favicon.ico · favicon.svg · favicon-16/32/48 · icon-192/512 · apple-touch-icon · site.webmanifest
assets/og/og-local.png, og-{31개 시·군 slug}.png (1200×630)
495d4f330c460d943f445b542949d37b.txt   IndexNow 키 파일
scripts/build.py               사이트 빌더 (설정 + CSV + news.json → 전체 페이지)
scripts/site_config.py         시·군 31개·권역·업종·행사·인센티브 프리셋·안내 문구 설정
scripts/ping_indexnow.py       IndexNow 제출 스크립트
assets/js/gift-card.js         지도·검색, 내 주변 거리순(haversine), ☆ 단골(localStorage), 가게 [공유]·?store= 딥링크
assets/js/common.js            허브 검색 폼, 홈 「내 단골」, 상단 지역 드롭다운, /regions/ 검색, 공유 토스트
assets/js/calculator.js        절약 계산기 (인센티브율·월 한도 프리셋 31개, 직접 수정 가능)
```

## 데이터 출처

- 경기데이터드림 「지역화폐 가맹점 현황」
  - 데이터셋: https://data.gg.go.kr/portal/data/service/selectServicePage.do?infId=3NPA52LBMO36CQEQ1GMY28894927&infSeq=1
  - 사용 파일: `지역화폐 가맹점 현황_26년1분기.zip` → `지역화폐 가맹점 현황_20260519.csv` (CP949)
  - 데이터 기준일(CSV `데이터기준일자`): **2026-03-31**, 페이지 최종 수정 2026-12-02
  - 이용 허락: 상업적이용허용 및 콘텐츠변경허용
- 포함 기준: `휴폐업상태코드 == '01'`(계속사업자)만. 휴업(02)·폐업(03)·상태 미확인(빈 값)은 제외.
- 경기도 31개 시·군 합계 (**2026-12-24 빌드**):

| 구분 | 건수 |
|---|---:|
| 계속사업자(수록) | **388,161** |
| 폐업(03) 제외 | 1,761 |
| 휴업(02) 제외 | 789 |
| 상태 미확인(빈값) 제외 | 25,848 |
| 위치 좌표 없음(지도 미표시·목록만) | 7,002 |

- 시·군별 건수·제외 건수는 `data/source.json`에 있습니다. 공공데이터에 **전화번호 항목이 없어** 전화번호는 표시하지 않습니다.
- 지역화폐 공식 명칭·운영 형태·시청 안내 링크는 경기지역화폐 포털(gmoney.or.kr)과 각 시청 안내를 대조했습니다.
  인센티브율·월 한도·문의처는 경기지역화폐 포털 「인센티브 현황」(2026년 12월)을 2026-12-24에 확인한 값입니다.

### CSV 내려받기 (수동)

1. 위 데이터셋 페이지의 **File** 탭으로 이동 (infSeq=4)
2. `지역화폐 가맹점 현황_26년1분기.zip` 의 **다운로드** → 활용 목적 선택 → 다운로드
3. 압축을 풀어 `data-src/지역화폐 가맹점 현황_20260519.csv` 로 둡니다. (`data-src/`는 `.gitignore`에 있어 커밋되지 않습니다)

API(`openapi.gg.go.kr/RegionMnyFacltStus`)는 인증키가 필요하며, 인증키 없이 호출하면 차단됩니다. 파일 다운로드는 로그인·키 없이 가능합니다.

## 빌드

```bash
python3 scripts/build.py --csv "data-src/지역화폐 가맹점 현황_20260519.csv"
```

- Python 3 표준 라이브러리만 사용합니다. CSV(102MB)를 한 번만 읽어 전 시·군을 처리합니다(약 8초, 산출물 약 140MB · 1,630파일).
- `scripts/site_config.py`의 `CITIES`에 시·군을 추가하고 같은 CSV로 다시 돌리면 도시 페이지·지도·업종 페이지·데이터 JSON·사이트맵·RSS·llms.txt가 함께 생성됩니다.
- 행사 정보(`EVENTS`)와 새 소식(`data/news.json`)은 공식 누리집·보도에서 확인한 것만 넣고, 카드마다 출처 링크와 확인일을 답니다.
- 새 소식은 `--news <파일>`로 다른 데이터 파일을 지정할 수도 있습니다(기본 `data/news.json`).

## 새 소식 추가 절차 (정기 루틴용)

1. `data/news.json`의 `items`에 항목을 하나 추가합니다.
   - 필수 필드: `id`(영문 소문자·숫자·하이픈, 상세 페이지 주소), `city`(시·군 slug), `category`, `title`, `summary`, `date`(YYYY-MM-DD), `source_name`, `source_url`(http/https), `verified`
   - 선택 필드: `period`(적용·행사 기간), `source_name2`, `source_url2`
   - `updated`를 마지막 확인일로 바꿉니다.
2. `python3 scripts/build.py --csv "data-src/지역화폐 가맹점 현황_20260519.csv"`
   → `data/news.json` 추가 시 개별 상세 페이지(`/{city}/news/{id}/`)도 자동 생성되고, `/news/`, `/{city}/news/`, 허브 최신 소식, 도시 페이지 소식, `rss.xml`·`/{city}/rss.xml`, `sitemap.xml`(lastmod), `llms.txt`가 함께 갱신됩니다.
   필수 필드가 비었거나 id가 중복되면 빌드가 멈춥니다.
3. `git add -A && git commit -m "news: ..." && git push origin main`
4. 라이브 반영(HTTP 200) 확인 후 `python3 scripts/ping_indexnow.py`

## 편의 기능 (전부 브라우저 JS · 서버비 0원)

- **내 주변 거리순** (`/{city}/gift-card/`): [내 주변 거리순] → `navigator.geolocation` → 하버사인 거리 → 가까운 순 정렬. 권한 거부·미지원·타임아웃 시 안내와 동네 선택 폴백. 위치는 서버로 보내지 않습니다.
- **단골 즐겨찾기**: 목록·팝업의 `☆ 단골 저장` 토글, 지도의 [☆ 내 단골 (N)] 필터, 홈의 「내 단골」 모아보기. `localStorage` 키 `qlocal.favs.v1`에 기기에만 저장.
- **가게 공유 딥링크**: 목록 행·지도 팝업의 `[공유]` → `https://local.quicktool.kr/{city}/gift-card/?store=<10자리 id>`. `navigator.share`가 있으면 네이티브 공유창, 없으면 클립보드 복사 + "링크가 복사됐어요" 토스트. 그 주소로 열면 해당 가게로 지도 줌인 + 팝업 오픈 + 목록 행 하이라이트. 없는 값이면 안내 후 기본 지도를 보여 줍니다. canonical은 `/{city}/gift-card/`로 유지.
- **소식 공유·상세 페이지**: 모든 소식에 `/{city}/news/{id}/` 상세 페이지(고유 title·description·og:type=article·og:image 1200×630·NewsArticle JSON-LD)와 `[링크 공유하기]` 버튼. 목록 카드에도 상세 링크와 `[공유]` 버튼이 있습니다.
- **지역화폐 인센티브 절약 계산기** (`/calculator/`): 경기 31개 시·군 프리셋(2026년 12월 기준, 직접 수정 가능) → 월 충전액·사용 비중 → 월·연 절약액·체감 할인율. 퀵툴즈 연말정산 카드 소득공제 계산기로 연결.
- **가맹점 오류·신규 제보**: 시·업종·지도 페이지 하단 `mailto:longsnake.kr@gmail.com` 링크.
- **RSS**: 전체 `https://local.quicktool.kr/rss.xml`은 새 소식 상세 글만 최신순으로 담습니다(정적 페이지 없음). 도시별 `/{city}/rss.xml`은 소식이 있는 시·군만 제공하고, `<head>`에 자동 발견 `<link rel="alternate">`를 넣습니다.

## 데이터 분류 규칙

- CSV `업종명(종목명)`에서 `/` 앞부분을 정리해 28개 생활 업종으로 매핑 (`site_config.CATEGORIES`)
- 학원 계열(입시·보습, 외국어, 예체능, 기타교육 등)은 상호명 키워드로 영어 / 수학 / 미술 / 음악·피아노 / 태권도·무술 / 그 밖의 학원으로 나눔
- 한 가게는 대표 업종 하나로만 셉니다. 어느 분류에도 안 맞는 가게는 지도·목록에는 나오지만 업종 페이지는 없습니다(`기타 업종`).
- 동네는 소재지 지번주소의 읍·면·동(법정동, 일반구 포함 시는 구 뒤의 동) 기준입니다. 주소가 다른 시·군으로 잘못 적힌 소수 행은 `동네 미상`으로 묶입니다.

## 배포

- GitHub Pages · `main` 브랜치 root · `CNAME` = `local.quicktool.kr`
- DNS (호스팅케이알): `local` CNAME → `jackdinealkim.github.io`
- HTTPS 강제 설정 후 `python3 scripts/ping_indexnow.py --dry-run` → `python3 scripts/ping_indexnow.py`

## 검증

- GEO Quick Wins(2026-12-24, Organization·dateModified·ItemList·speakable·/privacy/·llms-full.txt):
  - 정적 검증(`/workspace/qlocal/work/verify_geo.py`): 722 HTML(인증 파일 2개 제외) · sitemap 721 URL · 내부 링크 80,470개 오류 0 · Organization 722/722 · HowTo 0 · 소식 상세 speakable 9/9 · 업종 639페이지 dateModified+ItemList 639/639 · 금지어 0 · title/description/H1/canonical 오류 0
- v3(2026-12-24, 경기 31개 시·군 확장 + 소식 상세 + 공유 딥링크 + 살아있는 RSS):
  - 정적 검증: 721 HTML · sitemap 720 URL · RSS item 9 · 78,941 내부 링크 — title ≤60·description ≤155·H1 1개·canonical·JSON-LD 파싱·HowTo 0·중복 0·금지어 0 오류 0
  - claude-seo `page_checks.py`: 대표 110페이지(허브·지역 허브·계산기·31개 시·군 허브 전부·지도·업종·소식 상세 전부) findings 0
  - Playwright(데스크톱 1440×900 · 모바일 390×844): 27페이지×2 뷰포트 콘솔/페이지 에러 0 · 가로 넘침 0px, 기능 체크 56개 PASS(드롭다운·지역 검색·소식 OG/공유·?store= 딥링크·계산기 31개 프리셋·단골 저장)
- v2(2026-12-24): 99페이지 `page_checks` findings 0 · Playwright 30개 기능 체크 PASS

## SEO 메모

- **메타**: 모든 페이지 title `≤60자`, description `≤155자`(HTML 이스케이프 포함 기준), canonical 자기 URL, og:image 절대 URL(1200×630). 소식 상세는 `og:type=article` + `twitter:card=summary_large_image`.
- **sitemap.xml**: 소식 상세 `lastmod` = 그 소식 날짜, 업종 페이지 = 공공데이터 기준일(2026-03-31), 소식 목록 = 실린 소식 중 최근 날짜, 나머지 = 빌드일(2026-12-24). `changefreq`·`priority`는 쓰지 않습니다.
- **rss.xml**: 새 소식 상세 URL만 최신순으로 수록. 각 item에 title·link·guid(isPermaLink)·pubDate(RFC 822 +0900)·category(도시 · 분류)·description(요약 + 원문 출처) 포함. 도시별 피드는 `/{city}/rss.xml`.
- **llms.txt**: llmstxt.org 형식(H1·요약 blockquote·산문 → H2 목록), 맨 URL 없음. 31개 시·군 섹션. `llms-full.txt`(31개 시·군 인센티브 요약·최신 소식 요약·주요 허브 링크)로 연결.
- **JSON-LD**: 모든 페이지에 `Organization`(`@id`=`https://local.quicktool.kr/#organization`, `logo`=`/icon-512.png`, `sameAs`=`https://quicktool.kr/`, `parentOrganization`). 홈은 `WebSite`(`@id`)+`CollectionPage`(31개 시·군 `ItemList`)+FAQ, `/regions/`·도시 허브·가맹점 지도·업종·소식·행사 목록은 `CollectionPage`+`ItemList`+`BreadcrumbList`+`FAQPage`(모두 `dateModified`), 계산기는 `WebApplication`(`dateModified`), 소식 상세는 `NewsArticle`(`author`/`publisher`=Organization, `dateModified`, `speakable`) + `BreadcrumbList`, `/privacy/`는 `WebPage`. `HowTo` 0건, 파싱 오류 0건.
- **GEO Quick Wins (2026-12-24)**: GEO 감사(`documents/geo-audit-2026-12-24.md`) 기준으로 Organization 엔티티·`dateModified` 전면 반영·목록 `ItemList` 보강·소식 상세 `speakable`·`/privacy/` 신설·`llms-full.txt` 생성.
- **상단 내비게이션**: `지역` 드롭다운(6개 권역·31개 시·군 · 전체 지역 허브 링크) · 소식 · 계산기. 모바일에서도 가로 넘침 없음.
