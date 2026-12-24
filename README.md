# 퀵툴즈 로컬 (local.quicktool.kr)

경기도 구리시·남양주시·하남시의 **지역화폐 가맹점**을 동네·업종·지도로 찾아보는 정적 사이트입니다.
모든 페이지는 경기도 공공데이터(경기데이터드림 「지역화폐 가맹점 현황」)를 직접 내려받아 생성합니다.

- 라이브: https://local.quicktool.kr (GitHub Pages, `JackDinealKIM/quicktool-local`)
- 같은 팀 사이트: https://quicktool.kr (퀵툴즈 — 무료 계산기·이미지 도구)
- 문의: longsnake.kr@gmail.com

## 구성

```
/                              허브 (3개 시 카드 · 검색 · 내 단골 · 최신 소식 · 업종별 통계 · FAQ)
/news/                         새 소식 통합 허브 (구리·남양주·하남 최신 소식, 출처 링크·확인일)
/{city}/news/                  도시별 새 소식 (구리·남양주·하남)
/calculator/                   지역화폐 인센티브 절약 계산기 (구리사랑카드·남양주사랑상품권·하머니)
/{city}/                       도시 안내 (동네별·업종별 가맹점 수, 혜택·사용 제한·문의처, FAQ)
/{city}/gift-card/             실시간 검색·필터 · Leaflet+OpenStreetMap 지도 (클러스터링 · 내 주변 거리순 · ☆ 단골 저장)
/{city}/gift-card/{category}/  업종별 정적 페이지 (동네별 분포·대표 가게·가게 목록·업종별 이용 팁·맞춤 FAQ·ItemList JSON-LD)
/{city}/events/                이번 주 행사·공연·전시 (공식 출처 링크·확인일)
/data/news.json                새 소식 단일 데이터 파일 (수기·정기 루틴이 항목만 추가)
/data/{city}/manifest.json     도시 메타 (업종·동네·건수·좌표 중심)
/data/{city}/all.json          전체 가맹점 경량 배열 JSON
/data/{city}/dong-{i}.json     동별 분할 JSON (동네 파라미터로 진입할 때만 로드)
/data/source.json              데이터 출처·제외 건수·분류별 건수
sitemap.xml / rss.xml / robots.txt / llms.txt
favicon.ico · favicon.svg · favicon-16/32/48 · icon-192/512 · apple-touch-icon · site.webmanifest
assets/og/og-local.png, og-guri.png, og-namyangju.png, og-hanam.png (1200×630)
495d4f330c460d943f445b542949d37b.txt   IndexNow 키 파일
scripts/build.py               사이트 빌더 (설정 + CSV + news.json → 전체 페이지)
scripts/site_config.py         도시·업종·행사·인센티브 프리셋·안내 문구 설정
scripts/ping_indexnow.py       IndexNow 제출 스크립트 (DNS 연결 뒤 실행)
assets/js/gift-card.js         지도·검색, 내 주변 거리순(haversine), ☆ 단골(localStorage)
assets/js/common.js            허브 검색 폼, 홈 「내 단골」 모아보기
assets/js/calculator.js        절약 계산기 (인센티브율·월 한도 프리셋, 직접 수정 가능)
```

## 데이터 출처

- 경기데이터드림 「지역화폐 가맹점 현황」
  - 데이터셋: https://data.gg.go.kr/portal/data/service/selectServicePage.do?infId=3NPA52LBMO36CQEQ1GMY28894927&infSeq=1
  - 사용 파일: `지역화폐 가맹점 현황_26년1분기.zip` → `지역화폐 가맹점 현황_20260519.csv` (CP949)
  - 데이터 기준일(CSV `데이터기준일자`): **2026-03-31**, 페이지 최종 수정 2026-12-02
  - 이용 허락: 상업적이용허용 및 콘텐츠변경허용
- 포함 기준: `휴폐업상태코드 == '01'`(계속사업자)만.
  휴업(02)·폐업(03)·상태 미확인(빈 값)은 제외.
- 제외 건수 (3개 시):

| 시 | 계속사업자(수록) | 폐업(03) | 휴업(02) | 상태 미확인(빈값) |
|---|---:|---:|---:|---:|
| 구리시 | 6,080 | 29 | 10 | 213 |
| 남양주시 | 19,658 | 101 | 49 | 842 |
| 하남시 | 8,410 | 32 | 20 | 457 |
| 합계 | **34,148** | 162 | 79 | 1,512 |

- 공공데이터에 **전화번호 항목이 없어** 전화번호는 표시하지 않습니다.
- 위치 좌표가 비었거나 범위를 벗어난 가게(495곳)는 지도에 찍지 않고 목록에만 표시합니다.

### CSV 내려받기 (수동)

1. 위 데이터셋 페이지의 **File** 탭으로 이동 (infSeq=4)
2. `지역화폐 가맹점 현황_26년1분기.zip` 의 **다운로드** → 활용 목적 선택 → 다운로드
3. 압축을 풀어 `data-src/지역화폐 가맹점 현황_20260519.csv` 로 둡니다. (`data-src/`는 `.gitignore`에 있어 커밋되지 않습니다)

API(`openapi.gg.go.kr/RegionMnyFacltStus`)는 인증키가 필요하며, 인증키 없이 호출하면 차단됩니다.
파일 다운로드는 로그인·키 없이 가능합니다.

## 빌드

```bash
python3 scripts/build.py --csv "data-src/지역화폐 가맹점 현황_20260519.csv"
```

- Python 3 표준 라이브러리만 사용합니다.
- `scripts/site_config.py`의 `CITIES`에 시·군을 추가하고 같은 CSV로 다시 돌리면
  도시 페이지·지도·업종 페이지·데이터 JSON·사이트맵·RSS·llms.txt가 함께 생성됩니다.
  (지도 타일·좌표·안내 문구는 설정에 넣음)
- 행사 정보(`EVENTS`)와 새 소식(`data/news.json`)은 공식 누리집·보도에서 확인한 것만 넣고, 카드마다 출처 링크와 확인일을 답니다.
- 새 소식은 `--news <파일>`로 다른 데이터 파일을 지정할 수도 있습니다(기본 `data/news.json`).

## 새 소식 추가 절차 (정기 루틴용)

1. `data/news.json`의 `items` 맨 앞에 항목을 하나 추가합니다.
   - 필수 필드: `id`(영문 소문자·숫자·하이픈, 페이지 앵커), `city`(`guri`/`namyangju`/`hanam`), `category`, `title`, `summary`, `date`(YYYY-MM-DD), `source_name`, `source_url`(http/https), `verified`
   - 선택 필드: `period`(적용·행사 기간), `source_name2`, `source_url2`
   - `updated`를 마지막 확인일로 바꿉니다.
2. `python3 scripts/build.py --csv "data-src/지역화폐 가맹점 현황_20260519.csv"`
   → `/news/`, `/{city}/news/`, 허브 최신 소식, 도시 페이지 소식, `rss.xml`, `sitemap.xml`(lastmod), `llms.txt`가 함께 갱신됩니다.
   필수 필드가 비었거나 id가 중복되면 빌드가 멈춥니다.
3. `git add -A && git commit -m "news: ..." && git push origin main`
4. 라이브 반영(HTTP 200) 확인 후 `python3 scripts/ping_indexnow.py`

## 편의 기능 (전부 브라우저 JS · 서버비 0원)

- **내 주변 거리순** (`/{city}/gift-card/`): [내 주변 거리순] 버튼 → `navigator.geolocation` → 하버사인 거리 계산 → `약 320m` / `1.4km` 표시와 가까운 순 정렬. 권한 거부·미지원·타임아웃 시 안내 문구와 함께 동네 선택 드롭다운으로 폴백. 위치는 서버로 보내지 않습니다.
- **단골 즐겨찾기**: 목록·팝업의 `☆ 단골 저장` 토글, 지도의 [☆ 내 단골 (N)] 필터, 홈의 「내 단골」 모아보기. `localStorage` 키 `qlocal.favs.v1`에 기기에만 저장.
- **지역화폐 인센티브 절약 계산기** (`/calculator/`): 구리사랑카드·남양주사랑상품권·하머니 프리셋(2026-12-24 확인값, 직접 수정 가능) → 월 충전액·사용 비중 → 월·연 절약액·체감 할인율. 퀵툴즈 본진 연말정산 카드 소득공제 계산기(`https://quicktool.kr/20-card-deduction-calc/`)로 연결.
- **가맹점 오류·신규 제보**: 시·업종·지도 페이지 하단 `mailto:longsnake.kr@gmail.com` 링크(상호·주소 오류 제보).

## 데이터 분류 규칙

- CSV `업종명(종목명)`에서 `/` 앞부분을 정리해 28개 생활 업종으로 매핑 (`site_config.CATEGORIES`)
- 학원 계열(입시·보습, 외국어, 예체능, 기타교육 등)은 상호명 키워드로
  영어 / 수학 / 미술 / 음악·피아노 / 태권도·무술 / 그 밖의 학원으로 나눔
- 한 가게는 대표 업종 하나로만 셉니다. 어느 분류에도 안 맞는 가게는 지도·목록에는 나오지만 업종 페이지는 없습니다(`기타 업종`).

## 배포

- GitHub Pages · `main` 브랜치 root · `CNAME` = `local.quicktool.kr`
- DNS (호스팅케이알): `local` CNAME → `jackdinealkim.github.io`
- HTTPS 강제 설정 후 `python3 scripts/ping_indexnow.py --dry-run` → `python3 scripts/ping_indexnow.py`

## 검증

- Playwright로 데스크톱(1440×900)·모바일(390×844) 스크린샷, 콘솔 에러 0, 내부 링크 200, 가로 넘침 0px 확인
- JSON-LD 파싱, canonical/og/og:image, sitemap URL 전수 200 확인
- v2(2026-12-24): 99페이지 `page_checks` findings 0 · Playwright 30개 기능 체크(단골 저장/필터·홈 모아보기·거리순 정렬·권한 거부 폴백·계산기 프리셋/직접 수정) PASS · 가로 넘침 0px

## SEO 메모 (2026-12-24 claude-seo 최적화)

- **업종 페이지(84개)**: 동네별 분포 표(상위 8개 동네 + 나머지 합계)·가게가 많은 도로·동네별 대표 가게·업종별 이용 팁(`site_config.CATEGORY_DETAIL`)·4문항 데이터 기반 FAQ. 시 이용 안내(혜택·알아둘 점·문의처·공식 안내)는 도시·업종 순서에 따라 돌아가며 노출해 페이지 간 문구 중복을 줄입니다. 가게 목록은 동네별로 묶고 목록 하나가 55곳을 넘지 않게 나눕니다.
- **메타**: title `{시} {지역화폐} {업종} 가맹점 N곳 — 동네별 목록·지도 | 퀵툴즈 로컬`(31~51자), description 59~100자, 99페이지 중복 0.
- **sitemap.xml**: `lastmod`는 업종 페이지 84개 = 공공데이터 기준일(2026-03-31), 새 소식 페이지 4개(/news/·/{city}/news/) = 실린 소식 중 가장 최근 날짜, 나머지(허브·계산기·도시·가맹점 지도·행사) = 빌드일(2026-12-24). `changefreq`·`priority`는 쓰지 않습니다.
- **llms.txt**: llmstxt.org 제안 형식 — H1·요약 blockquote·산문 다음에 H2 섹션(주요 페이지 + 새 소식 + 시별 3개 섹션)과 `- [제목](URL): 설명` 목록만 둡니다. 맨 URL 없음.
- **JSON-LD**: CollectionPage(ItemList, 소식은 NewsArticle) + BreadcrumbList + FAQPage, 계산기는 WebApplication. `HowTo` 등 폐기 타입 없음, 파싱 오류 0.
- **v2 신규 페이지**: `/news/`(title 38자·desc 95자), `/{city}/news/`(title 33~39자·desc 88~94자), `/calculator/`(title 37자·desc 99자) — 모두 H1 1개·canonical·og:image 1200×630·page_checks findings 0.
