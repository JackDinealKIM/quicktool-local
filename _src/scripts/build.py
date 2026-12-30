#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""퀵툴즈 로컬(quicktool.kr/local) 정적 사이트 빌더.

사용 예:
    python3 scripts/build.py --csv "data-src/지역화폐 가맹점 현황_20260519.csv"
    python3 scripts/build.py --csv <경로> --out .

- 입력: 경기데이터드림 「지역화폐 가맹점 현황」 CSV (CP949, 헤더 포함)
- 출력: 허브 / 도시 / 가맹점 지도 / 업종별 페이지 / 행사 페이지 HTML,
        data/<city>/*.json, sitemap.xml, rss.xml, robots.txt, llms.txt, data/source.json
- 시·군 추가: scripts/site_config.py의 CITIES에 항목 추가 후 재실행
"""
import argparse
import collections
import csv
import datetime
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_config as CFG  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SITE = CFG.SITE
BRAND = CFG.BRAND
ORG_ID = SITE + "/#organization"
WEBSITE_ID = SITE + "/#website"
ORG_LOGO = SITE + "/icon-512.png"

EXACT_TO_SLUG = {}
for _c in CFG.CATEGORIES:
    for _k in _c.get("exact", []):
        EXACT_TO_SLUG[_k] = _c["slug"]
CAT_BY_SLUG = {c["slug"]: c for c in CFG.CATEGORIES}
ACADEMY_SLUGS = [c["slug"] for c in CFG.CATEGORIES if c.get("academy")]
OTHER = {"slug": "other", "label": "기타 업종", "phrase": "그 밖의 업종"}

# 동네 생활 공공데이터 6종 (2026-12-24 추가) — key = data/public/<key>/, seg = URL 조각
PUBLIC = [
    {"key": "goodprice", "seg": "good-price", "nav": "착한가격업소", "name": "착한가격업소",
     "blurb": "행안부 공공데이터의 대표 메뉴·가격과 지역화폐 사용 가능 표시"},
    {"key": "parking", "seg": "parking", "nav": "공영주차장·EV", "name": "공영주차장·전기차 충전소",
     "blurb": "무료/유료 공영주차장 요금·운영시간과 한전·환경공단 EV 충전소"},
    {"key": "night-clinic", "seg": "night-clinic", "nav": "달빛어린이병원", "name": "달빛어린이병원",
     "blurb": "국립중앙의료원 목록 기준 달빛어린이병원과 가까운 인접 시 병원"},
    {"key": "library", "seg": "library", "nav": "도서관", "name": "도서관",
     "blurb": "공공도서관·작은도서관 운영시간, 휴관일, 좌석, 도서 수"},
    {"key": "waste", "seg": "waste", "nav": "쓰레기·대형폐기물", "name": "생활쓰레기·대형폐기물",
     "blurb": "생활쓰레기 배출요일, 대형폐기물 수수료, 의류수거함 위치"},
    {"key": "festivals", "seg": "festivals", "nav": "지역 축제", "name": "지역 축제",
     "blurb": "시·군별 연례 축제 일정과 장소 — 지난 축제는 연례 참고로 구분"},
]
PUBLIC_BY_KEY = {p["key"]: p for p in PUBLIC}
PUBLIC_BY_SEG = {p["seg"]: p for p in PUBLIC}
PUBLIC_SEGS = {p["seg"] for p in PUBLIC}
PUBLIC_DATA = {}       # key -> {slug: payload}
PUBLIC_SUMMARY = {}    # data/public/summary.json
PUBLIC_SOURCES = {}    # data/public/sources.json

# 사이트맵 lastmod용 소식 날짜 (main에서 채운다)
NEWS_LASTMOD = {}
NEWS_DETAIL_LASTMOD = {}
# 도시별 RSS가 있는 시·군 (소식이 1건 이상인 곳, main에서 채운다)
RSS_CITIES = set()

# 실시간 공공데이터 허브 (data/live/*.json) — 2026-12-26 추가
LIVE_NAV_ALL = [
    ("expo", "전시·박람회·축제·공연"),
    ("holidays", "2027 공휴일·황금연휴"),
    ("weather", "날씨·미세먼지·특보"),
    ("real-estate", "아파트 실거래가"),
    ("bids", "나라장터 입찰공고"),
    ("compare", "31개 시·군 비교"),
    ("pharmacy", "약국"),
    ("kiosk", "무인민원발급기"),
    ("playground", "어린이놀이시설"),
    ("subway", "서울 지하철 혼잡도"),
]
LIVE_SEGS = {seg for seg, _ in LIVE_NAV_ALL if (REPO / "data" / "live" / f"{seg}.json").exists()}
LIVE_NAV = [(seg, nav) for seg, nav in LIVE_NAV_ALL if seg in LIVE_SEGS]


def _live():
    """build_live 모듈에 이 build 모듈(__main__ 포함)을 주입해 돌려준다."""
    import build_live
    build_live.B = sys.modules[__name__]
    return build_live


def esc(s):
    return html.escape(str(s), quote=True)


def comma(n):
    return f"{n:,}"


def md(d):
    """YYYY-MM-DD → MM.DD"""
    return d[5:].replace("-", ".")


def kr_date(d):
    """YYYY-MM-DD → YYYY.MM.DD"""
    return d.replace("-", ".")


def load_news(path):
    """data/news.json 단일 파일을 읽고 필수 항목을 검사한다."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    items = data.get("items") or []
    ids = set()
    city_slugs = {c["slug"] for c in CFG.CITIES} | set(CFG.NEWS_EXTRA_CITIES.keys())
    for it in items:
        for k in ("id", "city", "category", "title", "summary", "date",
                  "source_name", "source_url", "verified"):
            if not str(it.get(k, "")).strip():
                raise SystemExit(f"news.json 항목에 {k}가 비어 있습니다: {it.get('id')}")
        if it["city"] not in city_slugs:
            raise SystemExit(f"news.json city 값이 잘못됐습니다: {it['city']}")
        if it["id"] in ids:
            raise SystemExit(f"news.json id가 중복입니다: {it['id']}")
        if not re.fullmatch(r"[a-z0-9-]+", it["id"]):
            raise SystemExit(f"news.json id는 영문 소문자·숫자·하이픈만 씁니다: {it['id']}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", it["date"]):
            raise SystemExit(f"news.json date 형식이 YYYY-MM-DD가 아닙니다: {it['id']}")
        if not it["source_url"].startswith("http"):
            raise SystemExit(f"news.json source_url이 http(s)가 아닙니다: {it['id']}")
        ids.add(it["id"])
    items.sort(key=lambda x: (x["date"], x["id"]), reverse=True)
    data["items"] = items
    return data


def news_city_map(city_pack):
    """소식 도시 맵 — 31개 시·군 + 경기도 공통 같은 소식 전용 가상 지역 포함."""
    m = {p["cfg"]["slug"]: p["cfg"] for p in city_pack.values()}
    m.update({k: dict(v) for k, v in CFG.NEWS_EXTRA_CITIES.items()})
    return m


def news_city_cfg(slug, city_pack):
    if slug in city_pack:
        return city_pack[slug]["cfg"]
    return CFG.NEWS_EXTRA_CITIES[slug]


def news_city_order(city_pack, counts):
    """소식 칩·도시 링크 순서 — 경기도 공통이 있으면 맨 앞, 이어서 31개 시·군."""
    extra = [k for k in CFG.NEWS_EXTRA_CITIES if counts.get(k, 0)]
    return extra + [p["cfg"]["slug"] for p in city_pack.values() if counts.get(p["cfg"]["slug"], 0)]


def report_link(where):
    """가맹점 오류·신규 제보용 mailto 링크."""
    subject = f"[퀵툴즈 로컬] 가맹점 정보 오류·신규 제보 — {where}"
    body = ("가게 이름: \n주소: \n바로잡을 내용(또는 새로 알려주실 가게 정보): \n\n"
            "※ 보고 있는 지도 화면 주소를 함께 적어 주시면 확인이 빠릅니다.\n")
    href = "mailto:" + CFG.EMAIL + "?subject=" + quote(subject) + "&body=" + quote(body)
    return (f'<p class="report-line">가맹점 정보가 실제와 다른가요? '
            f'<a href="{esc(href)}">오류·신규 가맹점 제보하기</a>'
            f'<span class="muted"> — {esc(CFG.EMAIL)}로 메일이 열립니다.</span></p>')


# ────────────────────────────────────────────────────────────── 데이터 처리


def norm_cat(raw):
    c = (raw or "").strip().split("/")[0].strip()
    if "(" in c and ")" not in c:
        c += ")"
    return c


def classify(cat, name):
    if cat in EXACT_TO_SLUG:
        return EXACT_TO_SLUG[cat]
    if cat in CFG.ACADEMY_EXACT or "학원" in name or "교습소" in name:
        low = name.lower()
        for slug in ACADEMY_SLUGS:
            keys = CAT_BY_SLUG[slug].get("name_keys") or []
            if any(k.lower() in low for k in keys):
                return slug
        return "academy"
    return "other"


def extract_dong(city_name, jibun, road):
    # 일반구가 있는 시(수원·성남·용인·고양·부천·안산·안양·화성 등)는 시 이름과 동 사이에 구가 들어간다.
    pat = re.compile(r"^(?:경기도|경기)\s+" + re.escape(city_name) + r"\s+(?:\S+구\s+)?(\S+(?:읍|면|동)|\S+\d+가)")
    for addr in (jibun, road):
        a = (addr or "").strip()
        if not a:
            continue
        m = pat.match(a)
        if m:
            d = m.group(1)
            break
    else:
        d = ""
        for addr in (jibun, road):
            for mm in re.finditer(r"\(([^()]*)\)", addr or ""):
                for tok in mm.group(1).split(","):
                    tok = tok.strip()
                    if (re.fullmatch(r"\S{1,5}(?:읍|면|동)", tok)
                            and not any(w in tok for w in ("상가", "아파트", "빌딩", "상점"))):
                        d = tok
                        break
                if d:
                    break
            if d:
                break
        if not d:
            for addr in (jibun, road):
                mm = re.search(re.escape(city_name) + r"\s+(?:\S+구\s+)?\S*?(\S+(?:읍|면|동)|\S+\d+가)", addr or "")
                if mm:
                    d = mm.group(1)
                    break
    if not d:
        return "동네 미상"
    if d == "퇴계원면":
        d = "퇴계원읍"
    m2 = re.match(r"^(.+?)\d+동$", d)
    if m2:
        d = m2.group(1) + "동"
    return d


def load_csv_all(csv_path):
    """CSV를 한 번만 읽어 모든 시·군의 계속사업자(01) 레코드와 제외 건수를 모은다."""
    by_name = {c["name"]: c for c in CFG.CITIES}
    recs = {c["slug"]: [] for c in CFG.CITIES}
    excl = {c["slug"]: collections.Counter() for c in CFG.CITIES}
    with open(csv_path, "r", encoding="cp949", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        idx = {h.strip(): i for i, h in enumerate(header)}
        col = lambda row, key: row[idx[key]].strip() if key in idx and idx[key] < len(row) else ""
        for row in reader:
            if len(row) < 4:
                continue
            cfg = by_name.get(row[0].strip())
            if not cfg:
                continue
            slug = cfg["slug"]
            code = col(row, "휴폐업상태코드")
            if code != "01":
                excl[slug][code or "blank"] += 1
                continue
            name = cfg["name"]
            store = col(row, "상호명")
            cat_raw = col(row, "업종명(종목명)")
            cat = classify(norm_cat(cat_raw), store)
            dong = extract_dong(name, col(row, "소재지지번주소"), col(row, "소재지도로명주소"))
            addr = col(row, "소재지도로명주소") or col(row, "소재지지번주소")
            jibun = col(row, "소재지지번주소")
            try:
                lat = round(float(col(row, "위도")), 5)
                lng = round(float(col(row, "경도")), 5)
                if not (33.0 < lat < 39.0 and 124.0 < lng < 131.0):
                    lat = lng = None
            except ValueError:
                lat = lng = None
            recs[slug].append({
                "name": store, "cat": cat, "dong": dong, "addr": addr,
                "jibun": jibun, "lat": lat, "lng": lng,
            })
    for slug in recs:
        recs[slug].sort(key=lambda r: (r["name"], r["dong"], r["addr"]))
    return recs, excl


def load_city_rows(csv_path, cfg):
    """CSV에서 해당 시의 계속사업자(01)만 읽어 레코드 리스트로."""
    name = cfg["name"]
    recs = []
    with open(csv_path, "r", encoding="cp949", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        idx = {h.strip(): i for i, h in enumerate(header)}
        col = lambda row, key: row[idx[key]].strip() if key in idx and idx[key] < len(row) else ""
        for row in reader:
            if len(row) < 4 or row[0].strip() != name:
                continue
            if col(row, "휴폐업상태코드") != "01":
                continue
            store = col(row, "상호명")
            cat_raw = col(row, "업종명(종목명)")
            cat = classify(norm_cat(cat_raw), store)
            dong = extract_dong(name, col(row, "소재지지번주소"), col(row, "소재지도로명주소"))
            addr = col(row, "소재지도로명주소") or col(row, "소재지지번주소")
            jibun = col(row, "소재지지번주소")
            try:
                lat = round(float(col(row, "위도")), 5)
                lng = round(float(col(row, "경도")), 5)
                if not (33.0 < lat < 39.0 and 124.0 < lng < 131.0):
                    lat = lng = None
            except ValueError:
                lat = lng = None
            recs.append({
                "name": store, "cat": cat, "dong": dong, "addr": addr,
                "jibun": jibun, "lat": lat, "lng": lng,
            })
    recs.sort(key=lambda r: (r["name"], r["dong"], r["addr"]))
    return recs


def build_city_data(recs, cfg):
    cats = collections.Counter(r["cat"] for r in recs)
    dongs = collections.Counter(r["dong"] for r in recs)
    dong_list = [d for d, _ in dongs.most_common()]
    return {"cats": cats, "dongs": dongs, "dong_list": dong_list}


def store_id(r, used=None):
    """가게 공유 딥링크(?store=)용 10자리 ID. 이름·주소·지번으로 만든다."""
    base = hashlib.sha1((r["name"] + "|" + r["addr"] + "|" + r["jibun"]).encode("utf-8")).hexdigest()[:10]
    if used is None:
        return base
    sid = base
    n = 1
    while sid in used:
        n += 1
        sid = base + f"-{n}"
    used.add(sid)
    return sid


def write_data_json(out, slug, recs, stats, cfg):
    ddir = out / "data" / slug
    ddir.mkdir(parents=True, exist_ok=True)
    cat_slugs = [c["slug"] for c in CFG.CATEGORIES] + ["other"]
    cat_idx = {s: i for i, s in enumerate(cat_slugs)}
    cats_meta = [{"slug": c["slug"], "label": c["label"], "count": stats["cats"].get(c["slug"], 0)}
                 for c in CFG.CATEGORIES]
    cats_meta.append({"slug": "other", "label": OTHER["label"], "count": stats["cats"].get("other", 0)})
    cats_meta = [c for c in cats_meta if c["count"] > 0]

    dong_list = stats["dong_list"]
    dong_idx = {d: i for i, d in enumerate(dong_list)}
    used_ids = set()
    for r in recs:
        r["sid"] = store_id(r, used_ids)
    manifest = {
        "city": slug,
        "name": cfg["name"],
        "currency": cfg["currency"],
        "updated": CFG.DATA_SOURCE["data_date"],
        "total": len(recs),
        "center": cfg["center"],
        "zoom": cfg["zoom"],
        "cats": cats_meta,
        "dongs": [{"name": d, "count": stats["dongs"][d], "file": f"dong-{i}.json"} for i, d in enumerate(dong_list)],
        "all": "all.json",
    }
    (ddir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    def pack(rows):
        return [[r["lat"], r["lng"], r["name"], cat_idx[r["cat"]], dong_idx[r["dong"]], r["addr"], r["sid"]] for r in rows]

    all_data = {"c": [c["slug"] for c in cats_meta], "d": dong_list, "i": pack(recs)}
    (ddir / "all.json").write_text(json.dumps(all_data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for i, d in enumerate(dong_list):
        rows = [r for r in recs if r["dong"] == d]
        # 동 파일도 cat_idx/dong_idx 대신 슬러그/이름을 직접 담아 독립적으로 쓸 수 있게
        dong_data = {"c": [c["slug"] for c in cats_meta], "d": [d],
                     "i": [[r["lat"], r["lng"], r["name"], cat_idx[r["cat"]], 0, r["addr"], r["sid"]] for r in rows]}
        (ddir / f"dong-{i}.json").write_text(json.dumps(dong_data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return manifest


# ────────────────────────────────────────────────────────────── 공통 HTML


def jsonld(obj):
    return ('<script type="application/ld+json">'
            + json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            + "</script>")


def organization_ld():
    """사이트 운영 주체(Organization) 엔티티. 모든 페이지 <head>에 들어가고
    다른 JSON-LD가 @id(ORG_ID)로 가리킨다. sameAs는 실제로 운영 중인 채널만 쓴다."""
    return {
        "@context": "https://schema.org", "@type": "Organization",
        "@id": ORG_ID,
        "name": BRAND, "alternateName": "QuickTools Local",
        "url": SITE + "/",
        "logo": {"@type": "ImageObject", "url": ORG_LOGO, "width": 512, "height": 512},
        "description": CFG.SITE_DESC,
        "email": CFG.EMAIL,
        "sameAs": [CFG.MAIN_SITE],
        "parentOrganization": {"@type": "Organization", "name": CFG.MAIN_SITE_NAME, "url": CFG.MAIN_SITE},
    }


def org_ref():
    """다른 JSON-LD에서 Organization 노드를 가리킬 때 쓰는 참조."""
    return {"@id": ORG_ID, "@type": "Organization", "name": BRAND, "url": SITE + "/"}


def website_ld(modified=None):
    obj = {
        "@context": "https://schema.org", "@type": "WebSite",
        "@id": WEBSITE_ID,
        "name": BRAND, "alternateName": "QuickTools Local",
        "url": SITE + "/", "description": CFG.SITE_DESC, "inLanguage": "ko",
        "publisher": org_ref(),
    }
    if modified:
        obj["dateModified"] = modified
    return obj


def breadcrumb_ld(items):
    return {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n,
             "item": SITE + (p if p != "/" else "/")}
            for i, (n, p) in enumerate(items)
        ],
    }


def faq_ld(faqs):
    return {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q,
             "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }


def ga_block(base):
    """GA4(측정 ID G-DX16824PQH) 표준 gtag.js 스니펫 + 가벼운 이벤트 스크립트(2026-12-29).
    모든 /local/ 페이지 <head>에 정확히 1블록이 들어간다(GTM 미사용 — 이중 수집 방지)."""
    return ('<!-- GA4 tag start -->\n'
            '<!-- Google tag (gtag.js) -->\n'
            '<script async src="https://www.googletagmanager.com/gtag/js?id=G-DX16824PQH"></script>\n'
            '<script>\n'
            '  window.dataLayer = window.dataLayer || [];\n'
            '  function gtag(){dataLayer.push(arguments);}\n'
            "  gtag('js', new Date());\n"
            "  gtag('config', 'G-DX16824PQH');\n"
            '</script>\n'
            f'<script src="{base}assets/js/qt-analytics.js" defer data-qt-surface="local"></script>\n'
            '<!-- GA4 tag end -->')


def head(title, desc, path, base, og="og-local", extra_ld=None, og_title=None, og_type="website"):
    og_title = og_title or title
    img = f"{SITE}/assets/og/{og}.png"
    ga_html = ga_block(base)
    lds = [organization_ld()]
    if extra_ld:
        lds.extend(extra_ld)
    ld_html = "\n".join(jsonld(x) for x in lds)
    _slug = path.strip("/").split("/")[0] if path and path != "/" else ""
    if _slug in RSS_CITIES and _slug in CFG.CITY_BY_SLUG:
        rss_city_link = (f'\n<link rel="alternate" type="application/rss+xml" '
                         f'title="{esc(BRAND)} {esc(CFG.CITY_BY_SLUG[_slug]["short"])} 새 소식" '
                         f'href="{SITE}/{_slug}/rss.xml">')
    else:
        rss_city_link = ""
    return f"""<!DOCTYPE html>
<html lang="ko" data-base="{base}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{esc(path)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#1D4ED8">
<meta property="og:type" content="{esc(og_type)}">
<meta property="og:site_name" content="{esc(BRAND)}">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}{esc(path)}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(BRAND)} — {esc(cfg_head_city[0] or '경기 지역화폐 가맹점 지도')}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(og_title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{img}">
<link rel="alternate" type="application/rss+xml" title="{esc(BRAND)} 새 소식" href="{SITE}/rss.xml">{rss_city_link}
<link rel="icon" href="{base}favicon.ico" sizes="any">
<link rel="icon" href="{base}favicon.svg" type="image/svg+xml">
<link rel="icon" type="image/png" sizes="32x32" href="{base}favicon-32x32.png">
<link rel="icon" type="image/png" sizes="16x16" href="{base}favicon-16x16.png">
<link rel="apple-touch-icon" href="{base}apple-touch-icon.png">
<link rel="manifest" href="{base}site.webmanifest">
<link rel="preload" href="{base}assets/fonts/PretendardVariable-subset.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{base}assets/css/local.css">
{ld_html}
{ga_html}
</head>"""


cfg_head_city = [None]


def header(base, active=None, active_pd=None, active_live=None):
    cols = []
    for r in CFG.REGIONS:
        lis = []
        for s in r["slugs"]:
            cc = CFG.CITY_BY_SLUG[s]
            cur = ' aria-current="page"' if s == active else ""
            lis.append(f'<li><a href="{base}{s}/"{cur}>{esc(cc["short"])}<small>{esc(cc["currency"])}</small></a></li>')
        cols.append(f'<div class="nav-dd__col"><h3>{esc(r["name"])}</h3><ul>{"".join(lis)}</ul></div>')
    dd_cls = "nav-dd is-current" if (active in CFG.CITY_BY_SLUG or active == "regions") else "nav-dd"
    links = [("소식", f"{base}news/", "news"), ("계산기", f"{base}calculator/", "calculator")]
    nav = "".join(
        f'<a href="{href}"{" aria-current=\"page\"" if slug == active else ""}>{label}</a>'
        for label, href, slug in links
    )
    pd_cur = " is-current" if active_pd in PUBLIC_SEGS else ""
    pd_items = "".join(
        f'<li><a href="{base}{p["seg"]}/"'
        + (' aria-current="page"' if active_pd == p["seg"] else "")
        + f'>{esc(p["nav"])}</a></li>'
        for p in PUBLIC
    )
    pd_nav = (f'<details class="nav-dd{pd_cur}"><summary>생활정보</summary>'
              f'<div class="nav-dd__panel nav-dd__panel--list">'
              f'<div class="nav-dd__head"><a href="{base}good-price/">경기 31개 시·군 생활 정보 6종 '
              f'<span aria-hidden="true">→</span></a></div>'
              f'<ul class="nav-dd__list">{pd_items}</ul></div></details>')
    lv_cur = " is-current" if active_live in LIVE_SEGS else ""
    lv_items = "".join(
        f'<li><a href="{base}{seg}/"' + (' aria-current="page"' if active_live == seg else "") + f'>{esc(nav)}</a></li>'
        for seg, nav in LIVE_NAV)
    lv_nav = (f'<details class="nav-dd{lv_cur}"><summary>공공데이터</summary>'
              f'<div class="nav-dd__panel nav-dd__panel--list">'
              f'<div class="nav-dd__head"><a href="{base}compare/">실시간 공공데이터 허브 · 31개 시·군 비교 '
              f'<span aria-hidden="true">→</span></a></div>'
              f'<ul class="nav-dd__list">{lv_items}</ul></div></details>') if LIVE_NAV else ""
    return f"""<a class="skip" href="#main">본문 바로가기</a>
<header class="bar">
  <div class="bar__in">
    <a class="mark" href="{base}" aria-label="{esc(BRAND)} 홈">
      <span class="mark__badge" aria-hidden="true">L</span>
      <span class="mark__txt"><b>{esc(BRAND)}</b><i>QUICKTOOL.KR/LOCAL</i></span>
    </a>
    <nav class="nav" aria-label="주요 메뉴">
      <details class="{dd_cls}">
        <summary>지역</summary>
        <div class="nav-dd__panel">
          <div class="nav-dd__head"><a href="{base}regions/">전체 지역 허브 · 31개 시·군 검색 <span aria-hidden="true">→</span></a></div>
          <div class="nav-dd__cols">{"".join(cols)}</div>
        </div>
      </details>
      {nav}
      {pd_nav}
      {lv_nav}
    </nav>
    <a class="bar__home" href="{CFG.MAIN_SITE}" rel="noopener">퀵툴즈 도구 전체 <span aria-hidden="true">↗</span></a>
  </div>
</header>"""


def footer(base):
    city_links = "".join(f'<li><a href="{base}{cc["slug"]}/">{esc(cc["short"])}</a></li>' for cc in CFG.CITIES)
    return f"""<footer class="foot">
  <div class="wrap foot__in">
    <div class="foot__brand">
      <p class="foot__logo">{esc(BRAND)} <span>quicktool.kr/local</span></p>
      <p class="foot__desc">경기도 31개 시·군 지역화폐 가맹점을 동네와 업종으로 찾아보는 지역 정보 사이트입니다.</p>
      <p class="foot__desc">같은 팀이 만든 무료 도구 모음 <a href="{CFG.MAIN_SITE}" rel="noopener">퀵툴즈 도구 전체 (quicktool.kr) ↗</a></p>
      <p class="foot__desc">바로 가는 계산기: <a href="https://quicktool.kr/38-jeonse-vs-wolse/" rel="noopener">월세 vs 전세</a> · <a href="https://quicktool.kr/20-card-deduction-calc/" rel="noopener">카드 소득공제</a> · <a href="https://quicktool.kr/34-dsr-limit-calc/" rel="noopener">DSR 한도</a></p>
    </div>
    <div class="foot__cols">
      <div>
        <h2>지역</h2>
        <ul>
          <li><a href="{base}regions/">전체 지역 허브 (31개 시·군)</a></li>
        </ul>
        <ul class="foot__cities">{city_links}</ul>
      </div>
      <div>
        <h2>바로가기</h2>
        <ul>
          <li><a href="{CFG.MAIN_SITE}" rel="noopener">퀵툴즈 도구 전체 (38종)</a></li>
          <li><a href="https://quicktool.kr/38-jeonse-vs-wolse/" rel="noopener">월세 vs 전세 총주거비 계산</a></li>
          <li><a href="https://quicktool.kr/20-card-deduction-calc/" rel="noopener">2026 카드 소득공제 계산</a></li>
          <li><a href="https://quicktool.kr/34-dsr-limit-calc/" rel="noopener">스트레스 DSR 한도 계산</a></li>
          <li><a href="{base}guri/gift-card/">구리 가맹점 지도</a></li>
          <li><a href="{base}suwon/gift-card/">수원 가맹점 지도</a></li>
          <li><a href="{base}seongnam/gift-card/">성남 가맹점 지도</a></li>
          <li><a href="{base}news/">새 소식</a></li>
          <li><a href="{base}calculator/">절약 계산기</a></li>
          <li><a href="{base}good-price/">착한가격업소</a></li>
          <li><a href="{base}parking/">공영주차장·EV</a></li>
          <li><a href="{base}night-clinic/">달빛어린이병원</a></li>
          <li><a href="{base}library/">도서관</a></li>
          <li><a href="{base}waste/">생활쓰레기·대형폐기물</a></li>
          <li><a href="{base}festivals/">지역 축제</a></li>
          <li><a href="{base}expo/">전시·박람회·축제·공연</a></li>
          <li><a href="{base}holidays/">2027 공휴일·황금연휴</a></li>
          <li><a href="{base}weather/">날씨·미세먼지</a></li>
          <li><a href="{base}real-estate/">아파트 실거래가</a></li>
          <li><a href="{base}bids/">나라장터 입찰공고</a></li>
          <li><a href="{base}compare/">31개 시·군 비교</a></li>
          <li><a href="{base}pharmacy/">약국</a></li>
          <li><a href="{base}kiosk/">무인민원발급기</a></li>
          <li><a href="{base}playground/">어린이놀이시설</a></li>
          <li><a href="{base}subway/">지하철 혼잡도</a></li>
          <li><a href="{base}privacy/">개인정보 처리방침</a></li>
          <li><a href="{SITE}/sitemap.xml">사이트맵</a></li>
          <li><a href="{SITE}/rss.xml">RSS</a></li>
        </ul>
      </div>
      <div>
        <h2>공공데이터</h2>
        <ul>
          <li><a href="{esc(CFG.DATA_SOURCE['page_url'])}" rel="noopener">경기데이터드림 지역화폐 가맹점 현황 ↗</a></li>
          <li>기준일 {esc(CFG.DATA_SOURCE['data_date'])}</li>
          <li>계속사업자만 표시 · {esc(CFG.DATA_SOURCE['license'])}</li>
        </ul>
      </div>
    </div>
  </div>
  <div class="wrap foot__note">
    <p>이 사이트의 가맹점 정보는 경기도 공공데이터(경기데이터드림)를 정리한 참고 자료입니다.
       휴업·폐업 업소와 휴폐업 상태가 확인되지 않은 업소는 뺐습니다. 가맹점은 수시로 달라지므로
       결제 전에 매장이나 경기지역화폐 앱에서 한 번 더 확인하세요. 공공데이터에는 전화번호 항목이 없어 전화번호는 표시하지 않습니다.</p>
    <p>© {esc(CFG.BUILD_DATE[:4])} {esc(BRAND)} · <a href="{base}privacy/">개인정보 처리방침</a> · 문의 {esc(CFG.EMAIL)}</p>
  </div>
</footer>"""


def crumb_html(items):
    lis = []
    for i, (name, href) in enumerate(items):
        if href:
            lis.append(f'<li><a href="{href}">{esc(name)}</a></li>')
        else:
            lis.append(f'<li aria-current="page">{esc(name)}</li>')
    return '<nav class="crumb" aria-label="현재 위치"><ol>' + "".join(lis) + "</ol></nav>"


def faq_html(faqs):
    out = []
    for q, a in faqs:
        out.append(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>")
    return '<div class="faq">' + "".join(out) + "</div>"


def page(title, desc, path, base, body, active=None, og="og-local", extra_ld=None, og_title=None, og_type="website", active_pd=None, active_live=None):
    return (head(title, desc, path, base, og=og, extra_ld=extra_ld, og_title=og_title, og_type=og_type)
            + "\n<body>\n" + header(base, active, active_pd, active_live) + "\n" + body + "\n" + footer(base)
            + f'\n<script src="{base}assets/js/common.js" defer></script>\n</body>\n</html>\n')


def title_ok(core, alt=None):
    """브랜드를 붙인 title이 60자(HTML 이스케이프 포함)를 넘지 않도록 짧은 쪽을 고른다."""
    suffix = f" | {BRAND}"
    for c in (core, alt):
        if c and len(esc(f"{c}{suffix}")) <= 60:
            return f"{c}{suffix}"
    c = core
    while c and len(esc(f"{c}{suffix}")) > 60:
        c = c[:-1]
    if c:
        return f"{c.rstrip()}{suffix}"
    return esc(core)[:60]


def fit_desc(s):
    """meta description을 HTML 이스케이프 후 기준 155자 안으로 맞춘다."""
    s = s.strip()
    if len(esc(s)) <= 155:
        return s
    cut = s
    while cut and len(esc(cut)) > 154:
        cut = cut[:-1]
    for sep in (" ", "·", ","):
        i = cut.rfind(sep)
        if i > 100:
            cut = cut[:i]
            break
    cut = cut.rstrip()
    while cut and len(esc(cut + "…")) > 155:
        cut = cut[:-1].rstrip()
    return cut + "…"


# ────────────────────────────────────────────────────────────── 페이지


def build_hub(out, city_pack, news):
    cities = [city_pack[c["slug"]] for c in CFG.CITIES]
    n_cities = len(cities)
    total = sum(p["total"] for p in cities)
    cat_totals = collections.Counter()
    cat_cities = collections.defaultdict(list)
    for p in cities:
        for c in CFG.CATEGORIES:
            n = p["stats"]["cats"].get(c["slug"], 0)
            cat_totals[c["slug"]] += n
            if n:
                cat_cities[c["slug"]].append((n, p["cfg"]))
    for k in cat_cities:
        cat_cities[k].sort(key=lambda x: (-x[0], x[1]["short"]))
    top_cities = sorted(cities, key=lambda p: (-p["total"], p["cfg"]["short"]))[:8]

    faqs = [
        ("퀵툴즈 로컬에서는 무엇을 볼 수 있나요?",
         f"경기도 31개 시·군의 지역화폐 가맹점 {comma(total)}곳을 동네와 업종으로 찾아볼 수 있습니다. "
         "지도에서 위치를 확인하거나 업종별 목록에서 가게 이름과 주소를 볼 수 있고, 시·군별 지역화폐 혜택과 절약 계산기도 제공합니다."),
        ("가맹점 정보는 어디서 가져왔나요?",
         f"경기도 공공데이터 포털인 경기데이터드림의 '지역화폐 가맹점 현황' 파일({CFG.DATA_SOURCE['data_date']} 기준)을 정리했습니다. "
         "휴업·폐업 업소와 휴폐업 상태가 비어 있는 업소는 빼고, 계속사업자로 확인된 가맹점만 실었습니다."),
        ("지역화폐 가맹점인지 어떻게 확인하나요?",
         "이 사이트의 지도에서 시·군을 고른 뒤 가게 이름을 검색하거나 업종별 목록에서 찾아보세요. "
         "경기지역화폐 앱이나 경기지역화폐 홈페이지(gmoney.or.kr)의 '가맹점 찾기'에서도 확인할 수 있습니다. "
         "가맹 상태는 수시로 바뀌므로 결제 전에 매장에 한 번 더 물어보세요."),
        ("왜 우리 동네 가게가 목록에 없나요?",
         f"공공데이터 기준일({CFG.DATA_SOURCE['data_date']}) 뒤에 새로 등록됐거나 휴업·폐업·상태 미확인으로 분류된 가게는 목록에서 빠질 수 있습니다. "
         "지도에 보이지 않더라도 실제로는 가맹점일 수 있으니 경기지역화폐 앱에서 확인해 주세요."),
        ("어느 시·군까지 열려 있나요?",
         "경기도 31개 시·군 전체를 열었습니다. 상단의 [지역] 메뉴나 전체 지역 허브(/regions/)에서 권역별로 찾거나 시·군 이름·지역화폐 이름으로 검색할 수 있습니다."),
        ("시·군마다 인센티브가 다른가요?",
         "네, 시·군마다 인센티브율과 월 한도가 다릅니다. 절약 계산기에서 2026년 12월 기준 경기지역화폐 인센티브 현황으로 확인한 31개 시·군 값을 고르거나 직접 고쳐 계산해 볼 수 있습니다. "
         "예산이 소진되면 조기에 끝날 수 있으니 충전 전에 앱 공지를 확인하세요."),
        ("내 주변 거리순 정렬과 단골 저장은 어떻게 쓰나요?",
         "가맹점 지도에서 [내 주변 거리순]을 누르면 위치 권한을 허용한 경우 현재 위치에서 가까운 순으로 정렬하고 각 가게까지의 거리를 보여 줍니다. "
         "가게 오른쪽 ☆를 누르면 이 브라우저에 단골로 저장되고, 이 홈의 [내 단골]이나 지도의 [☆ 내 단골]에서 모아 볼 수 있습니다. "
         "위치와 단골 목록은 기기 밖으로 보내지 않습니다."),
    ]

    city_map = news_city_map(city_pack)
    latest_news = news["items"][:3]
    news_teaser = f"""
  <section class="wrap sec" aria-label="최신 소식">
    <div class="sec__head"><h2 class="h2">최신 소식</h2><a class="sec__more" href="news/">새 소식 전체 보기 →</a></div>
    {news_mini_html(latest_news, city_map, "root")}
  </section>""" if latest_news else ""

    opt_groups = []
    for r in CFG.REGIONS:
        opts = "".join(
            f'<option value="{s}"{" selected" if s == "guri" else ""}>{esc(CFG.CITY_BY_SLUG[s]["name"])}</option>'
            for s in r["slugs"])
        opt_groups.append(f'<optgroup label="{esc(r["name"])}">{opts}</optgroup>')

    region_tiles = []
    for r in CFG.REGIONS:
        rp = [city_pack[s] for s in r["slugs"]]
        rtotal = sum(x["total"] for x in rp)
        region_tiles.append(f"""
      <a class="region-tile" href="regions/#{r['slug']}">
        <span class="kick">{esc(r['name'])} · {len(r['slugs'])}개 시·군</span>
        <b class="mono">{comma(rtotal)}곳</b>
        <span class="region-tile__desc">{esc(r['desc'])}</span>
      </a>""")

    city_cards = []
    for p in top_cities:
        c = p["cfg"]
        city_cards.append(f"""
      <article class="city-card">
        <div class="city-card__top"><span class="kick">{esc(c['name'])}</span><h3>{esc(c['currency'])}</h3></div>
        <p class="city-card__num"><b class="mono">{comma(p['total'])}</b><span>곳 가맹점</span></p>
        <p class="city-card__sub">{esc(c['short'])} · {len(p['stats']['dong_list'])}개 동네 · {sum(1 for x in CFG.CATEGORIES if p['stats']['cats'].get(x['slug'], 0))}개 업종</p>
        <p class="city-card__intro">{esc(c['intro'].split('.')[0])}.</p>
        <div class="city-card__links">
          <a class="btn btn--primary" href="{c['slug']}/gift-card/">지도에서 찾기</a>
          <a class="btn btn--ghost" href="{c['slug']}/">지역 안내</a>
        </div>
      </article>""")

    cat_rows = []
    for c in CFG.CATEGORIES:
        tops = cat_cities[c["slug"]][:3]
        top_html = ", ".join(
            f'<a href="{cc["slug"]}/gift-card/{c["slug"]}/">{esc(cc["short"])} {comma(n)}</a>' for n, cc in tops) or '<span class="muted">-</span>'
        cat_rows.append(
            f'<tr><th scope="row">{esc(c["label"])}</th><td class="mono num">{comma(cat_totals[c["slug"]])}</td>'
            f'<td class="top-cities">{top_html}</td></tr>')
    cat_table = f"""
    <div class="table-wrap">
    <table class="cat-table cat-table--hub">
      <thead><tr><th scope="col">업종</th><th scope="col">31개 시·군 합계</th><th scope="col">가맹점이 많은 시·군</th></tr></thead>
      <tbody>{''.join(cat_rows)}</tbody>
    </table>
    </div>"""

    quick_chips = "".join(
        f'<a href="{p["cfg"]["slug"]}/">{esc(p["cfg"]["short"])} {esc(p["cfg"]["currency"])}</a>' for p in top_cities[:6])
    quick_chips += '<a href="regions/">전체 31개 시·군 →</a>'

    live_home = _live().home_cards("./") if LIVE_NAV else ""

    body = f"""<main id="main">
  <section class="hero wrap">
    <p class="kick">경기 31개 시·군 지역화폐 가맹점 지도</p>
    <h1 class="h1">경기 31개 시·군 가게,<br><em>지역화폐로</em> 쓰이는 곳 찾기</h1>
    <p class="lede">수원페이·용인와이페이·고양페이부터 구리사랑카드까지 경기도 31개 시·군 지역화폐 가맹점 <strong>{comma(total)}곳</strong>을 경기도 공공데이터({esc(CFG.DATA_SOURCE['data_date'])} 기준)로 정리했습니다. 시·군과 업종을 골라 지도에서 바로 확인하세요.</p>
    <form class="search" action="guri/gift-card/" method="get" data-city-pick>
      <label class="sr-only" for="hub-city">시·군 선택</label>
      <select id="hub-city" name="__city">
        {''.join(opt_groups)}
      </select>
      <label class="sr-only" for="hub-q">가게 이름이나 업종</label>
      <input id="hub-q" name="q" type="search" placeholder="가게 이름·업종 검색 (예: 약국, 미용실, 편의점)" autocomplete="off">
      <button class="btn btn--primary" type="submit">찾기</button>
    </form>
    <div class="chips" aria-label="가맹점이 많은 지역">{quick_chips}</div>
    <div class="hero__cta">
      <a class="btn btn--ghost" href="regions/">전체 지역 허브</a>
      <a class="btn btn--ghost" href="calculator/">지역화폐 절약 계산기</a>
      <a class="btn btn--ghost" href="news/">새 소식·공지</a>
    </div>
  </section>

  <section class="wrap sec" aria-label="권역별 찾기">
    <div class="sec__head"><h2 class="h2">권역별로 찾기</h2><a class="sec__more" href="regions/">전체 31개 시·군 검색 →</a></div>
    <div class="region-grid">{''.join(region_tiles)}
    </div>
  </section>

  <section class="wrap sec" aria-label="가맹점이 많은 시·군">
    <div class="sec__head"><h2 class="h2">가맹점이 많은 시·군</h2><a class="sec__more" href="regions/">전체 지역 보기 →</a></div>
    <div class="city-grid">{''.join(city_cards)}
    </div>
  </section>

  <section class="wrap sec" id="my-favs">
    <div class="sec__head">
      <h2 class="h2">내 단골 <span class="muted mono" id="fav-home-count">(0)</span></h2>
      <p>지도에서 ☆ 단골 저장을 누른 가게가 여기에 모입니다. 이 브라우저에만 저장되고 다른 기기에는 남지 않습니다.</p>
    </div>
    <div class="fav-home" id="fav-home">
      <div class="panel"><p class="body-p">아직 저장한 단골이 없습니다. <a href="regions/">전체 지역 허브</a>에서 가맹점 지도를 골라 가게 오른쪽의 ☆를 누르면 이곳에 모여요.</p></div>
    </div>
  </section>

{news_teaser}

  <section class="wrap sec" aria-label="동네 생활 정보 6종">
    <div class="sec__head"><h2 class="h2">동네 생활 정보 6종</h2><a class="sec__more" href="good-price/">착한가격업소부터 →</a></div>
    <p class="body-p">지역화폐 가맹점과 함께 보면 좋은 경기도 공공데이터를 시·군별로 정리했습니다. 착한가격업소, 공영주차장·전기차 충전소, 달빛어린이병원, 도서관, 생활쓰레기·대형폐기물, 지역 축제입니다.</p>
    {public_home_cards("./")}
  </section>

  <section class="wrap sec" id="live-hub" aria-label="실시간 공공데이터 허브">
    <div class="sec__head"><h2 class="h2">실시간 공공데이터 허브</h2><a class="sec__more" href="compare/">31개 시·군 비교표 →</a></div>
    <p class="body-p">data.go.kr 공공데이터를 매일 낮 12시에 새로 받아 정리하는 페이지입니다. 전시·박람회와 축제, 2027 공휴일·황금연휴, 오늘 날씨·미세먼지, 아파트 실거래가, 나라장터 입찰공고, 31개 시·군 비교를 한곳에서 볼 수 있습니다.</p>
    {live_home}
  </section>

  <section class="wrap sec">
    <div class="stat-grid">
      <div class="stat"><b class="mono">{comma(total)}</b><span>가맹점 (31개 시·군)</span></div>
      <div class="stat"><b class="mono">{n_cities}</b><span>시·군 · 경기도 전체</span></div>
      <div class="stat"><b class="mono">{len(CFG.CATEGORIES)}</b><span>업종 분류</span></div>
      <div class="stat"><b class="mono">{esc(md(CFG.DATA_SOURCE['data_date']))}</b><span>공공데이터 기준일</span></div>
    </div>
    <p class="source-note">출처: 경기데이터드림 「지역화폐 가맹점 현황」(최종 수정 {esc(CFG.DATA_SOURCE['page_updated'])}, 파일 {esc(CFG.DATA_SOURCE['file'])}). 계속사업자로 확인된 가맹점만 셌습니다.</p>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">어떤 업종을 찾으세요?</h2><p>31개 시·군 합계와 가맹점이 많은 시·군을 보여 줍니다. 시·군 이름을 누르면 그 지역의 업종별 목록으로 갑니다.</p></div>
    {cat_table}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">이렇게 씁니다</h2></div>
    <ol class="steps">
      <li><b>1</b><div><h3>시·군 고르기</h3><p>전체 지역 허브에서 31개 시·군을 권역별로 찾거나 시·군 이름·지역화폐 이름으로 검색합니다.</p></div></li>
      <li><b>2</b><div><h3>지도에서 찾기</h3><p>가게 이름이나 업종(예: 약국, 미용실)을 검색하면 지도와 목록이 함께 바뀝니다.</p></div></li>
      <li><b>3</b><div><h3>결제 전 확인</h3><p>가맹 상태는 자주 바뀝니다. 방문 전에 경기지역화폐 앱이나 매장에 한 번 더 확인하세요.</p></div></li>
    </ol>
  </section>

  <section class="wrap sec">
    <div class="panel panel--accent">
      <div>
        <p class="kick">같은 팀이 만든 무료 도구</p>
        <h2 class="h2">계산기·이미지 정리, 퀵툴즈에서 바로</h2>
        <p class="body-p">연봉 실수령액, 부동산 세금, 연말정산, 이미지 용량 줄이기까지 — 설치 없이 브라우저에서 쓰는 무료 도구 38종을 <a href="{CFG.MAIN_SITE}" rel="noopener">quicktool.kr</a>에서 만나보세요.</p>
        <p class="body-p">전세·월세를 고민 중이라면 <a href="https://quicktool.kr/38-jeonse-vs-wolse/" rel="noopener">월세 vs 전세 총주거비 비교</a>, 연말정산 때는 <a href="https://quicktool.kr/20-card-deduction-calc/" rel="noopener">카드 소득공제 계산기</a>, 대출 전에는 <a href="https://quicktool.kr/34-dsr-limit-calc/" rel="noopener">DSR 한도 계산기</a>를 함께 써 보세요.</p>
      </div>
      <a class="btn btn--primary" href="{CFG.MAIN_SITE}" rel="noopener">퀵툴즈 도구 전체 <span aria-hidden="true">↗</span></a>
    </div>
  </section>

  <section class="wrap sec" id="faq">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
  </section>
</main>"""

    cfg_head_city[0] = None
    desc = fit_desc(f"경기도 31개 시·군 지역화폐 가맹점 {comma(total)}곳을 동네·업종·지도로 찾아보세요. "
                    f"경기도 공공데이터({CFG.DATA_SOURCE['data_date']} 기준)로 정리하고 시·군별 인센티브 절약 계산기까지 제공합니다.")
    path = "/"
    ld = [
        website_ld(CFG.BUILD_DATE),
        {"@context": "https://schema.org", "@type": "CollectionPage", "@id": SITE + "/#webpage",
         "url": SITE + "/", "name": "경기 31개 시·군 지역화폐 가맹점 지도", "description": desc,
         "inLanguage": "ko", "dateModified": CFG.BUILD_DATE, "isPartOf": {"@id": WEBSITE_ID},
         "mainEntity": {"@type": "ItemList", "name": "경기 31개 시·군 지역화폐 가맹점 허브",
                        "numberOfItems": n_cities,
                        "itemListOrder": "https://schema.org/ItemListUnordered",
                        "itemListElement": [
                            {"@type": "ListItem", "position": i + 1,
                             "name": f"{p['cfg']['name']} {p['cfg']['currency']} 가맹점",
                             "url": f"{SITE}/{p['cfg']['slug']}/"}
                            for i, p in enumerate(cities)]}},
        breadcrumb_ld([("홈", "/")]), faq_ld(faqs)]
    title = title_ok(f"경기 지역화폐 가맹점 지도 — 31개 시·군 {comma(total)}곳",
                     f"경기 지역화폐 가맹점 지도 — 31개 시·군")
    html_doc = page(title, desc, path, "./", body, active=None, og="og-local", extra_ld=ld)
    (out / "index.html").write_text(html_doc, encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


def build_regions(out, city_pack):
    """전체 지역 허브 /regions/ — 31개 시·군을 권역별로 찾고 검색한다."""
    cities = [city_pack[c["slug"]] for c in CFG.CITIES]
    total = sum(p["total"] for p in cities)
    base = "../"
    all_slugs = [c["slug"] for c in CFG.CITIES]

    blocks = []
    jump = []
    for r in CFG.REGIONS:
        rp = [city_pack[s] for s in r["slugs"]]
        rtotal = sum(x["total"] for x in rp)
        jump.append(f'<a href="#{r["slug"]}">{esc(r["name"])} <b>{len(r["slugs"])}</b></a>')
        cards = []
        for p in rp:
            c = p["cfg"]
            search_txt = f"{c['name']} {c['short']} {c['currency']} {c.get('currency_alt', '')}"
            cards.append(f"""
        <article class="city-card region-card" data-region="{r['slug']}" data-search="{esc(search_txt)}">
          <div class="city-card__top"><span class="kick">{esc(c['name'])}</span><h3>{esc(c['currency'])}</h3></div>
          <p class="city-card__num"><b class="mono">{comma(p['total'])}</b><span>곳 가맹점</span></p>
          <p class="city-card__sub">{esc(c['short'])} · {len(p['stats']['dong_list'])}개 동네 · {sum(1 for x in CFG.CATEGORIES if p['stats']['cats'].get(x['slug'], 0))}개 업종</p>
          <p class="city-card__intro">{esc(c['intro'].split('.')[0])}.</p>
          <div class="city-card__links">
            <a class="btn btn--primary" href="{base}{c['slug']}/gift-card/">지도에서 찾기</a>
            <a class="btn btn--ghost" href="{base}{c['slug']}/">{esc(c['short'])} 지역 안내</a>
          </div>
        </article>""")
        blocks.append(f"""
  <section class="wrap sec region-block" id="{r['slug']}" data-region-block="{r['slug']}">
    <div class="sec__head">
      <h2 class="h2">{esc(r['name'])} <span class="muted mono region-count">{len(r['slugs'])}개 시·군 · {comma(rtotal)}곳</span></h2>
      <p>{esc(r['desc'])}</p>
    </div>
    <div class="region-city-grid">{''.join(cards)}
    </div>
  </section>""")

    faqs = [
        ("경기도 31개 시·군 지역화폐 가맹점이 모두 있나요?",
         f"네. 경기데이터드림의 「지역화폐 가맹점 현황」({CFG.DATA_SOURCE['data_date']} 기준)에서 계속사업자로 확인된 가맹점 {comma(total)}곳을 31개 시·군 전체로 정리했습니다. "
         "휴업·폐업 업소와 휴폐업 상태가 비어 있는 곳은 뺐습니다."),
        ("권역 구분은 무엇을 기준으로 했나요?",
         "행정 구역 구분이 아니라 지도에서 찾기 쉽도록 동북부·서북부·서남부·중부·남동부·남부 6개로 묶은 참고 구분입니다. 시·군 이름이나 지역화폐 이름으로도 바로 검색할 수 있습니다."),
        ("시·군마다 지역화폐 앱이 다른가요?",
         "대부분의 시·군은 경기지역화폐 앱을 씁니다. 성남시(모바일)와 시흥시(모바일)는 지역상품권 chak 앱을, 김포시는 김포페이 전용 앱을 안내하고 있습니다. 자세한 내용은 각 시·군 안내 페이지를 확인하세요."),
        ("시·군별 충전 혜택과 한도는 어디서 보나요?",
         "절약 계산기에서 2026년 12월 기준 경기지역화폐 인센티브 현황으로 확인한 31개 시·군의 인센티브율과 월 한도를 시·군별로 계산해 볼 수 있습니다. 달마다·예산에 따라 바뀌니 충전 전에 앱 공지도 확인하세요."),
        ("가맹점 정보가 실제와 다르면 어떻게 하나요?",
         f"각 시·군 지도 아래의 '오류·신규 가맹점 제보하기' 링크로 {CFG.EMAIL}에 알려 주세요. 가맹 상태는 수시로 바뀌니 결제 전에 매장이나 경기지역화폐 앱에서 한 번 더 확인하는 게 좋습니다."),
    ]

    body = f"""<main id="main">
  {crumb_html([("홈", base), ("전체 지역", None)])}
  <section class="wrap hero hero--sub hero--tight">
    <p class="kick">경기 31개 시·군 · 전체 지역 허브</p>
    <h1 class="h1">경기 31개 시·군<br><em>지역화폐 가맹점 찾기</em></h1>
    <p class="lede">경기도 31개 시·군의 지역화폐 가맹점 <strong>{comma(total)}곳</strong>을 권역별로 정리했습니다. 시·군 이름이나 지역화폐 이름을 검색해 가맹점 지도와 지역 안내로 바로 이동하세요.</p>
    <div class="region-search">
      <label for="region-q">시·군 검색</label>
      <input id="region-q" type="search" placeholder="시·군 이름·지역화폐 이름 검색 (예: 수원, 하머니, 성남사랑상품권)" autocomplete="off">
      <p class="region-search__meta" id="region-count" role="status" aria-live="polite">31개 시·군 전체</p>
    </div>
    <div class="chips region-jump" aria-label="권역 바로가기">{''.join(jump)}</div>
    <p class="region-empty" id="region-empty" hidden>검색과 맞는 시·군이 없습니다. 다른 이름으로 찾아보거나 검색어를 지워 보세요.</p>
  </section>
{''.join(blocks)}

  <section class="wrap sec" aria-label="동네 생활 정보 6종">
    <div class="sec__head"><h2 class="h2">동네 생활 정보 6종</h2><p>시·군별 공공데이터로 정리한 착한가격업소·공영주차장·달빛어린이병원·도서관·쓰레기·축제입니다.</p></div>
    {public_home_cards(base)}
  </section>

  <section class="wrap sec">
    <div class="panel panel--accent">
      <div>
        <p class="kick">지역화폐 혜택 계산</p>
        <h2 class="h2">31개 시·군 인센티브로 얼마 아끼는지 계산해 보세요</h2>
        <p class="body-p">2026년 12월 기준 경기지역화폐 인센티브 현황으로 확인한 시·군별 인센티브율과 월 한도로 월·연 절약액을 바로 계산할 수 있습니다.</p>
      </div>
      <a class="btn btn--primary" href="{base}calculator/">절약 계산기</a>
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    <p class="source-note">출처: 경기도 공공데이터 경기데이터드림 「지역화폐 가맹점 현황」({esc(CFG.DATA_SOURCE['data_date'])} 기준, 계속사업자만). 지역화폐 명칭·인센티브는 경기지역화폐 포털과 각 시청 안내를 {esc(CFG.BUILD_DATE)} 확인했습니다.</p>
  </section>
</main>"""

    cfg_head_city[0] = None
    desc = fit_desc(f"경기도 31개 시·군 지역화폐 가맹점 {comma(total)}곳을 권역별로 찾고 시·군 이름·지역화폐 이름으로 검색하세요. "
                    "수원페이·용인와이페이·고양페이부터 구리사랑카드까지 시·군별 안내와 지도로 이동합니다.")
    path = "/regions/"
    title = title_ok("경기 31개 시·군 지역화폐 가맹점 — 지역별 찾기")
    ld = [
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": "경기 31개 시·군 지역화폐 가맹점 찾기",
         "url": SITE + path, "description": desc, "inLanguage": "ko",
         "dateModified": CFG.BUILD_DATE, "isPartOf": website_ld(),
         "mainEntity": {"@type": "ItemList", "name": "경기 31개 시·군 지역화폐 가맹점 목록",
                        "numberOfItems": len(cities),
                        "itemListOrder": "https://schema.org/ItemListUnordered",
                        "itemListElement": [
                            {"@type": "ListItem", "position": i + 1,
                             "name": f"{city_pack[s]['cfg']['name']} {city_pack[s]['cfg']['currency']} 가맹점",
                             "url": f"{SITE}/{s}/"}
                            for i, s in enumerate(all_slugs)]}},
        breadcrumb_ld([("홈", "/"), ("전체 지역", path)]),
        faq_ld(faqs),
    ]
    (out / "regions").mkdir(parents=True, exist_ok=True)
    (out / "regions" / "index.html").write_text(
        page(title, desc, path, base, body, active="regions", og="og-local", extra_ld=ld), encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


def guides_html(c):
    benefits = "".join(f"<li><b>{esc(k)}</b><span>{esc(v)}</span></li>" for k, v in c["benefits"])
    limits = "".join(f"<li>{esc(x)}</li>" for x in c["limits"])
    contacts = "".join(f"<li><b>{esc(k)}</b><span class='mono'>{esc(v)}</span></li>" for k, v in c["contacts"])
    links = "".join(f'<li><a href="{esc(u)}" rel="noopener">{esc(l)} <span aria-hidden="true">↗</span></a></li>' for l, u in c["links"])
    return {"benefits": benefits, "limits": limits, "contacts": contacts, "links": links}


def build_city(out, slug, p, news=None):
    c = p["cfg"]
    stats = p["stats"]
    total = p["total"]
    base = "../"
    dong_tiles = "".join(
        f'<a class="tile" href="gift-card/?dong={esc(d)}"><span>{esc(d)}</span><b class="mono">{comma(stats["dongs"][d])}</b></a>'
        for d in stats["dong_list"]
    )
    cat_cards = []
    for cat in CFG.CATEGORIES:
        n = stats["cats"].get(cat["slug"], 0)
        if not n:
            continue
        cat_cards.append(
            f'<a class="cat-card" href="gift-card/{cat["slug"]}/"><span>{esc(cat["label"])}</span><b class="mono">{comma(n)}</b></a>')
    cat_grid = "".join(cat_cards)
    g = guides_html(c)
    conv = stats["cats"].get("convenience", 0)
    med = sum(stats["cats"].get(s, 0) for s in ("pediatrics", "internal", "ent", "derm", "ortho", "eye", "dental", "oriental", "pharmacy"))
    edu = sum(stats["cats"].get(s, 0) for s in ("english", "math", "art", "music", "taekwondo", "academy", "books"))
    food = stats["cats"].get("food", 0)
    cafe = stats["cats"].get("cafe", 0)

    faqs = [
        (f"{c['currency']} 가맹점은 어떻게 찾나요?",
         f"경기도가 공개한 {c['name']} 가맹점 {comma(total)}곳을 지도에 올려 두었습니다. 지도에서 가게 이름이나 업종(예: 약국, 미용실)으로 검색하거나, "
         "위의 업종별 목록에서 찾을 수 있어요. 경기지역화폐 앱의 '가맹점 찾기'에서도 확인할 수 있습니다."),
        (f"{c['currency']}는 편의점에서도 쓸 수 있나요?",
         f"가맹점으로 등록된 편의점에서 쓸 수 있습니다. 이 목록에는 업종이 편의점인 가맹점이 {comma(conv)}곳 있습니다. "
         "같은 브랜드라도 매장마다 다르니 지도에서 '편의점'을 검색해 확인하세요."),
        ("대형마트나 프랜차이즈 직영점에서도 쓸 수 있나요?",
         "백화점·대형마트·기업형 슈퍼마켓(SSM)·프랜차이즈 직영점·유흥·사행업소 등은 쓸 수 없습니다. "
         "동네 마트·음식점·학원·병원 같은 지역 가게가 대부분입니다. 가까운 곳은 지도에서 '마트'를 검색해 찾아보세요."),
        ("병원·약국·학원에서도 쓸 수 있나요?",
         f"가맹점이면 쓸 수 있습니다. 이 목록에서 병원·약국 같은 의료·건강 업종이 {comma(med)}곳, 학원·서점 같은 교육 업종이 {comma(edu)}곳, "
         f"음식점이 {comma(food)}곳, 카페·베이커리가 {comma(cafe)}곳입니다. 위 업종별 목록에서 진료과목·과목별로 나눠 볼 수 있어요."),
        (f"{c['currency']} 충전 혜택은 얼마인가요?",
         " / ".join(f"{k}: {v}" for k, v in c["benefits"][:2]) + " 제도는 바뀔 수 있으니 충전 전에 공식 안내를 확인하세요."),
        ("가게가 목록에 없는데 가맹점이 맞나요?",
         f"이 목록은 {CFG.DATA_SOURCE['data_date']} 기준 공공데이터에서 계속사업자로 확인된 곳만 담았습니다. "
         "그 뒤에 새로 등록됐거나 상태가 비어 있는 가게는 빠졌을 수 있습니다. 경기지역화폐 앱이나 아래 공식 문의처에서 확인해 주세요."),
    ]

    events = CFG.EVENTS.get(slug, [])
    week_events = [e for e in events if e["start"] <= CFG.THIS_WEEK_END and e["end"] >= CFG.THIS_WEEK_START]
    event_teaser = ""
    if events:
        event_teaser = f"""
  <section class="wrap sec">
    <div class="sec__head">
      <h2 class="h2">{esc(c['short'])} 이번 주 행사·공연·전시</h2>
      <a class="sec__more" href="events/">전체 일정 보기 →</a>
    </div>
    <ul class="event-mini">
      {''.join(f'<li><span class="badge">{esc(e["type"])}</span><b>{esc(e["title"])}</b><span class="mono">{esc(e["start"][5:].replace("-", "."))}{(" ~ " + e["end"][5:].replace("-", ".")) if e["end"] != e["start"] else ""}</span><span class="muted">{esc(e["place"])}</span></li>' for e in week_events[:5])}
    </ul>
  </section>"""

    city_news = [x for x in (news or {}).get("items", []) if x["city"] == slug]
    news_teaser = ""
    if city_news:
        article_map = {slug: c}
        news_teaser = f"""
  <section class="wrap sec">
    <div class="sec__head">
      <h2 class="h2">{esc(c['short'])} 새 소식</h2>
      <a class="sec__more" href="news/">소식 전체 보기 →</a>
    </div>
    {news_mini_html(city_news[:3], article_map, "city")}
  </section>"""

    cta_events = '<a class="btn btn--ghost" href="events/">이번 주 행사·공연</a>' if events else ""
    cta_news = (f'<a class="btn btn--ghost" href="news/">{esc(c["short"])} 새 소식</a>' if city_news
                else f'<a class="btn btn--ghost" href="{esc(c["links"][0][1])}" rel="noopener">{esc(c["short"])}청 공식 안내 <span aria-hidden="true">↗</span></a>')
    news_link_line = (f'<li><a href="{base}news/">{esc(c["short"])} 새 소식·공지 모아보기 <span aria-hidden="true">→</span></a></li>'
                      if city_news else "")

    body = f"""<main id="main">
  {crumb_html([("홈", base), ("전체 지역", base + "regions/"), (c['name'], None)])}
  <section class="hero wrap hero--sub">
    <p class="kick">{esc(c['name'])} · {esc(c['currency_alt'])}</p>
    <h1 class="h1">{esc(c['currency'])} 가맹점<br><em>{comma(total)}곳</em></h1>
    <p class="lede">{esc(c['currency'])}로 결제할 수 있는 {esc(c['name'])} 가맹점 {comma(total)}곳을 경기도 공공데이터({esc(CFG.DATA_SOURCE['data_date'])} 기준)로 정리했습니다. 휴업·폐업 업소와 휴폐업 상태가 확인되지 않은 곳은 뺐습니다.</p>
    <div class="hero__cta">
      <a class="btn btn--primary" href="gift-card/">지도에서 가맹점 찾기</a>
      {cta_events}
      <a class="btn btn--ghost" href="{base}calculator/">절약 계산기</a>
      {cta_news}
    </div>
    <ul class="hero__meta">
      <li><b class="mono">{comma(total)}</b><span>가맹점</span></li>
      <li><b class="mono">{len(stats['dong_list'])}</b><span>읍·면·동</span></li>
      <li><b class="mono">{sum(1 for x in CFG.CATEGORIES if stats['cats'].get(x['slug'], 0))}</b><span>업종</span></li>
      <li><b class="mono">{esc(CFG.DATA_SOURCE['data_date'])}</b><span>기준일</span></li>
    </ul>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">동네별 {esc(c['currency'])} 가맹점</h2><p>동네를 누르면 지도에서 그 동네 가맹점만 보여 줍니다.</p></div>
    <div class="tile-grid">{dong_tiles}</div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">업종별 {esc(c['currency'])} 가맹점</h2><p>업종을 누르면 가게 이름과 주소를 목록으로 볼 수 있습니다.</p></div>
    <div class="cat-grid">{cat_grid}</div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">{esc(c['currency'])} 이렇게 씁니다</h2><p>공식 안내를 바탕으로 정리했습니다.</p></div>
    <div class="info-grid">
      <div class="panel">
        <h3>{esc(c['currency'])}란</h3>
        <p class="body-p">{esc(c['intro'])}</p>
        <h4>혜택</h4>
        <ul class="kv">{g['benefits']}</ul>
      </div>
      <div class="panel">
        <h3>쓰기 전에 알아둘 점</h3>
        <ul class="bullets">{g['limits']}</ul>
        <h4>문의처</h4>
        <ul class="kv">{g['contacts']}</ul>
        <h4>공식 안내</h4>
        <ul class="linklist">{g['links']}</ul>
        <p class="source-note">공식 안내 최종 확인: {esc(CFG.BUILD_DATE)} (각 누리집 최종 수정일 기준)</p>
        <ul class="linklist">
          <li><a href="{base}calculator/">{esc(c['currency'])} 충전 인센티브 절약 계산기 <span aria-hidden="true">→</span></a></li>
          {news_link_line}
          <li><a href="{base}regions/">경기 31개 시·군 전체 지역 허브 <span aria-hidden="true">→</span></a></li>
        </ul>
      </div>
    </div>
  </section>
{event_teaser}{news_teaser}
  <section class="wrap sec" aria-label="생활 정보 6종">
    <div class="sec__head"><h2 class="h2">{esc(c['short'])} 생활 정보 6종</h2><p>착한가격업소·공영주차장·달빛어린이병원·도서관·생활쓰레기·축제를 시·군별 공공데이터로 정리했습니다.</p></div>
    {public_city_cards(slug, base)}
  </section>
  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    {report_link(c['name'])}
  </section>
</main>"""

    cfg_head_city[0] = c["name"]
    desc = fit_desc(f"{c['currency']}({c['name']}) 가맹점 {comma(total)}곳을 동네·업종별로 찾아보세요. "
                    f"지도 검색과 업종별 목록, {CFG.DATA_SOURCE['data_date']} 기준 공공데이터 정리.")
    path = f"/{slug}/"
    city_cats = [cat for cat in CFG.CATEGORIES if stats["cats"].get(cat["slug"], 0)]
    ld = [
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{c['currency']} 가맹점 {comma(total)}곳",
         "url": SITE + path, "description": desc, "inLanguage": "ko",
         "dateModified": CFG.BUILD_DATE, "isPartOf": website_ld(),
         "mainEntity": {"@type": "ItemList", "name": f"{c['name']} {c['currency']} 업종별 가맹점",
                        "numberOfItems": len(city_cats),
                        "itemListOrder": "https://schema.org/ItemListUnordered",
                        "itemListElement": [
                            {"@type": "ListItem", "position": i + 1,
                             "name": f"{c['short']} {cat['label']} 가맹점",
                             "url": f"{SITE}/{slug}/gift-card/{cat['slug']}/"}
                            for i, cat in enumerate(city_cats)]}},
        breadcrumb_ld([("홈", "/"), (c["name"], path)]),
        faq_ld(faqs),
    ]
    title = title_ok(f"{c['currency']} 가맹점 {comma(total)}곳 — 동네·업종별 찾기", f"{c['currency']} 가맹점 {comma(total)}곳 — 업종별 찾기")
    (out / slug / "index.html").parent.mkdir(parents=True, exist_ok=True)
    (out / slug / "index.html").write_text(
        page(title, desc, path, base, body, active=slug, og=f"og-{slug}", extra_ld=ld), encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


def build_giftcard(out, slug, p, manifest):
    c = p["cfg"]
    stats = p["stats"]
    total = p["total"]
    base = "../../"
    dong_opts = "".join(f'<option value="{esc(d)}">{esc(d)} ({comma(stats["dongs"][d])})</option>' for d in stats["dong_list"])
    cat_opts = "".join(
        f'<option value="{cat["slug"]}">{esc(cat["label"])} ({comma(stats["cats"][cat["slug"]])})</option>'
        for cat in CFG.CATEGORIES if stats["cats"].get(cat["slug"], 0))
    other_n = stats["cats"].get("other", 0)
    if other_n:
        cat_opts += f'<option value="other">기타 업종 ({comma(other_n)})</option>'

    faqs = [
        ("지도에서 가게를 어떻게 찾나요?",
         "가게 이름이나 업종(예: 약국, 미용실, 편의점)을 검색창에 넣으면 지도와 아래 목록이 함께 바뀝니다. "
         "업종과 동네를 드롭다운에서 골라 좁힐 수도 있습니다."),
        ("지도에 일부 가게가 보이지 않아요.",
         "공공데이터에 위치 좌표가 없는 가게는 지도에 찍히지 않고 아래 목록에만 나옵니다. 또 가까운 가게가 많으면 지도에서 숫자로 묶여 표시되니, 확대하거나 검색으로 좁혀 보세요."),
        ("가게 이름이 목록에 없어요.",
         f"이 지도는 {CFG.DATA_SOURCE['data_date']} 기준 경기도 공공데이터에서 계속사업자로 확인된 가맹점만 보여 줍니다. "
         "그 뒤에 새로 등록됐거나 휴업·폐업·상태 미확인인 가게는 빠질 수 있습니다. 경기지역화폐 앱에서 확인해 주세요."),
        ("이 가게가 정말 가맹점인가요?",
         "가맹점은 수시로 바뀝니다. 결제 전에 매장에 물어보거나 경기지역화폐 앱의 '가맹점 찾기'에서 한 번 더 확인하세요."),
        ("내 주변 거리순 정렬과 단골 저장은 어떻게 쓰나요?",
         "가게 이름 아래 목록에서 [내 주변 거리순]을 누르면 현재 위치에서 가까운 순으로 정렬하며 각 가게까지의 거리를 보여 줍니다. "
         "위치 권한을 허용하지 않으면 안내 문구와 함께 동네 선택으로 골라 볼 수 있습니다. "
         "가게 오른쪽 ☆를 누르면 이 브라우저에 단골로 저장되고, [☆ 내 단골] 버튼을 누르면 저장한 가게만 모아 보여 줍니다."),
    ]

    body = f"""<main id="main">
  {crumb_html([("홈", base), ("전체 지역", base + "regions/"), (c['short'], base + slug + "/"), ("가맹점 지도", None)])}
  <section class="wrap hero hero--tight">
    <p class="kick">{esc(c['name'])} · {esc(c['currency'])}</p>
    <h1 class="h1">{esc(c['currency'])} 가맹점 <em>지도에서 찾기</em></h1>
    <p class="lede">{esc(c['name'])} 가맹점 <strong>{comma(total)}곳</strong>을 지도에서 찾아보세요. 가게 이름이나 업종을 검색하거나 업종·동네로 좁힐 수 있습니다.</p>
  </section>

  <section class="wrap map-section" aria-label="가맹점 검색">
    <form class="filters" id="filters" onsubmit="return false">
      <div class="filters__q">
        <label for="q">검색</label>
        <input id="q" type="search" placeholder="가게 이름·업종 (예: 약국, 미용실)" autocomplete="off">
      </div>
      <div>
        <label for="cat">업종</label>
        <select id="cat"><option value="">전체 업종</option>{cat_opts}</select>
      </div>
      <div>
        <label for="dong">동네</label>
        <select id="dong"><option value="">전체 동네</option>{dong_opts}</select>
      </div>
      <div class="filters__btn"><button type="button" class="btn btn--ghost" id="reset">초기화</button></div>
    </form>
    <div class="quick-tools" role="group" aria-label="편의 기능">
      <button type="button" class="btn btn--ghost" id="nearby" aria-pressed="false">내 주변 거리순</button>
      <button type="button" class="btn btn--ghost" id="fav-filter" aria-pressed="false">☆ 내 단골 <span class="mono" id="fav-count">(0)</span></button>
      <p class="quick-note" id="nearby-note" role="status" aria-live="polite">가게를 누르면 지도에서 위치를 보여 주고, 오른쪽 ☆로 단골을 저장할 수 있습니다. 가게의 [공유]를 누르면 이 가게로 바로 열리는 링크가 만들어집니다.</p>
    </div>
    <p class="map-status" id="status" role="status" aria-live="polite">가맹점 데이터를 불러오는 중…</p>
    <noscript><p class="quick-note">지도와 실시간 검색은 브라우저에서 자바스크립트를 켜야 동작합니다. 아래 업종별 목록은 자바스크립트 없이도 볼 수 있습니다.</p></noscript>
    <div class="map-box">
      <div id="map" data-city="{slug}" aria-label="{esc(c['short'])} 가맹점 지도"></div>
      <div id="map-msg" class="map-msg" hidden></div>
    </div>
    <p class="source-note">지도: OpenStreetMap · 기준일 {esc(CFG.DATA_SOURCE['data_date'])} · 위치 좌표가 없는 가게는 목록에만 표시됩니다. 카카오·네이버 등 지도 앱에서 보려면 가게 정보의 '지도에서 보기'를 누르세요.</p>
    <div class="store-head">
      <h2 class="h2">가맹점 목록</h2>
      <span class="muted" id="list-count"></span>
    </div>
    <ul class="store-list" id="list"></ul>
    <div class="more-wrap"><button type="button" class="btn btn--ghost" id="more" hidden>더 보기</button></div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">업종별 목록으로 찾기</h2><a class="sec__more" href="../">지역 안내로 →</a></div>
    <div class="chips chips--wrap">
      {''.join(f'<a href="{cat["slug"]}/">{esc(cat["label"])} ({comma(stats["cats"][cat["slug"]])})</a>' for cat in CFG.CATEGORIES if stats["cats"].get(cat["slug"], 0))}
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    {report_link(c['name'] + ' 가맹점 지도')}
  </section>
</main>"""

    cfg_head_city[0] = c["name"]
    desc = fit_desc(f"{c['currency']} 가맹점 {comma(total)}곳을 지도에서 검색하세요. "
                    f"가게 이름·업종·동네로 찾고, {esc(CFG.DATA_SOURCE['data_date'])} 기준 공공데이터로 확인한 목록입니다.")
    path = f"/{slug}/gift-card/"
    title = title_ok(f"{c['currency']} 가맹점 지도·검색 — {comma(total)}곳", f"{c['currency']} 가맹점 지도 — {comma(total)}곳")
    ld = [
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{c['currency']} 가맹점 지도",
         "url": SITE + path, "description": desc, "inLanguage": "ko",
         "dateModified": CFG.BUILD_DATE, "isPartOf": website_ld(),
         "mainEntity": {"@type": "ItemList",
                        "name": f"{c['name']} {c['currency']} 가맹점 목록 (가나다순 상위 30곳)",
                        "numberOfItems": min(30, total),
                        "itemListOrder": "https://schema.org/ItemListUnordered",
                        "itemListElement": [
                            {"@type": "ListItem", "position": i + 1,
                             "name": f"{r['name']} ({r['dong']})",
                             "url": f"{SITE}/{slug}/gift-card/?store={r['sid']}"}
                            for i, r in enumerate(p["recs"][:30])]}},
        breadcrumb_ld([("홈", "/"), (c["name"], f"/{slug}/"), ("가맹점 지도", path)]),
        faq_ld(faqs),
    ]
    body = f'<script>window.__CITY__="{slug}";window.__BASE__="{base}";</script>\n' + body
    body += f'\n<script src="{base}assets/vendor/leaflet/leaflet.js" defer></script>\n'
    body += f'<script src="{base}assets/vendor/leaflet/leaflet.markercluster.js" defer></script>\n'
    body += f'<script src="{base}assets/js/gift-card.js" defer></script>'
    # leaflet css + cluster css in head: inject via extra head links using a marker replacement
    html_doc = page(title, desc, path, base, body, active=slug, og=f"og-{slug}", extra_ld=ld)
    html_doc = html_doc.replace(
        f'<link rel="stylesheet" href="{base}assets/css/local.css">',
        f'<link rel="stylesheet" href="{base}assets/vendor/leaflet/leaflet.css">\n'
        f'<link rel="stylesheet" href="{base}assets/vendor/leaflet/MarkerCluster.css">\n'
        f'<link rel="stylesheet" href="{base}assets/vendor/leaflet/MarkerCluster.Default.css">\n'
        f'<link rel="stylesheet" href="{base}assets/css/local.css">')
    (out / slug / "gift-card" / "index.html").parent.mkdir(parents=True, exist_ok=True)
    (out / slug / "gift-card" / "index.html").write_text(html_doc, encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


def fmt_share(part, whole):
    """0~100% 비중을 짧게 표기. 작은 값은 소수 둘째·셋째 자리까지."""
    v = (part / whole * 100) if whole else 0.0
    if v >= 10:
        return f"{v:.0f}%"
    if v >= 1:
        return f"{v:.1f}%"
    if v >= 0.1:
        return f"{v:.2f}%"
    return f"{v:.3f}%"


def road_of(addr):
    """도로명주소에서 도로명만 뽑는다. 지번주소뿐이면 None."""
    parts = (addr or "").split()
    if len(parts) >= 3 and ("로" in parts[2] or "길" in parts[2]):
        return parts[2]
    return None


def build_categories(out, slug, p, city_pack):
    c = p["cfg"]
    stats = p["stats"]
    recs = p["recs"]
    base = "../../../"
    pages = []
    by_cat = collections.defaultdict(list)
    for r in recs:
        by_cat[r["cat"]].append(r)

    # 경기 31개 시·군 업종별 합계 (다른 시·군과 비교용)
    cat_all = collections.Counter()
    for sp in city_pack.values():
        for cc in CFG.CATEGORIES:
            cat_all[cc["slug"]] += sp["stats"]["cats"].get(cc["slug"], 0)
    all_slugs = [x["slug"] for x in CFG.CITIES]
    n_cities = len(all_slugs)
    city_idx = {s: i for i, s in enumerate(all_slugs)}

    # 이 시의 업종 순위 (가맹점 많은 순, '기타' 제외)
    rank_order = [cc["slug"] for cc in
                  sorted(CFG.CATEGORIES, key=lambda cc: -stats["cats"].get(cc["slug"], 0))]
    total = p["total"]
    date_txt = CFG.DATA_SOURCE["data_date"]

    for cat in CFG.CATEGORIES:
        cs = cat["slug"]
        items = by_cat.get(cs, [])
        if not items:
            continue
        detail = CFG.CATEGORY_DETAIL.get(cs, {})
        n = len(items)
        dongs = collections.Counter(r["dong"] for r in items)
        top_list = dongs.most_common()
        top = top_list[:3]
        top_dong, top_n = top[0]
        dongs_with = len(dongs)
        top_share = top_n / n
        avg_per_dong = n / dongs_with
        rank = rank_order.index(cs) + 1
        share_city = fmt_share(n, total)
        share3 = fmt_share(n, cat_all[cs])
        coord_no = sum(1 for r in items if r["lat"] is None)
        coord_yes = n - coord_no
        label = cat["label"]
        phrase_txt = label if cat["phrase"] == label else f"{label}, {cat['phrase']}"
        page_path = f"/{slug}/gift-card/{cs}/"
        fmt_kw = dict(currency=c["currency"], city=c["name"], short=c["short"], label=label)

        # 도로명별 분포 (도로명주소가 있는 가게만)
        roads = collections.Counter(x for x in (road_of(r["addr"]) for r in items) if x)
        road_lead = ""
        if roads:
            road_lead = ("가게가 많은 도로는 "
                         + ", ".join(f"{esc(rd)} {comma(k)}곳" for rd, k in roads.most_common(5))
                         + " 순입니다.")

        # 다른 시·군 같은 업종 (가맹점 많은 순 상위 6곳 + 순위 문장용 전체 목록)
        others = []
        for s2 in all_slugs:
            if s2 == slug:
                continue
            p2 = city_pack[s2]
            c2 = p2["cfg"]
            others.append({"slug": s2, "short": c2["short"], "name": c2["name"],
                           "currency": c2["currency"], "n": p2["stats"]["cats"].get(cs, 0)})
        others_sorted = sorted(others, key=lambda o: (-o["n"], o["name"]))
        higher = sum(1 for o in others if o["n"] > n)
        same = sum(1 for o in others if o["n"] == n)
        if higher == 0:
            rank_all_txt = f"{n_cities}개 시·군 중 공동 1위입니다." if same else f"{n_cities}개 시·군 중 가장 많습니다."
        else:
            rank_all_txt = f"{n_cities}개 시·군 중 {higher + 1}위입니다." + (" (공동 포함)" if same else "")
        other_txt = ", ".join(f"{o['name']} {comma(o['n'])}곳" for o in others_sorted[:3])
        top_other_cards = [o for o in others_sorted if o["n"]][:6]

        # 대표 가맹점 샘플 (가장 많은 동네 우선, 이름순으로 최대 3곳 — 실제 상호만)
        samples = []
        for d, _k in top_list:
            if any(s[1] == d for s in samples):
                continue
            for r in items:
                if r["dong"] == d:
                    samples.append((r["name"], d))
                    if len(samples) >= 3:
                        break
            if len(samples) >= 3:
                break
        sample_names = ", ".join(s[0] for s in samples[:3])

        # 동네별 분포 표 (상위 8개 동네 + 나머지 합계)
        dist = top_list[:8]
        rest = n - sum(k for _, k in dist)
        dong_rows = []
        for d, k in dist:
            dong_rows.append(
                f'<tr><th scope="row"><a href="../?cat={cs}&amp;dong={esc(d)}">{esc(d)}</a></th>'
                f'<td class="mono num">{comma(k)}</td><td class="mono num">{fmt_share(k, n)}</td></tr>')
        if rest > 0:
            dong_rows.append(
                f'<tr><th scope="row">나머지 {dongs_with - len(dist)}개 동네</th>'
                f'<td class="mono num">{comma(rest)}</td><td class="mono num">{fmt_share(rest, n)}</td></tr>')
        dist_table = (
            '<div class="table-wrap"><table class="cat-table dist-table">'
            '<thead><tr><th scope="col">동네</th><th scope="col">가맹점</th>'
            '<th scope="col">비중</th></tr></thead>'
            f'<tbody>{"".join(dong_rows)}</tbody></table></div>')

        # 동네별 분포 문단 — 실제 숫자와 조건에 따라 문장이 달라진다
        if dongs_with == 1:
            dist_lead = f"{esc(c['name'])} {esc(label)} 가맹점 {comma(n)}곳은 모두 {esc(top_dong)}에 있습니다."
        else:
            parts = [f"{esc(top[0][0])} {comma(top[0][1])}곳({fmt_share(top[0][1], n)})"]
            parts += [f"{esc(d)} {comma(k)}곳" for d, k in top[1:]]
            dist_lead = (f"{comma(n)}곳 가운데 " + ", ".join(parts)
                         + f" 순으로 많습니다. {dongs_with}개 동네, 동네당 평균 {avg_per_dong:.1f}곳입니다.")
            if top_share >= 0.5:
                dist_lead += f" {esc(top_dong)}에 절반 이상이 모여 있습니다."
            elif top_share < 0.3:
                dist_lead += " 여러 동네에 고르게 나뉜 편입니다."
        dist_lead += f" 대표 가맹점은 {esc(sample_names)} 등입니다."

        # 동네별 대표 가게 (실제 상호 최대 3곳씩)
        dong_samples = []
        for d, k in top_list[:5]:
            names_d = [r["name"] for r in items if r["dong"] == d][:3]
            dong_samples.append(
                f'<li><b>{esc(d)}</b> {esc(", ".join(names_d))}<span class="muted">'
                f'{" 등 " + comma(k) + "곳" if k > len(names_d) else ""}</span></li>')
        dong_sample_html = '<ul class="bullets dong-sample">' + "".join(dong_samples) + "</ul>"

        # 가맹점 목록 — 동네별로 묶고, 한 목록이 55곳을 넘지 않게 나눠 긴 목록도 가볍게
        CHUNK = 55
        dong_blocks = []
        for d, k in top_list:
            d_items = [r for r in items if r["dong"] == d]
            chunks = []
            for i in range(0, len(d_items), CHUNK):
                lis = "".join(
                    f'<li><b>{esc(r["name"])}</b><span class="store-addr">{esc(r["addr"])}</span></li>'
                    for r in d_items[i:i + CHUNK])
                chunks.append(f'<ul class="store-list store-list--static store-list--grouped">{lis}</ul>')
            dong_blocks.append(
                f'<section class="store-dong"><h3 class="h3 store-dong__title">{esc(d)} '
                f'<span class="muted mono">{comma(k)}곳</span></h3>{"".join(chunks)}</section>')
        store_html = '<div class="store-groups">' + "".join(dong_blocks) + "</div>"

        # 업종별 이용 팁 (업종마다 다른 내용) + 시 등록 기준 한 줄
        tips = [t.format(**fmt_kw) for t in detail.get("tips", [])]
        tips_html = "".join(f"<li>{esc(t)}</li>" for t in tips)
        rule = CFG.CITY_REGISTER_RULE.get(slug, "")

        # 같은 업종 다른 도시 · 비슷한 업종
        other_cards = "".join(
            f'<a class="cat-card" href="{base}{o["slug"]}/gift-card/{cs}/">'
            f'<span>{esc(o["short"])} {esc(label)} 가맹점</span><b class="mono">{comma(o["n"])}곳</b></a>'
            for o in top_other_cards)
        rel_cards = []
        for rs in detail.get("related", []):
            rc = CAT_BY_SLUG.get(rs)
            rn = stats["cats"].get(rs, 0)
            if rc and rn:
                rel_cards.append(
                    f'<a class="cat-card" href="../{rs}/"><span>{esc(rc["label"])}</span>'
                    f'<b class="mono">{comma(rn)}곳</b></a>')
        rel_html = "".join(rel_cards)

        # 자주 묻는 질문 — 페이지마다 실제 수치·상호·업종 팁으로 채운 4문항
        if dongs_with == 1:
            dist_faq = (f"{top_dong}에 모두 {comma(n)}곳이 있습니다. "
                        f"대표 가맹점은 {sample_names} 등입니다.")
        else:
            rest_parts = [f"{d} {comma(k)}곳" for d, k in top[1:]]
            if rest_parts:
                dist_faq = (f"{top_dong} {comma(top_n)}곳({fmt_share(top_n, n)})이 가장 많고, "
                            + ", ".join(rest_parts) + "이 뒤를 잇습니다. ")
            else:
                dist_faq = (f"{top_dong} {comma(top_n)}곳({fmt_share(top_n, n)})이 가장 많고, "
                            f"나머지 {dongs_with - 1}개 동네에 나뉘어 있습니다. ")
            dist_faq += (f"{dongs_with}개 동네에 동네당 평균 {avg_per_dong:.1f}곳이고, "
                         f"대표 가맹점은 {sample_names} 등입니다.")
        if coord_no:
            coord_note = f" 위치 좌표가 없는 {comma(coord_no)}곳은 목록에만 있습니다."
        else:
            coord_note = ""

        faqs = [
            (f"{c['name']} {c['currency']} {label} 가맹점은 몇 곳인가요?",
             f"{date_txt} 기준 경기도 공공데이터(계속사업자만)로 {comma(n)}곳입니다. "
             f"{c['name']} 전체 {comma(total)}곳의 {share_city}, 경기 31개 시·군 전체 {label} {comma(cat_all[cs])}곳 중 {share3}이고, "
             f"{c['name']} 업종 가운데 {rank}번째로 많습니다."),
            (f"{label} 가맹점은 어느 동네에 많나요?", dist_faq),
            (detail.get("faq_q", f"{label}에서도 {{currency}}를 쓸 수 있나요?").format(**fmt_kw),
             detail.get("faq_a", "가맹점으로 등록된 매장이면 {currency}로 결제할 수 있습니다. 매장마다 다를 수 있으니 확인하세요.").format(**fmt_kw)),
            (f"다른 시·군의 {label} 가맹점은 몇 곳인가요?",
             f"경기 31개 시·군에서 {label} 가맹점이 많은 곳은 {other_txt} 순입니다. {c['short']}는 {rank_all_txt}"),
        ]

        # 시 이용 안내 — 도시·업종 순서에 따라 혜택·제한·문의처·공식 안내를 돌아가며 보여 줘
        # 업종 페이지마다(그리고 같은 업종이라도 도시마다) 안내 문구가 겹치지 않게 한다.
        ci = [x["slug"] for x in CFG.CATEGORIES].index(cs)
        cj = city_idx[slug]
        k1 = ci + cj
        ben1_k, ben1_v = c["benefits"][k1 % len(c["benefits"])]
        ben2_k, ben2_v = c["benefits"][(k1 + 1) % len(c["benefits"])]
        lim1_v = c["limits"][k1 % len(c["limits"])]
        lim2_v = c["limits"][(k1 + 1) % len(c["limits"])]
        ct_k, ct_v = c["contacts"][k1 % len(c["contacts"])]
        lk_label, lk_url = c["links"][k1 % len(c["links"])]
        city_block = f"""
  <section class="wrap sec">
    <div class="panel">
      <h3>{esc(c['currency'])} 이용 안내</h3>
      <ul class="kv">
        <li><b>{esc(ben1_k)}</b><span>{esc(ben1_v)}</span></li>
        <li><b>{esc(ben2_k)}</b><span>{esc(ben2_v)}</span></li>
        <li><b>알아둘 점</b><span>{esc(lim1_v)}</span></li>
        <li><b>알아둘 점</b><span>{esc(lim2_v)}</span></li>
      </ul>
      <p class="source-note">문의: {esc(ct_k)} <span class="mono">{esc(ct_v)}</span> · <a href="{esc(lk_url)}" rel="noopener">{esc(lk_label)} <span aria-hidden="true">↗</span></a></p>
      <ul class="linklist">
        <li><a href="{base}{slug}/">{esc(c['name'])} {esc(c['currency'])} 전체 안내 (혜택·사용 제한·문의처) <span aria-hidden="true">→</span></a></li>
        <li><a href="{base}{slug}/gift-card/">지도에서 {esc(c['short'])} 전체 가맹점 찾기 <span aria-hidden="true">→</span></a></li>
        <li><a href="{base}calculator/">{esc(c['currency'])} 절약 계산기 <span aria-hidden="true">→</span></a></li>
      </ul>
    </div>
  </section>"""

        lede = (f"{esc(c['name'])}에서 {esc(c['currency'])}로 결제할 수 있는 {esc(phrase_txt)} 가맹점 {comma(n)}곳입니다. "
                f"{esc(c['name'])} 전체 {comma(total)}곳의 {share_city}, 경기 31개 시·군 같은 업종 {comma(cat_all[cs])}곳 중 {share3}입니다.")

        body = f"""<main id="main">
  {crumb_html([("홈", base), ("전체 지역", base + "regions/"), (c['short'], base + slug + "/"), ("가맹점 지도", base + slug + "/gift-card/"), (label, None)])}
  <section class="wrap hero hero--sub hero--tight">
    <p class="kick">{esc(c['name'])} · {esc(c['currency'])} · {esc(label)}</p>
    <h1 class="h1">{esc(c['currency'])} {esc(label)} 가맹점<br><em>{comma(n)}곳</em></h1>
    <p class="lede">{lede}</p>
    <div class="hero__cta">
      <a class="btn btn--primary" href="../?cat={cs}">지도에서 {esc(label)}만 보기</a>
      <a class="btn btn--ghost" href="{base}{slug}/">전체 업종 보기</a>
    </div>
    <ul class="hero__meta">
      <li><b class="mono">{comma(n)}</b><span>가맹점</span></li>
      <li><b class="mono">{dongs_with}</b><span>동네</span></li>
      <li><b class="mono">{esc(top_dong)}</b><span>가장 많은 동네</span></li>
      <li><b class="mono">{esc(date_txt)}</b><span>기준일</span></li>
    </ul>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">{esc(c['name'])} {esc(label)} 가맹점 동네별 분포</h2></div>
    <p class="body-p">{dist_lead}{(" " + road_lead) if road_lead else ""}</p>
    <div class="dist-wrap">{dist_table}</div>
    <h3 class="h3 dong-sample-title">동네별 대표 가게</h3>
    {dong_sample_html}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">{esc(c['name'])} {esc(label)} 가맹점 목록</h2><p>동네별로 묶어 이름순으로 정리했습니다.{coord_note}</p></div>
    {store_html}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">{esc(label)} 이용 팁</h2></div>
    <div class="panel">
      <ul class="bullets">{tips_html}</ul>
      <p class="source-note">{esc(c['name'])} 가맹점 등록 기준: {esc(rule)}</p>
    </div>
  </section>

{city_block}

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 시·군 {esc(label)} 가맹점</h2><p>가맹점이 많은 순 6곳입니다. <a class="sec__more" href="{base}regions/">31개 시·군 전체 보기 →</a></p></div>
    <div class="cat-grid rel-grid">{other_cards}</div>
    <h3 class="h3 rel-sub">{esc(c['name'])}의 비슷한 업종</h3>
    <div class="cat-grid rel-grid">{rel_html}</div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    <p class="source-note">출처: 경기도 공공데이터 경기데이터드림 「지역화폐 가맹점 현황」({esc(date_txt)} 기준, 계속사업자만)을 {esc(BRAND)}이 정리했습니다. 전화번호·영업시간 항목은 원본에 없습니다. 결제 전에 매장이나 경기지역화폐 앱에서 확인하세요.</p>
    {report_link(c['name'] + ' ' + label)}
  </section>
</main>"""

        cfg_head_city[0] = c["name"]
        desc = fit_desc(f"{c['name']} {c['currency']} {label} 가맹점 {comma(n)}곳. {top_dong} 등 동네별 분포와 가게 목록·지도, "
                        f"{label} 이용 팁을 {date_txt} 기준 공공데이터로 정리했습니다.")
        title = title_ok(f"{c['short']} {c['currency']} {label} 가맹점 {comma(n)}곳 — 동네별 목록·지도",
                         f"{c['short']} {c['currency']} {label} 가맹점 {comma(n)}곳")
        ld = [
            {"@context": "https://schema.org", "@type": "CollectionPage",
             "name": f"{c['name']} {c['currency']} {label} 가맹점",
             "url": SITE + page_path, "description": desc, "inLanguage": "ko",
             "dateModified": CFG.BUILD_DATE,
             "isPartOf": website_ld(),
             "mainEntity": {
                 "@type": "ItemList", "numberOfItems": n,
                 "itemListElement": [
                     {"@type": "ListItem", "position": i + 1,
                      "name": f"{r['name']} ({r['dong']})"}
                     for i, r in enumerate(items)
                 ]}},
            breadcrumb_ld([("홈", "/"), (c["name"], f"/{slug}/"), ("가맹점 지도", f"/{slug}/gift-card/"),
                           (label, page_path)]),
            faq_ld(faqs),
        ]
        html_doc = page(title, desc, page_path, base, body, active=slug, og=f"og-{slug}", extra_ld=ld)
        d = out / slug / "gift-card" / cs
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(html_doc, encoding="utf-8")
        pages.append({"title": title, "desc": desc, "path": page_path, "cat": cs, "n": n,
                      "name": f"{c['currency']} {label} 가맹점 ({c['short']})"})
    return pages


def fmt_date_range(e):
    s, t = e["start"], e["end"]
    def fmt(d):
        y, m, dd = d.split("-")
        return f"{int(m)}월 {int(dd)}일"
    if s == t:
        return f"{s[:4]}년 {fmt(s)}"
    if s[:4] == t[:4]:
        return f"{s[:4]}년 {fmt(s)} ~ {fmt(t)}"
    return f"{s[:4]}년 {fmt(s)} ~ {t[:4]}년 {fmt(t)}"


def build_events(out, slug, p):
    c = p["cfg"]
    base = "../../"
    events = CFG.EVENTS.get(slug, [])

    def event_card(e, mark_week):
        meta_rows = []
        meta_rows.append(f'<dt>일시</dt><dd>{esc(fmt_date_range(e))} · {esc(e["time"])}</dd>')
        meta_rows.append(f'<dt>장소</dt><dd>{esc(e["place"])}{(" · " + esc(e["address"])) if e.get("address") else ""}</dd>')
        if e.get("fee"):
            meta_rows.append(f'<dt>요금</dt><dd>{esc(e["fee"])}</dd>')
        if e.get("age"):
            meta_rows.append(f'<dt>대상</dt><dd>{esc(e["age"])}</dd>')
        srcs = f'<a href="{esc(e["source_url"])}" rel="noopener" target="_blank">출처: {esc(e["source_name"])} <span aria-hidden="true">↗</span></a>'
        if e.get("source_url2"):
            srcs += f'<a href="{esc(e["source_url2"])}" rel="noopener" target="_blank">{esc(e["source_name2"])} <span aria-hidden="true">↗</span></a>'
        note = f'<p class="event-note">{esc(e["note"])}</p>' if e.get("note") else ""
        return f"""<article class="event-card">
        <div class="event-card__top"><span class="badge badge--{esc(e['type'])}">{esc(e['type'])}</span><span class="event-date mono">{esc(md(e['start']))}{(' ~ ' + md(e['end'])) if e['end'] != e['start'] else ''}</span></div>
        <h3>{esc(e['title'])}</h3>
        <dl class="event-meta">{''.join(meta_rows)}</dl>
        {note}
        <p class="event-src">{srcs}</p>
        <p class="event-verified">확인일 {esc(e['verified'])}</p>
      </article>"""

    week = [e for e in events if e["start"] <= CFG.THIS_WEEK_END and e["end"] >= CFG.THIS_WEEK_START]
    later = [e for e in events if e["start"] > CFG.THIS_WEEK_END]
    past = [e for e in events if e["end"] < CFG.THIS_WEEK_START]
    # 단기 행사 먼저(종료일 순), 기간 전시는 뒤로
    def sort_key(e):
        return (e["end"] != e["start"], e["start"], e["end"])
    week.sort(key=sort_key)
    later.sort(key=sort_key)

    faqs = [
        (f"{c['short']} 행사 정보는 어디서 모았나요?",
         "구리문화재단·남양주문화재단·하남문화재단, 시립도서관, 문화체육관광부 공연 정보, 한국문화정보원 지역공연 ON, "
         "실학박물관 같은 공식 누리집과 지방 언론 보도를 대조해 확인한 것만 실었습니다. 각 행사 카드에 출처 링크가 있습니다."),
        ("일정이 바뀌거나 취소되면 어떻게 하나요?",
         "공연·전시 일정과 요금은 주최 측 사정으로 바뀔 수 있습니다. 방문 전에 각 카드의 공식 출처 링크나 문의처에서 다시 확인하세요."),
        ("예약이나 신청은 어떻게 하나요?",
         "공연은 각 공연의 예매처(하남문화재단·남양주문화재단·NOL 티켓 등)에서, 도서관 프로그램은 시립도서관 누리집의 '문화행사신청'에서 받습니다. "
         "카드에 적힌 문의처로 전화해 확인해도 됩니다."),
    ]

    week_html = "".join(event_card(e, True) for e in week) or '<p class="body-p">이번 주 등록된 일정이 없습니다.</p>'
    later_html = "".join(event_card(e, False) for e in later)
    later_sec = f"""
  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다음 일정</h2><p>이번 주 뒤에 이어지는 행사입니다.</p></div>
    <div class="event-grid">{later_html}</div>
  </section>""" if later else ""
    past_sec = ""
    if past:
        past_sec = f"""
  <section class="wrap sec">
    <details class="past">
      <summary>이번 주에 끝난 일정 보기 ({len(past)}건)</summary>
      <div class="event-grid">{''.join(event_card(e, False) for e in past)}</div>
    </details>
  </section>"""

    culture_links = "".join(
        f'<li><a href="{esc(u)}" rel="noopener" target="_blank">{esc(l)} <span aria-hidden="true">↗</span></a></li>'
        for l, u in c.get("culture_links", []))

    body = f"""<main id="main">
  {crumb_html([("홈", base), (c['short'], base + slug + "/"), ("행사·공연·전시", None)])}
  <section class="wrap hero hero--sub hero--tight">
    <p class="kick">{esc(c['name'])} · {esc(md(CFG.THIS_WEEK_START))} ~ {esc(md(CFG.THIS_WEEK_END))}</p>
    <h1 class="h1">{esc(c['short'])} 이번 주<br><em>행사·공연·전시</em></h1>
    <p class="lede">{esc(c['name'])} 공식 누리집과 공연·전시 안내에서 확인한 {esc(CFG.BUILD_DATE)} 기준 일정입니다. {esc(BRAND)}가 확인한 일정과 요금은 바뀔 수 있으니 방문 전에 카드에 있는 공식 출처에서 다시 확인하세요.</p>
    <div class="hero__cta">
      <a class="btn btn--primary" href="../gift-card/">가맹점 지도 보기</a>
      <a class="btn btn--ghost" href="../">{esc(c['short'])} 지역 안내</a>
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">이번 주 일정</h2><p>{esc(md(CFG.THIS_WEEK_START))} ~ {esc(md(CFG.THIS_WEEK_END))} · {len(week)}건</p></div>
    <div class="event-grid">{week_html}</div>
  </section>
{later_sec}{past_sec}
  <section class="wrap sec">
    <div class="panel">
      <h3>{esc(c['short'])} 문화·도서관 공식 누리집</h3>
      <ul class="linklist">{culture_links}</ul>
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
  </section>
</main>"""

    cfg_head_city[0] = c["name"]
    desc = fit_desc(f"{c['name']} 이번 주({md(CFG.THIS_WEEK_START)}~{md(CFG.THIS_WEEK_END)}) "
                    f"공연·전시·도서관 행사 {len(week)}건을 공식 출처 링크와 함께 정리했습니다.")
    path = f"/{slug}/events/"
    title = title_ok(f"{c['short']} 이번 주 행사·공연·전시 일정 ({md(CFG.THIS_WEEK_START)}~{md(CFG.THIS_WEEK_END)})")
    ld_items = []
    for e in events:
        ev = {
            "@type": "Event", "name": e["title"], "startDate": e["start"], "endDate": e["end"],
            "eventStatus": "https://schema.org/EventScheduled",
            "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
            "location": {"@type": "Place", "name": e["place"],
                         **({"address": {"@type": "PostalAddress", "streetAddress": e["address"],
                                         "addressRegion": "경기도", "addressCountry": "KR"}} if e.get("address") else {})},
            "description": (e.get("note") or f"{e['time']} · {e['place']}" + (f" · {e['fee']}" if e.get('fee') else "")),
            "url": SITE + path,
        }
        ld_items.append({"@type": "ListItem", "position": len(ld_items) + 1, "item": ev})
    ld = [
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{c['short']} 이번 주 행사·공연·전시",
         "url": SITE + path, "description": desc, "inLanguage": "ko",
         "dateModified": CFG.BUILD_DATE, "isPartOf": website_ld(),
         "mainEntity": {"@type": "ItemList", "numberOfItems": len(ld_items), "itemListElement": ld_items}},
        breadcrumb_ld([("홈", "/"), (c["name"], f"/{slug}/"), ("행사·공연·전시", path)]),
        faq_ld(faqs),
    ]
    (out / slug / "events").mkdir(parents=True, exist_ok=True)
    (out / slug / "events" / "index.html").write_text(
        page(title, desc, path, base, body, active=slug, og=f"og-{slug}", extra_ld=ld), encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


# ────────────────────────────────────────────────────────────── 새 소식·계산기


def news_mini_html(items, city_map, mode="root"):
    lis = []
    for n in items:
        c = city_map.get(n["city"])
        short = c["short"] if c else n["city"]
        href = (f"{n['city']}/news/{n['id']}/" if mode == "root" else f"news/{n['id']}/")
        lis.append(
            f'<li><span class="badge badge--city">{esc(short)}</span>'
            f'<a href="{href}">{esc(n["title"])}</a>'
            f'<time class="mono" datetime="{esc(n["date"])}">{esc(md(n["date"]))}</time></li>')
    return '<ul class="news-mini">' + "".join(lis) + "</ul>"


def news_detail_path(n):
    return f"/{n['city']}/news/{n['id']}/"


def news_card_html(n, city_map, base="", link_city=False):
    c = city_map[n["city"]]
    detail = news_detail_path(n)
    if link_city:
        city_badge = f'<a class="badge badge--city" href="{base}{n["city"]}/news/">{esc(c["short"])}</a>'
    else:
        city_badge = f'<span class="badge badge--city">{esc(c["short"])}</span>'
    src = (f'<a href="{esc(n["source_url"])}" rel="noopener" target="_blank">{esc(n["source_name"])} '
           f'<span aria-hidden="true">↗</span></a>')
    if n.get("source_url2"):
        src += (f'<a href="{esc(n["source_url2"])}" rel="noopener" target="_blank">{esc(n["source_name2"])} '
                f'<span aria-hidden="true">↗</span></a>')
    period = f'<dt>기간</dt><dd>{esc(n["period"])}</dd>' if n.get("period") else ""
    return f'''<article class="news-card" id="{esc(n['id'])}">
        <div class="news-card__top">{city_badge}<span class="badge badge--cat">{esc(n['category'])}</span><time class="news-date mono" datetime="{esc(n['date'])}">{esc(kr_date(n['date']))}</time></div>
        <h3><a href="{base}{esc(detail.lstrip('/'))}">{esc(n['title'])}</a></h3>
        <p class="news-sum">{esc(n['summary'])}</p>
        <dl class="news-meta">{period}<dt>출처</dt><dd class="news-src">{src}</dd></dl>
        <div class="news-card__foot">
          <a class="sec__more" href="{base}{esc(detail.lstrip('/'))}">자세히 보기 <span aria-hidden="true">→</span></a>
          <button type="button" class="share-btn" data-share-url="{SITE}{esc(detail)}" data-share-title="{esc(n['title'])}" aria-label="{esc(n['title'])} 링크 공유하기">공유</button>
        </div>
        <p class="event-verified">확인일 {esc(n['verified'])}</p>
      </article>'''


def news_article_ld(n):
    path = news_detail_path(n)
    return {
        "@type": "NewsArticle",
        "headline": n["title"],
        "description": n.get("summary") or "",
        "datePublished": n["date"],
        "dateModified": n.get("verified") or n["date"],
        "url": f"{SITE}{path}",
        "mainEntityOfPage": f"{SITE}{path}",
        "articleSection": n["category"],
        "author": org_ref(),
        "publisher": org_ref(),
        "image": f"{SITE}/assets/og/og-{n['city']}.png",
        "isBasedOn": n["source_url"],
        "inLanguage": "ko",
    }


def build_news_hub(out, news, city_pack):
    items = news["items"]
    city_map = news_city_map(city_pack)
    counts = collections.Counter(x["city"] for x in items)
    city_order = news_city_order(city_pack, counts)
    base = "../"
    n = len(items)
    updated = news.get("updated") or CFG.BUILD_DATE

    chips = f'<a href="{base}news/" aria-current="page">전체 <b>{n}</b></a>' + "".join(
        f'<a href="{base}{slug}/news/">{esc(city_map[slug]["short"])} 소식 <b>{counts.get(slug, 0)}</b></a>'
        for slug in city_order)
    cards = "".join(news_card_html(x, city_map, base=base, link_city=True) for x in items)
    city_links = "".join(
        f'<a class="cat-card" href="{base}{slug}/news/"><span>{esc(city_map[slug]["name"])} 새 소식</span>'
        f'<b class="mono">{counts.get(slug, 0)}건</b></a>' for slug in city_order)

    faqs = [
        ("퀵툴즈 로컬 새 소식은 어디서 모았나요?",
         "경기도청과 경기도 31개 시·군청 공지사항·보도자료, 경기지역화폐 안내, 문화재단·도서관 안내와 지방 언론 보도를 직접 확인해 정리했습니다. "
         "각 소식 카드에 원문 출처 링크와 확인일을 붙였습니다."),
        ("얼마나 자주 새 소식이 올라오나요?",
         "지역화폐 인센티브율·월 한도처럼 자주 바뀌는 소식과 시청 공지, 연말연시 행사를 확인되는 대로 추가합니다. "
         "새 소식이 올라오면 이 페이지와 RSS(rss.xml)에 함께 반영됩니다."),
        ("지역화폐 인센티브가 바뀐 것 같아요. 어디서 확인하나요?",
         "이 페이지의 지역화폐 소식과 각 시 뉴스 페이지에서 최근 변경을 볼 수 있고, 절약 계산기에서 최신 인센티브율과 월 한도로 "
         "예상 절약액을 계산해 볼 수 있습니다. 충전 전에는 경기지역화폐 앱 공지도 확인하세요."),
        ("소식에 틀린 내용이 있으면 어떻게 하나요?",
         f"각 카드의 출처 링크에서 원문을 다시 확인할 수 있습니다. 잘못된 내용이나 새 소식을 알려 주시려면 {CFG.EMAIL}로 연락해 주세요."),
    ]

    body = f"""<main id="main">
  {crumb_html([("홈", base), ("새 소식", None)])}
  <section class="wrap hero hero--sub hero--tight">
    <p class="kick">새 소식 · {esc(kr_date(updated))} 기준</p>
    <h1 class="h1">경기도 31개 시·군<br><em>새 소식</em></h1>
    <p class="lede">경기도 공통 소식과 31개 시·군의 지역화폐 인센티브 변경, 시청 공지, 복지·교통·주거·안전 소식을 공식 출처와 함께 정리했습니다. {esc(kr_date(updated))} 기준 확인한 소식 <strong>{n}건</strong>입니다.</p>
    <div class="chips" aria-label="지역별 소식">{chips}</div>
    <div class="hero__cta">
      <a class="btn btn--ghost" href="{base}rss.xml">RSS 피드로 구독</a>
      <a class="btn btn--ghost" href="{base}regions/">전체 지역 허브</a>
    </div>
  </section>

  <section class="wrap sec" aria-label="최신 소식 목록">
    <div class="sec__head"><h2 class="h2">최신 소식</h2><p>최신순 · {n}건</p></div>
    <div class="news-grid">{cards}</div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">도시별 소식</h2><p>도시를 고르면 그 지역 소식만 모아 볼 수 있습니다.</p></div>
    <div class="cat-grid">{city_links}</div>
  </section>

  <section class="wrap sec">
    <div class="panel panel--accent">
      <div>
        <p class="kick">지역화폐 혜택 계산</p>
        <h2 class="h2">인센티브로 얼마 아끼는지 계산해 보세요</h2>
        <p class="body-p">31개 시·군 지역화폐의 인센티브율과 월 한도로 월·연 절약액을 바로 계산할 수 있습니다.</p>
      </div>
      <a class="btn btn--primary" href="{base}calculator/">절약 계산기</a>
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">이번 주 행사·공연·전시도 함께 보기</h2></div>
    <ul class="linklist">
      <li><a href="{base}guri/events/">구리 이번 주 행사·공연·전시 <span aria-hidden="true">→</span></a></li>
      <li><a href="{base}namyangju/events/">남양주 이번 주 행사·공연·전시 <span aria-hidden="true">→</span></a></li>
      <li><a href="{base}hanam/events/">하남 이번 주 행사·공연·전시 <span aria-hidden="true">→</span></a></li>
    </ul>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    <p class="source-note">{esc(CFG.NEWS_SOURCE_NOTE)}</p>
  </section>
</main>"""

    cfg_head_city[0] = None
    desc = fit_desc("경기도 공통 소식과 31개 시·군의 지역화폐 인센티브·한도 변경, 시청 공지, 복지·교통·주거·행사 소식을 "
                    f"공식 출처 링크와 함께 정리했습니다. {esc(kr_date(updated))} 기준 최신 소식 {n}건이며, 소식마다 개별 상세 페이지와 공유 링크가 있습니다.")
    path = "/news/"
    title = title_ok("경기도 31개 시·군 새 소식 — 지역화폐·생활 공지", "경기 31개 시·군 새 소식 — 지역화폐·공지")
    ld = [
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": "경기도 31개 시·군 새 소식",
         "url": SITE + path, "description": desc, "inLanguage": "ko", "dateModified": updated,
         "isPartOf": website_ld(),
         "mainEntity": {"@type": "ItemList", "numberOfItems": n,
                        "itemListElement": [
                            {"@type": "ListItem", "position": i + 1, "item": news_article_ld(x)}
                            for i, x in enumerate(items)]}},
        breadcrumb_ld([("홈", "/"), ("새 소식", path)]),
        faq_ld(faqs),
    ]
    (out / "news").mkdir(parents=True, exist_ok=True)
    (out / "news" / "index.html").write_text(
        page(title, desc, path, base, body, active="news", og="og-local", extra_ld=ld), encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


def build_city_news(out, slug, p, news, city_pack):
    c = p["cfg"]
    base = "../../"
    city_map = news_city_map(city_pack)
    counts = collections.Counter(x["city"] for x in news["items"])
    city_order = news_city_order(city_pack, counts)
    items = [x for x in news["items"] if x["city"] == slug]
    n = len(items)
    updated = news.get("updated") or CFG.BUILD_DATE
    cards = "".join(news_card_html(x, {slug: c}, base=base) for x in items)
    inc = next((x for x in CFG.INCENTIVES if x["slug"] == slug), None)

    faqs = []
    if inc:
        faqs.append((f"{c['currency']} 인센티브는 지금 얼마인가요?",
                     f"{inc['basis']} (확인일 {inc['verified']}, 출처: {inc['source_name']})"))
    faqs += [
        (f"{c['short']} 소식은 어디서 확인하나요?",
         f"{c['name']} 공지사항·문화재단·도서관 등 공식 누리집과 지방 언론 보도를 확인해 정리합니다. "
         "각 카드의 출처 링크에서 원문을 볼 수 있습니다."),
        ("다른 도시 소식과 절약 계산기는 어디에 있나요?",
         "전체 소식은 새 소식 허브에서, 충전 인센티브로 아끼는 금액은 절약 계산기에서 볼 수 있습니다."
         + (f" 이번 주 공연·전시 일정은 {c['short']} 행사 페이지에 정리해 두었습니다." if CFG.EVENTS.get(slug) else "")),
    ]
    ev_btn = ('<a class="btn btn--ghost" href="../events/">이번 주 행사</a>'
              if CFG.EVENTS.get(slug) else "")

    other_links = "".join(
        f'<a class="cat-card" href="{base}{s2}/news/"><span>{esc(city_map[s2]["short"])} 새 소식</span>'
        f'<b class="mono">{counts.get(s2, 0)}건</b></a>' for s2 in city_order if s2 != slug)

    body = f"""<main id="main">
  {crumb_html([("홈", base), (c['name'], base + slug + "/"), ("새 소식", None)])}
  <section class="wrap hero hero--sub hero--tight">
    <p class="kick">{esc(c['name'])} · 새 소식</p>
    <h1 class="h1">{esc(c['short'])} <em>새 소식</em></h1>
    <p class="lede">{esc(c['name'])}의 최근 소식을 공식 출처와 함께 정리했습니다. {esc(kr_date(updated))} 기준 {n}건이며, 지역화폐 인센티브와 시청 공지를 확인되는 대로 더합니다.</p>
    <div class="hero__cta">
      <a class="btn btn--ghost" href="{base}news/">전체 새 소식</a>
      <a class="btn btn--ghost" href="{base}{slug}/rss.xml">{esc(c['short'])} 소식 RSS</a>
      <a class="btn btn--ghost" href="{base}calculator/">절약 계산기</a>
      <a class="btn btn--ghost" href="../gift-card/">가맹점 지도</a>
      {ev_btn}
    </div>
  </section>

  <section class="wrap sec" aria-label="{esc(c['short'])} 최신 소식">
    <div class="sec__head"><h2 class="h2">{esc(c['short'])} 최신 소식</h2><p>최신순 · {n}건</p></div>
    <div class="news-grid">{cards or '<p class="body-p">등록된 소식이 아직 없습니다.</p>'}</div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 도시 소식</h2><a class="sec__more" href="{base}news/">전체 새 소식 →</a></div>
    <div class="cat-grid">{other_links}</div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    <p class="source-note">{esc(CFG.NEWS_SOURCE_NOTE)}</p>
  </section>
</main>"""

    cfg_head_city[0] = c["name"]
    desc = fit_desc(f"{c['name']}의 최신 소식 {n}건을 공식 출처와 함께 정리했습니다. "
                    f"{c['currency']} 인센티브·월 한도와 시청 공지, 교통·안전 소식을 {esc(kr_date(updated))} 기준으로 확인했습니다.")
    path = f"/{slug}/news/"
    title = title_ok(f"{c['short']} 새 소식 — {c['currency']} 인센티브·시청 공지", f"{c['short']} 새 소식 — {c['currency']} 공지")
    ld = [
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{c['short']} 새 소식",
         "url": SITE + path, "description": desc, "inLanguage": "ko", "dateModified": updated,
         "isPartOf": website_ld(),
         "mainEntity": {"@type": "ItemList", "numberOfItems": n,
                        "itemListElement": [
                            {"@type": "ListItem", "position": i + 1, "item": news_article_ld(x)}
                            for i, x in enumerate(items)]}},
        breadcrumb_ld([("홈", "/"), (c["name"], f"/{slug}/"), ("새 소식", path)]),
        faq_ld(faqs),
    ]
    (out / slug / "news").mkdir(parents=True, exist_ok=True)
    (out / slug / "news" / "index.html").write_text(
        page(title, desc, path, base, body, active="news", og=f"og-{slug}", extra_ld=ld), encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


def build_extra_news(out, slug, c, news, city_pack):
    """소식 전용 가상 지역(경기도 공통) 목록 /gyeonggi/news/ — 도시 허브가 없는 지역용."""
    base = "../../"
    city_map = news_city_map(city_pack)
    counts = collections.Counter(x["city"] for x in news["items"])
    city_order = news_city_order(city_pack, counts)
    items = [x for x in news["items"] if x["city"] == slug]
    n = len(items)
    updated = news.get("updated") or CFG.BUILD_DATE
    cards = "".join(news_card_html(x, {slug: c}, base=base) for x in items)
    other_links = "".join(
        f'<a class="cat-card" href="{base}{s2}/news/"><span>{esc(city_map[s2]["short"])} 새 소식</span>'
        f'<b class="mono">{counts.get(s2, 0)}건</b></a>' for s2 in city_order if s2 != slug)

    faqs = [
        ("경기도 공통 소식은 어떤 내용인가요?",
         "경기도청 보도자료와 경기지역화폐(경기도시장상권진흥원) 안내처럼 특정 시·군 하나가 아니라 31개 시·군에 함께 적용되는 소식을 모았습니다. "
         "각 카드의 출처 링크에서 원문을 확인할 수 있습니다."),
        ("내 시·군 소식만 따로 볼 수 있나요?",
         "아래 도시별 소식에서 31개 시·군 중 원하는 지역을 고르면 그 지역 소식만 모아 볼 수 있습니다."),
    ]

    body = f"""<main id="main">
  {crumb_html([("홈", base), ("새 소식", base + "news/"), ("경기도 공통 소식", None)])}
  <section class="wrap hero hero--sub hero--tight">
    <p class="kick">{esc(c['name'])} · 새 소식 · {esc(kr_date(updated))} 기준</p>
    <h1 class="h1">경기도 공통<br><em>새 소식</em></h1>
    <p class="lede">경기도청과 경기지역화폐가 31개 시·군에 함께 알린 소식을 공식 출처와 함께 정리했습니다. {esc(kr_date(updated))} 기준 {n}건입니다.</p>
    <div class="hero__cta">
      <a class="btn btn--ghost" href="{base}news/">전체 새 소식</a>
      <a class="btn btn--ghost" href="{base}regions/">경기 31개 시·군 지역 허브</a>
      <a class="btn btn--ghost" href="{base}calculator/">절약 계산기</a>
    </div>
  </section>

  <section class="wrap sec" aria-label="경기도 공통 최신 소식">
    <div class="sec__head"><h2 class="h2">경기도 공통 최신 소식</h2><p>최신순 · {n}건</p></div>
    <div class="news-grid">{cards or '<p class="body-p">등록된 소식이 아직 없습니다.</p>'}</div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">도시별 소식</h2><a class="sec__more" href="{base}news/">전체 새 소식 →</a></div>
    <div class="cat-grid">{other_links}</div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    <p class="source-note">{esc(CFG.NEWS_SOURCE_NOTE)}</p>
  </section>
</main>"""

    cfg_head_city[0] = c["name"]
    desc = fit_desc(f"경기도청과 경기지역화폐가 31개 시·군에 함께 알린 공통 소식 {n}건을 공식 출처와 함께 정리했습니다. "
                    f"{esc(kr_date(updated))} 기준 경기지역화폐 약관·복지·주거 소식을 확인했습니다.")
    path = f"/{slug}/news/"
    title = title_ok("경기도 공통 새 소식 — 경기지역화폐·복지·주거 공지", "경기도 공통 새 소식 — 경기도 공지")
    ld = [
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": "경기도 공통 새 소식",
         "url": SITE + path, "description": desc, "inLanguage": "ko", "dateModified": updated,
         "isPartOf": website_ld(),
         "mainEntity": {"@type": "ItemList", "numberOfItems": n,
                        "itemListElement": [
                            {"@type": "ListItem", "position": i + 1, "item": news_article_ld(x)}
                            for i, x in enumerate(items)]}},
        breadcrumb_ld([("홈", "/"), ("새 소식", "/news/"), ("경기도 공통 새 소식", path)]),
        faq_ld(faqs),
    ]
    (out / slug / "news").mkdir(parents=True, exist_ok=True)
    (out / slug / "news" / "index.html").write_text(
        page(title, desc, path, base, body, active="news", og="og-local", extra_ld=ld), encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


def news_detail_title(n):
    suffix = f" | {BRAND}"
    core = n["title"]
    for cand in (f"{core}{suffix}", core):
        if len(esc(cand)) <= 60:
            return cand
    while core and len(esc(core)) > 60:
        core = core[:-1]
    core = core.rstrip()
    while core and len(esc(core + "…")) > 60:
        core = core[:-1].rstrip()
    return core + "…"


def build_news_detail(out, n, city_pack, news):
    """소식 개별 상세 페이지 /{city}/news/{id}/ — 개별 OG 태그와 공유 버튼."""
    slug = n["city"]
    c = news_city_cfg(slug, city_pack)
    is_extra = bool(c.get("_extra_news"))
    base = "../../../"
    path = news_detail_path(n)
    title = news_detail_title(n)
    desc = fit_desc(n["summary"])
    others = [x for x in news["items"] if x["city"] == slug and x["id"] != n["id"]]
    extra = [x for x in news["items"] if x["city"] != slug]
    related = (others + extra)[:3]

    src_html = (f'<a href="{esc(n["source_url"])}" rel="noopener" target="_blank">{esc(n["source_name"])} '
                f'<span aria-hidden="true">↗</span></a>')
    if n.get("source_url2"):
        src_html += (f'<a href="{esc(n["source_url2"])}" rel="noopener" target="_blank">{esc(n["source_name2"])} '
                     f'<span aria-hidden="true">↗</span></a>')
    period_row = f'<dt>기간</dt><dd>{esc(n["period"])}</dd>' if n.get("period") else ""

    rel_items = []
    for r in related:
        rc = news_city_cfg(r["city"], city_pack)
        rel_items.append(
            f'<li><span class="badge badge--city">{esc(rc["short"])}</span>'
            f'<a href="{base}{r["city"]}/news/{r["id"]}/">{esc(r["title"])}</a>'
            f'<time class="mono" datetime="{esc(r["date"])}">{esc(md(r["date"]))}</time></li>')
    related_html = ('<div class="panel"><h3>이어서 볼 소식</h3><ul class="news-mini news-mini--detail">'
                    + "".join(rel_items) + '</ul></div>') if rel_items else ""

    if is_extra:
        hero_place = f'<a class="btn btn--ghost" href="{base}regions/">경기 31개 시·군 지역 허브</a>'
        side_place = (f'          <li><a href="{base}regions/">경기 31개 시·군 지역 허브 <span aria-hidden="true">→</span></a></li>\n')
    else:
        hero_place = f'<a class="btn btn--ghost" href="{base}{slug}/gift-card/">{esc(c["currency"])} 가맹점 지도</a>'
        side_place = (f'          <li><a href="{base}{slug}/">{esc(c["name"])} {esc(c["currency"])} 지역 안내 <span aria-hidden="true">→</span></a></li>\n'
                      f'          <li><a href="{base}{slug}/gift-card/">{esc(c["short"])} 가맹점 지도에서 찾기 <span aria-hidden="true">→</span></a></li>\n')

    body = f"""<main id="main">
  {crumb_html([("홈", base), ("새 소식", base + "news/"), (c["short"] + " 새 소식", base + slug + "/news/"), (n["title"], None)])}
  <section class="wrap hero hero--sub hero--tight">
    <p class="kick">{esc(c["name"])} · {esc(n["category"])} · {esc(kr_date(n["date"]))}</p>
    <h1 class="h1">{esc(n["title"])}</h1>
    <p class="lede">{esc(n["summary"])}</p>
    <div class="hero__cta">
      <button type="button" class="btn btn--primary share-btn" data-share-url="{SITE}{esc(path)}" data-share-title="{esc(n['title'])}">링크 공유하기</button>
      <a class="btn btn--ghost" href="{esc(n['source_url'])}" rel="noopener" target="_blank">원문 출처 보기 <span aria-hidden="true">↗</span></a>
      <a class="btn btn--ghost" href="{base}{slug}/news/"> {esc(c["short"])} 소식 목록</a>
      {hero_place}
    </div>
    <ul class="hero__meta">
      <li><b class="mono">{esc(n["date"])}</b><span>소식 날짜</span></li>
      <li><b class="mono">{esc(n["verified"])}</b><span>확인일</span></li>
      <li><b>{esc(n["category"])}</b><span>분류</span></li>
      <li><b>{esc(c["short"])}</b><span>지역</span></li>
    </ul>
  </section>

  <section class="wrap sec">
    <div class="info-grid">
      <article class="panel">
        <h2 class="h2">소식 요약</h2>
        <p class="body-p">{esc(n["summary"])}</p>
        <h3 class="h3 news-detail-sub">확인한 내용</h3>
        <dl class="news-meta news-meta--detail">
          {period_row}
          <dt>출처</dt><dd class="news-src">{src_html}</dd>
          <dt>확인일</dt><dd>{esc(n["verified"])}</dd>
        </dl>
        <p class="source-note">이 소식은 {esc(n["source_name"])}의 내용을 {esc(kr_date(n["verified"]))}에 확인해 정리했습니다. 혜택·일정·운영 시간은 바뀔 수 있으니 이용 전에 원문과 공식 안내를 다시 확인하세요.</p>
        <div class="news-detail-actions">
          <button type="button" class="btn btn--ghost share-btn" data-share-url="{SITE}{esc(path)}" data-share-title="{esc(n['title'])}">이 소식 링크 공유하기</button>
          <a class="btn btn--ghost" href="{esc(n['source_url'])}" rel="noopener" target="_blank">원문 확인하기 <span aria-hidden="true">↗</span></a>
        </div>
      </article>
      <div class="panel">
        <h3>{esc(c["short"])} 돌아가기</h3>
        <ul class="linklist">
          <li><a href="{base}{slug}/news/">{esc(c["short"])} 새 소식 전체 보기 <span aria-hidden="true">→</span></a></li>
          <li><a href="{base}news/">퀵툴즈 로컬 새 소식 허브 <span aria-hidden="true">→</span></a></li>
{side_place}          <li><a href="{base}calculator/">{esc(c["currency"])} 절약 계산기 <span aria-hidden="true">→</span></a></li>
          <li><a href="{base}regions/">경기 31개 시·군 전체 지역 허브 <span aria-hidden="true">→</span></a></li>
        </ul>
        <p class="source-note">링크를 카카오톡·문자로 보내면 이 소식만 미리보기 카드로 열립니다.</p>
      </div>
    </div>
  </section>

  <section class="wrap sec">
    {related_html}
  </section>
</main>"""

    cfg_head_city[0] = c["name"]
    ld = [
        {"@context": "https://schema.org", "@type": "NewsArticle",
         "headline": n["title"], "description": desc,
         "datePublished": n["date"], "dateModified": n.get("verified") or n["date"],
         "url": SITE + path, "mainEntityOfPage": SITE + path,
         "articleSection": n["category"], "inLanguage": "ko",
         "author": org_ref(),
         "publisher": org_ref(),
         "image": f"{SITE}/assets/og/og-local.png" if is_extra else f"{SITE}/assets/og/og-{slug}.png",
         "speakable": {"@type": "SpeakableSpecification",
                       "cssSelector": ["h1", ".hero .lede"]},
         "isBasedOn": n["source_url"]},
        breadcrumb_ld([("홈", "/"), ("새 소식", "/news/"), (c["short"] + " 새 소식", f"/{slug}/news/"),
                       (n["title"], path)]),
    ]
    d = out / slug / "news" / n["id"]
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(
        page(title, desc, path, base, body, active="news", og=("og-local" if is_extra else f"og-{slug}"),
             extra_ld=ld, og_title=n["title"], og_type="article"), encoding="utf-8")
    return {"title": title, "desc": desc, "path": path, "date": n["date"]}


def build_calculator(out):
    base = "../"
    presets = [{"slug": x["slug"], "name": x["name"], "rate": x["rate"], "limit": x["limit"],
                "basis": x["basis"], "verified": x["verified"],
                "source_name": x["source_name"], "source_url": x["source_url"]}
               for x in CFG.INCENTIVES]
    preset_opts = "".join(
        f'<option value="{esc(x["slug"])}">{esc(x["name"])} · {esc(CFG.CITY_BY_SLUG[x["city"]]["short"])}</option>'
        for x in CFG.INCENTIVES)
    first = CFG.INCENTIVES[0]
    preset_cards = []
    for x in CFG.INCENTIVES:
        cshort = CFG.CITY_BY_SLUG[x["city"]]["short"]
        preset_cards.append(f'''<article class="event-card" id="preset-{esc(x["slug"])}">
        <div class="event-card__top"><span class="badge badge--cat">{esc(cshort)} · {esc(x["name"])}</span><span class="event-date mono">확인일 {esc(x["verified"])}</span></div>
        <h3>{esc(x["name"])} — {x["rate"]:g}% · 월 {comma(x["limit"])}원 한도</h3>
        <p class="event-note">{esc(x["basis"])}</p>
        <p class="event-src"><a href="{esc(x["source_url"])}" rel="noopener" target="_blank">출처: {esc(x["source_name"])} <span aria-hidden="true">↗</span></a></p>
      </article>''')

    faqs = [
        ("계산기에 나오는 인센티브율과 한도는 어디서 확인한 값인가요?",
         "2026년 12월 24일 기준으로 경기지역화폐 포털의 「인센티브 현황」(2026년 12월)과 각 시청 공식 안내를 확인해 31개 시·군 값을 넣었습니다. "
         "수원페이는 2027년 1월 개편안(수원시 보도자료 2026-12-28)을 먼저 반영해 10%·월 30만 원으로 넣었습니다. "
         "예를 들어 구리사랑카드는 8%·월 50만 원, 용인와이페이는 10%·월 30만 원, 성남사랑상품권은 8%·월 30만 원, 고양페이는 8%·월 40만 원입니다. "
         "예산이나 정책에 따라 달라지므로 계산기의 숫자를 직접 고쳐 볼 수 있고, 충전 전에 경기지역화폐 앱 공지를 확인하세요."),
        ("월 충전 한도를 넘겨 충전하면 어떻게 되나요?",
         "한도를 넘는 금액에는 인센티브가 붙지 않습니다. 그래서 한도를 넘겨 충전하면 실제로 아끼는 비율을 뜻하는 체감 할인율이 내려갑니다. "
         "계산기에서 충전액을 바꾸면 체감 할인율이 바로 바뀌는 것을 볼 수 있습니다."),
        ("충전한 돈을 다 쓰지 못하면 절약액은 얼마인가요?",
         "사용 비중을 100%보다 낮추면 그만큼 실제로 쓴 몫의 절약액만 계산합니다. 쓰지 않고 남긴 금액은 사라지지 않고 잔액으로 남아 다음 달에 이어 쓸 수 있습니다."),
        ("할인형과 추가형은 계산이 다른가요?",
         "성남사랑상품권·시흥화폐 시루·김포페이·의왕사랑상품권·하머니처럼 할인된 가격에 상품권을 사는 할인형과, 충전하면 비율만큼 더해 주는 추가형은 "
         "절약액 계산식이 같습니다(금액 × 비율). 다만 지급 시점과 사용 방법이 다를 수 있으니 각 시청 안내를 확인하세요."),
        ("소득공제도 함께 받을 수 있나요?",
         "카드형 지역화폐는 결제액에 대해 연말정산 소득공제 30%를 받을 수 있습니다. 앱에서 미리 신청해야 하고, "
         "신청 전 결제분은 소급 적용되지 않습니다. 카드·체크카드 공제와 비교하려면 퀵툴즈의 연말정산 신용카드·체크카드 소득공제 계산기를 함께 써 보세요."),
        ("계산 결과가 실제와 다를 수 있나요?",
         "이 계산기는 참고용입니다. 인센티브율·월 한도·예산은 달마다 바뀌고, 예산이 소진되면 조기에 종료될 수 있습니다. "
         "또 남양주 특별할인가맹점처럼 매장 할인이 따로 붙는 경우와 임시 캐시백 이벤트는 이 계산에 넣지 않았습니다."),
    ]

    body = f"""<main id="main">
  {crumb_html([("홈", base), ("절약 계산기", None)])}
  <section class="wrap hero hero--sub hero--tight">
    <p class="kick">경기 31개 시·군 지역화폐 절약 계산기</p>
    <h1 class="h1">경기 31개 시·군<br><em>지역화폐</em> 절약 계산기</h1>
    <p class="lede">월 충전액과 사용 비중을 넣으면 충전 인센티브로 한 달에, 1년에 얼마를 아끼는지 바로 계산합니다. 2026년 12월 경기지역화폐 인센티브 현황으로 확인한 31개 시·군의 인센티브율과 월 한도를 프리셋으로 넣었고, 숫자는 직접 고쳐 쓸 수 있습니다.</p>
  </section>

  <section class="wrap sec">
    <div class="calc-grid">
      <form class="calc-form panel" id="calc-form" onsubmit="return false">
        <h2 class="h2">충전 계획 입력</h2>
        <div class="calc-field">
          <label for="calc-preset">지역화폐 (시·군)</label>
          <select id="calc-preset">{preset_opts}</select>
        </div>
        <div class="calc-row">
          <div class="calc-field">
            <label for="calc-rate">인센티브율 (%)</label>
            <input id="calc-rate" type="number" inputmode="decimal" min="0" max="100" step="0.1" value="{first['rate']:g}">
          </div>
          <div class="calc-field">
            <label for="calc-limit">월 충전 한도 (원)</label>
            <input id="calc-limit" type="number" inputmode="numeric" min="0" step="10000" value="{first['limit']}">
          </div>
        </div>
        <div class="calc-row">
          <div class="calc-field">
            <label for="calc-charge">월 충전액 (원)</label>
            <input id="calc-charge" type="number" inputmode="numeric" min="0" step="10000" value="{first['limit']}">
          </div>
          <div class="calc-field">
            <label for="calc-share">사용 비중 (%)</label>
            <input id="calc-share" type="number" inputmode="decimal" min="0" max="100" step="1" value="100">
          </div>
        </div>
        <p class="calc-hint" id="calc-preset-basis">{esc(first['basis'])}</p>
      </form>

      <div class="calc-result panel" aria-live="polite">
        <h2 class="h2">계산 결과</h2>
        <dl class="calc-out">
          <div><dt>월 절약액</dt><dd><b class="mono" id="calc-month">40,000원</b><span>한 달 기준</span></dd></div>
          <div><dt>연 절약액</dt><dd><b class="mono" id="calc-year">480,000원</b><span>12개월 기준</span></dd></div>
          <div><dt>체감 할인율</dt><dd><b class="mono" id="calc-eff">8.0%</b><span>실제로 쓴 금액 대비 절약 비율</span></dd></div>
        </dl>
        <p class="calc-note" id="calc-note"></p>
      </div>
    </div>
    <p class="source-note">계산식: 월 절약액 = min(월 충전액, 월 충전 한도) × 인센티브율 × 사용 비중, 연 절약액 = 월 절약액 × 12, 체감 할인율 = 월 절약액 ÷ (월 충전액 × 사용 비중). 남양주 특별할인가맹점의 매장 할인, 임시 캐시백 이벤트, 카드 소득공제는 계산에 넣지 않았습니다.</p>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">31개 시·군 인센티브 기준 (2026년 12월)</h2><p>출처: <a href="{esc(CFG.GMONE_INCENTIVE)}" rel="noopener" target="_blank">경기지역화폐 인센티브 현황 ↗</a> · 달마다·예산에 따라 바뀔 수 있습니다.</p></div>
    <div class="event-grid event-grid--presets">{''.join(preset_cards)}</div>
  </section>

  <section class="wrap sec">
    <div class="panel panel--accent">
      <div>
        <p class="kick">퀵툴즈 본진 생활 계산기</p>
        <h2 class="h2">카드 소득공제까지 함께 확인하세요</h2>
        <p class="body-p">지역화폐 결제액은 연말정산 소득공제 30% 대상입니다(앱에서 신청 필요). <a href="https://quicktool.kr/20-card-deduction-calc/" rel="noopener">연말정산 신용카드·체크카드 소득공제 계산기</a>에서 총급여 25% 문턱과 추가공제까지 한 번에 계산해 보세요.</p>
      </div>
      <a class="btn btn--primary" href="https://quicktool.kr/20-card-deduction-calc/" rel="noopener">소득공제 계산기 <span aria-hidden="true">↗</span></a>
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
  </section>
</main>"""

    cfg_head_city[0] = None
    desc = fit_desc("경기도 31개 시·군 지역화폐의 충전 인센티브율과 월 한도로 월·연 절약액과 체감 할인율을 계산합니다. "
                    "2026년 12월 경기지역화폐 인센티브 현황 기준, 숫자는 직접 수정할 수 있습니다.")
    path = "/calculator/"
    title = title_ok("지역화폐 인센티브 절약 계산기 — 경기 31개 시·군")
    ld = [
        {"@context": "https://schema.org", "@type": "WebApplication",
         "name": "경기 31개 시·군 지역화폐 인센티브 절약 계산기", "url": SITE + path, "description": desc,
         "applicationCategory": "FinanceApplication", "operatingSystem": "All", "inLanguage": "ko",
         "dateModified": CFG.BUILD_DATE, "isPartOf": website_ld(),
         "author": org_ref(), "publisher": org_ref(),
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}},
        breadcrumb_ld([("홈", "/"), ("절약 계산기", path)]),
        faq_ld(faqs),
    ]
    body += (f'\n<script>window.__CALC_PRESETS__={json.dumps(presets, ensure_ascii=False)};'
             f'</script>\n<script src="{base}assets/js/calculator.js" defer></script>')
    (out / "calculator").mkdir(parents=True, exist_ok=True)
    (out / "calculator" / "index.html").write_text(
        page(title, desc, path, base, body, active="calculator", og="og-local", extra_ld=ld), encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


def build_404(out):
    base = "/local/"
    body = f"""<main id="main">
  <section class="wrap hero">
    <p class="kick">404</p>
    <h1 class="h1">페이지를 찾을 수 없어요</h1>
    <p class="lede">주소가 바뀌었거나 없어진 페이지입니다. 아래에서 지역을 다시 골라 주세요.</p>
    <div class="hero__cta">
      <a class="btn btn--primary" href="/local/">퀵툴즈 로컬 홈</a>
      <a class="btn btn--ghost" href="/local/regions/">전체 지역 허브 (31개 시·군)</a>
      <a class="btn btn--ghost" href="/local/guri/gift-card/">구리 가맹점 지도</a>
      <a class="btn btn--ghost" href="/local/suwon/gift-card/">수원 가맹점 지도</a>
      <a class="btn btn--ghost" href="/local/calculator/">절약 계산기</a>
    </div>
  </section>
</main>"""
    html_doc = page(f"페이지를 찾을 수 없습니다 | {BRAND}", "요청한 페이지를 찾을 수 없습니다.", "/404.html", base, body, extra_ld=None)
    (out / "404.html").write_text(html_doc, encoding="utf-8")


def build_privacy(out):
    """개인정보 처리방침 /privacy/ — 브라우저 로컬 저장·위치 미전송·공공데이터 출처·오류 제보."""
    base = "../"
    path = "/privacy/"
    ds = CFG.DATA_SOURCE
    fs_data = esc(kr_date(ds["data_date"]))
    body = f"""<main id="main">
  {crumb_html([("홈", base), ("개인정보 처리방침", None)])}
  <section class="wrap hero hero--sub hero--tight">
    <p class="kick">개인정보 처리방침 · 시행일 {esc(kr_date(CFG.BUILD_DATE))}</p>
    <h1 class="h1">개인정보 <em>처리방침</em></h1>
    <p class="lede">퀵툴즈 로컬(quicktool.kr/local, 이하 ‘사이트’)이 어떤 정보를 처리하고, 어떤 정보를 처리하지 않는지 밝힙니다.
      요지는 셋입니다. <strong>회원가입·로그인이 없고, 단골 즐겨찾기는 이 브라우저에만 저장되며, 위치는 거리 계산에만 쓰고 서버로 보내지 않습니다.</strong></p>
  </section>

  <section class="wrap sec">
    <div class="policy">
      <article class="panel" id="favorites">
        <p class="kick">01</p>
        <h2 class="h2">브라우저에만 저장하는 정보 — 단골 즐겨찾기</h2>
        <p class="body-p">가게 오른쪽의 ☆를 누르면 그 가게가 ‘단골’로 저장됩니다. 이 목록은 방문자의 브라우저 저장소(localStorage, 키 이름 <code>qlocal.favs.v1</code>)에만 남고, 사이트 운영자나 다른 기기로 보내지 않습니다.</p>
        <ul class="bullets">
          <li>저장되는 내용: 가게를 구분하는 데 필요한 가게 이름·주소·동네와 공유용 ID</li>
          <li>브라우저의 사이트 데이터를 지우거나 [☆ 내 단골]에서 저장을 해제하면 바로 사라집니다.</li>
          <li>운영자는 이 목록을 볼 수 없고, 보관하는 사본도 없습니다.</li>
        </ul>
      </article>

      <article class="panel" id="location">
        <p class="kick">02</p>
        <h2 class="h2">위치정보 — 거리 계산에만 쓰고 보내지 않습니다</h2>
        <p class="body-p">가맹점 지도에서 [내 주변 거리순]을 누르면 브라우저가 현재 위치를 묻습니다. 동의한 경우에만 기기의 위치를 받아, 브라우저 안에서 각 가게까지의 거리를 계산해 가까운 순으로 정렬합니다.</p>
        <ul class="bullets">
          <li>위치 좌표는 사이트 서버나 외부 서비스로 전송·저장하지 않습니다.</li>
          <li>권한을 거부하거나 위치 기능을 지원하지 않아도 동네·업종 선택으로 똑같이 찾아볼 수 있습니다.</li>
          <li>위치 권한은 브라우저·기기 설정에서 언제든 끌 수 있습니다.</li>
        </ul>
      </article>

      <article class="panel" id="logs">
        <p class="kick">03</p>
        <h2 class="h2">자동으로 남는 접속 기록과 방문 통계</h2>
        <p class="body-p">이 사이트는 GitHub Pages로 제공됩니다. 페이지를 요청하는 과정에서 호스팅 사업자(GitHub, Inc.)가 접속 IP, 브라우저 종류, 요청 시각 같은 일반적인 접속 기록을 처리할 수 있습니다. 운영자가 따로 수집·보관하는 정보가 아니며 GitHub의 개인정보 처리 기준을 따릅니다.</p>
        <p class="body-p">운영자는 사이트 이용 현황을 파악하기 위해 Google 애널리틱스 4(GA4, 측정 ID <code>G-DX16824PQH</code>)로 익명 방문 통계를 수집합니다. GA4는 쿠키를 이용해 방문 페이지, 머문 시간, 기기·브라우저 종류, 대략적인 지역, 유입 경로, 사이트 안에서 누른 버튼과 이동한 페이지 같은 이용 정보를 수집하며, 이 정보는 Google LLC의 서버에서 처리될 수 있습니다(Google 개인정보처리방침: <a href="https://policies.google.com/privacy" rel="noopener" target="_blank">policies.google.com/privacy ↗</a>).</p>
        <ul class="bullets">
          <li><strong>위치·단골·검색어 원문은 통계로도 보내지 않습니다.</strong> 위치 좌표, 단골 목록, 검색창에 입력한 글자 원문은 GA4로 전송하지 않으며, 검색은 글자 수 구간만 기록합니다.</li>
          <li>운영자는 위 방문 통계 외에 방문자별 사용 기록을 모으는 분석 도구를 두지 않습니다. 단골 저장에 쓰는 브라우저 저장소(localStorage)도 서버로 전송되지 않습니다.</li>
          <li>회원가입·로그인 절차가 없어 이름·전화번호·이메일 주소를 받지 않습니다.</li>
        </ul>
        <p class="body-p"><strong>쿠키 차단 방법:</strong> 브라우저 설정에서 쿠키를 차단하거나 삭제하면 GA4 통계 수집을 막을 수 있고, Google 애널리틱스 차단 브라우저 부가기능(<a href="https://tools.google.com/dlpage/gaoptout" rel="noopener" target="_blank">tools.google.com/dlpage/gaoptout ↗</a>)을 설치해도 됩니다. 쿠키를 막아도 가맹점 지도·계산기 등 모든 기능은 그대로 동작합니다.</p>
      </article>

      <article class="panel" id="data">
        <p class="kick">04</p>
        <h2 class="h2">가맹점 정보와 공공데이터 출처</h2>
        <p class="body-p">사이트의 가맹점 목록은 경기도 공공데이터 포털 경기데이터드림의 「지역화폐 가맹점 현황」(데이터 기준일 {fs_data})을 정리한 참고 자료입니다. 휴업·폐업 업소와 휴폐업 상태가 확인되지 않은 업소는 빼고 계속사업자로 확인된 가맹점만 실었습니다.</p>
        <ul class="bullets">
          <li>공공데이터 이용 허락: {esc(ds['license'])}</li>
          <li>가맹점은 수시로 달라지므로 결제 전에 매장이나 경기지역화폐 앱에서 한 번 더 확인해야 합니다.</li>
          <li>공공데이터에 전화번호·영업시간 항목이 없어 사이트에서 제공하지 않습니다.</li>
        </ul>
        <p class="source-note">출처: <a href="{esc(ds['page_url'])}" rel="noopener" target="_blank">경기데이터드림 지역화폐 가맹점 현황 <span aria-hidden="true">↗</span></a> · 파일 {esc(ds['file'])}</p>
      </article>

      <article class="panel" id="contact">
        <p class="kick">05</p>
        <h2 class="h2">오류 제보·문의</h2>
        <p class="body-p">가맹점 정보가 실제와 다른 경우나 새로 알려 주실 가게가 있으면 아래 이메일로 보내 주세요. [오류·신규 가맹점 제보하기]를 누르면 방문자의 메일 앱이 열리고, 사이트가 메일을 대신 보내지는 않습니다.</p>
        <ul class="kv">
          <li><b>운영</b><span>{esc(BRAND)} (QuickTools Local)</span></li>
          <li><b>이메일</b><span><a href="mailto:{esc(CFG.EMAIL)}">{esc(CFG.EMAIL)}</a></span></li>
          <li><b>같은 팀</b><span><a href="{CFG.MAIN_SITE}" rel="noopener">퀵툴즈 quicktool.kr <span aria-hidden="true">↗</span></a> · <a href="https://quicktool.kr/privacy.html" rel="noopener">퀵툴즈 개인정보 처리방침 <span aria-hidden="true">↗</span></a></span></li>
        </ul>
        <p class="body-p">보내 주신 내용은 가맹점 오류 확인·정정 목적으로만 사용하고, 그 밖의 용도로 쓰지 않습니다.</p>
      </article>

      <article class="panel" id="changes">
        <p class="kick">06</p>
        <h2 class="h2">방침 변경</h2>
        <p class="body-p">이 방침이 바뀌면 이 페이지에 개정일과 함께 게시합니다. 시행일 {esc(kr_date(CFG.BUILD_DATE))} · 최종 개정 {esc(kr_date(CFG.BUILD_DATE))}.</p>
        <ul class="linklist">
          <li><a href="{base}regions/">경기 31개 시·군 전체 지역 허브 <span aria-hidden="true">→</span></a></li>
          <li><a href="{base}calculator/">지역화폐 인센티브 절약 계산기 <span aria-hidden="true">→</span></a></li>
          <li><a href="{base}news/">새 소식 <span aria-hidden="true">→</span></a></li>
        </ul>
      </article>
    </div>
  </section>
</main>"""

    cfg_head_city[0] = None
    desc = fit_desc("퀵툴즈 로컬 개인정보 처리방침. 단골 즐겨찾기는 브라우저에만 저장하고 위치는 보내지 않으며, "
                    "가맹점 정보 출처와 방문 통계(GA4)·쿠키 차단 방법을 밝힙니다.")
    title = title_ok("개인정보 처리방침 — 단골·위치·공공데이터 안내")
    ld = [
        {"@context": "https://schema.org", "@type": "WebPage", "@id": SITE + path + "#webpage",
         "url": SITE + path, "name": title, "description": desc, "inLanguage": "ko",
         "datePublished": CFG.BUILD_DATE, "dateModified": CFG.BUILD_DATE,
         "isPartOf": website_ld(), "mainEntity": org_ref()},
        breadcrumb_ld([("홈", "/"), ("개인정보 처리방침", path)]),
    ]
    (out / "privacy").mkdir(parents=True, exist_ok=True)
    (out / "privacy" / "index.html").write_text(
        page(title, desc, path, base, body, active=None, og="og-local", extra_ld=ld), encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


# ────────────────────────────────────────────────────────────── 생활 공공데이터 6종 (2026-12-24)


def pd_load():
    """data/public/summary.json · sources.json · 섹션별 도시 JSON을 메모리에 올린다."""
    global PUBLIC_SUMMARY, PUBLIC_SOURCES
    base = REPO / "data" / "public"
    PUBLIC_SUMMARY = json.loads((base / "summary.json").read_text(encoding="utf-8"))
    PUBLIC_SOURCES = json.loads((base / "sources.json").read_text(encoding="utf-8"))
    PUBLIC_DATA.clear()
    for p in PUBLIC:
        PUBLIC_DATA[p["key"]] = {}
        for c in CFG.CITIES:
            f = base / p["key"] / f"{c['slug']}.json"
            PUBLIC_DATA[p["key"]][c["slug"]] = (
                json.loads(f.read_text(encoding="utf-8")) if f.exists() else None)


def pd_won(v):
    if v is None or v == "":
        return ""
    try:
        return f"{int(round(float(v))):,}원"
    except (TypeError, ValueError):
        return str(v)


def pd_int(v):
    if v is None or v == "":
        return ""
    try:
        x = float(v)
        return f"{int(x):,}" if x == int(x) else str(v)
    except (TypeError, ValueError):
        return str(v)


def pd_count(v):
    if v is None:
        return "0"
    try:
        x = float(v)
        return f"{int(x):,}" if x == int(x) else f"{x:,}"
    except (TypeError, ValueError):
        return str(v)


def pd_hours(sp, none_txt=""):
    if not sp:
        return none_txt
    if sp[0] == "24시간":
        return "24시간"
    return f"{sp[0]}~{sp[1]}"


def pd_src(key, basis=None, extra=""):
    """데이터 기준일 · 출처(기관명·데이터셋명·링크) · 라이선스 한 줄."""
    s = PUBLIC_SOURCES[key]
    b = basis or s["basis"]
    tail = f" · {extra}" if extra else ""
    return (f'<p class="source-note pd-src">데이터 기준일 {esc(b)} · 출처: {esc(s["provider"])} '
            f'「{esc(s["dataset"])}」 <a href="{esc(s["url"])}" rel="noopener">원문 보기 '
            f'<span aria-hidden="true">↗</span></a> · 라이선스: {esc(s["license"])}{tail}</p>')


def pd_rel_date(d):
    """기준일을 YYYY-MM-DD 그대로 — 없으면 '기준일 미상'."""
    return d or "기준일 미상"


def pd_with_leaflet(doc, base):
    """Leaflet CSS를 head에 끼워 넣는다(지도 있는 페이지 전용)."""
    return doc.replace(
        f'<link rel="stylesheet" href="{base}assets/css/local.css">',
        f'<link rel="stylesheet" href="{base}assets/vendor/leaflet/leaflet.css">\n'
        f'<link rel="stylesheet" href="{base}assets/vendor/leaflet/MarkerCluster.css">\n'
        f'<link rel="stylesheet" href="{base}assets/vendor/leaflet/MarkerCluster.Default.css">\n'
        f'<link rel="stylesheet" href="{base}assets/css/local.css">')


def pd_leaflet_scripts(base):
    return (f'\n<script src="{base}assets/vendor/leaflet/leaflet.js" defer></script>'
            f'\n<script src="{base}assets/vendor/leaflet/leaflet.markercluster.js" defer></script>'
            f'\n<script src="{base}assets/js/public-data.js" defer></script>')


def pd_map_html(key, slug, base, center, zoom, label):
    cx = f"{center[0]},{center[1]}"
    return (f'<div class="map-box pd-map-box">'
            f'<div class="pd-map" data-pd-map data-kind="{key}" '
            f'data-src="{base}data/public/{key}/{slug}.json" '
            f'data-center="{cx}" data-zoom="{zoom}" aria-label="{esc(label)}"></div>'
            f'<div class="pd-map-msg" hidden></div></div>')


def pd_tools(chips, placeholder, count_txt="", nearby=False):
    """필터 칩 + 검색 + 개수. chips = [(value,label,count)] (value '' = 전체)."""
    ch = "".join(
        f'<button type="button" class="chip pd-chip{" is-on" if i == 0 else ""}" '
        f'data-pd-f="{esc(v)}">{esc(lbl)} <b>{comma(cnt)}</b></button>'
        for i, (v, lbl, cnt) in enumerate(chips))
    near_btn = ('<button class="btn btn--ghost pd-near" type="button" data-pd-near '
                'aria-pressed="false">내 주변 거리순</button>') if nearby else ""
    return (f'<div class="pd-tools">'
            f'<div class="chips pd-chips" role="group" aria-label="항목 고르기">{ch}</div>'
            f'<input class="pd-search" type="search" data-pd-q placeholder="{esc(placeholder)}" '
            f'autocomplete="off" aria-label="{esc(placeholder)}">'
            f'{near_btn}'
            f'<span class="muted pd-count" data-pd-count>{esc(count_txt)}</span>'
            f'</div>')


def pd_other_hub_links(base):
    return ('<div class="chips chips--wrap pd-hub-links">' + "".join(
        f'<a href="{base}{p["seg"]}/">{esc(p["nav"])}</a>' for p in PUBLIC) + "</div>")


def public_home_cards(base):
    """홈·지역 허브용 — 생활 정보 6종 허브 카드."""
    s = PUBLIC_SUMMARY
    texts = {
        "goodprice": f'착한가격업소 {comma(s["goodprice"]["total"])}곳',
        "parking": f'공영주차장 {comma(s["parking"]["total"])}곳 · EV 충전소',
        "night-clinic": f'달빛어린이병원 {comma(s["night-clinic"]["total"])}곳',
        "library": f'도서관 {comma(s["library"]["total"])}곳',
        "waste": f'배출요일 · 대형폐기물 {comma(s["waste"]["total_bulky"])}항목 · 의류수거함 {comma(s["waste"]["total_bins"])}곳',
        "festivals": f'지역 축제 {comma(s["festivals"]["total"])}건',
    }
    cards = []
    for p in PUBLIC:
        cards.append(f"""
      <a class="pd-link-card" href="{base}{p['seg']}/">
        <span class="kick">{esc(p['nav'])}</span>
        <b>{esc(texts[p['key']])}</b>
        <span class="pd-link-card__desc">{esc(p['blurb'])}</span>
        <span class="pd-link-card__go">31개 시·군 보기 <span aria-hidden="true">→</span></span>
      </a>""")
    return ('<div class="pd-link-grid">' + "".join(cards) + "</div>")


def public_city_cards(slug, base):
    """도시 허브용 — 이 도시의 생활 정보 6종 카드."""
    cards = []
    cs = PUBLIC_SUMMARY
    for p in PUBLIC:
        key = p["key"]
        c = cs[key]["cities"].get(slug, {})
        if key == "goodprice":
            main = f'착한가격업소 {comma(c.get("total", 0))}곳'
        elif key == "parking":
            main = f'공영주차장 {comma(c.get("total", 0))}곳 · 한전 EV {comma(c.get("ev_kepco", 0))}곳'
        elif key == "night-clinic":
            if c.get("own"):
                main = f'달빛어린이병원 {comma(c["own"])}곳'
            else:
                main = f'달빛어린이병원 없음 · 가까운 곳 {comma(c.get("listed", 0))}곳'
        elif key == "library":
            main = f'도서관 {comma(c.get("total", 0))}곳'
        elif key == "waste":
            bits = []
            if c.get("discharge"):
                bits.append("배출요일")
            if c.get("bulky"):
                bits.append(f'대형폐기물 {comma(c["bulky"])}항목')
            if c.get("bins"):
                bits.append(f'의류수거함 {comma(c["bins"])}곳')
            main = " · ".join(bits) if bits else "자료 없음"
        else:
            main = f'축제 {comma(c.get("total", 0))}건'
        cards.append(f"""
      <a class="pd-link-card" href="{base}{slug}/{p['seg']}/">
        <span class="kick">{esc(p['nav'])}</span>
        <b>{esc(main)}</b>
        <span class="pd-link-card__desc">{esc(p['blurb'])}</span>
        <span class="pd-link-card__go">{esc(p['nav'])} 보기 <span aria-hidden="true">→</span></span>
      </a>""")
    return ('<div class="pd-link-grid">' + "".join(cards) + "</div>")


def pd_page_ld(path, name, desc, items, crumbs, faqs, page_type="CollectionPage"):
    """신규 페이지 공통 JSON-LD: 컬렉션 페이지 + ItemList + Breadcrumb + FAQ."""
    ld = [{
        "@context": "https://schema.org", "@type": page_type, "@id": SITE + path + "#webpage",
        "url": SITE + path, "name": name, "description": desc, "inLanguage": "ko",
        "dateModified": CFG.BUILD_DATE, "isPartOf": {"@id": WEBSITE_ID},
        "publisher": org_ref(),
        "mainEntity": {
            "@type": "ItemList", "name": name, "numberOfItems": len(items),
            "itemListOrder": "https://schema.org/ItemListUnordered",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": nm, "url": url}
                for i, (nm, url) in enumerate(items)],
        },
    }, breadcrumb_ld(crumbs), faq_ld(faqs)]
    return ld


def pd_other_city_links(slug, cur_seg, base, city_cfg):
    """같은 도시의 다른 생활 정보 6종 링크 칩."""
    chips = []
    for p in PUBLIC:
        if p["seg"] == cur_seg:
            continue
        chips.append(f'<a href="{base}{slug}/{p["seg"]}/">{esc(p["nav"])}</a>')
    chips.append(f'<a href="{base}{slug}/">{esc(city_cfg["short"])} 지역 안내</a>')
    return '<div class="chips chips--wrap pd-other-links">' + "".join(chips) + "</div>"


def _pd_hero(kick, h1, lede, meta, extra=""):
    m = "".join(f'<li><b class="mono">{v}</b><span>{esc(l)}</span></li>' for v, l in meta)
    return f"""  <section class="wrap hero hero--sub">
    <p class="kick">{kick}</p>
    <h1 class="h1">{h1}</h1>
    <p class="lede">{lede}</p>
    <ul class="hero__meta">{m}</ul>
    {extra}
  </section>"""


def _pd_hub_doc(out, key, title_core, title_alt, desc, hero_html, sections_html, faqs, ld_items, crumbs):
    p = PUBLIC_BY_KEY[key]
    seg, path, base = p["seg"], f"/{p['seg']}/", "../"
    body = f"""<main id="main">
  {crumb_html([("홈", base), (p["name"], None)])}
{hero_html}

{sections_html}

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 생활 정보</h2><p>같은 방식으로 정리한 경기도 31개 시·군 생활 정보입니다.</p></div>
    {pd_other_hub_links(base)}
  </section>

  <section class="wrap sec" id="faq">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    {report_link(p["name"] + " 안내")}
  </section>
</main>"""
    cfg_head_city[0] = None
    title = title_ok(title_core, title_alt)
    ld = pd_page_ld(path, p["name"] + " — 경기 31개 시·군", desc, ld_items, crumbs, faqs)
    doc = page(title, desc, path, base, body, active=seg, og="og-local", extra_ld=ld, active_pd=seg)
    (out / seg).mkdir(parents=True, exist_ok=True)
    (out / seg / "index.html").write_text(doc, encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


# ── 착한가격업소 허브

def _hub_goodprice(out):
    key = "goodprice"
    s = PUBLIC_SUMMARY[key]
    rows = []
    for c in CFG.CITIES:
        slug = c["slug"]
        cs = s["cities"].get(slug, {"total": 0, "with_coord": 0, "lc_matched": 0, "induty": {}})
        han = cs.get("induty", {}).get("한식", 0)
        rows.append(
            f'<tr><th scope="row"><a href="../{slug}/good-price/">{esc(c["name"])}</a></th>'
            f'<td class="num mono">{comma(cs["total"])}</td><td class="num mono">{comma(han)}</td>'
            f'<td class="num mono">{comma(cs["lc_matched"])}</td>'
            f'<td class="num mono">{comma(cs["with_coord"])}</td></tr>')
    city_table = f"""    <div class="table-wrap"><table class="cat-table pd-table pd-table--num">
      <thead><tr><th scope="col">시·군</th><th scope="col">착한가격업소</th><th scope="col">한식</th><th scope="col">지역화폐 가능 표시</th><th scope="col">지도 좌표 확인</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    ind = collections.Counter()
    for cs in s["cities"].values():
        ind.update(cs.get("induty", {}))
    ind_rows = "".join(
        f'<tr><th scope="row">{esc(k)}</th><td class="num mono">{comma(v)}</td>'
        f'<td class="num mono">{fmt_share(v, s["total"])}</td></tr>'
        for k, v in ind.most_common())
    ind_table = f"""    <div class="table-wrap"><table class="cat-table pd-table pd-table--num">
      <thead><tr><th scope="col">업종</th><th scope="col">업소 수</th><th scope="col">비율</th></tr></thead>
      <tbody>{ind_rows}</tbody>
    </table></div>"""

    faqs = [
        ("착한가격업소가 무엇인가요?",
         "행정안전부와 지자체가 가격이 저렴하고 위생·서비스 수준이 양호한 업소를 착한가격업소로 지정해 공개합니다. "
         "이 사이트는 행정안전부가 공공데이터포털에 공개한 「착한가격업소 현황」(2026-09-30 기준)을 경기도 31개 시·군별로 정리했습니다."),
        ("메뉴 가격은 실제와 같나요?",
         "표에 있는 대표 메뉴와 가격은 지자체가 공공데이터에 등록한 값입니다. 가격은 바뀔 수 있으니 방문 전에 매장에 한 번 더 확인하세요. "
         "전화번호는 공공데이터에 없어 싣지 않았습니다."),
        ("'지역화폐 가능' 표시는 무엇인가요?",
         f"같은 시·군의 지역화폐 가맹점 목록과 업소 이름·주소가 정확히 일치하는 곳에만 표시했습니다. "
         f"경기도 전체 {comma(s['total'])}곳 중 {comma(s['lc_matched'])}곳이 해당합니다. 가맹 상태는 바뀔 수 있으니 결제 전에 지역화폐 가맹점 지도에서 확인하세요."),
        ("데이터는 얼마나 자주 바뀌나요?",
         "행정안전부는 분기마다 착한가격업소 현황을 갱신합니다. 이 사이트의 데이터 기준일은 2026-09-30이며, "
         "지도 좌표는 goodprice.go.kr 착한가격업소 지도에서 2026-12-24에 확인해 이름이 맞는 곳만 붙였습니다."),
        ("지도에 보이지 않는 업소가 있나요?",
         f"좌표를 확인한 {comma(s['with_coord'])}곳은 지도에 표시하고, 좌표를 찾지 못한 나머지 "
         f"{comma(s['total'] - s['with_coord'])}곳은 목록에만 표시합니다. 네이버지도·카카오맵 검색 링크도 함께 제공합니다."),
    ]
    hero = _pd_hero(
        "경기도 31개 시·군 · 착한가격업소",
        f'경기 착한가격업소<br><em>31개 시·군 {comma(s["total"])}곳</em>',
        f'행정안전부 「착한가격업소 현황」({esc(s["basis"])} 기준)에 등록된 경기도 31개 시·군 착한가격업소 '
        f'<strong>{comma(s["total"])}곳</strong>을 대표 메뉴·가격과 함께 정리했습니다. 시·군을 누르면 지도와 업종별 목록으로 갑니다.',
        [(comma(s["total"]), "착한가격업소 (경기도)"), ("31", "시·군 전체"), (comma(len(ind)), "업종 분류"), (esc(md(s["basis"])), "데이터 기준일")])
    sections = f"""
  <section class="wrap sec" aria-label="시·군별 착한가격업소">
    <div class="sec__head"><h2 class="h2">시·군별로 찾기</h2><p>시·군 이름을 누르면 이 도시의 착한가격업소 지도와 메뉴·가격 목록으로 갑니다.</p></div>
    {city_table}
    <p class="source-note">'지역화폐 가능 표시'는 같은 시·군 지역화폐 가맹점 데이터와 업소 이름·주소가 일치한 곳의 수입니다. '지도 좌표 확인'은 goodprice.go.kr 지도에서 위치를 확인한 곳의 수입니다.</p>
  </section>

  <section class="wrap sec" aria-label="업종별 분포">
    <div class="sec__head"><h2 class="h2">업종별 분포</h2><p>경기도 31개 시·군 전체를 합한 값입니다.</p></div>
    {ind_table}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">착한가격업소 이렇게 봅니다</h2></div>
    <ol class="steps">
      <li><b>1</b><div><h3>시·군 고르기</h3><p>위 표에서 시·군을 누르면 그 도시의 착한가격업소 페이지로 갑니다.</p></div></li>
      <li><b>2</b><div><h3>메뉴·가격 보기</h3><p>업소 카드에서 대표 메뉴와 가격, 주소를 확인하고 업종 칩으로 골라 보세요.</p></div></li>
      <li><b>3</b><div><h3>방문 전 확인</h3><p>가격은 바뀔 수 있고 지역화폐 사용 여부는 별도입니다. 결제 전에 매장이나 가맹점 지도에서 확인하세요.</p></div></li>
    </ol>
  </section>

  <section class="wrap sec">
    {pd_src("goodprice", extra="지도 좌표: " + PUBLIC_SOURCES["goodprice"]["coord"])}
  </section>"""
    ld_items = [(f"{c['name']} 착한가격업소", f"{SITE}/{c['slug']}/good-price/") for c in CFG.CITIES]
    return _pd_hub_doc(
        out, key,
        f"착한가격업소 — 경기 31개 시·군 {comma(s['total'])}곳", "착한가격업소 — 경기 31개 시·군",
        fit_desc(f"경기도 31개 시·군 착한가격업소 {comma(s['total'])}곳을 시·군별로 찾아보세요. "
                 f"행정안전부 공공데이터({s['basis']} 기준)의 대표 메뉴·가격과 지역화폐 사용 가능 표시·지도를 정리했습니다."),
        hero, sections, faqs, ld_items, [("홈", "/"), ("착한가격업소", "/good-price/")])


# ── 공영주차장 · EV 허브

def _hub_parking(out):
    key = "parking"
    s = PUBLIC_SUMMARY[key]
    tot_ev = sum(v["ev_kepco"] for v in s["cities"].values())
    tot_env = sum(v["ev_env_chargers"] for v in s["cities"].values())
    tot_fast = sum(v["ev_env_fast"] for v in s["cities"].values())
    rows = []
    for c in CFG.CITIES:
        slug = c["slug"]
        cs = s["cities"].get(slug, {})
        rows.append(
            f'<tr><th scope="row"><a href="../{slug}/parking/">{esc(c["name"])}</a></th>'
            f'<td class="num mono">{comma(cs.get("total", 0))}</td><td class="num mono">{comma(cs.get("free", 0))}</td>'
            f'<td class="num mono">{comma(cs.get("paid", 0) + cs.get("mixed", 0))}</td>'
            f'<td class="num mono">{comma(cs.get("ev_kepco", 0))}</td>'
            f'<td class="num mono">{comma(cs.get("ev_env_chargers", 0))}</td>'
            f'<td class="mono">{esc(kr_date(cs.get("basis") or "-"))}</td></tr>')
    city_table = f"""    <div class="table-wrap"><table class="cat-table pd-table pd-table--num">
      <thead><tr><th scope="col">시·군</th><th scope="col">공영주차장</th><th scope="col">무료</th><th scope="col">유료·혼합</th><th scope="col">한전 EV</th><th scope="col">환경공단 충전기</th><th scope="col">주차장 기준일</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    faqs = [
        ("무료 공영주차장이 없는 시·군도 있나요?",
         "있습니다. 전국주차장정보표준데이터에 무료로 등록된 공영주차장이 0곳인 시·군이 있습니다(예: 구리시). "
         "그런 시·군 페이지에는 '표준데이터 기준 무료 등록 0곳'이라고 정직하게 표시하고 유료·혼합 주차장 목록을 보여 드립니다. "
         "현장에서 무료로 개방하는 주차장은 시청 누리집에서 확인하세요."),
        ("주차 요금과 운영시간은 정확한가요?",
         "국토교통부·지방자치단체가 공공데이터포털에 등록한 전국주차장정보표준데이터를 정리한 값입니다. "
         "주차장마다 기준일이 다르고 요금이 바뀔 수 있으니 출차 전에 현장 안내판이나 관리기관에 확인하세요."),
        ("전기차 충전소는 실시간으로 비어 있는지 알 수 있나요?",
         "아니요. 이 사이트는 한국전력공사 「충전소의 위치 및 현황 정보」(2025-12-31 기준)와 "
         "한국환경공단 「전기차 충전소 위치 및 운영정보」 파일(2022-10-27 기준, 200,000행 상한)을 정리한 정적 자료입니다. "
         "실시간 충전 상태는 환경부 '전기차 충전소 정보' 앱이나 운영기관에서 확인해야 합니다."),
        ("환경공단 충전기는 왜 지도에 없나요?",
         "한국환경공단 파일데이터에는 위도·경도가 없어 충전기 수와 급속·완속 비율 요약만 보여 드립니다. "
         "또 200,000행에서 잘린 파일이라 실제 충전기 수보다 적을 수 있다는 한계가 있습니다."),
        ("내 주변 거리순 정렬은 어떻게 쓰나요?",
         "시·군 페이지의 [내 주변 거리순]을 누르면 위치 권한을 허용한 경우 현재 위치에서 가까운 주차장부터 거리와 함께 정렬합니다. "
         "위치는 브라우저 안 거리 계산에만 쓰고 서버로 보내지 않습니다."),
    ]
    hero = _pd_hero(
        "경기도 31개 시·군 · 공영주차장 · 전기차 충전소",
        f'경기 공영주차장 <em>{comma(s["total"])}곳</em><br>· 전기차 충전소',
        f'국토교통부·지자체 「전국주차장정보표준데이터」의 공영주차장 <strong>{comma(s["total"])}곳</strong>'
        f'(무료 {comma(s["free"])}곳)과 한국전력공사·한국환경공단 전기차 충전소를 시·군별로 정리했습니다. '
        f'요금·운영시간·구획수와 지도를 함께 봅니다.',
        [(comma(s["total"]), "공영주차장 (경기도)"), (comma(s["free"]), "무료 주차장"), (comma(tot_ev), "한전 EV 충전소"),
         (comma(tot_fast), "환경공단 급속 충전기")])
    sections = f"""
  <section class="wrap sec" aria-label="시·군별 공영주차장·EV">
    <div class="sec__head"><h2 class="h2">시·군별로 찾기</h2><p>시·군 이름을 누르면 주차장 지도와 요금·운영시간, 전기차 충전소 목록으로 갑니다.</p></div>
    {city_table}
    <p class="source-note">주차장은 전국주차장정보표준데이터의 '공영' 주차장만 셌습니다(민영 {comma(s['excluded_private'])}곳 제외, 같은 주차장의 중복 행은 기준일이 최신인 행만).
      한전 EV는 한국전력공사가 운영하는 충전소, 환경공단 충전기는 파일데이터 요약값입니다.</p>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">데이터 한계</h2></div>
    <ul class="bullets">
      <li>무료 공영주차장 수는 표준데이터에 등록된 요금 정보 기준입니다. 시·군이 등록하지 않은 무료 개방 주차장은 빠질 수 있습니다.</li>
      <li>표준데이터는 반기 갱신이지만 시·군마다 기준일이 달라, 페이지마다 주차장별 기준일을 함께 표시했습니다.</li>
      <li>한국환경공단 파일은 2022-10-27 기준·200,000행 상한이라 현재 충전기 수와 다를 수 있고, 좌표가 없어 지도에 표시하지 않습니다.</li>
    </ul>
  </section>

  <section class="wrap sec">
    {pd_src("parking")}
    {pd_src("ev_kepco")}
    {pd_src("ev_env")}
  </section>"""
    ld_items = [(f"{c['name']} 공영주차장·전기차 충전소", f"{SITE}/{c['slug']}/parking/") for c in CFG.CITIES]
    return _pd_hub_doc(
        out, key,
        f"공영주차장·전기차 충전소 — 경기 31개 시·군", "공영주차장·EV — 경기 31개 시·군",
        fit_desc(f"경기도 31개 시·군 공영주차장 {comma(s['total'])}곳(무료 {comma(s['free'])}곳)의 요금·운영시간·구획수와 "
                 f"한전·환경공단 전기차 충전소를 지도로 찾아보세요. 전국주차장정보표준데이터 기준."),
        hero, sections, faqs, ld_items, [("홈", "/"), ("공영주차장·EV", "/parking/")])


# ── 달빛어린이병원 허브

def _hub_night_clinic(out):
    key = "night-clinic"
    s = PUBLIC_SUMMARY[key]
    rows = []
    for c in CFG.CITIES:
        slug = c["slug"]
        cs = s["cities"].get(slug, {"own": 0, "near": []})
        if cs["own"]:
            near_txt = "—"
        else:
            near_txt = ", ".join(f'{esc(n)} ({esc(ct)} 약 {km}km)'
                                 for n, ct, km in cs.get("near", [])[:2]) or "—"
        rows.append(
            f'<tr><th scope="row"><a href="../{slug}/night-clinic/">{esc(c["name"])}</a></th>'
            f'<td class="num mono">{comma(cs["own"])}</td>'
            f'<td class="pd-cell-left">{near_txt}</td></tr>')
    city_table = f"""    <div class="table-wrap"><table class="cat-table pd-table">
      <thead><tr><th scope="col">시·군</th><th scope="col">달빛어린이병원</th><th scope="col">자체 병원이 없을 때 가까운 곳 (시청 기준 직선거리)</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    # 시·군별 병원 카드
    blocks = []
    for c in CFG.CITIES:
        slug = c["slug"]
        d = PUBLIC_DATA[key][slug]
        if not d or not d["own"]:
            continue
        lis = "".join(
            f'<li><b>{esc(x["n"])}</b> <span class="badge pd-badge">{esc(x["g"])}</span> '
            f'<span class="muted">{esc(x["tel"] or "")}</span><br><span class="pd-addr">{esc(x["a"])}</span></li>'
            for x in d["items"] if x["own"])
        blocks.append(f'<div class="pd-city-block"><h3><a href="../{slug}/night-clinic/">{esc(c["name"])} '
                      f'<span class="mono muted">{d["own"]}곳</span></a></h3><ul class="pd-mini-list">{lis}</ul></div>')
    blocks_html = '<div class="pd-city-blocks">' + "".join(blocks) + "</div>"

    faqs = [
        ("달빛어린이병원이 무엇인가요?",
         "밤이나 휴일에 소아 진료가 필요한 경우 도움을 받을 수 있도록 보건복지부·지자체가 지정한 어린이병원·의원입니다. "
         "국립중앙의료원이 경기도 목록을 안내하고 있으며, 이 사이트는 2026-12-24에 확인한 목록을 정리했습니다."),
        ("달빛어린이병원이 없는 시·군은 어떻게 하나요?",
         "국립중앙의료원 목록에 경기도 45곳이 있지만 21개 시·군에만 있어, 구리시 등 10개 시·군에는 없습니다. "
         "해당 시·군 페이지에서는 시청에서 가까운 인접 시 병원을 거리순으로 안내합니다."),
        ("진료시간은 언제인가요?",
         "국립중앙의료원 공개 목록에는 병원별 진료시간이 없어 이 사이트에 표시하지 않았습니다. "
         "방문 전에 병원 대표전화로 진료시간과 휴일 운영 여부를 확인하세요."),
        ("응급 상황이면 어디로 가야 하나요?",
         "달빛어린이병원은 응급실이 아닙니다. 숨쉬기 힘들거나 의식이 없는 등 응급 증상이면 바로 119에 연락하세요. "
         "응급의료포털(e-gen.or.kr)에서 가까운 응급실도 확인할 수 있습니다."),
    ]
    hero = _pd_hero(
        "국립중앙의료원 경기도 목록 · 2026-12-24 확인",
        f'경기 달빛어린이병원<br><em>{comma(s["total"])}곳 · {s["own_cities"]}개 시·군</em>',
        f'국립중앙의료원이 안내하는 경기도 달빛어린이병원 <strong>{comma(s["total"])}곳</strong>을 시·군별로 정리했습니다. '
        f'달빛어린이병원이 없는 시·군은 시청에서 가까운 인접 시 병원을 거리순으로 안내합니다.',
        [(comma(s["total"]), "달빛어린이병원 (경기도)"), (f'{s["own_cities"]}개', "병원이 있는 시·군"),
         (f'{31 - s["own_cities"]}개', "가까운 인접 시로 안내"), ("119", "응급 증상 시")])
    sections = f"""
  <section class="wrap sec">
    <div class="pd-note pd-note--warn"><b>응급 증상이면 119</b> — 달빛어린이병원은 심야·휴일 소아 진료를 돕는 곳으로 응급실이 아닙니다.
      숨쉬기 힘들거나 의식이 없는 등 응급 증상이면 바로 119에 연락하세요.
      <a href="https://www.e-gen.or.kr/moonlight/main.do" rel="noopener">응급의료포털 달빛어린이병원 안내 ↗</a></div>
  </section>

  <section class="wrap sec" aria-label="시·군별 달빛어린이병원">
    <div class="sec__head"><h2 class="h2">시·군별로 찾기</h2><p>시·군 이름을 누르면 병원 위치·대표전화와 가까운 곳 안내를 봅니다.</p></div>
    {city_table}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">달빛어린이병원이 있는 시·군 ({s["own_cities"]}개)</h2><p>경기도 목록 45곳을 시·군별로 묶었습니다.</p></div>
    {blocks_html}
  </section>

  <section class="wrap sec">
    {pd_src("night-clinic")}
  </section>"""
    ld_items = [(f"{c['name']} 달빛어린이병원", f"{SITE}/{c['slug']}/night-clinic/") for c in CFG.CITIES]
    return _pd_hub_doc(
        out, key,
        f"달빛어린이병원 — 경기도 {s['total']}곳 (시·군별 안내)", "달빛어린이병원 — 경기도 시·군별 안내",
        fit_desc(f"국립중앙의료원 경기도 달빛어린이병원 {s['total']}곳을 시·군별로 정리했습니다. "
                 "병원이 없는 시·군은 가까운 인접 시 병원을 거리순으로 안내하고, 응급 증상은 119를 안내합니다."),
        hero, sections, faqs, ld_items, [("홈", "/"), ("달빛어린이병원", "/night-clinic/")])


# ── 도서관 허브

def _hub_library(out):
    key = "library"
    s = PUBLIC_SUMMARY[key]
    rows = []
    for c in CFG.CITIES:
        slug = c["slug"]
        cs = s["cities"].get(slug, {"total": 0, "public": 0, "small": 0, "other": 0, "basis": ""})
        rows.append(
            f'<tr><th scope="row"><a href="../{slug}/library/">{esc(c["name"])}</a></th>'
            f'<td class="num mono">{comma(cs["public"])}</td><td class="num mono">{comma(cs["small"])}</td>'
            f'<td class="num mono">{comma(cs["total"])}</td>'
            f'<td class="mono">{esc(kr_date(cs["basis"] or "-"))}</td></tr>')
    city_table = f"""    <div class="table-wrap"><table class="cat-table pd-table pd-table--num">
      <thead><tr><th scope="col">시·군</th><th scope="col">공공도서관</th><th scope="col">작은도서관</th><th scope="col">전체</th><th scope="col">기준일</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    faqs = [
        ("도서관 정보는 어디서 가져왔나요?",
         "문화체육관광부·한국도서관협회와 지자체가 공공데이터포털에 등록한 「전국도서관표준데이터」를 정리했습니다. "
         "시·군마다 데이터 기준일이 달라 각 도서관 카드에 기준일을 표시했습니다."),
        ("작은도서관이 없거나 적게 나오는 시·군이 있나요?",
         "있습니다. 표준데이터에는 시·군이 등록한 도서관만 들어 있어, 남양주시·하남시처럼 작은도서관을 등록하지 않은 곳은 공공도서관만 표시됩니다. "
         "시·군 페이지에 '표준데이터에 작은도서관이 등록되어 있지 않습니다'라고 안내합니다."),
        ("휴관일과 운영시간은 정확한가요?",
         "표준데이터에 등록된 값을 그대로 보여 줍니다. 00:00~00:00으로 등록된 요일은 '등록 없음(휴관)'으로 표시했습니다. "
         "임시 휴관·단축 운영은 도서관 누리집이나 전화로 확인하세요."),
        ("열람좌석과 장서 수는 무엇을 기준으로 하나요?",
         "표준데이터의 열람좌석수·자료수(도서) 항목입니다. 기준일이 오래된 도서관은 실제와 차이가 있을 수 있습니다."),
    ]
    hero = _pd_hero(
        "경기도 31개 시·군 · 전국도서관표준데이터",
        f'경기 도서관 <em>{comma(s["total"])}곳</em><br>· 공공·작은도서관',
        f'전국도서관표준데이터에 등록된 경기도 31개 시·군 도서관 <strong>{comma(s["total"])}곳</strong>'
        f'(공공도서관 {comma(s["public"])}곳 · 작은도서관 {comma(s["small"])}곳)의 운영시간·휴관일·열람좌석·도서 수를 정리했습니다.',
        [(comma(s["total"]), "도서관 (경기도)"), (comma(s["public"]), "공공도서관"), (comma(s["small"]), "작은도서관"), ("31", "시·군 전체")])
    sections = f"""
  <section class="wrap sec" aria-label="시·군별 도서관">
    <div class="sec__head"><h2 class="h2">시·군별로 찾기</h2><p>시·군 이름을 누르면 도서관 지도와 운영시간·휴관일 목록으로 갑니다.</p></div>
    {city_table}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">도서관 표 읽는 법</h2></div>
    <ul class="bullets">
      <li>도서관 유형은 표준데이터의 구분대로 공공도서관·작은도서관·어린이도서관·전문도서관으로 나눴습니다.</li>
      <li>운영시간은 평일·토요일·공휴일로 나눠 표시하고, 00:00~00:00으로 등록된 값은 '등록 없음(휴관)'으로 적었습니다.</li>
      <li>대출 가능 권수·일수와 열람좌석수, 도서 수는 도서관별 기준일(데이터 기준일자)을 함께 표시했습니다.</li>
    </ul>
  </section>

  <section class="wrap sec">
    {pd_src("library")}
  </section>"""
    ld_items = [(f"{c['name']} 도서관", f"{SITE}/{c['slug']}/library/") for c in CFG.CITIES]
    return _pd_hub_doc(
        out, key,
        f"도서관 — 경기 31개 시·군 {comma(s['total'])}곳", "도서관 — 경기 31개 시·군",
        fit_desc(f"경기도 31개 시·군 공공도서관·작은도서관 {comma(s['total'])}곳의 운영시간, 휴관일, 열람좌석, 도서 수를 "
                 "지도와 함께 찾아보세요. 전국도서관표준데이터 기준."),
        hero, sections, faqs, ld_items, [("홈", "/"), ("도서관", "/library/")])


# ── 생활쓰레기·대형폐기물·의류수거함 허브

def _hub_waste(out):
    key = "waste"
    s = PUBLIC_SUMMARY[key]
    rows = []
    for c in CFG.CITIES:
        slug = c["slug"]
        cs = s["cities"].get(slug, {})
        rows.append(
            f'<tr><th scope="row"><a href="../{slug}/waste/">{esc(c["name"])}</a></th>'
            f'<td class="num mono">{comma(cs.get("discharge", 0))}</td>'
            f'<td class="mono">{esc(kr_date(cs.get("discharge_basis") or "-"))}</td>'
            f'<td class="num mono">{comma(cs.get("bulky", 0)) if cs.get("bulky") else "—"}</td>'
            f'<td class="num mono">{comma(cs.get("bins", 0)) if cs.get("bins") else "—"}</td></tr>')
    city_table = f"""    <div class="table-wrap"><table class="cat-table pd-table pd-table--num">
      <thead><tr><th scope="col">시·군</th><th scope="col">배출요일 자료</th><th scope="col">배출요일 기준일</th><th scope="col">대형폐기물 항목</th><th scope="col">의류수거함</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    faqs = [
        ("생활쓰레기 배출요일은 어디서 가져왔나요?",
         "행정안전부·지자체가 운영하는 생활쓰레기배출정보(localdata.go.kr, 매일 갱신)에서 경기도 31개 시·군 자료를 정리했습니다. "
         "시·군마다 기준일이 달라 표에 기준일을 함께 표시했고, 오래된 자료는 '기준일이 오래됨'으로 구분했습니다."),
        ("대형폐기물 수수료가 없는 시·군도 있나요?",
         "있습니다. 전국대형폐기물수거수수료정보표준데이터에는 경기도 20개 시·군 자료만 등록되어 있어, "
         "나머지 11개 시·군(구리시·하남시 등)은 '표준데이터에 등록되지 않음'이라고 안내하고 시청 공식 안내로 연결합니다."),
        ("의류수거함 위치는 어디까지 나오나요?",
         "전국의류수거함표준데이터(15139214)에 등록된 7개 시·군(수원·평택·안양·가평·구리·용인·과천)만 지도에 표시합니다. "
         "나머지 시·군은 표준데이터에 등록된 자료가 없다고 정직하게 안내합니다."),
        ("배출요일이 권역·도로마다 다른 곳도 있나요?",
         "네. 남양주시는 7개 권역, 파주시·고양시·시흥시 등은 동별 권역으로 나뉘고, 안성시·의왕시·양평군은 도로·마을 단위 자료가 있습니다. "
         "시·군 페이지 표에서 해당 구역을 찾아보세요."),
    ]
    hero = _pd_hero(
        "경기도 31개 시·군 · 생활쓰레기·대형폐기물·의류수거함",
        f'경기 쓰레기 배출요일<br><em>· 대형폐기물 · 의류수거함</em>',
        f'행정안전부 생활쓰레기배출정보(매일 갱신)의 경기도 31개 시·군 배출요일 {comma(s["total_discharge"])}건, '
        f'대형폐기물 수수료 {comma(s["total_bulky"])}항목({s["bulky_cities"]}개 시·군), '
        f'의류수거함 {comma(s["total_bins"])}곳({s["bins_cities"]}개 시·군)을 정리했습니다.',
        [(comma(s["total_discharge"]), "배출요일 자료 (31개 시·군)"), (comma(s["total_bulky"]), f"대형폐기물 항목 ({s['bulky_cities']}개 시·군)"),
         (comma(s["total_bins"]), f"의류수거함 ({s['bins_cities']}개 시·군)"), ("3종", "정리한 생활 정보")])
    sections = f"""
  <section class="wrap sec" aria-label="시·군별 쓰레기 정보">
    <div class="sec__head"><h2 class="h2">시·군별로 찾기</h2><p>시·군 이름을 누르면 배출요일표, 대형폐기물 수수료표, 의류수거함 지도로 갑니다.</p></div>
    {city_table}
    <p class="source-note">'—'는 해당 표준데이터에 그 시·군 자료가 등록되어 있지 않다는 뜻입니다. 그런 시·군 페이지에는 공백을 숨기지 않고 공식 안내로 연결합니다.</p>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">자료별 한계</h2></div>
    <ul class="bullets">
      <li><b>배출요일</b>: 시·군마다 기준일이 다릅니다. 기준일이 수년 전인 시·군(여주·연천·포천 등)은 '기준일이 오래됨'으로 표시했으니 시청 최신 안내를 확인하세요.</li>
      <li><b>대형폐기물 수수료</b>: 표준데이터에 등록된 20개 시·군만 있습니다. 구리시·하남시는 등록 자료가 없어 시청 안내로 연결합니다.</li>
      <li><b>의류수거함</b>: 표준데이터에 등록된 7개 시·군만 있습니다. 수거함 위치는 수시로 바뀔 수 있습니다.</li>
    </ul>
  </section>

  <section class="wrap sec">
    {pd_src("waste_discharge")}
    {pd_src("bulky")}
    {pd_src("bins")}
  </section>"""
    ld_items = [(f"{c['name']} 생활쓰레기·대형폐기물·의류수거함", f"{SITE}/{c['slug']}/waste/") for c in CFG.CITIES]
    return _pd_hub_doc(
        out, key,
        f"쓰레기 배출요일·대형폐기물 수수료·의류수거함 — 경기 31개 시·군", "쓰레기 배출요일·대형폐기물 — 경기 31개 시·군",
        fit_desc(f"경기도 31개 시·군 생활쓰레기 배출요일, 대형폐기물 수수료표, 의류수거함 위치를 한 곳에서 찾아보세요. "
                 "행정안전부·환경부 공공데이터 기준일을 함께 표시했습니다."),
        hero, sections, faqs, ld_items, [("홈", "/"), ("생활쓰레기·대형폐기물", "/waste/")])


# ── 지역 축제 허브

def _hub_festivals(out):
    key = "festivals"
    s = PUBLIC_SUMMARY[key]
    today = CFG.BUILD_DATE
    rows = []
    for c in CFG.CITIES:
        slug = c["slug"]
        cs = s["cities"].get(slug, {"total": 0, "years": {}, "basis": "", "latest": ""})
        y26 = cs.get("years", {}).get("2026", 0)
        rows.append(
            f'<tr><th scope="row"><a href="../{slug}/festivals/">{esc(c["name"])}</a></th>'
            f'<td class="num mono">{comma(y26)}</td><td class="num mono">{comma(cs["total"])}</td>'
            f'<td class="mono">{esc(kr_date(cs["latest"] or "-"))}</td>'
            f'<td class="mono">{esc(kr_date(cs["basis"] or "-"))}</td></tr>')
    city_table = f"""    <div class="table-wrap"><table class="cat-table pd-table pd-table--num">
      <thead><tr><th scope="col">시·군</th><th scope="col">2026년 축제</th><th scope="col">전체(지난 축제 포함)</th><th scope="col">가장 최근 축제 시작일</th><th scope="col">데이터 기준일</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    # 2026년 월별 달력
    cal = collections.defaultdict(list)
    for c in CFG.CITIES:
        d = PUBLIC_DATA[key][c["slug"]]
        for x in (d or {}).get("items", []):
            if (x["start"] or "")[:4] == "2026":
                m = int(x["start"][5:7]) if len(x["start"]) >= 7 else 0
                cal[m].append((x["start"], x["end"], x["n"], c, x["place"]))
    month_names = {1: "1월", 2: "2월", 3: "3월", 4: "4월", 5: "5월", 6: "6월", 7: "7월", 8: "8월",
                   9: "9월", 10: "10월", 11: "11월", 12: "12월"}
    cal_parts = []
    for m in range(1, 13):
        if not cal.get(m):
            continue
        cal[m].sort()
        lis = "".join(
            f'<li><span class="mono pd-cal-date">{md(sd)}{("~" + md(ed[5:])) if ed and ed != sd else ""}</span>'
            f'<span class="pd-cal-name">{esc(nm)}</span>'
            f'<span class="muted"><a href="../{c["slug"]}/festivals/">{esc(c["short"])}</a> · {esc(pl or "")}</span></li>'
            for sd, ed, nm, c, pl in cal[m])
        cal_parts.append(f'<div class="pd-cal-month"><h3>{month_names[m]} <span class="mono muted">{len(cal[m])}건</span></h3><ul class="pd-cal-list">{lis}</ul></div>')
    cal_html = "".join(cal_parts)

    faqs = [
        ("축제 정보는 어디서 가져왔나요?",
         "문화체육관광부·한국관광공사·지자체가 공공데이터포털에 등록한 「전국문화축제표준데이터」를 정리했습니다. "
         "시·군마다 데이터 기준일이 달라 페이지에 함께 표시했습니다."),
        ("2027년 축제 일정도 있나요?",
         "표준데이터는 지자체가 등록한 시점의 축제만 담고 있어 다음 해 일정은 아직 거의 없습니다. "
         "이 사이트는 지난 축제를 '연례 참고'로 구분해 보여 주며, 다음 해 일정과 변경 여부는 시·군 공식 누리집에서 확인해야 합니다."),
        ("지난 축제는 왜 목록에 있나요?",
         "전국문화축제표준데이터에 지난 연도 축제가 포함되어 있어, 해마다 비슷한 시기에 열리는 연례 축제를 참고할 수 있도록 연도별로 구분해 남겨 두었습니다."),
        ("축제 장소와 주최·주관은 어디서 확인하나요?",
         "각 축제 카드에 개최장소, 주관·주최 기관, 전화번호, 홈페이지가 있는 경우 함께 표시했습니다. "
         "홈페이지 링크가 없는 축제는 시·군 문화재단이나 시청 누리집 공지를 확인하세요."),
    ]
    hero = _pd_hero(
        "경기도 31개 시·군 · 전국문화축제표준데이터",
        f'경기 지역 축제<br><em>{comma(s["total"])}건 · 31개 시·군</em>',
        f'전국문화축제표준데이터에 등록된 경기도 31개 시·군 축제 <strong>{comma(s["total"])}건</strong>을 '
        f'2026년 월별 달력과 시·군별 목록으로 정리했습니다. 지난 축제는 ‘연례 참고’로 구분했습니다.',
        [(comma(s["total"]), "축제·행사 (지난 축제 포함)"), (f"{sum(len(v) for v in cal.values())}건", "2026년 축제 달력"),
         ("31", "시·군 전체"), (esc(md(today)), "오늘 기준")])
    sections = f"""
  <section class="wrap sec" aria-label="시·군별 축제">
    <div class="sec__head"><h2 class="h2">시·군별로 찾기</h2><p>시·군 이름을 누르면 그 도시의 연례 축제 일정과 장소·전화번호를 봅니다.</p></div>
    {city_table}
  </section>

  <section class="wrap sec" aria-label="2026년 경기 축제 달력">
    <div class="sec__head"><h2 class="h2">2026년 경기 축제 달력</h2><p>{esc(kr_date(today))} 기준으로 모두 끝난 축제입니다. 해마다 비슷한 시기에 열리는 축제를 찾을 때 참고하세요.</p></div>
    <div class="pd-cal">{cal_html}</div>
  </section>

  <section class="wrap sec">
    <div class="pd-note"><b>다음 해 일정은 공식 공지에서 확인하세요.</b> 표준데이터는 지자체가 등록한 축제만 담고 있어
      취소·변경·새 축제가 반영되지 않을 수 있습니다. 축제별 홈페이지나 시·군 문화재단 공지를 함께 확인해 주세요.</div>
  </section>

  <section class="wrap sec">
    {pd_src("festivals")}
  </section>"""
    ld_items = [(f"{c['name']} 지역 축제", f"{SITE}/{c['slug']}/festivals/") for c in CFG.CITIES]
    return _pd_hub_doc(
        out, key,
        f"경기 지역 축제 달력 — 31개 시·군 {comma(s['total'])}건", "경기 지역 축제 달력 — 31개 시·군",
        fit_desc(f"경기도 31개 시·군 지역 축제 {comma(s['total'])}건을 2026년 월별 달력과 시·군별로 정리했습니다. "
                 "전국문화축제표준데이터 기준이며 지난 축제는 연례 참고로 구분했습니다."),
        hero, sections, faqs, ld_items, [("홈", "/"), ("지역 축제", "/festivals/")])


def build_public_hubs(out):
    ents = []
    ents.append(_hub_goodprice(out))
    ents.append(_hub_parking(out))
    ents.append(_hub_night_clinic(out))
    ents.append(_hub_library(out))
    ents.append(_hub_waste(out))
    ents.append(_hub_festivals(out))
    return ents


# ────────────────────────────────────────────────────── 도시별 페이지

def _pd_finish_city(out, key, slug, title_core, title_alt, desc, body, ld_items, faqs, scripts=True):
    p = PUBLIC_BY_KEY[key]
    c = CFG.CITY_BY_SLUG[slug]
    seg, path, base = p["seg"], f"/{slug}/{p['seg']}/", "../../"
    cfg_head_city[0] = c["name"]
    title = title_ok(title_core, title_alt)
    desc = fit_desc(desc)
    crumbs = [("홈", "/"), (c["name"], f"/{slug}/"), (p["name"], path)]
    ld = pd_page_ld(path, f"{c['name']} {p['name']}", desc, ld_items, crumbs, faqs)
    if scripts:
        body = body + pd_leaflet_scripts(base)
    doc = page(title, desc, path, base, body, active=slug, og=f"og-{slug}", extra_ld=ld, active_pd=seg)
    if scripts:
        doc = pd_with_leaflet(doc, base)
    (out / slug / seg).mkdir(parents=True, exist_ok=True)
    (out / slug / seg / "index.html").write_text(doc, encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


def _pd_map_links(city_name, name):
    q = quote(f"{name} {city_name}")
    return (f'<a class="pd-ext" href="https://map.naver.com/p/search/{q}" rel="noopener" target="_blank">'
            f'네이버지도에서 보기 <span aria-hidden="true">↗</span></a>'
            f'<a class="pd-ext" href="https://map.kakao.com/?q={q}" rel="noopener" target="_blank">'
            f'카카오맵 <span aria-hidden="true">↗</span></a>')


def _city_goodprice(out, slug):
    key = "goodprice"
    c = CFG.CITY_BY_SLUG[slug]
    d = PUBLIC_DATA[key][slug]
    items = d["items"]
    n = len(items)
    ind_counts = collections.Counter(x["i"] for x in items).most_common()
    lc_n = sum(x["lc"] for x in items)
    coord_n = sum(1 for x in items if x["la"] is not None)
    chips = [("", "전체", n)] + [(k, k, v) for k, v in ind_counts]
    tools = pd_tools(chips, "이름·메뉴·주소 검색", f"{comma(n)}곳")
    cards = []
    for i, x in enumerate(items):
        menus = "".join(
            f'<li><span>{esc(mn)}</span><b class="mono">{pd_won(mp) if isinstance(mp, (int, float)) else esc(mp)}</b></li>'
            for mn, mp in (x["m"] or []))
        menu_html = (f'<ul class="pd-menus">{menus}</ul>' if menus
                     else '<p class="pd-meta muted">대표 메뉴 정보가 등록되지 않았습니다.</p>')
        lc_badge = '<span class="badge pd-badge pd-badge--lc">지역화폐 가능</span>' if x["lc"] else ""
        t = f'{x["n"]} {x["i"]} {x["a"]} ' + " ".join(f"{mn} {mp}" for mn, mp in (x["m"] or []))
        cards.append(f"""<li class="pd-card" id="place-{i + 1}" data-pd-item data-g="{esc(x["i"])}" data-t="{esc(t)}" data-la="{x["la"] or ""}" data-ln="{x["ln"] or ""}">
  <div class="pd-card__head"><h3>{esc(x["n"])}</h3><div class="pd-badges"><span class="badge pd-badge">{esc(x["i"])}</span>{lc_badge}</div></div>
  <p class="pd-addr">{esc(x["a"])}</p>
  {menu_html}
  <p class="pd-card__foot">{_pd_map_links(c["name"], x["n"])}</p>
</li>""")
    body = f"""<main id="main">
  {crumb_html([("홈", "../../"), (c["short"], "../"), ("착한가격업소", None)])}
  <section class="wrap hero hero--sub">
    <p class="kick">{esc(c["name"])} · 착한가격업소</p>
    <h1 class="h1">{esc(c["short"])} 착한가격업소 <em>{comma(n)}곳</em></h1>
    <p class="lede">행정안전부 「착한가격업소 현황」({esc(d["basis"])} 기준)에 등록된 {esc(c["name"])} 착한가격업소
      <strong>{comma(n)}곳</strong>입니다. 대표 메뉴와 가격을 보고 업종으로 골라 보세요.</p>
    <ul class="hero__meta">
      <li><b class="mono">{comma(n)}</b><span>착한가격업소</span></li>
      <li><b class="mono">{comma(len(ind_counts))}</b><span>업종</span></li>
      <li><b class="mono">{comma(lc_n)}</b><span>지역화폐 가능 표시</span></li>
      <li><b class="mono">{esc(kr_date(d["basis"]))}</b><span>데이터 기준일</span></li>
    </ul>
  </section>

  <section class="wrap sec pd-scope" data-pd-scope aria-label="착한가격업소 목록">
    {tools}
    <p class="quick-note">목록은 자바스크립트 없이도 보입니다. 지도와 필터는 스크립트를 켜면 동작합니다. 메뉴·가격은 지자체가 등록한 값이니 방문 전에 확인하세요.</p>
    {pd_map_html(key, slug, "../../", c["center"], c["zoom"], c["name"] + " 착한가격업소 지도")}
    <ul class="pd-list">{''.join(cards)}</ul>
    <div class="more-wrap"><button class="btn btn--ghost" type="button" data-pd-more hidden>더 보기</button></div>
    <p class="source-note">지도: OpenStreetMap · 좌표를 확인한 {comma(coord_n)}곳은 지도에, {comma(n - coord_n)}곳은 목록에만 표시합니다.
      '지역화폐 가능'은 {esc(c["currency"])} 가맹점 데이터와 업소 이름·주소가 정확히 일치한 {comma(lc_n)}곳에만 붙였습니다.</p>
    {pd_src("goodprice", basis=d["basis"], extra="지도 좌표: goodprice.go.kr 착한가격업소 지도 2026-12-24 조회")}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])}의 다른 생활 정보</h2></div>
    {pd_other_city_links(slug, "good-price", "../../", c)}
  </section>

  <section class="wrap sec" id="faq">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(_city_goodprice_faqs(c, items, ind_counts, d["basis"], lc_n, coord_n))}
    {report_link(c["name"] + " 착한가격업소")}
  </section>
</main>"""
    ld_items = [(f'{x["n"]} ({x["i"]})', f'{SITE}/{slug}/good-price/#place-{i + 1}') for i, x in enumerate(items[:20])]
    return _pd_finish_city(
        out, key, slug,
        f"{c['short']} 착한가격업소 {n}곳 — 메뉴·가격·지도", f"{c['short']} 착한가격업소 {n}곳 — 메뉴·가격",
        f"{c['name']} 착한가격업소 {n}곳의 대표 메뉴와 가격을 업종별로 찾아보세요. "
        f"행정안전부 공공데이터({d['basis']} 기준)와 지역화폐 사용 가능 표시·지도를 함께 제공합니다.",
        body, ld_items, _city_goodprice_faqs(c, items, ind_counts, d["basis"], lc_n, coord_n))


def _city_goodprice_faqs(c, items, ind_counts, basis, lc_n, coord_n):
    top = ", ".join(f"{k} {v}곳" for k, v in ind_counts[:3])
    n = len(items)
    nocoord = n - coord_n
    return [
        (f"{c['short']} 착한가격업소는 몇 곳인가요?",
         f"행정안전부 「착한가격업소 현황」({basis} 기준)에 {c['name']} 착한가격업소는 {comma(n)}곳이 등록되어 있습니다. "
         f"업종별로는 {top} 순입니다."),
        ("대표 메뉴 가격이 실제와 다른데요?",
         "메뉴와 가격은 지자체가 공공데이터에 등록한 값이라 실제 매장 가격과 다를 수 있습니다. "
         "가격 인상이나 메뉴 변경은 바로 반영되지 않으니 방문 전에 매장에 확인하시고, 다르면 이메일로 알려 주세요."),
        (f"'{c['currency']}' 가능 표시는 무엇인가요?",
         f"같은 시·군의 지역화폐({c['currency']}) 가맹점 목록과 업소 이름·주소가 정확히 일치하는 곳에만 표시했습니다. "
         f"{c['name']} {comma(n)}곳 중 {comma(lc_n)}곳이 해당합니다. 이름이 다르거나 표기가 달라 매칭되지 않은 가게도 실제로는 가맹점일 수 있으니 "
         f"결제 전에 가맹점 지도에서 확인하세요."),
        ("지도에 보이지 않는 가게가 있나요?",
         f"네. 좌표를 확인한 {comma(coord_n)}곳은 지도에 표시하고, 좌표를 찾지 못한 {comma(nocoord)}곳은 목록에만 표시합니다. "
         "목록의 '네이버지도에서 보기' 링크로 위치를 확인할 수 있습니다." if nocoord else
         "이 도시의 착한가격업소는 모두 좌표를 확인해 지도에 표시했습니다. 지도에서 가게 이름을 눌러 메뉴와 주소를 확인하세요."),
    ]


def _city_parking(out, slug):
    key = "parking"
    c = CFG.CITY_BY_SLUG[slug]
    d = PUBLIC_DATA[key][slug]
    items = d["parking"]["items"]
    n = len(items)
    free = sum(1 for x in items if x["fee"] == "무료")
    paid = sum(1 for x in items if x["fee"] == "유료")
    mixed = sum(1 for x in items if x["fee"] == "혼합")
    coord_n = sum(1 for x in items if x["la"] is not None)
    basis = d["parking"]["basis"]
    chips = [("", "전체", n)]
    if free:
        chips.append(("무료", "무료", free))
    if paid:
        chips.append(("유료", "유료", paid))
    if mixed:
        chips.append(("혼합", "혼합", mixed))
    tools = pd_tools(chips, "주차장 이름·주소 검색", f"{comma(n)}곳", nearby=True)

    if free == 0:
        callout = (f'<div class="pd-note pd-note--warn"><b>표준데이터 기준 무료 공영주차장 0곳</b> — '
                   f'{esc(c["name"])}는 전국주차장정보표준데이터({esc(kr_date(basis))} 기준)에 무료로 등록된 공영주차장이 없습니다. '
                   f'유료 공영 {comma(paid)}곳' + (f'·혼합 {comma(mixed)}곳' if mixed else '') +
                   f'이 등록되어 있으니 아래 목록에서 확인하세요. 현장에서 무료로 개방하는 주차장은 시청 누리집에서 확인해야 합니다.</div>')
    else:
        callout = (f'<div class="pd-note"><b>무료 공영주차장 {comma(free)}곳</b> — '
                   f'전체 공영주차장 {comma(n)}곳 중 무료 {comma(free)}곳 · 유료 {comma(paid)}곳' +
                   (f' · 혼합 {comma(mixed)}곳' if mixed else '') + f'입니다. 위 필터에서 [무료]를 눌러 모아 볼 수 있습니다.</div>')

    cards = []
    for i, x in enumerate(items):
        hrs = []
        if x["wd"]:
            hrs.append("평일 " + pd_hours(x["wd"]))
        if x["sat"]:
            hrs.append("토 " + pd_hours(x["sat"]))
        if x["hol"]:
            hrs.append("공휴일 " + pd_hours(x["hol"]))
        hrs_txt = " · ".join(hrs) if hrs else "운영시간 정보 없음"
        fee_parts = []
        if x["fee"] != "무료":
            if x["bt"] and x["bc"] is not None:
                fee_parts.append(f"기본 {pd_int(x['bt'])}분 {pd_won(x['bc'])}")
            if x["at"] and x["ac"]:
                fee_parts.append(f"추가 {pd_int(x['at'])}분 {pd_won(x['ac'])}")
            if x["daytk"]:
                fee_parts.append(f"1일 {pd_won(x['daytk'])}")
            if x["month"]:
                fee_parts.append(f"월정기 {pd_won(x['month'])}")
        if x["fee"] == "무료":
            fee_txt = "무료"
        elif fee_parts:
            fee_txt = ("혼합(일부 무료) — " if x["fee"] == "혼합" else "") + " · ".join(fee_parts)
        else:
            fee_txt = ("혼합(일부 무료)" if x["fee"] == "혼합" else "유료") + " — 요금 정보가 등록되지 않았습니다(현장 확인)"
        fee_cls = {"무료": "pd-fee-free", "유료": "pd-fee-paid", "혼합": "pd-fee-mixed"}.get(x["fee"], "")
        note_html = (f'<details class="pd-more"><summary>감면·특기사항</summary><p>{esc(x["note"])}</p></details>'
                     if x["note"] else "")
        org_txt = esc(x["org"] or "") + (f' · <span class="mono">{esc(x["tel"])}</span>' if x["tel"] else "")
        t = f'{x["n"]} {x["ty"]} {x["fee"]} {x["a"]} {x["org"]} {x["note"]}'
        cards.append(f"""<li class="pd-card" id="parking-{i + 1}" data-pd-item data-g="{esc(x["fee"])}" data-t="{esc(t)}" data-la="{x["la"] or ""}" data-ln="{x["ln"] or ""}">
  <div class="pd-card__head"><h3>{esc(x["n"])}</h3><div class="pd-badges"><span class="badge pd-badge {fee_cls}">{esc(x["fee"])}</span><span class="badge pd-badge">{esc(x["ty"])}</span><span class="pd-dist mono" hidden></span></div></div>
  <p class="pd-addr">{esc(x["a"])}</p>
  <dl class="pd-dl">
    <div><dt>요금</dt><dd>{esc(fee_txt)}</dd></div>
    <div><dt>운영</dt><dd>{esc(x["day"] or "")}{(' · ' + esc(hrs_txt)) if hrs_txt else ''}</dd></div>
    <div><dt>구획</dt><dd>{pd_count(x["sp"]) if x["sp"] else "정보 없음"}{("면") if x["sp"] else ""}</dd></div>
    <div><dt>관리</dt><dd>{org_txt}</dd></div>
    <div><dt>결제</dt><dd>{esc(x["pay"] or "정보 없음")}</dd></div>
  </dl>
  {note_html}
  <p class="pd-card__foot">{_pd_map_links(c["name"], x["n"])}<span class="muted pd-basis">기준일 {esc(x["basis"] or "-")}</span></p>
</li>""")

    # EV
    kp = d["ev"]["kepco"]["items"]
    env = d["ev"]["env"]
    kp_coord = sum(1 for x in kp if x["la"] is not None)
    kp_cards = "".join(f"""<li class="pd-card pd-card--sm" id="ev-{i + 1}">
  <div class="pd-card__head"><h3>{esc(x["n"])}</h3><span class="badge pd-badge">한전</span></div>
  <p class="pd-addr">{esc(x["a"])}{(" " + esc(x["d"])) if x["d"] else ""}</p>
  <dl class="pd-dl">
    <div><dt>이용시간</dt><dd>{esc(x["h"] or "정보 없음")}</dd></div>
    <div><dt>문의</dt><dd>{esc(x["tel"] or "—")}</dd></div>
    <div><dt>등록</dt><dd class="mono">{esc(x["reg"] or "—")}</dd></div>
  </dl>
</li>""" for i, x in enumerate(kp))
    kp_center = c["center"]
    if kp and kp[0]["la"] is not None:
        pass
    ev_map = pd_map_html("parking", slug, "../../", kp_center, c["zoom"], c["name"] + " 한전 전기차 충전소 지도")
    ev_map = ev_map.replace('data-kind="parking"', 'data-kind="ev" data-path="ev.kepco.items"')
    ev_section = f"""
  <section class="wrap sec" id="ev" aria-label="전기차 충전소">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])} 전기차 충전소</h2><p>한국전력공사가 운영하는 충전소 {comma(len(kp))}곳과 한국환경공단 등록 충전기 현황입니다.</p></div>
    <div class="pd-note"><b>한국환경공단 등록 충전기 {comma(env['chargers'])}기</b> — 급속 {comma(env['fast'])}기 · 완속 {comma(env['slow'])}기
      (충전소 {comma(env['stations'])}곳). 파일 기준일 2022-10-27이며 200,000행 상한으로 잘린 파일이라 실제보다 적을 수 있습니다.
      위경도가 없어 지도에는 표시하지 않습니다.</div>
    {('<p class="pd-subhead"><b>한전 충전소 위치</b> — 좌표가 있는 ' + comma(kp_coord) + '곳을 지도에 표시합니다.</p>' + ev_map) if kp else ''}
    <ul class="pd-list pd-list--compact">{kp_cards}</ul>
    {pd_src("ev_kepco", basis=d["ev"]["kepco"]["basis"])}
    {pd_src("ev_env", basis=env["basis"], extra="20만행 상한·좌표 없음")}
  </section>"""

    faq_items = _city_parking_faqs(c, items, free, paid, mixed, basis, kp, env)
    body = f"""<main id="main">
  {crumb_html([("홈", "../../"), (c["short"], "../"), ("공영주차장·EV", None)])}
  <section class="wrap hero hero--sub">
    <p class="kick">{esc(c["name"])} · 공영주차장 · 전기차 충전소</p>
    <h1 class="h1">{esc(c["short"])} 공영주차장<br><em>· 전기차 충전소</em></h1>
    <p class="lede">전국주차장정보표준데이터({esc(kr_date(basis))} 기준)의 {esc(c["name"])} 공영주차장 <strong>{comma(n)}곳</strong>과
      한전 전기차 충전소 {comma(len(kp))}곳, 환경공단 등록 충전기 {comma(env["chargers"])}기를 정리했습니다.</p>
    <ul class="hero__meta">
      <li><b class="mono">{comma(n)}</b><span>공영주차장</span></li>
      <li><b class="mono">{comma(free)}</b><span>무료</span></li>
      <li><b class="mono">{comma(len(kp))}</b><span>한전 EV 충전소</span></li>
      <li><b class="mono">{comma(env["fast"])}</b><span>환경공단 급속 충전기</span></li>
    </ul>
  </section>

  <section class="wrap sec pd-scope" data-pd-scope aria-label="공영주차장 목록">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])} 공영주차장 {comma(n)}곳</h2></div>
    {callout}
    {tools}
    {pd_map_html(key, slug, "../../", c["center"], c["zoom"], c["name"] + " 공영주차장 지도").replace('data-kind="parking"', 'data-kind="parking" data-path="parking.items"')}
    <ul class="pd-list">{''.join(cards)}</ul>
    <div class="more-wrap"><button class="btn btn--ghost" type="button" data-pd-more hidden>더 보기</button></div>
    {pd_src("parking", basis=basis, extra="공영 주차장만 수록")}
  </section>
{ev_section}

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])}의 다른 생활 정보</h2></div>
    {pd_other_city_links(slug, "parking", "../../", c)}
  </section>

  <section class="wrap sec" id="faq">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faq_items)}
    {report_link(c["name"] + " 공영주차장")}
  </section>
</main>"""
    ld_items = [(f'{x["n"]} ({x["fee"]}·{x["ty"]})', f'{SITE}/{slug}/parking/#parking-{i + 1}') for i, x in enumerate(items[:20])]
    return _pd_finish_city(
        out, key, slug,
        (f"{c['short']} 공영주차장 {n}곳·EV 충전소 — 무료 {free}곳" if free else f"{c['short']} 공영주차장 {n}곳·EV 충전소"),
        (f"{c['short']} 공영주차장·EV 충전소" if free else f"{c['short']} 공영주차장·EV"),
        f"{c['name']} 공영주차장 {n}곳(무료 {free}곳)의 요금·운영시간·구획수와 한전 전기차 충전소 {len(kp)}곳을 지도로 찾아보세요. "
        f"전국주차장정보표준데이터({basis} 기준).",
        body, ld_items, faq_items)


def _city_parking_faqs(c, items, free, paid, mixed, basis, kp, env):
    if free:
        faq1 = (f"{c['short']} 무료 공영주차장은 어디 있나요?",
                f"전국주차장정보표준데이터({basis} 기준)에 {c['name']} 무료 공영주차장은 {comma(free)}곳이 등록되어 있습니다. "
                f"위 목록에서 요금 [무료] 필터를 누르면 무료 주차장만 모아 볼 수 있습니다. "
                f"무료 {comma(free)}곳 · 유료 {comma(paid)}곳" + (f" · 혼합 {comma(mixed)}곳" if mixed else "") + "입니다.")
    else:
        faq1 = (f"{c['short']} 무료 공영주차장은 없나요?",
                f"전국주차장정보표준데이터({basis} 기준)에는 {c['name']}의 무료 공영주차장이 0곳으로 등록되어 있습니다. "
                f"유료 공영 {comma(paid)}곳" + (f"·혼합 {comma(mixed)}곳" if mixed else "") + "이 등록되어 있으니 위 목록에서 요금과 운영시간을 확인하세요. "
                "표준데이터에 등록되지 않은 무료 개방 주차장은 시청 누리집에서 확인해야 합니다.")
    return [
        faq1,
        ("주차 요금과 운영시간은 정확한가요?",
         "주차장별 데이터 기준일이 다르며, 공공데이터에 등록된 요금·운영시간을 그대로 보여 줍니다. "
         "요금 정보가 비어 있는 유료 주차장은 현장 안내판이나 관리기관에 확인하세요."),
        ("전기차 충전소가 지금 비어 있는지 알 수 있나요?",
         f"아니요. 한전 충전소 {len(kp)}곳은 2025-12-31 기준 위치·이용시간 자료이고, 환경공단 충전기 {comma(env['chargers'])}기는 2022-10-27 파일 요약입니다. "
         "실시간 충전 가능 여부는 환경부 '전기차 충전소 정보' 앱이나 운영기관에서 확인하세요."),
        ("내 주변 거리순 정렬은 어떻게 쓰나요?",
         "[내 주변 거리순]을 누르고 위치 권한을 허용하면 현재 위치에서 가까운 주차장부터 거리와 함께 정렬합니다. "
         "위치는 브라우저 안 거리 계산에만 쓰고 서버로 보내지 않습니다. 위치를 허용하지 않으면 안내 문구만 표시되고 목록은 그대로 남습니다."),
    ]


def _city_night_clinic(out, slug):
    key = "night-clinic"
    c = CFG.CITY_BY_SLUG[slug]
    d = PUBLIC_DATA[key][slug]
    items = d["items"]
    own = d["own"]
    n = len(items)
    near_n = n - own
    if own:
        center, zoom = c["center"], c["zoom"]
    else:
        center = [items[0]["la"], items[0]["ln"]]
        zoom = 11
    cards = []
    for i, x in enumerate(items):
        tel_digits = re.sub(r"\D", "", x["tel"] or "")
        tel_html = f'<a class="mono" href="tel:{tel_digits}">{esc(x["tel"])}</a>' if x["tel"] else '<span class="muted">전화번호 정보 없음</span>'
        badge = ('<span class="badge pd-badge pd-badge--lc">이 도시</span>' if x["own"]
                 else f'<span class="badge pd-badge">{esc(x["city"])} · 약 {x["km"]}km</span>')
        cards.append(f"""<li class="pd-card" id="clinic-{i + 1}" data-pd-item>
  <div class="pd-card__head"><h3>{esc(x["n"])}</h3><div class="pd-badges"><span class="badge pd-badge">{esc(x["g"])}</span>{badge}</div></div>
  <p class="pd-addr">{esc(x["a"])}</p>
  <dl class="pd-dl">
    <div><dt>대표전화</dt><dd>{tel_html}</dd></div>
    <div><dt>기관구분</dt><dd>{esc(x["g"])}</dd></div>
    <div><dt>위치</dt><dd>{esc(x["city"])}{(' · ' + esc(c["short"]) + '청 기준 약 ' + str(x["km"]) + 'km') if not x["own"] and x["km"] is not None else ''}</dd></div>
  </dl>
  <p class="pd-card__foot">{_pd_map_links(c["name"], x["n"])}</p>
</li>""")
    if own:
        head_note = (f'<div class="pd-note"><b>{esc(c["name"])}에는 달빛어린이병원이 {comma(own)}곳 있습니다.</b> '
                     f'국립중앙의료원이 안내하는 경기도 달빛어린이병원 목록(2026-12-24 확인) 기준입니다. '
                     f'방문 전에 대표전화로 진료시간과 휴일 운영 여부를 확인하세요.</div>')
        faq1 = (f"{c['short']}에 달빛어린이병원이 있나요?",
                f"네. 국립중앙의료원 경기도 목록(2026-12-24 확인)에 {c['name']} 달빛어린이병원은 {own}곳({', '.join(x['n'] for x in items if x['own'])})이 있습니다. "
                "진료시간은 병원마다 다르니 방문 전에 대표전화로 확인하세요.")
        title_core = f"{c['short']} 달빛어린이병원 {own}곳 — 위치·전화"
        title_alt = f"{c['short']} 달빛어린이병원 {own}곳"
        desc_main = f"{c['name']} 달빛어린이병원 {own}곳의 위치·대표전화를 확인하세요. 국립중앙의료원 경기도 목록(2026-12-24 확인) 기준이며 응급 증상은 119 안내."
    else:
        near_txt = ", ".join(f'{x["n"]}({x["city"]} 약 {x["km"]}km)' for x in items[:2])
        head_note = (f'<div class="pd-note pd-note--warn"><b>국립중앙의료원 목록에 {esc(c["name"])} 달빛어린이병원은 없습니다.</b> '
                     f'경기도 45곳 목록(2026-12-24 확인)을 확인한 결과 {esc(c["name"])}에는 없어, '
                     f'{esc(c["short"])}청이 있는 곳을 기준으로 가까운 인접 시 병원 {comma(near_n)}곳을 거리순으로 안내합니다: {esc(near_txt)}. '
                     f'거리는 직선거리이므로 실제 이동 시간은 지도 앱에서 확인하세요.</div>')
        faq1 = (f"{c['short']}에 달빛어린이병원이 없나요?",
                f"네. 국립중앙의료원이 안내하는 경기도 달빛어린이병원 45곳(2026-12-24 확인)에 {c['name']}는 없습니다. "
                f"위 목록에는 {c['short']}청 기준으로 가까운 인접 시 병원 {n}곳을 거리순으로 안내했습니다: {near_txt}.")
        title_core = f"{c['short']} 달빛어린이병원 없음 — 가까운 곳 {n}곳"
        title_alt = f"{c['short']} 달빛어린이병원 — 가까운 곳 {n}곳"
        desc_main = f"국립중앙의료원 경기도 달빛어린이병원 목록에 {c['name']}는 없습니다. {c['short']}청 기준 가까운 인접 시 병원 {n}곳을 거리·전화와 함께 안내합니다."
    faqs = [
        faq1,
        ("달빛어린이병원에 언제 가면 되나요?",
         "달빛어린이병원은 밤이나 휴일에 아이가 아플 때 소아 진료를 도울 수 있도록 지정된 병원입니다. "
         "국립중앙의료원 공개 목록에는 병원별 진료시간이 없어 이 페이지에 표시하지 않았습니다. 방문 전에 대표전화로 확인하세요."),
        ("응급 상황이면 어디로 가야 하나요?",
         "달빛어린이병원은 응급실이 아닙니다. 숨쉬기 힘들거나 의식이 없는 등 응급 증상이면 바로 119에 연락하세요. "
         "응급의료포털(e-gen.or.kr)에서 가까운 응급실도 확인할 수 있습니다."),
        ("이 목록은 최신인가요?",
         "국립중앙의료원 누리집의 경기도 달빛어린이병원 목록을 2026-12-24에 확인한 값입니다. 지정이 바뀌면 목록이 달라질 수 있으니 "
         "응급의료포털 달빛어린이병원 안내에서도 확인하세요."),
    ]
    body = f"""<main id="main">
  {crumb_html([("홈", "../../"), (c["short"], "../"), ("달빛어린이병원", None)])}
  <section class="wrap hero hero--sub">
    <p class="kick">{esc(c["name"])} · 달빛어린이병원 · 응급 안내</p>
    <h1 class="h1">{esc(c["short"])} 달빛어린이병원{' <em>' + str(own) + '곳</em>' if own else '<br><em>가까운 곳 ' + str(n) + '곳</em>'}</h1>
    <p class="lede">국립중앙의료원이 안내하는 경기도 달빛어린이병원 목록({esc(kr_date(CFG.BUILD_DATE))} 확인)을 바탕으로 정리했습니다.</p>
    <ul class="hero__meta">
      <li><b class="mono">{comma(own)}</b><span>{esc(c["short"])} 자체 병원</span></li>
      <li><b class="mono">{comma(near_n)}</b><span>가까운 인접 시 병원</span></li>
      <li><b class="mono">119</b><span>응급 증상 시</span></li>
      <li><b class="mono">{esc(kr_date(CFG.BUILD_DATE))}</b><span>목록 확인일</span></li>
    </ul>
  </section>

  <section class="wrap sec">
    {head_note}
    <div class="pd-note pd-note--warn"><b>응급 증상이면 119</b> — 달빛어린이병원은 응급실이 아닙니다.
      숨쉬기 힘들거나 의식이 없는 등 응급 증상이면 바로 119에 연락하세요.
      <a href="https://www.e-gen.or.kr/moonlight/main.do" rel="noopener">응급의료포털 달빛어린이병원 안내 <span aria-hidden="true">↗</span></a></div>
  </section>

  <section class="wrap sec" aria-label="달빛어린이병원 목록">
    <div class="sec__head"><h2 class="h2">{'달빛어린이병원 ' + str(own) + '곳' if own else '가까운 달빛어린이병원 ' + str(n) + '곳'}</h2></div>
    {pd_map_html(key, slug, "../../", center, zoom, c["name"] + " 달빛어린이병원 지도").replace('data-kind="night-clinic"', 'data-kind="night-clinic" data-path="items"')}
    <ul class="pd-list">{''.join(cards)}</ul>
    {pd_src("night-clinic", basis=CFG.BUILD_DATE, extra="국립중앙의료원 누리집 목록 기준")}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])}의 다른 생활 정보</h2></div>
    {pd_other_city_links(slug, "night-clinic", "../../", c)}
  </section>

  <section class="wrap sec" id="faq">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    {report_link(c["name"] + " 달빛어린이병원")}
  </section>
</main>"""
    ld_items = [(f'{x["n"]} ({x["g"]}, {x["city"]})', f'{SITE}/{slug}/night-clinic/#clinic-{i + 1}') for i, x in enumerate(items[:20])]
    return _pd_finish_city(out, key, slug, title_core, title_alt, desc_main, body, ld_items, faqs)


def _city_library(out, slug):
    key = "library"
    c = CFG.CITY_BY_SLUG[slug]
    d = PUBLIC_DATA[key][slug]
    items = d["items"]
    n = len(items)
    ty_counts = collections.Counter(x["ty"] for x in items).most_common()
    pub = sum(1 for x in items if x["ty"] == "공공도서관")
    small = sum(1 for x in items if x["ty"] == "작은도서관")
    basis = d["basis"]
    chips = [("", "전체", n)] + [(k, k, v) for k, v in ty_counts]
    tools = pd_tools(chips, "도서관 이름·주소 검색", f"{comma(n)}곳")
    cards = []
    for i, x in enumerate(items):
        wd = pd_hours(x["wd"], "정보 없음")
        sat = pd_hours(x["sat"], "휴관으로 등록")
        hol = pd_hours(x["hol"], "휴관으로 등록")
        seats = (f'{pd_count(x["seats"])}석' if x["seats"] else "정보 없음")
        books = (f'{pd_count(x["books"])}권' if x["books"] else "정보 없음")
        lon = (f'대출 {pd_count(x["lon"])}권 · {pd_count(x["londays"])}일' if x["lon"] else "")
        foot = ""
        if x["tel"]:
            foot += f'<a class="mono" href="tel:{re.sub(r"[^0-9]", "", x["tel"])}">{esc(x["tel"])}</a>'
        if x["home"]:
            foot += f'<a class="pd-ext" href="{esc(x["home"])}" rel="noopener" target="_blank">도서관 홈페이지 <span aria-hidden="true">↗</span></a>'
        foot += _pd_map_links(c["name"], x["n"])
        t = f'{x["n"]} {x["ty"]} {x["a"]} {x["closed"]} {x["org"]}'
        cards.append(f"""<li class="pd-card" id="lib-{i + 1}" data-pd-item data-g="{esc(x["ty"])}" data-t="{esc(t)}" data-la="{x["la"] or ""}" data-ln="{x["ln"] or ""}">
  <div class="pd-card__head"><h3>{esc(x["n"])}</h3><div class="pd-badges"><span class="badge pd-badge">{esc(x["ty"])}</span></div></div>
  <p class="pd-addr">{esc(x["a"])}</p>
  <dl class="pd-dl">
    <div><dt>평일</dt><dd class="mono">{esc(wd)}</dd></div>
    <div><dt>토요일</dt><dd class="mono">{esc(sat)}</dd></div>
    <div><dt>공휴일</dt><dd class="mono">{esc(hol)}</dd></div>
    <div><dt>휴관일</dt><dd>{esc(x["closed"] or "정보 없음")}</dd></div>
    <div><dt>좌석·장서</dt><dd>열람좌석 {esc(seats)} · 도서 {esc(books)}{(' · ' + esc(lon)) if lon else ''}</dd></div>
    <div><dt>기준일</dt><dd class="mono">{esc(x["basis"] or "-")}</dd></div>
  </dl>
  <p class="pd-card__foot">{foot}</p>
</li>""")
    small_note = ""
    if small == 0:
        small_note = ('<div class="pd-note pd-note--warn"><b>표준데이터에 이 도시의 작은도서관은 등록되어 있지 않습니다.</b> '
                      '전국도서관표준데이터(15013109)에는 시·군이 등록한 도서관만 들어 있어, 위 목록에도 공공도서관 등 등록된 도서관만 표시합니다. '
                      '동네 작은도서관은 시·군 도서관 누리집에서 확인하세요.</div>')
    faqs = [
        (f"{c['short']}에는 도서관이 몇 곳 있나요?",
         f"전국도서관표준데이터({basis or '기준일 미상'} 기준)에 {c['name']} 도서관은 {comma(n)}곳이 등록되어 있습니다. "
         + " · ".join(f"{k} {comma(v)}곳" for k, v in ty_counts) + "입니다."),
        ("운영시간과 휴관일은 정확한가요?",
         "표준데이터에 등록된 평일·토요일·공휴일 운영시간과 휴관일을 그대로 보여 줍니다. "
         "00:00~00:00으로 등록된 요일은 '휴관으로 등록'으로 표시했습니다. 임시 휴관은 도서관 누리집이나 전화로 확인하세요."),
        ("도서관마다 기준일이 다른가요?",
         "네. 도서관별 데이터 기준일자를 카드에 표시했습니다. 기준일이 오래된 도서관은 운영시간·좌석·장서 수가 실제와 다를 수 있습니다."),
        ("열람좌석과 대출 권수는 어떻게 보나요?",
         "카드의 '좌석·장서' 줄에서 열람좌석수, 자료수(도서), 대출 가능 권수·일수를 확인할 수 있습니다. 값이 비어 있으면 표준데이터에 등록되지 않은 것입니다."),
    ]
    body = f"""<main id="main">
  {crumb_html([("홈", "../../"), (c["short"], "../"), ("도서관", None)])}
  <section class="wrap hero hero--sub">
    <p class="kick">{esc(c["name"])} · 도서관</p>
    <h1 class="h1">{esc(c["short"])} 도서관 <em>{comma(n)}곳</em></h1>
    <p class="lede">전국도서관표준데이터({esc(basis or "기준일 미상")} 기준)에 등록된 {esc(c["name"])} 도서관
      <strong>{comma(n)}곳</strong>의 운영시간·휴관일·열람좌석·도서 수를 정리했습니다.</p>
    <ul class="hero__meta">
      <li><b class="mono">{comma(n)}</b><span>도서관</span></li>
      <li><b class="mono">{comma(pub)}</b><span>공공도서관</span></li>
      <li><b class="mono">{comma(small)}</b><span>작은도서관</span></li>
      <li><b class="mono">{esc(kr_date(basis or "-"))}</b><span>데이터 기준일</span></li>
    </ul>
  </section>

  <section class="wrap sec pd-scope" data-pd-scope aria-label="도서관 목록">
    {small_note}
    {tools}
    {pd_map_html(key, slug, "../../", c["center"], c["zoom"], c["name"] + " 도서관 지도").replace('data-kind="library"', 'data-kind="library" data-path="items"')}
    <ul class="pd-list">{''.join(cards)}</ul>
    <div class="more-wrap"><button class="btn btn--ghost" type="button" data-pd-more hidden>더 보기</button></div>
    {pd_src("library", basis=basis)}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])}의 다른 생활 정보</h2></div>
    {pd_other_city_links(slug, "library", "../../", c)}
  </section>

  <section class="wrap sec" id="faq">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    {report_link(c["name"] + " 도서관")}
  </section>
</main>"""
    ld_items = [(f'{x["n"]} ({x["ty"]})', f'{SITE}/{slug}/library/#lib-{i + 1}') for i, x in enumerate(items[:20])]
    return _pd_finish_city(
        out, key, slug,
        f"{c['short']} 도서관 {n}곳 — 운영시간·휴관일·좌석", f"{c['short']} 도서관 {n}곳 — 운영시간·휴관일",
        f"{c['name']} 도서관 {n}곳(공공 {pub}곳·작은 {small}곳)의 운영시간, 휴관일, 열람좌석, 도서 수를 지도와 함께 찾아보세요. "
        f"전국도서관표준데이터({basis or '기준일 미상'} 기준).",
        body, ld_items, faqs)


def _pd_dong_of(addr):
    for part in (addr or "").replace("(", " ").replace(")", " ").split():
        if re.fullmatch(r"[가-힣0-9]{1,6}(?:동|읍|면)", part):
            return part
    return "기타"


def _pd_waste_discharge_rows(raw):
    rows = []
    if len(raw) <= 20:
        for x in raw:
            region = esc(x["g"])
            if x["t"] and x["t"] not in (x["g"], "없음"):
                region += f' <span class="muted">— {esc(x["t"])}</span>'
            rows.append(dict(x, region_html=region))
    else:
        groups = collections.OrderedDict()
        for x in raw:
            k = (x["pt"], x["ld"], x["fd"], x["rd"], x["lt"], x["ft"], x["rt"], x["no"],
                 x["dept"], x["tel"], x["basis"])
            groups.setdefault(k, [])
            nm = x["t"] if x["t"] not in ("", "없음") else x["g"]
            if nm and nm not in groups[k]:
                groups[k].append(nm)
        for k, names in groups.items():
            pt, ld, fd, rd, lt, ft, rt, no, dept, tel, basis = k
            rows.append({
                "pt": pt, "ld": ld, "fd": fd, "rd": rd, "lt": lt, "ft": ft, "rt": rt, "no": no,
                "dept": dept, "tel": tel, "basis": basis,
                "region_html": esc(", ".join(names)) + f' <span class="muted">({len(names)}곳)</span>',
                "_search": " ".join(names),
            })
    return rows


def _city_waste(out, slug):
    key = "waste"
    c = CFG.CITY_BY_SLUG[slug]
    d = PUBLIC_DATA[key][slug]
    dis_raw = d["discharge"]["items"]
    dis_rows = _pd_waste_discharge_rows(dis_raw)
    dis_basis = d["discharge"]["basis"]
    dis_dates = d["discharge"]["dates"]
    bulky = d["bulky"]["items"]
    bulky_basis = d["bulky"]["basis"]
    bins = d["bins"]["items"]
    bins_basis = d["bins"]["basis"]
    link_label, link_url = (c["links"][0] if c.get("links") else ("시청 누리집", "https://www.gg.go.kr/"))
    dis_old = dis_basis and dis_basis < "2025-01-01"

    # ── 1. 배출요일 표
    dtrs = []
    for i, x in enumerate(dis_rows):
        old = x["basis"] < "2025-01-01"
        old_b = ' <span class="badge pd-badge pd-old">기준일 오래됨</span>' if old else ""
        ld_cell = (esc(x["ld"] or "—") + (f'<br><span class="mono">{esc(x["lt"])}</span>' if x["lt"] else ""))
        fd_cell = (esc(x["fd"] or "—") + (f'<br><span class="mono">{esc(x["ft"])}</span>' if x["ft"] else ""))
        rd_cell = (esc(x["rd"] or "—") + (f'<br><span class="mono">{esc(x["rt"])}</span>' if x["rt"] else ""))
        ser = " ".join(str(v) for v in (x.get("_search", ""), x["g"] if "g" in x else "", x["pt"], x["ld"], x["fd"], x["rd"], x["no"], x["dept"]))
        dtrs.append(f"""<tr data-pd-row data-g="{esc(x["ld"])}" data-t="{esc(ser)}">
  <th scope="row">{x["region_html"]}<br><span class="muted">{esc(x["pt"] or "")}</span></th>
  <td>{ld_cell}</td><td>{fd_cell}</td><td>{rd_cell}</td>
  <td>{esc(x["no"] or "—")}</td>
  <td>{esc(x["dept"] or "")}{('<br><span class="mono">' + esc(x["tel"]) + '</span>') if x["tel"] else ""}</td>
  <td class="mono">{esc(x["basis"] or "-")}{old_b}</td>
</tr>""")
    dis_table = f"""<div class="pd-tscope" data-pd-tscope>
      <div class="pd-tools pd-tools--table">
        <input class="pd-search" type="search" data-pd-tq placeholder="{esc(c['short'])} 배출 구역·도로 이름으로 찾기" autocomplete="off" aria-label="배출 구역 검색">
        <span class="muted pd-count" data-pd-tcount></span>
      </div>
      <div class="table-wrap"><table class="pd-table pd-table--waste">
        <thead><tr><th scope="col">구역·대상 지역</th><th scope="col">생활쓰레기</th><th scope="col">음식물</th><th scope="col">재활용</th><th scope="col">미수거일</th><th scope="col">문의</th><th scope="col">기준일</th></tr></thead>
        <tbody>{''.join(dtrs)}</tbody>
      </table></div>
      <div class="more-wrap"><button class="btn btn--ghost" type="button" data-pd-tmore hidden>더 보기</button></div>
    </div>"""
    if dis_basis and len(dis_dates) > 1:
        dates_txt = ", ".join(f"{k} {v}건" for k, v in sorted(dis_dates.items(), reverse=True))
        dis_note = f'<p class="source-note">구역마다 데이터 기준일이 다릅니다: {esc(dates_txt)}.</p>'
    else:
        dis_note = ""

    # ── 2. 대형폐기물
    if bulky:
        cats = collections.Counter(x["c"] for x in bulky).most_common()
        tchips = "".join(
            f'<button type="button" class="chip pd-chip{" is-on" if i == 0 else ""}" data-pd-tf="{esc(v)}">{esc(lbl)} <b>{comma(cnt)}</b></button>'
            for i, (v, lbl, cnt) in enumerate([("", "전체", len(bulky))] + [(k, k, v) for k, v in cats]))
        btrs = []
        for i, x in enumerate(bulky):
            fee_txt = "무료" if x["fee"] == 0 else pd_won(x["fee"])
            ser = f'{x["n"]} {x["c"]} {x["s"]} {fee_txt}'
            btrs.append(f"""<tr data-pd-row data-g="{esc(x["c"])}" data-t="{esc(ser)}">
  <th scope="row">{esc(x["n"])}</th><td>{esc(x["c"])}</td><td>{esc(x["s"] or "—")}</td>
  <td class="num mono">{esc(fee_txt)}</td></tr>""")
        bulky_html = f"""<div class="pd-tscope" data-pd-tscope>
      <div class="chips pd-chips" role="group" aria-label="대형폐기물 구분">{tchips}</div>
      <div class="pd-tools pd-tools--table">
        <input class="pd-search" type="search" data-pd-tq placeholder="품명으로 찾기 (예: 장롱, 냉장고, 매트리스)" autocomplete="off" aria-label="대형폐기물 품명 검색">
        <span class="muted pd-count" data-pd-tcount></span>
      </div>
      <div class="table-wrap"><table class="pd-table">
        <thead><tr><th scope="col">품명</th><th scope="col">구분</th><th scope="col">규격</th><th scope="col">수수료</th></tr></thead>
        <tbody>{''.join(btrs)}</tbody>
      </table></div>
      <div class="more-wrap"><button class="btn btn--ghost" type="button" data-pd-tmore hidden>더 보기</button></div>
    </div>"""
        bulky_src = pd_src("bulky", basis=bulky_basis)
    else:
        bulky_html = f"""<div class="pd-empty">
      <h3>표준데이터에 대형폐기물 수수료가 등록되어 있지 않습니다</h3>
      <p class="body-p">{esc(c["name"])}는 전국대형폐기물수거수수료정보표준데이터(15114146)에 등록된 자료가 없습니다(2026-12-24 확인).
        실제 신고·배출 전에 시청 누리집의 대형폐기물 수수료 안내에서 품목별 금액을 확인하세요.</p>
      <p class="pd-empty__links"><a class="btn btn--ghost" href="{esc(link_url)}" rel="noopener" target="_blank">{esc(c["short"])}청 공식 안내 <span aria-hidden="true">↗</span></a></p>
    </div>"""
        bulky_src = pd_src("bulky", basis="자료 없음(공백 안내)", extra="15114146에 해당 시·군 미등록")

    # ── 3. 의류수거함
    if bins:
        bins_map = pd_map_html(key, slug, "../../", c["center"], c["zoom"], c["name"] + " 의류수거함 지도").replace(
            'data-kind="waste"', 'data-kind="bins" data-path="bins.items"')
        if len(bins) <= 250:
            bcards = []
            for i, x in enumerate(bins):
                t = f'{x["n"]} {x["a"]} {x["lot"]} {x["dtl"]} {x["org"]}'
                dtl = f' <span class="muted">({esc(x["dtl"])})</span>' if x["dtl"] else ""
                meta = esc(x["org"] or "") + ((' · 기준일 ' + esc(x["basis"])) if x["basis"] else "")
                bcards.append(f"""<li class="pd-card pd-card--sm" id="bin-{i + 1}" data-pd-item data-t="{esc(t)}" data-la="{x["la"] or ""}" data-ln="{x["ln"] or ""}">
  <div class="pd-card__head"><h3>{esc(x["n"] or "의류수거함")}</h3></div>
  <p class="pd-addr">{esc(x["a"])}{dtl}</p>
  <p class="pd-meta muted">{meta}</p>
</li>""")
            bins_extra = f'<ul class="pd-list pd-list--compact">{"" .join(bcards)}</ul>'
        else:
            dongs = collections.Counter(_pd_dong_of(x["lot"] or x["a"]) for x in bins).most_common()
            drows = "".join(f'<tr><th scope="row">{esc(k)}</th><td class="num mono">{comma(v)}</td></tr>' for k, v in dongs)
            bins_extra = (f'<div class="table-wrap"><table class="cat-table pd-table pd-table--num pd-table--narrow">'
                          f'<thead><tr><th scope="col">동·읍·면 (주소 기준)</th><th scope="col">의류수거함</th></tr></thead>'
                          f'<tbody>{drows}</tbody></table></div>'
                          f'<p class="source-note">{esc(c["short"])} 의류수거함은 {comma(len(bins))}곳으로 많아 개별 목록 대신 동별 개수와 지도만 표시합니다. 지도를 확대해 위치를 확인하세요.</p>')
        bins_html = f"""{bins_map}{bins_extra}"""
        bins_src = pd_src("bins", basis=bins_basis)
    else:
        bins_html = f"""<div class="pd-empty">
      <h3>표준데이터에 의류수거함 자료가 등록되어 있지 않습니다</h3>
      <p class="body-p">전국의류수거함표준데이터(15139214)에는 {esc(c["name"])} 자료가 없습니다(2026-12-24 확인).
        경기도에서는 수원·평택·안양·가평·구리·용인·과천 7개 시·군만 등록되어 있습니다.
        동네 의류수거함 위치는 시청 분리배출 안내나 동 행정복지센터에서 확인하세요.</p>
      <p class="pd-empty__links"><a class="btn btn--ghost" href="{esc(link_url)}" rel="noopener" target="_blank">{esc(c["short"])}청 공식 안내 <span aria-hidden="true">↗</span></a></p>
    </div>"""
        bins_src = pd_src("bins", basis="자료 없음(공백 안내)", extra="15139214에 해당 시·군 미등록")

    faqs = _city_waste_faqs(c, dis_raw, dis_rows, dis_basis, bulky, bins, link_url, bulky_basis, bins_basis)
    body = f"""<main id="main">
  {crumb_html([("홈", "../../"), (c["short"], "../"), ("생활쓰레기·대형폐기물", None)])}
  <section class="wrap hero hero--sub">
    <p class="kick">{esc(c["name"])} · 생활쓰레기 · 대형폐기물 · 의류수거함</p>
    <h1 class="h1">{esc(c["short"])} 생활쓰레기<br><em>· 대형폐기물 · 의류수거함</em></h1>
    <p class="lede">{esc(c["name"])}의 생활쓰레기 배출요일({esc(kr_date(dis_basis or "-"))} 기준),
      대형폐기물 수수료({'%s개 항목' % comma(len(bulky)) if bulky else '자료 없음'}), 의류수거함({'%s곳' % comma(len(bins)) if bins else '자료 없음'})을 한 페이지에 정리했습니다.</p>
    <ul class="hero__meta">
      <li><b class="mono">{comma(len(dis_rows))}</b><span>배출요일 구역·묶음</span></li>
      <li><b class="mono">{comma(len(bulky)) if bulky else "—"}</b><span>대형폐기물 항목</span></li>
      <li><b class="mono">{comma(len(bins)) if bins else "—"}</b><span>의류수거함</span></li>
      <li><b class="mono">{esc(kr_date(dis_basis or "-"))}</b><span>배출요일 기준일</span></li>
    </ul>
  </section>

  <section class="wrap sec" id="discharge">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])} 생활쓰레기 배출요일</h2><p>구역·도로별 배출요일과 시간, 미수거일입니다. 검색창에 동네나 도로 이름을 넣어 찾아보세요.</p></div>
    {('<div class="pd-note pd-note--warn"><b>기준일이 오래된 자료입니다.</b> 이 도시 배출요일 자료의 기준일은 ' + esc(dis_basis) + '입니다. 그 뒤 배출요일·시간이 바뀌었을 수 있으니 시청 최신 안내를 함께 확인하세요.</div>') if dis_old else ''}
    {dis_table}
    {dis_note}
    {pd_src("waste_discharge", basis=dis_basis)}
  </section>

  <section class="wrap sec" id="bulky">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])} 대형폐기물 수수료</h2><p>{'품명이나 규격으로 찾아 수수료를 확인하세요.' if bulky else '표준데이터에 등록된 자료가 없어 시청 안내로 연결합니다.'}</p></div>
    {bulky_html}
    {bulky_src}
  </section>

  <section class="wrap sec" id="bins">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])} 의류수거함</h2><p>{'지도와 목록에서 동네 의류수거함을 찾아보세요.' if bins else '전국의류수거함표준데이터에 이 도시 자료가 등록되어 있지 않습니다.'}</p></div>
    {bins_html}
    {bins_src}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])}의 다른 생활 정보</h2></div>
    {pd_other_city_links(slug, "waste", "../../", c)}
  </section>

  <section class="wrap sec" id="faq">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    {report_link(c["name"] + " 생활쓰레기·대형폐기물")}
  </section>
</main>"""
    ld_items = [(f'{c["short"]} 생활쓰레기 배출요일', f'{SITE}/{slug}/waste/#discharge'),
                (f'{c["short"]} 대형폐기물 수수료', f'{SITE}/{slug}/waste/#bulky'),
                (f'{c["short"]} 의류수거함', f'{SITE}/{slug}/waste/#bins')]
    return _pd_finish_city(
        out, key, slug,
        f"{c['short']} 쓰레기 배출요일·대형폐기물 수수료·의류수거함", f"{c['short']} 쓰레기 배출요일·대형폐기물",
        f"{c['name']} 생활쓰레기 배출요일({dis_basis or '기준일 미상'} 기준), 대형폐기물 수수료 {len(bulky) if bulky else 0}개 항목, "
        f"의류수거함 {len(bins) if bins else 0}곳을 한 페이지에 정리했습니다. 행안부·환경부 공공데이터 기준일을 함께 표시합니다.",
        body, ld_items, faqs)


def _city_waste_faqs(c, dis_raw, dis_rows, dis_basis, bulky, bins, link_url, bulky_basis="", bins_basis=""):
    lds = collections.Counter(x["ld"] for x in dis_raw).most_common()
    if len(lds) == 1:
        x0 = dis_raw[0]
        faq1 = (f"{c['short']} 생활쓰레기는 언제 버리나요?",
                f"생활쓰레기배출정보({dis_basis} 기준)에 따르면 {c['name']}는 {x0['ld']}요일 "
                f"{x0['lt']} 시간대에 '{x0['pt']}' 방식으로 배출하고, 미수거일은 '{x0['no'] or '없음'}'입니다. "
                f"음식물쓰레기 {x0['fd']} {x0['ft']} · 재활용 {x0['rd']} {x0['rt']}입니다.")
    else:
        top = lds[0][0] if lds else ""
        faq1 = (f"{c['short']} 생활쓰레기는 언제 버리나요?",
                f"{c['name']}는 구역·도로마다 배출요일이 달라 위 표를 보고 찾아야 합니다({len(dis_raw)}건, 기준일 {dis_basis}). "
                f"가장 많은 배출요일은 '{top}'이며, 검색창에 동네나 도로 이름을 넣으면 해당 구역만 볼 수 있습니다.")
    if bulky:
        cats = collections.Counter(x["c"] for x in bulky).most_common()
        faq2 = (f"{c['short']} 대형폐기물 수수료는 얼마인가요?",
                f"전국대형폐기물수거수수료정보표준데이터({bulky_basis or '기준일 미상'} 기준)에 {c['name']} 대형폐기물 항목은 "
                f"{comma(len(bulky))}개가 등록되어 있습니다. " + ", ".join(f"{k} {v}항목" for k, v in cats) + "입니다. "
                "위 표 검색창에서 품명을 찾아 규격별 수수료를 확인하세요.")
    else:
        faq2 = (f"{c['short']} 대형폐기물 수수료는 얼마인가요?",
                f"전국대형폐기물수거수수료정보표준데이터(15114146)에는 {c['name']} 자료가 등록되어 있지 않습니다. "
                "이 페이지는 수수료를 추정하지 않고, 시청 공식 안내로 연결합니다. 신고·배출 전에 시청 누리집에서 품목별 수수료를 확인하세요.")
    if bins:
        faq3 = (f"{c['short']} 의류수거함은 어디 있나요?",
                f"전국의류수거함표준데이터({bins_basis or '기준일 미상'} 기준)에 {c['name']} 의류수거함은 {comma(len(bins))}곳이 등록되어 있습니다. "
                "위 지도와 목록에서 위치를 확인하세요. 수거함 위치는 수시로 바뀔 수 있습니다.")
    else:
        faq3 = (f"{c['short']} 의류수거함은 어디 있나요?",
                f"전국의류수거함표준데이터(15139214)에는 {c['name']} 자료가 등록되어 있지 않습니다. "
                "이 페이지는 빈 목록을 채우지 않고 시청 분리배출 안내로 연결합니다.")
    old_any = any(x["basis"] < "2025-01-01" for x in dis_rows) or (bulky_basis and bulky_basis < "2025-01-01")
    faq4 = ("기준일이 오래된 자료도 있나요?",
            "네. 지자체가 등록한 기준일이 빠져 있거나 수년 전인 자료가 있습니다. 기준일이 2025년 이전인 행에는 '기준일 오래됨' 표시를 붙였으니 "
            "실제 배출 전에 시청 최신 안내를 확인하세요." if old_any else
            "이 도시 자료는 모두 2025년 이후 기준입니다. 다만 공공데이터 갱신에는 시간이 걸리므로 배출 전에 시청 안내를 한 번 더 확인하세요.")
    return [faq1, faq2, faq3, faq4]


def _pd_date_range(s, e):
    if not s:
        return "일정 미상"
    if not e or e == s:
        return f"{kr_date(s)}"
    if s[:4] == e[:4]:
        return f"{kr_date(s)} ~ {md(e)}"
    return f"{kr_date(s)} ~ {kr_date(e)}"


def _city_festivals(out, slug):
    key = "festivals"
    c = CFG.CITY_BY_SLUG[slug]
    d = PUBLIC_DATA[key][slug]
    items = d["items"]
    n = len(items)
    today = CFG.BUILD_DATE
    upcoming = sorted([x for x in items if (x["end"] or x["start"]) >= today], key=lambda x: (x["start"], x["end"], x["n"]))
    rest = [x for x in items if x not in upcoming]
    rest.sort(key=lambda x: (x["start"], x["end"], x["n"]), reverse=True)
    years = collections.Counter((x["start"] or "")[:4] for x in items)
    y26 = years.get("2026", 0)
    latest = max((x["start"] for x in items), default="")

    def card(x, idx):
        home = (f'<a class="pd-ext" href="{esc(x["home"])}" rel="noopener" target="_blank">축제 홈페이지 '
                f'<span aria-hidden="true">↗</span></a>' if x["home"] else "")
        tel = (f'<a class="mono" href="tel:{re.sub(r"[^0-9]", "", x["tel"])}">{esc(x["tel"])}</a>' if x["tel"] else "—")
        content = f'<p class="pd-fest-content">{esc(x["c"])}</p>' if x["c"] else ""
        host = x["host"] or "—"
        place = x["place"] or "—"
        return f"""<li class="pd-card" id="fest-{idx}" data-pd-item>
  <div class="pd-card__head"><h3>{esc(x["n"])}</h3><div class="pd-badges"><span class="badge pd-badge">{esc((x["start"] or "")[:4] or "연도 미상")}</span></div></div>
  <p class="pd-meta"><b class="mono">{esc(_pd_date_range(x["start"], x["end"]))}</b> · {esc(place)}</p>
  {content}
  <dl class="pd-dl">
    <div><dt>주관·주최</dt><dd>{esc(host)}</dd></div>
    <div><dt>문의</dt><dd>{tel}</dd></div>
    <div><dt>주소</dt><dd>{esc(x["a"] or "—")}</dd></div>
  </dl>
  <p class="pd-card__foot">{home}{_pd_map_links(c["name"], x["n"])}<span class="muted pd-basis">기준일 {esc(x["basis"] or "-")}</span></p>
</li>"""

    idx = 0
    upcoming_cards = []
    for x in upcoming:
        idx += 1
        upcoming_cards.append(card(x, idx))
    past_blocks = []
    by_year = collections.OrderedDict()
    for x in rest:
        y = (x["start"] or "")[:4] or "연도 미상"
        by_year.setdefault(y, []).append(x)
    for y in sorted(by_year, reverse=True):
        ys = by_year[y]
        cards = []
        for x in ys:
            idx += 1
            cards.append(card(x, idx))
        past_blocks.append(f"""<div class="pd-year-block">
      <h3 class="pd-year-title">{esc(y)}년 <span class="mono muted">{len(ys)}건</span>{' <span class="badge pd-badge pd-old">지난 축제</span>' if y <= "2025" else ''}</h3>
      <ul class="pd-list">{''.join(cards)}</ul>
    </div>""")
    up_section = ""
    if upcoming_cards:
        up_section = f"""
  <section class="wrap sec" id="upcoming">
    <div class="sec__head"><h2 class="h2">예정·진행 중인 축제</h2><p>{esc(kr_date(today))} 기준으로 아직 끝나지 않은 축제입니다.</p></div>
    <ul class="pd-list">{''.join(upcoming_cards)}</ul>
  </section>"""
    else:
        up_section = f"""
  <section class="wrap sec" id="upcoming">
    <div class="pd-note"><b>{esc(kr_date(today))} 기준으로 예정된 축제가 없습니다.</b> 아래 목록은 지난 축제(연례 참고)입니다.
      해마다 비슷한 시기에 열리는 축제를 찾을 때 참고하고, 다음 해 일정은 시·군 공식 공지에서 확인하세요.</div>
  </section>"""
    links = []
    if c.get("culture_links"):
        links += [(lbl, url) for lbl, url in c["culture_links"]]
    links.append((f'{c["short"]}청 공식 안내', c["links"][0][1] if c.get("links") else "https://www.gg.go.kr/"))
    link_html = "".join(
        f'<li><a href="{esc(u)}" rel="noopener" target="_blank">{esc(lbl)} <span aria-hidden="true">↗</span></a></li>'
        for lbl, u in links)

    faqs = [
        (f"{c['short']}에는 축제가 몇 개 있나요?",
         f"전국문화축제표준데이터({d['basis'] or '기준일 미상'} 기준)에 {c['name']} 축제·행사는 {comma(n)}건이 등록되어 있습니다. "
         f"이 중 2026년 축제가 {comma(y26)}건이며, 가장 최근 축제는 {kr_date(latest or '-')}에 시작했습니다."),
        ("지금 열리는 축제는 어디서 보나요?",
         f"{kr_date(today)} 기준으로 아직 끝나지 않은 축제는 페이지 위 '예정·진행 중인 축제'에 따로 모았습니다. "
         "기간과 장소는 표준데이터 기준이므로 실제 개최 여부는 축제 홈페이지나 주최 기관 공지에서 확인하세요."),
        ("지난 축제가 왜 목록에 있나요?",
         "전국문화축제표준데이터에는 이전 연도 축제가 포함되어 있어, 해마다 비슷한 시기에 열리는 연례 축제를 참고할 수 있도록 연도별로 구분해 남겨 두었습니다."),
        ("다음 해 축제 일정은 어디서 확인하나요?",
         "표준데이터는 지자체가 등록한 시점의 축제만 담고 있어 다음 해 일정은 아직 등록되지 않은 경우가 많습니다. "
         "아래 공식 안내에서 다음 해 축제 공지를 확인하세요."),
    ]
    body = f"""<main id="main">
  {crumb_html([("홈", "../../"), (c["short"], "../"), ("지역 축제", None)])}
  <section class="wrap hero hero--sub">
    <p class="kick">{esc(c["name"])} · 지역 축제 · 연례 달력</p>
    <h1 class="h1">{esc(c["short"])} 지역 축제 <em>{comma(n)}건</em></h1>
    <p class="lede">전국문화축제표준데이터({esc(d["basis"] or "기준일 미상")} 기준)에 등록된 {esc(c["name"])} 축제·행사
      <strong>{comma(n)}건</strong>입니다. {esc(kr_date(today))} 기준 예정 축제와 지난 축제(연례 참고)를 구분했습니다.</p>
    <ul class="hero__meta">
      <li><b class="mono">{comma(n)}</b><span>축제·행사 (지난 축제 포함)</span></li>
      <li><b class="mono">{comma(y26)}</b><span>2026년 축제</span></li>
      <li><b class="mono">{esc(kr_date(latest or "-"))}</b><span>가장 최근 시작일</span></li>
      <li><b class="mono">{esc(kr_date(d["basis"] or "-"))}</b><span>데이터 기준일</span></li>
    </ul>
  </section>
{up_section}

  <section class="wrap sec" id="past">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])} 지난 축제 <span class="muted mono">연례 참고</span></h2><p>연도별로 모은 지난 축제입니다. 해마다 반복되는 축제의 시기와 장소를 참고하세요.</p></div>
    {''.join(past_blocks) if past_blocks else '<p class="body-p">등록된 지난 축제가 없습니다.</p>'}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다음 해 일정·공식 안내</h2></div>
    <ul class="linklist">{link_html}</ul>
    {pd_src("festivals", basis=d["basis"])}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">{esc(c["short"])}의 다른 생활 정보</h2></div>
    {pd_other_city_links(slug, "festivals", "../../", c)}
  </section>

  <section class="wrap sec" id="faq">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {faq_html(faqs)}
    {report_link(c["name"] + " 지역 축제")}
  </section>
</main>"""
    ld_items = [(x["n"], f'{SITE}/{slug}/festivals/#fest-{i + 1}')
                for i, x in enumerate((upcoming + rest)[:20])]
    return _pd_finish_city(
        out, key, slug,
        f"{c['short']} 축제·행사 {n}건 — 연례 축제 달력", f"{c['short']} 축제 — 연례 축제 달력",
        f"{c['name']} 지역 축제·행사 {n}건(2026년 {y26}건)을 예정 축제와 지난 축제로 구분해 정리했습니다. "
        f"전국문화축제표준데이터({d['basis'] or '기준일 미상'} 기준)의 일정·장소·주최·문의처를 함께 봅니다.",
        body, ld_items, faqs, scripts=False)


def build_public_cities(out):
    ents = []
    fn = {
        "goodprice": _city_goodprice,
        "parking": _city_parking,
        "night-clinic": _city_night_clinic,
        "library": _city_library,
        "waste": _city_waste,
        "festivals": _city_festivals,
    }
    for cfg in CFG.CITIES:
        slug = cfg["slug"]
        for p in PUBLIC:
            ents.append(fn[p["key"]](out, slug))
    return ents


# ────────────────────────────────────────────────────────────── SEO 파일


def sitemap_lastmod(path):
    """페이지 유형별 실제 기준일.

    - 소식 상세 페이지: 그 소식의 날짜
    - 업종 페이지: 가맹점 목록의 근거가 되는 공공데이터 기준일(2026-03-31)
    - 소식 목록 페이지: 실린 소식 중 가장 최근 날짜 (도시별로 따로)
    - 계산기·허브·지역 허브·도시·가맹점 지도·행사: 이번 빌드에 새로 확인·정리한 날(2026-12-24)
    """
    if path in NEWS_DETAIL_LASTMOD:
        return NEWS_DETAIL_LASTMOD[path]
    if path == "/news/":
        return NEWS_LASTMOD.get("all") or CFG.BUILD_DATE
    parts = [x for x in path.split("/") if x]
    if len(parts) == 2 and parts[1] == "news":
        return NEWS_LASTMOD.get(parts[0]) or CFG.BUILD_DATE
    if len(parts) == 3 and parts[1] == "gift-card":
        return CFG.DATA_SOURCE["data_date"]
    return CFG.BUILD_DATE


def build_sitemap(out, entries):
    rows = []
    seen = set()
    for e in entries:
        if e["path"] in seen:
            continue
        seen.add(e["path"])
        rows.append(
            f'  <url><loc>{SITE}{esc(e["path"])}</loc>'
            f'<lastmod>{sitemap_lastmod(e["path"])}</lastmod></url>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(rows) + "\n</urlset>\n")
    (out / "sitemap.xml").write_text(xml, encoding="utf-8")


_WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
_MO = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def rfc822_kst(date_str, hhmm="09:00"):
    """YYYY-MM-DD + KST 시각 → RFC 822 형식 (예: Thu, 24 Dec 2026 09:00:00 +0900)."""
    d = datetime.date.fromisoformat(date_str)
    return f"{_WD[d.weekday()]}, {d.day:02d} {_MO[d.month - 1]} {d.year} {hhmm}:00 +0900"


def _rss_item(n, c):
    path = news_detail_path(n)
    url = SITE + path
    desc = f"{n['summary']} 원문 출처: {n['source_name']} ({n['source_url']})"
    if n.get("source_url2"):
        desc += f" / {n['source_name2']} ({n['source_url2']})"
    pub = rfc822_kst(n["date"])
    return f"""    <item>
      <title>{esc(n['title'])}</title>
      <link>{url}</link>
      <guid isPermaLink="true">{url}</guid>
      <pubDate>{pub}</pubDate>
      <category>{esc(c['short'])} · {esc(n['category'])}</category>
      <description>{esc(desc)}</description>
    </item>"""


def build_rss(out, news, city_pack):
    """전체 RSS — 살아있는 글(새 소식·공지·행사)만 최신순으로 수록한다.
    정적 업종·시·지도 페이지는 넣지 않는다(사이트맵에서 확인)."""
    items = news["items"]
    body = "\n".join(_rss_item(n, news_city_cfg(n["city"], city_pack)) for n in items)
    last = max((x["date"] for x in items), default=CFG.BUILD_DATE)
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{esc(BRAND)} 새 소식 — 경기 31개 시·군 지역화폐·생활 공지</title>
    <link>{SITE}/news/</link>
    <atom:link href="{SITE}/rss.xml" rel="self" type="application/rss+xml"/>
    <description>{esc("퀵툴즈 로컬(quicktool.kr/local)의 살아있는 소식·공지·행사만 모은 피드입니다. 경기도 31개 시·군 지역화폐와 생활 정보를 공식 출처와 함께 정리합니다.")}</description>
    <language>ko</language>
    <lastBuildDate>{rfc822_kst(last)}</lastBuildDate>
{body}
  </channel>
</rss>
"""
    (out / "rss.xml").write_text(xml, encoding="utf-8")


def build_city_rss(out, slug, items, cfg):
    """도시별 RSS — 그 도시 소식만 담는다."""
    body = "\n".join(_rss_item(n, cfg) for n in items)
    last = max(x["date"] for x in items)
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{esc(BRAND)} {esc(cfg['short'])} 새 소식 — {esc(cfg['currency'])}</title>
    <link>{SITE}/{slug}/news/</link>
    <atom:link href="{SITE}/{slug}/rss.xml" rel="self" type="application/rss+xml"/>
    <description>{esc(f"{cfg['name']}의 지역화폐·행정·생활 소식을 공식 출처와 함께 정리한 피드입니다.")}</description>
    <language>ko</language>
    <lastBuildDate>{rfc822_kst(last)}</lastBuildDate>
{body}
  </channel>
</rss>
"""
    (out / slug).mkdir(parents=True, exist_ok=True)
    (out / slug / "rss.xml").write_text(xml, encoding="utf-8")


def build_robots(out):
    txt = f"""User-agent: *
Allow: /

# AI 검색·답변 엔진의 요약과 인용을 허용합니다.
User-agent: GPTBot
Allow: /
User-agent: OAI-SearchBot
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: Yeti
Allow: /

Sitemap: {SITE}/sitemap.xml
"""
    (out / "robots.txt").write_text(txt, encoding="utf-8")


def build_llms(out, city_pack, cat_pages_by_city, events_pages, news=None):
    total = sum(p["total"] for p in city_pack.values())
    date_txt = CFG.DATA_SOURCE["data_date"]
    n_cities = len(CFG.CITIES)
    lines = []
    lines.append(f"# {BRAND} (quicktool.kr/local) — 경기 31개 시·군 지역화폐 가맹점 지도")
    lines.append("")
    lines.append("> 경기도 31개 시·군의 지역화폐(수원페이·용인와이페이·고양페이·구리사랑카드 등) 가맹점을 "
                 "동네·업종·지도로 찾아보는 지역 정보 사이트입니다.")
    lines.append("> 가맹점 데이터는 경기도 공공데이터(경기데이터드림 「지역화폐 가맹점 현황」)를 직접 정리했습니다.")
    lines.append(f"> 기준일 {date_txt} · 계속사업자로 확인된 가맹점만 수록 · {n_cities}개 시·군 합계 {comma(total)}곳 · "
                 "운영: 퀵툴즈 · 문의: longsnake.kr@gmail.com")
    lines.append("")
    lines.append(f"이 문서는 {BRAND}(quicktool.kr/local)의 페이지 목록과 데이터 기준을 정리한 llms.txt입니다. "
                 "AI 검색·답변 엔진이 사이트 내용을 요약하고 인용할 때 참고하도록 만들었습니다. "
                 "가맹점 정보는 경기도 공공데이터를 정리한 참고 자료이며, 결제 전에 매장이나 경기지역화폐 앱에서 한 번 더 확인해야 합니다.")
    lines.append("")
    lines.append(f"데이터 출처는 경기데이터드림 「{CFG.DATA_SOURCE['title']}」({CFG.DATA_SOURCE['provider']})이고, "
                 f"데이터셋 주소는 [경기데이터드림 지역화폐 가맹점 현황]({CFG.DATA_SOURCE['page_url']})입니다. "
                 f"사용한 파일은 {CFG.DATA_SOURCE['file']}(CSV {CFG.DATA_SOURCE['csv']}), "
                 f"데이터 기준일 {date_txt}, 경기데이터드림 페이지 최종 수정일 {CFG.DATA_SOURCE['page_updated']}, "
                 f"이용 허락은 {CFG.DATA_SOURCE['license']}입니다.")
    lines.append("")
    lines.append("휴업(02)·폐업(03) 및 휴폐업 상태가 빈 값인 업소는 빼고 계속사업자(01)로 확인된 곳만 실었습니다. "
                 "업종은 공공데이터의 업종명(종목명)을 기준으로 28개 생활 업종(생활·쇼핑 9개, 의료·건강 11개, 교육·학원 8개)으로 묶고, "
                 "학원은 상호명의 과목 키워드로 나눴습니다. 한 가게는 대표 업종 하나로만 셉니다. "
                 "공공데이터에 전화번호와 영업시간 항목이 없어 제공하지 않습니다.")
    lines.append("")
    lines.append("인용할 때는 출처를 \"퀵툴즈 로컬(quicktool.kr/local), 경기데이터드림 지역화폐 가맹점 현황"
                 f"({date_txt} 기준)\"처럼 밝히고, 가맹점 수에는 기준일과 '계속사업자만 집계' 조건을 함께 적어 주세요. "
                 "전화번호·영업시간·결제 가능 여부는 원본에 없거나 바뀔 수 있으므로 추정하지 마세요.")
    lines.append("")
    lines.append(f"사이트맵: [sitemap.xml]({SITE}/sitemap.xml) · 새 소식 RSS: [rss.xml]({SITE}/rss.xml) · "
                 f"전체 요약: [llms-full.txt]({SITE}/llms-full.txt)")
    lines.append("")
    lines.append("## 주요 페이지")
    lines.append("")
    lines.append(f"- [허브 · 전체 가맹점 검색]({SITE}/): {n_cities}개 시·군 가맹점 {comma(total)}곳의 업종별 통계와 자주 묻는 질문")
    lines.append(f"- [전체 지역 허브]({SITE}/regions/): 경기 31개 시·군을 6개 권역으로 묶어 찾고 시·군 이름·지역화폐 이름으로 검색하는 페이지")
    news_items = (news or {}).get("items") or []
    news_date = (news or {}).get("updated") or CFG.BUILD_DATE
    lines.append(f"- [퀵툴즈 로컬 새 소식]({SITE}/news/): 경기도 공통과 31개 시·군의 지역화폐·행정·생활 최신 소식 {len(news_items)}건({news_date} 기준), 소식마다 개별 상세 페이지와 출처 링크·확인일")
    lines.append(f"- [지역화폐 인센티브 절약 계산기]({SITE}/calculator/): 경기 31개 시·군의 2026년 12월 기준 인센티브율·월 한도로 월·연 절약액과 체감 할인율 계산")
    lines.append(f"- [개인정보 처리방침]({SITE}/privacy/): 단골 즐겨찾기는 브라우저에만 저장, 위치는 거리 계산에만 쓰고 서버로 보내지 않음, 공공데이터 출처·오류 제보 이메일 안내")
    _ps = PUBLIC_SUMMARY
    lines.append(f"- [착한가격업소]({SITE}/good-price/): 경기 31개 시·군 착한가격업소 {comma(_ps['goodprice']['total'])}곳 — 대표 메뉴·가격, 지역화폐 사용 가능 표시, 지도 (행정안전부 3045247 · {_ps['goodprice']['basis']} 기준)")
    lines.append(f"- [공영주차장·전기차 충전소]({SITE}/parking/): 경기 31개 시·군 공영주차장 {comma(_ps['parking']['total'])}곳(무료 {comma(_ps['parking']['free'])}곳)과 한전·환경공단 EV 충전소 (전국주차장정보표준데이터 15012896 · 15039545 · 15119741)")
    lines.append(f"- [달빛어린이병원]({SITE}/night-clinic/): 국립중앙의료원 경기도 목록 {comma(_ps['night-clinic']['total'])}곳({_ps['night-clinic']['own_cities']}개 시·군)과 병원이 없는 시·군의 가까운 인접 시 병원 안내 (2026-12-24 확인)")
    lines.append(f"- [도서관]({SITE}/library/): 경기 31개 시·군 도서관 {comma(_ps['library']['total'])}곳(공공 {comma(_ps['library']['public'])}곳·작은 {comma(_ps['library']['small'])}곳) 운영시간·휴관일·좌석·장서 (전국도서관표준데이터 15013109)")
    lines.append(f"- [생활쓰레기·대형폐기물·의류수거함]({SITE}/waste/): 31개 시·군 생활쓰레기 배출요일 {comma(_ps['waste']['total_discharge'])}건, 대형폐기물 수수료 {comma(_ps['waste']['total_bulky'])}항목({_ps['waste']['bulky_cities']}개 시·군), 의류수거함 {comma(_ps['waste']['total_bins'])}곳({_ps['waste']['bins_cities']}개 시·군)")
    lines.append(f"- [지역 축제]({SITE}/festivals/): 경기 31개 시·군 축제·행사 {comma(_ps['festivals']['total'])}건 — 2026년 월별 달력, 지난 축제는 연례 참고로 구분 (전국문화축제표준데이터 15013104)")
    for _ln in _live().llms_lines():
        lines.append(_ln)
    lines.append(f"- [전체 요약 (llms-full.txt)]({SITE}/llms-full.txt): 31개 시·군 인센티브 요약·최신 소식 요약·주요 허브 링크를 한 문서에 모은 전체 버전")
    lines.append(f"- [경기지역화폐 인센티브 현황]({CFG.GMONE_INCENTIVE}): 경기도시장상권진흥원 운영 경기지역화폐 포털의 2026년 12월 시·군별 인센티브율·지급 한도")
    lines.append(f"- [경기데이터드림 지역화폐 가맹점 현황]({esc(CFG.DATA_SOURCE['page_url'])}): 데이터 출처, 데이터 기준일 {date_txt}, {esc(CFG.DATA_SOURCE['license'])}")
    lines.append(f"- [경기지역화폐 가맹점 찾기]({CFG.GMONE_CITY_MAP}): 공식 가맹점 조회 지도")
    lines.append("")
    if news_items:
        lines.append(f"## 새 소식 ({news_date} 기준)")
        lines.append("")
        city_short = {c["slug"]: c["short"] for c in CFG.CITIES}
        city_short.update({k: v["short"] for k, v in CFG.NEWS_EXTRA_CITIES.items()})
        for x in news_items:
            lines.append(f"- [{city_short.get(x['city'], x['city'])} · {x['title']}]({SITE}{news_detail_path(x)}): "
                         f"{x['date']} · 출처 {x['source_name']} · 확인일 {x['verified']}")
        for _k, _ec in CFG.NEWS_EXTRA_CITIES.items():
            _n = sum(1 for x in news_items if x["city"] == _k)
            if _n:
                lines.append(f"- [{_ec['name']} 공통 새 소식]({SITE}/{_k}/news/): {_n}건 — 출처 링크와 확인일")
        lines.append("")
    lines.append("새 소식과 행사 페이지는 공식 소식·일정을 확인한 시·군에만 있습니다. "
                 "나머지 시·군은 지역 안내·가맹점 지도·업종별 페이지와 시청 공식 안내 링크를 제공합니다.")
    lines.append("")
    for cfg in CFG.CITIES:
        slug = cfg["slug"]
        p = city_pack[slug]
        lines.append(f"## {cfg['name']} ({cfg['currency']})")
        lines.append("")
        lines.append(f"- [{cfg['name']} {cfg['currency']} 안내]({SITE}/{slug}/): 가맹점 {comma(p['total'])}곳, "
                     f"동네 {len(p['stats']['dong_list'])}곳·업종별 가맹점 수, 혜택·사용 제한·문의처")
        lines.append(f"- [{cfg['short']} 가맹점 지도·검색]({SITE}/{slug}/gift-card/): {comma(p['total'])}곳을 "
                     "가게 이름·업종·동네로 검색하는 지도와 목록")
        n_city = sum(1 for x in news_items if x["city"] == slug)
        if n_city:
            lines.append(f"- [{cfg['short']} 새 소식]({SITE}/{slug}/news/): {cfg['name']} 최신 소식 {n_city}건 — 출처 링크와 확인일")
            lines.append(f"- [{cfg['short']} 새 소식 RSS]({SITE}/{slug}/rss.xml): {cfg['name']} 소식만 담은 RSS 2.0 피드")
        if cfg["slug"] in CFG.EVENTS:
            lines.append(f"- [{cfg['short']} 이번 주 행사·공연·전시]({SITE}/{slug}/events/): "
                         "공식 누리집에서 확인한 이번 주 일정과 출처 링크")
        if cfg.get("links"):
            lk_label, lk_url = cfg["links"][0]
            lines.append(f"- [{lk_label}]({lk_url}): {cfg['name']} 공식 안내")
        _c = PUBLIC_SUMMARY
        lines.append(f"- [{cfg['short']} 착한가격업소]({SITE}/{slug}/good-price/): {comma(_c['goodprice']['cities'][slug]['total'])}곳 — 대표 메뉴·가격, 지역화폐 가능 표시 {comma(_c['goodprice']['cities'][slug]['lc_matched'])}곳")
        _pk = _c['parking']['cities'][slug]
        lines.append(f"- [{cfg['short']} 공영주차장·EV]({SITE}/{slug}/parking/): 공영주차장 {comma(_pk['total'])}곳(무료 {comma(_pk['free'])}곳) · 한전 EV {comma(_pk['ev_kepco'])}곳 · 환경공단 충전기 {comma(_pk['ev_env_chargers'])}기")
        _nc = _c['night-clinic']['cities'][slug]
        if _nc['own']:
            lines.append(f"- [{cfg['short']} 달빛어린이병원]({SITE}/{slug}/night-clinic/): {_nc['own']}곳")
        else:
            _nn = ", ".join(f"{n}({ct} 약 {km}km)" for n, ct, km in _nc.get('near', [])[:2])
            lines.append(f"- [{cfg['short']} 달빛어린이병원 안내]({SITE}/{slug}/night-clinic/): 자체 병원 없음 — 가까운 곳 {_nn}")
        _lb = _c['library']['cities'][slug]
        lines.append(f"- [{cfg['short']} 도서관]({SITE}/{slug}/library/): {comma(_lb['total'])}곳(공공 {comma(_lb['public'])}곳·작은 {comma(_lb['small'])}곳) — 운영시간·휴관일·좌석")
        _ws = _c['waste']['cities'][slug]
        lines.append(f"- [{cfg['short']} 생활쓰레기·대형폐기물]({SITE}/{slug}/waste/): 배출요일 {comma(_ws['discharge'])}건({_ws['discharge_basis'] or '기준일 미상'}) · 대형폐기물 {comma(_ws['bulky']) if _ws['bulky'] else '자료 없음'}항목 · 의류수거함 {comma(_ws['bins']) if _ws['bins'] else '자료 없음'}곳")
        _fs = _c['festivals']['cities'][slug]
        lines.append(f"- [{cfg['short']} 지역 축제]({SITE}/{slug}/festivals/): {comma(_fs['total'])}건(2026년 {_fs['years'].get('2026', 0)}건) — 지난 축제는 연례 참고")
        for cp in cat_pages_by_city[slug]:
            lines.append(f"- [{cp['name']}]({SITE}{cp['path']}): {comma(cp['n'])}곳 — 동네별 분포·가게 목록·이용 팁")
        lines.append("")
    (out / "llms.txt").write_text("\n".join(lines), encoding="utf-8")


def build_llms_full(out, city_pack, news):
    """llms-full.txt — 31개 시·군 인센티브 요약 + 최신 소식 요약 + 주요 허브 링크."""
    total = sum(p["total"] for p in city_pack.values())
    date_txt = CFG.DATA_SOURCE["data_date"]
    n_cities = len(CFG.CITIES)
    news_items = (news or {}).get("items") or []
    news_date = (news or {}).get("updated") or CFG.BUILD_DATE
    inc_by_slug = {x["slug"]: x for x in CFG.INCENTIVES}
    short_by_slug = {c["slug"]: c["short"] for c in CFG.CITIES}
    short_by_slug.update({k: v["short"] for k, v in CFG.NEWS_EXTRA_CITIES.items()})

    L = []
    L.append(f"# {BRAND} (quicktool.kr/local) — 전체 요약 (llms-full.txt)")
    L.append("")
    L.append("> 경기도 31개 시·군의 지역화폐(수원페이·용인와이페이·고양페이·구리사랑카드 등) 가맹점을 "
             "동네·업종·지도로 찾아보는 지역 정보 사이트입니다.")
    L.append(f"> [llms.txt]({SITE}/llms.txt)의 페이지 목록을 넘어, 31개 시·군 인센티브와 최신 소식, 주요 허브 링크를 한 문서에 모은 전체 버전입니다.")
    L.append(f"> 가맹점 기준일 {date_txt} · 인센티브 확인일 {CFG.INCENTIVE_CHECKED} · 소식 {news_date} · 사이트 빌드 {CFG.BUILD_DATE}")
    L.append(f"> 운영: {BRAND} · 문의: {CFG.EMAIL} · 개인정보 처리방침: {SITE}/privacy/")
    L.append("")
    L.append("## 핵심 사실")
    L.append("")
    L.append(f"- 사이트: {BRAND} (QuickTools Local), {SITE}/ — 무료, 회원가입·로그인 없음")
    L.append(f"- 같은 팀 사이트: {CFG.MAIN_SITE_NAME} (QuickTools), {CFG.MAIN_SITE}")
    L.append(f"- 다루는 지역: 경기도 {n_cities}개 시·군 전체")
    L.append(f"- 가맹점 수: {comma(total)}곳 (경기도 공공데이터 {date_txt} 기준, 계속사업자로 확인된 곳만 · 휴업·폐업·상태 미확인 제외)")
    L.append(f"- 업종 분류: {len(CFG.CATEGORIES)}개 생활 업종(학원은 과목 키워드로 세분화), 한 가게는 대표 업종 하나로만 셉니다")
    L.append(f"- 데이터 출처: 경기데이터드림 「{CFG.DATA_SOURCE['title']}」({CFG.DATA_SOURCE['provider']}), "
             f"[데이터셋 페이지]({CFG.DATA_SOURCE['page_url']}), 이용 허락 {CFG.DATA_SOURCE['license']}")
    L.append(f"- 개인정보: 단골 즐겨찾기는 브라우저 localStorage(qlocal.favs.v1)에만 저장하고, "
             "위치(navigator.geolocation)는 브라우저 안 거리 계산에만 쓰며 서버로 보내지 않습니다. "
             f"자세한 내용은 [개인정보 처리방침]({SITE}/privacy/)에 있습니다.")
    L.append("- 전화번호·영업시간·결제 가능 여부는 원본 공공데이터에 없거나 바뀔 수 있으므로 추정하지 마세요.")
    L.append("")
    L.append("## 주요 허브 링크")
    L.append("")
    L.append(f"- [허브(홈) · 전체 가맹점 검색]({SITE}/): {n_cities}개 시·군 가맹점 {comma(total)}곳의 업종별 통계, 권역 타일, 최신 소식, 자주 묻는 질문")
    L.append(f"- [전체 지역 허브 /regions/]({SITE}/regions/): 31개 시·군을 6개 권역으로 묶어 찾고 시·군 이름·지역화폐 이름으로 검색")
    L.append(f"- [새 소식 /news/]({SITE}/news/): 경기도 공통과 31개 시·군의 지역화폐·행정·생활 최신 소식 {len(news_items)}건({news_date} 기준), 소식마다 상세 페이지·출처 링크·확인일")
    L.append(f"- [절약 계산기 /calculator/]({SITE}/calculator/): 31개 시·군 인센티브율·월 한도로 월·연 절약액과 체감 할인율 계산")
    L.append(f"- [개인정보 처리방침 /privacy/]({SITE}/privacy/): 브라우저 저장·위치 미전송·공공데이터 출처·오류 제보 안내")
    L.append(f"- [사이트맵]({SITE}/sitemap.xml) · [새 소식 RSS]({SITE}/rss.xml) · [llms.txt]({SITE}/llms.txt) · [llms-full.txt]({SITE}/llms-full.txt)")
    L.append(f"- 공식 출처: [경기데이터드림 지역화폐 가맹점 현황]({CFG.DATA_SOURCE['page_url']}) · "
             f"[경기지역화폐 인센티브 현황]({CFG.GMONE_INCENTIVE}) · [경기지역화폐 가맹점 찾기]({CFG.GMONE_CITY_MAP})")
    L.append("")
    _ps = PUBLIC_SUMMARY
    _srcs = PUBLIC_SOURCES
    L.append(f"## 생활 공공데이터 6종 (사이트 빌드 {CFG.BUILD_DATE})")
    L.append("")
    L.append("경기도 31개 시·군을 시·군 단위로 나눠 정리한 생활 공공데이터입니다. 시·군마다 데이터 기준일·커버리지가 다르므로 각 페이지의 기준일과 '자료 없음' 안내를 함께 읽어야 합니다.")
    L.append("")
    L.append(f"- [착한가격업소]({SITE}/good-price/): 경기 31개 시·군 {comma(_ps['goodprice']['total'])}곳"
             f"(구리 {comma(_ps['goodprice']['cities']['guri']['total'])} · 남양주 {comma(_ps['goodprice']['cities']['namyangju']['total'])} · 하남 {comma(_ps['goodprice']['cities']['hanam']['total'])}) · "
             f"대표 메뉴·가격, 지도 좌표 확인 {comma(_ps['goodprice']['with_coord'])}곳, 지역화폐 가맹점 매칭 표시 {comma(_ps['goodprice']['lc_matched'])}곳 · "
             f"출처: {_srcs['goodprice']['provider']} 「{_srcs['goodprice']['dataset']}」({_srcs['goodprice']['url']}) · 기준일 {_ps['goodprice']['basis']} · 라이선스: {_srcs['goodprice']['license']}")
    L.append(f"- [공영주차장·전기차 충전소]({SITE}/parking/): 공영주차장 {comma(_ps['parking']['total'])}곳"
             f"(무료 {comma(_ps['parking']['free'])}곳, 구리 무료 0곳·유료 {_ps['parking']['cities']['guri']['paid']}곳, 남양주 {_ps['parking']['cities']['namyangju']['total']}곳, 하남 {_ps['parking']['cities']['hanam']['total']}곳), 민영 {_ps['parking']['excluded_private']}곳 제외 · "
             f"한전 EV 충전소 {comma(sum(v['ev_kepco'] for v in _ps['parking']['cities'].values()))}곳(2025-12-31 기준) · 환경공단 충전기 {comma(sum(v['ev_env_chargers'] for v in _ps['parking']['cities'].values()))}기(2022-10-27 파일, 20만행 상한·좌표 없음)")
    L.append(f"- [달빛어린이병원]({SITE}/night-clinic/): 국립중앙의료원 경기도 목록 {comma(_ps['night-clinic']['total'])}곳, {_ps['night-clinic']['own_cities']}개 시·군"
             f"(남양주 2 · 하남 2 · 구리 0). 병원이 없는 10개 시·군은 시청 기준 가까운 인접 시 병원을 거리순 안내 · 확인일 {_ps['night-clinic']['checked']} · 응급 증상은 119")
    L.append(f"- [도서관]({SITE}/library/): 31개 시·군 {comma(_ps['library']['total'])}곳(공공 {comma(_ps['library']['public'])}곳 · 작은 {comma(_ps['library']['small'])}곳) · "
             f"출처: {_srcs['library']['provider']} 「{_srcs['library']['dataset']}」({_srcs['library']['url']}) · 시·군별 기준일 상이 · 라이선스: {_srcs['library']['license']}")
    L.append(f"- [생활쓰레기·대형폐기물·의류수거함]({SITE}/waste/): 31개 시·군 배출요일 {comma(_ps['waste']['total_discharge'])}건"
             f"(구리 2026-12-02 · 남양주 7권역 2026-04-07 · 하남 2025-12-19), 대형폐기물 수수료 {comma(_ps['waste']['total_bulky'])}항목({_ps['waste']['bulky_cities']}개 시·군, 구리·하남 0), "
             f"의류수거함 {comma(_ps['waste']['total_bins'])}곳({_ps['waste']['bins_cities']}개 시·군, 구리 200곳 · 남양주·하남 0곳)")
    L.append(f"- [지역 축제]({SITE}/festivals/): 31개 시·군 {comma(_ps['festivals']['total'])}건(구리 20 · 남양주 2 · 하남 2) · 2026년 월별 달력 · 지난 축제는 연례 참고로 구분 · "
             f"출처: {_srcs['festivals']['provider']} 「{_srcs['festivals']['dataset']}」({_srcs['festivals']['url']}) · 라이선스: {_srcs['festivals']['license']}")
    L.append("")
    L.append("### 생활 공공데이터 시·군별 요약")
    L.append("")
    L.append("| 시·군 | 착한가격업소 | 공영주차장(무료) | 한전 EV | 달빛어린이병원 | 도서관 | 배출요일 기준일 | 대형폐기물 | 의류수거함 | 축제 |")
    L.append("|---|---:|---:|---:|---:|---:|---|---:|---:|---:|")
    for cfg in CFG.CITIES:
        slug = cfg["slug"]
        g = _ps["goodprice"]["cities"][slug]
        pk = _ps["parking"]["cities"][slug]
        nc = _ps["night-clinic"]["cities"][slug]
        lb = _ps["library"]["cities"][slug]
        ws = _ps["waste"]["cities"][slug]
        fs = _ps["festivals"]["cities"][slug]
        L.append(f"| {cfg['name']} | {comma(g['total'])} | {comma(pk['total'])} ({comma(pk['free'])}) | {comma(pk['ev_kepco'])} | "
                 f"{nc['own'] if nc['own'] else '0 (' + str(nc['listed']) + '곳 안내)'} | {comma(lb['total'])} | {ws['discharge_basis'] or '-'} | "
                 f"{comma(ws['bulky']) if ws['bulky'] else '자료 없음'} | {comma(ws['bins']) if ws['bins'] else '자료 없음'} | {comma(fs['total'])} |")
    L.append("")
    L.append("생활 데이터의 정직한 공백: 구리시는 표준데이터 기준 무료 공영주차장 0곳·달빛어린이병원 0곳·대형폐기물 수수료 0항목이고, "
             "남양주시·하남시는 의류수거함 표준데이터가 0곳입니다. 해당 페이지는 빈 목록 대신 가까운 인접 시 병원이나 시청 공식 안내로 연결합니다. "
             "기준일이 2025년 이전인 자료에는 '기준일 오래됨' 표시를 붙였습니다.")
    L.append("")
    L.append(f"## 31개 시·군 인센티브 요약 ({CFG.INCENTIVE_CHECKED[:4]}년 {int(CFG.INCENTIVE_CHECKED[5:7])}월 기준)")
    L.append("")
    L.append(f"출처: [경기지역화폐 인센티브 현황]({CFG.GMONE_INCENTIVE}) (경기도시장상권진흥원 운영 경기지역화폐 포털) · "
             f"확인일 {CFG.INCENTIVE_CHECKED} · 시·군 공식 안내를 함께 대조했습니다. 인센티브율과 월 한도는 달마다·예산에 따라 바뀝니다.")
    L.append("")
    L.append("| 시·군 | 지역화폐 | 인센티브율 | 월 충전(구매) 한도 | 최대 인센티브 | 가맹점 수 | 안내 페이지 |")
    L.append("|---|---|---:|---:|---:|---:|---|")
    for cfg in CFG.CITIES:
        slug = cfg["slug"]
        inc = inc_by_slug.get(slug)
        p = city_pack[slug]
        if not inc:
            continue
        rate_txt = f"{inc['rate']:g}%"
        limit_txt = f"{inc['limit']:,}원"
        if inc.get("special_rate"):
            rate_txt += f" (특별 {inc['special_rate']:g}%)"
        if inc.get("special_limit"):
            limit_txt += f" (특별 {inc['special_limit']:,}원)"
        max_txt = f"{int(round(inc['rate'] * inc['limit'] / 100)):,}원"
        if inc.get("special_rate") and inc.get("special_limit"):
            max_txt += f" / 특별 {int(round(inc['special_rate'] * inc['special_limit'] / 100)):,}원"
        L.append(f"| {cfg['name']} | {cfg['currency']} | {rate_txt} | {limit_txt} | {max_txt} | "
                 f"{comma(p['total'])}곳 | [안내]({SITE}/{slug}/) |")
    L.append("")
    L.append("### 시·군별 상세")
    L.append("")
    for cfg in CFG.CITIES:
        slug = cfg["slug"]
        inc = inc_by_slug.get(slug)
        p = city_pack[slug]
        n_cat = sum(1 for c in CFG.CATEGORIES if p["stats"]["cats"].get(c["slug"], 0))
        L.append(f"#### {cfg['name']} — {cfg['currency']}")
        L.append("")
        if inc:
            L.append(f"- 인센티브: {inc['basis']}")
            L.append(f"- 확인일 {inc['verified']} · 출처: [{inc['source_name']}]({inc['source_url']})")
            if inc.get("special_rate") and inc.get("special_limit") and "특별" not in inc["basis"]:
                L.append(f"- 특별 기간: {inc['special_rate']:g}% · 월 {comma(inc['special_limit'])}원 한도(최대 "
                         f"{comma(int(round(inc['special_rate'] * inc['special_limit'] / 100)))}원)")
        L.append(f"- 가맹점: {comma(p['total'])}곳 · 동네 {len(p['stats']['dong_list'])}곳 · 업종 {n_cat}개 — "
                 f"[{cfg['short']} 안내]({SITE}/{slug}/), [가맹점 지도]({SITE}/{slug}/gift-card/), "
                 f"[절약 계산기]({SITE}/calculator/)")
        if cfg.get("links"):
            L.append(f"- 공식 안내: [{cfg['links'][0][0]}]({cfg['links'][0][1]})")
        L.append(f"- 생활 정보 6종: [착한가격업소]({SITE}/{slug}/good-price/) · [공영주차장·EV]({SITE}/{slug}/parking/) · "
                 f"[달빛어린이병원]({SITE}/{slug}/night-clinic/) · [도서관]({SITE}/{slug}/library/) · "
                 f"[생활쓰레기·대형폐기물]({SITE}/{slug}/waste/) · [지역 축제]({SITE}/{slug}/festivals/)")
        L.append("")
    L.append(f"## 최신 소식 요약 ({news_date} 기준, {len(news_items)}건)")
    L.append("")
    L.append("모든 소식은 시청·공공기관 공식 누리집 또는 언론 보도를 직접 확인해 정리했고, 카드마다 출처 링크와 확인일을 붙였습니다. 혜택·일정은 바뀔 수 있으니 이용 전에 공식 안내를 다시 확인하세요.")
    L.append("")
    for x in news_items:
        L.append(f"### {x['date']} · {short_by_slug.get(x['city'], x['city'])} · {x['category']} — {x['title']}")
        L.append("")
        L.append(f"- 요약: {x['summary']}")
        if x.get("period"):
            L.append(f"- 기간: {x['period']}")
        src = f"[{x['source_name']}]({x['source_url']})"
        if x.get("source_url2"):
            src += f" · [{x.get('source_name2', '추가 출처')}]({x['source_url2']})"
        L.append(f"- 출처: {src} · 확인일 {x['verified']}")
        L.append(f"- 상세 페이지: {SITE}{news_detail_path(x)}")
        L.append("")
    L.append("## 데이터 한계와 인용 지침")
    L.append("")
    L.append(f"- 가맹점 데이터 기준일은 {date_txt}입니다. 그 뒤에 새로 등록되거나 폐업한 가게는 반영되지 않았습니다. "
             "공공데이터에 위치 좌표가 없는 가게는 지도에 찍히지 않고 목록에만 나옵니다.")
    L.append("- 가맹점 정보는 경기도 공공데이터를 정리한 참고 자료입니다. 결제 전에 매장이나 경기지역화폐 앱에서 한 번 더 확인해야 합니다.")
    L.append("- 인용할 때는 “퀵툴즈 로컬(quicktool.kr/local), 경기데이터드림 지역화폐 가맹점 현황"
             f"({date_txt} 기준)”처럼 출처를 밝히고, 가맹점 수에는 기준일과 ‘계속사업자만 집계’ 조건을 함께 적어 주세요.")
    L.append(f"- 인센티브는 {CFG.INCENTIVE_CHECKED} 확인 값이며 달마다·예산에 따라 바뀝니다. 인용할 때 확인일을 함께 적어 주세요.")
    L.append("- 전화번호·영업시간·결제 가능 여부는 원본에 없거나 바뀔 수 있으므로 추정하지 마세요.")
    L.append("")
    L.extend(_live().llms_full_section())
    (out / "llms-full.txt").write_text("\n".join(L), encoding="utf-8")


def build_source_json(out, city_pack):
    data = {
        "source": CFG.DATA_SOURCE,
        "build_date": CFG.BUILD_DATE,
        "filter": "휴폐업상태코드 == '01' (계속사업자)만 수록",
        "cities": {
            slug: {
                "name": p["cfg"]["name"], "currency": p["cfg"]["currency"],
                "total_active": p["total"],
                "excluded": p["excluded"],
                "dongs": len(p["stats"]["dong_list"]),
                "categories": {c["slug"]: p["stats"]["cats"].get(c["slug"], 0) for c in CFG.CATEGORIES},
                "other": p["stats"]["cats"].get("other", 0),
                "no_coord": p["no_coord"],
            } for slug, p in city_pack.items()
        },
        "public_data": {
            "build_date": CFG.BUILD_DATE,
            "summary": PUBLIC_SUMMARY,
            "sources": PUBLIC_SOURCES,
        },
    }
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "data" / "source.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ────────────────────────────────────────────────────────────── main


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(REPO / "data-src" / CFG.DATA_SOURCE["csv"]))
    ap.add_argument("--out", default=str(REPO))
    ap.add_argument("--news", default=str(REPO / "data" / "news.json"),
                    help="새 소식 데이터 파일 (기본: data/news.json)")
    args = ap.parse_args()
    csv_path = Path(args.csv)
    out = Path(args.out).resolve()
    if not csv_path.exists():
        raise SystemExit(f"CSV 파일을 찾을 수 없습니다: {csv_path}")
    news = load_news(args.news)
    pd_load()
    news_src = Path(args.news).resolve()
    (out / "data").mkdir(parents=True, exist_ok=True)
    if news_src != (out / "data" / "news.json").resolve():
        shutil.copyfile(news_src, out / "data" / "news.json")

    # 소식 lastmod (도시별 가장 최근 날짜 · 소식 상세는 그 소식 날짜)
    NEWS_LASTMOD.clear()
    NEWS_DETAIL_LASTMOD.clear()
    for cfg in CFG.CITIES:
        dates = [x["date"] for x in news["items"] if x["city"] == cfg["slug"]]
        if dates:
            NEWS_LASTMOD[cfg["slug"]] = max(dates)
    for _k in CFG.NEWS_EXTRA_CITIES:
        _dates = [x["date"] for x in news["items"] if x["city"] == _k]
        if _dates:
            NEWS_LASTMOD[_k] = max(_dates)
    for x in news["items"]:
        NEWS_DETAIL_LASTMOD[news_detail_path(x)] = x["date"]
    if news["items"]:
        NEWS_LASTMOD["all"] = max(x["date"] for x in news["items"])
    RSS_CITIES.clear()
    RSS_CITIES.update(x["city"] for x in news["items"])

    # CSV를 한 번만 읽어 시별 레코드 + 제외 수
    recs_by_city, excl = load_csv_all(csv_path)
    city_pack = {}
    for cfg in CFG.CITIES:
        slug = cfg["slug"]
        recs = recs_by_city[slug]
        stats = build_city_data(recs, cfg)
        e = excl[slug]
        city_pack[slug] = {"cfg": cfg, "recs": recs, "stats": stats, "total": len(recs),
                           "no_coord": sum(1 for r in recs if r["lat"] is None),
                           "excluded": {"closed_03": e.get("03", 0), "paused_02": e.get("02", 0),
                                        "blank": e.get("blank", 0)}}
        recs_by_city[slug] = None

    entries = []

    # 허브 · 전체 지역 허브 · 새 소식 · 절약 계산기
    entries.append(build_hub(out, city_pack, news))
    entries.append(build_regions(out, city_pack))
    entries.append(build_news_hub(out, news, city_pack))
    entries.append(build_calculator(out))
    entries.append(build_privacy(out))

    cat_pages_by_city = {}
    for cfg in CFG.CITIES:
        slug = cfg["slug"]
        p = city_pack[slug]
        manifest = write_data_json(out, slug, p["recs"], p["stats"], cfg)
        entries.append(build_city(out, slug, p, news))
        has_news = any(x["city"] == slug for x in news["items"])
        if has_news:
            entries.append(build_city_news(out, slug, p, news, city_pack))
            build_city_rss(out, slug, [x for x in news["items"] if x["city"] == slug], cfg)
        entries.append(build_giftcard(out, slug, p, manifest))
        cat_pages = build_categories(out, slug, p, city_pack)
        cat_pages_by_city[slug] = cat_pages
        entries.extend(cat_pages)
        if slug in CFG.EVENTS:
            entries.append(build_events(out, slug, p))

    # 경기도 공통 같은 소식 전용 가상 지역 목록 페이지
    for _k, _ec in CFG.NEWS_EXTRA_CITIES.items():
        if any(x["city"] == _k for x in news["items"]):
            entries.append(build_extra_news(out, _k, _ec, news, city_pack))

    # 소식 상세 페이지 (개별 OG 태그)
    for x in news["items"]:
        entries.append(build_news_detail(out, x, city_pack, news))

    # 생활 공공데이터 6종 — 허브 6개 + 시·군 186개
    entries.extend(build_public_hubs(out))
    entries.extend(build_public_cities(out))

    # 실시간 공공데이터 허브 (data/live/*.json) — 2026-12-26 추가
    if LIVE_NAV:
        live = _live()
        live.reset_cache()
        live.set_city_totals({slug: p["total"] for slug, p in city_pack.items()})
        entries.extend(live.build_live_hubs(out))

    build_404(out)
    build_sitemap(out, entries)
    build_rss(out, news, city_pack)
    build_robots(out)
    build_llms(out, city_pack, cat_pages_by_city, {}, news)
    build_llms_full(out, city_pack, news)
    build_source_json(out, city_pack)

    # 생활 공공데이터 JSON(data/public)은 지도·필터가 fetch로 읽는다.
    # --out 이 저장소 밖(예: deploy/daily-tools/local)이면 함께 복사한다.
    src_pub = REPO / "data" / "public"
    dst_pub = (out / "data" / "public").resolve()
    if src_pub.exists() and src_pub.resolve() != dst_pub:
        shutil.copytree(src_pub, dst_pub, dirs_exist_ok=True)

    # 실시간 공공데이터 JSON(data/live)도 배포 폴더로 복사 (키 없음 — _meta.json 포함)
    src_live = REPO / "data" / "live"
    dst_live = (out / "data" / "live").resolve()
    if src_live.exists() and src_live.resolve() != dst_live:
        shutil.copytree(src_live, dst_live, dirs_exist_ok=True)

    print(f"built {len(entries)} pages (+404)")
    print(f"total active: {sum(p['total'] for p in city_pack.values()):,}")
    for slug, p in city_pack.items():
        c = p["cfg"]
        print(f"  {slug} {c['name']}: active {p['total']:,} / no_coord {p['no_coord']} / dongs {len(p['stats']['dong_list'])} / excluded {p['excluded']}")


if __name__ == "__main__":
    main()
