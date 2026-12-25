#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data.go.kr 승인 API 13종 + 무료 파일데이터 일일 수집기 — 퀵툴즈 로컬 라이브 허브.

- 인증키는 환경변수 DATA_GO_KR_API_KEY 에서만 읽습니다 (Decoding 일반 인증키).
- 키 값은 로그·JSON·에러 메시지·URL 로그 어디에도 남기지 않습니다.
  로그에는 endpoint 경로(쿼리스트링 제외)만 찍습니다.
- 결과: _src/data/live/*.json + _src/data/live/_meta.json

실행 예:
    DATA_GO_KR_API_KEY=... python3 scripts/fetch_datago.py
    python3 scripts/fetch_datago.py --only holidays,weather
"""
import argparse
import collections
import csv
import datetime
import http.cookiejar
import io
import json
import math
import os
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_config as CFG  # noqa: E402

REPO = Path(__file__).resolve().parent.parent          # _src
LIVE = REPO / "data" / "live"
KST = datetime.timezone(datetime.timedelta(hours=9))
UA = "QuickToolsLocal/1.0 (+https://quicktool.kr/local/)"

KEY = (os.environ.get("DATA_GO_KR_API_KEY") or "").strip()
CITIES = CFG.CITIES
CITY_BY_NAME = {c["name"]: c for c in CITIES}
CITY_BY_SLUG = {c["slug"]: c for c in CITIES}

# ── 수도권/지역 분류용 시·도 이름
SIDO = ["서울특별시", "부산광역시", "대구광역시", "인천광역시", "광주광역시", "대전광역시", "울산광역시",
        "세종특별자치시", "경기도", "강원특별자치도", "강원도", "충청북도", "충청남도", "전북특별자치도",
        "전라북도", "전남광주통합특별시", "전라남도", "경상북도", "경상남도", "제주특별자치도", "제주도"]
SIDO_SHORT = {
    "서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천",
    "광주광역시": "광주", "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종",
    "경기도": "경기", "강원특별자치도": "강원", "강원도": "강원", "충청북도": "충북", "충청남도": "충남",
    "전북특별자치도": "전북", "전라북도": "전북", "전남광주통합특별시": "전남·광주", "전라남도": "전남",
    "경상북도": "경북", "경상남도": "경남", "제주특별자치도": "제주", "제주도": "제주",
}

# ── 국토교통부 아파트 실거래가 LAWD_CD (시·군·구 5자리, 경기 31개 시·군 전체)
LAWD = {
    "suwon": ["41111", "41113", "41115", "41117"],
    "seongnam": ["41131", "41133", "41135"],
    "uijeongbu": ["41150"],
    "anyang": ["41171", "41173"],
    "bucheon": ["41192", "41194", "41196"],
    "gwangmyeong": ["41210"],
    "pyeongtaek": ["41220"],
    "dongducheon": ["41250"],
    "ansan": ["41271", "41273"],
    "goyang": ["41281", "41285", "41287"],
    "gwacheon": ["41290"],
    "guri": ["41310"],
    "namyangju": ["41360"],
    "osan": ["41370"],
    "siheung": ["41390"],
    "gunpo": ["41410"],
    "uiwang": ["41430"],
    "hanam": ["41450"],
    "yongin": ["41461", "41463", "41465"],
    "paju": ["41480"],
    "icheon": ["41500"],
    "anseong": ["41550"],
    "gimpo": ["41570"],
    "hwaseong": ["41591", "41593", "41595", "41597"],
    "gwangju": ["41610"],
    "yangju": ["41630"],
    "pocheon": ["41650"],
    "yeoju": ["41670"],
    "yeoncheon": ["41800"],
    "gapyeong": ["41820"],
    "yangpyeong": ["41830"],
}

# ── 에어코리아 경기도 측정소명 → 시·군 slug (2026-12 측정소 목록 기준)
AIR_STATION_CITY = {
    "소사본동": "bucheon", "내동": "bucheon", "중2동": "bucheon", "오정동": "bucheon", "송내대로(중동)": "bucheon",
    "경안동": "gwangju", "오포1동": "gwangju", "곤지암": "gwangju",
    "김량장동": "yongin", "수지": "yongin", "기흥": "yongin", "중부대로(구갈동)": "yongin", "모현읍": "yongin",
    "이동읍": "yongin", "백암면": "yongin", "원삼면": "yongin",
    "설성면": "icheon", "창전동": "icheon", "장호원읍": "icheon", "부발읍": "icheon",
    "관인면": "pocheon", "선단동": "pocheon", "일동면": "pocheon",
    "사우동": "gimpo", "고촌읍": "gimpo", "월곶면": "gimpo", "한강신도시": "gimpo", "한강로": "gimpo",
    "당동": "gunpo", "산본동": "gunpo",
    "오산동": "osan",
    "금암로(신장동)": "hanam", "신장동": "hanam", "미사": "hanam", "감일": "hanam",
    "남양읍": "hwaseong", "향남읍": "hwaseong", "동탄": "hwaseong", "우정읍": "hwaseong", "청계동": "hwaseong",
    "새솔동": "hwaseong", "봉담읍": "hwaseong", "서신면": "hwaseong",
    "백석읍": "yangju", "고읍": "yangju",
    "보산동": "dongducheon",
    "봉산동": "pocheon",
    "공도읍": "anseong", "죽산면": "anseong", "중앙동(경기)": "anseong",
    "대신면": "yeoju", "가남읍": "yeoju",
    "연천": "yeoncheon", "전곡": "yeoncheon", "연천(DMZ)": "yeoncheon",
    "가평": "gapyeong", "설악면": "gapyeong",
    "용문면": "yangpyeong", "양평읍": "yangpyeong",
    "신풍동": "suwon", "인계동": "suwon", "광교동": "suwon", "영통동": "suwon", "천천동": "suwon",
    "경수대로(동수원)": "suwon", "고색동": "suwon", "호매실": "suwon",
    "대왕판교로(백현동)": "seongnam", "단대동": "seongnam", "정자동": "seongnam", "수내동": "seongnam",
    "성남대로(모란역)": "seongnam", "복정동": "seongnam", "운중동": "seongnam", "상대원동": "seongnam",
    "의정부동": "uijeongbu", "의정부1동": "uijeongbu", "송산3동": "uijeongbu",
    "안양8동": "anyang", "부림동": "anyang", "호계3동": "anyang", "안양2동": "anyang",
    "철산동": "gwangmyeong", "소하동": "gwangmyeong",
    "고잔동": "ansan", "초지동": "ansan", "본오동": "ansan", "원곡동": "ansan", "부곡동1": "ansan",
    "대부동": "ansan", "호수동": "ansan", "중앙대로(고잔동)": "ansan",
    "별양동": "gwacheon", "과천동": "gwacheon",
    "교문동": "guri", "동구동": "guri",
    "부곡3동": "gunpo",
    "고천동": "uiwang",
    "정왕동": "siheung", "시화산단": "siheung", "대야동": "siheung", "목감동": "siheung", "장현동": "siheung",
    "서해안로": "siheung", "배곧동": "siheung",
    "금곡동": "namyangju", "오남읍": "namyangju", "별내동": "namyangju", "화도읍": "namyangju",
    "경춘로": "namyangju", "와부읍": "namyangju", "진접읍": "namyangju",
    "비전동": "pyeongtaek", "안중": "pyeongtaek", "평택항": "pyeongtaek", "송북동": "pyeongtaek",
    "청북읍": "pyeongtaek", "고덕동": "pyeongtaek",
    "금촌동": "paju", "운정": "paju", "파주": "paju", "파주읍": "paju",
    "행신동": "goyang", "식사동": "goyang", "백마로(마두역)": "goyang", "신원동": "goyang", "주엽동": "goyang",
}

# ────────────────────────────────────────────────────── 공통 유틸


def now_kst():
    return datetime.datetime.now(KST)


def iso_now():
    return now_kst().replace(microsecond=0).isoformat()


def scrub(s):
    """문자열에서 인증키 값을 지운다 (로그·에러 메시지용)."""
    if not s:
        return s
    s = str(s)
    if KEY:
        s = s.replace(KEY, "[KEY]")
        s = s.replace(urllib.parse.quote(KEY, safe=""), "[KEY]")
    return s


def _err_from_body(body):
    """data.go.kr 오류 응답에서 사람이 읽을 짧은 사유만 뽑는다."""
    try:
        d = json.loads(body)
    except Exception:
        return scrub(body.strip())[:120] or "non-json error body"
    for path in (("OpenAPI_ServiceResponse", "cmmMsgHeader"), ("response", "header")):
        node = d
        for p in path:
            node = node.get(p, {}) if isinstance(node, dict) else {}
        if isinstance(node, dict) and (node.get("returnAuthMsg") or node.get("resultMsg")):
            msg = node.get("returnAuthMsg") or node.get("resultMsg")
            code = node.get("returnReasonCode") or node.get("resultCode") or ""
            return f"{msg} (code {code})".strip()
    return "error body"


def http_json(endpoint, params, timeout=20, retries=1):
    """GET JSON. 반환: (data|None, meta). meta에는 http 상태와 오류 사유만 담는다."""
    last = {"http": None, "error": None}
    for attempt in range(retries + 1):
        q = dict(params)
        q["serviceKey"] = KEY
        url = endpoint + "?" + urllib.parse.urlencode(q, safe="")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                status = r.status
            txt = raw.decode("utf-8", "replace")
            try:
                data = json.loads(txt)
            except Exception:
                return None, {"http": status, "error": "non-json response"}
            # 인증키 오류는 HTTP 200으로도 올 수 있다
            hdr = _result_header(data)
            if hdr and str(hdr.get("resultCode", "")) not in ("00", "0", "000", "0000"):
                code = str(hdr.get("resultCode"))
                if code in ("03", "93"):  # 데이터 없음은 정상
                    return data, {"http": status, "error": None}
                return None, {"http": status, "error": scrub(f"{hdr.get('resultMsg')} (code {code})")[:160]}
            return data, {"http": status, "error": None}
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", "replace")
            except Exception:
                pass
            last = {"http": e.code, "error": _err_from_body(body)}
        except Exception as e:  # noqa: BLE001
            last = {"http": None, "error": scrub(f"{type(e).__name__}: {e}")[:160]}
        if attempt < retries:
            time.sleep(1.2)
    return None, last


def _result_header(data):
    if not isinstance(data, dict):
        return None
    if isinstance(data.get("response"), dict):
        return data["response"].get("header")
    if isinstance(data.get("header"), dict):
        return data["header"]
    return None


def items_of(data):
    """data.go.kr 응답(3가지 형태)에서 item 배열만 꺼낸다."""
    if not isinstance(data, dict):
        return []
    node = data
    if isinstance(node.get("response"), dict):
        node = node["response"]
    if isinstance(node.get("body"), dict):
        node = node["body"]
    it = node.get("items")
    if it is None:
        return []
    if isinstance(it, list):
        return it
    if isinstance(it, dict):
        x = it.get("item")
        if isinstance(x, list):
            return x
        if isinstance(x, dict):
            return [x]
    return []


def total_of(data):
    if not isinstance(data, dict):
        return 0
    node = data
    if isinstance(node.get("response"), dict):
        node = node["response"]
    if isinstance(node.get("body"), dict):
        node = node["body"]
    for k in ("totalCount", "totalCnt"):
        v = node.get(k)
        if v is not None:
            try:
                return int(v)
            except Exception:
                pass
    return 0


def fetch_paged(endpoint, params, rows=1000, max_pages=30, timeout=30, page_key="pageNo", rows_key="numOfRows"):
    """페이지를 넘겨 전체 items를 모은다. 반환 (items, meta)."""
    out = []
    page = 1
    total = None
    http = None
    err = None
    while page <= max_pages:
        p = dict(params)
        p[page_key] = page
        p[rows_key] = rows
        data, meta = http_json(endpoint, p, timeout=timeout)
        http = meta.get("http")
        if data is None:
            err = meta.get("error")
            break
        its = items_of(data)
        if total is None:
            total = total_of(data)
        out.extend(its)
        if not its or (total is not None and len(out) >= total) or len(its) < rows:
            break
        page += 1
    return out, {"http": http, "error": err, "total": total or len(out)}


def sido_of(addr):
    addr = (addr or "").strip()
    for s in SIDO:
        if addr.startswith(s):
            return SIDO_SHORT.get(s, s)
    if addr.startswith("전남"):
        return "전남·광주"
    if addr.startswith("강원"):
        return "강원"
    if addr.startswith("전북"):
        return "전북"
    return "기타"


def gyeonggi_slug_of(addr):
    addr = (addr or "").strip()
    if not addr.startswith("경기도"):
        return None
    rest = addr[3:].strip()
    for c in CITIES:
        if rest.startswith(c["name"]):
            return c["slug"]
    return None


def save(name, payload):
    LIVE.mkdir(parents=True, exist_ok=True)
    p = LIVE / name
    p.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return p


def _num(v, default=None):
    try:
        return float(str(v).replace(",", "").strip())
    except Exception:
        return default


# ────────────────────────────────────────────────────── 1. 전시·박람회·축제·공연


def _norm_date(s):
    s = (s or "").strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    if len(s) == 10 and s[4] == "-":
        return s
    return ""


def fetch_expo(today):
    end = today + datetime.timedelta(days=120)
    start_s, end_s = today.strftime("%Y%m%d"), end.strftime("%Y%m%d")
    items = []
    seen_titles = set()
    notes = {}

    # (a) 한국관광공사 국문 관광정보 서비스 — searchFestival2
    fest, m_fest = fetch_paged(
        "https://apis.data.go.kr/B551011/KorService2/searchFestival2",
        {"MobileOS": "ETC", "MobileApp": "QuickToolsLocal", "_type": "json", "arrange": "C",
         "eventStartDate": start_s, "eventEndDate": end_s}, rows=100)
    n_fest = 0
    for x in fest:
        title = (x.get("title") or "").strip()
        if not title:
            continue
        s = _norm_date(x.get("eventstartdate"))
        e = _norm_date(x.get("eventenddate"))
        if not s or (e and e < today.isoformat()):
            continue
        addr = " ".join(v for v in [(x.get("addr1") or "").strip(), (x.get("addr2") or "").strip()] if v)
        it = {
            "id": "f" + str(x.get("contentid") or len(items)),
            "kind": "축제·행사",
            "title": title,
            "start": s, "end": e or s,
            "place": (x.get("addr2") or "").strip() or "",
            "addr": addr,
            "region": sido_of(addr),
            "city": gyeonggi_slug_of(addr),
            "image": (x.get("firstimage") or "").strip(),
            "tel": (x.get("tel") or "").strip(),
            "url": f"https://korean.visitkorea.or.kr/detail/ms_detail.do?cotid={x.get('contentid')}" if x.get("contentid") else "",
            "source": "한국관광공사 국문 관광정보(KorService2)",
            "src": "tour",
        }
        items.append(it)
        seen_titles.add(title)
        n_fest += 1
    notes["tour_festival"] = {"count": n_fest, "http": m_fest.get("http"), "error": m_fest.get("error")}

    # (b) 전국문화축제표준데이터
    clt, m_clt = fetch_paged(
        "https://api.data.go.kr/openapi/tn_pubr_public_cltur_fstvl_api",
        {"type": "json"}, rows=1000)
    n_clt = 0
    for x in clt:
        nm = (x.get("fstvlNm") or "").strip()
        s = _norm_date(x.get("fstvlStartDate"))
        e = _norm_date(x.get("fstvlEndDate")) or s
        if not nm or not s or e < today.isoformat():
            continue
        if nm in seen_titles or (len(nm) > 5 and nm[5:] in seen_titles):
            continue
        addr = (x.get("rdnmadr") or x.get("lnmadr") or "").strip()
        home = (x.get("homepageUrl") or "").strip()
        if home and not home.startswith("http"):
            home = "http://" + home
        items.append({
            "id": "c" + str(len(items)),
            "kind": "축제",
            "title": nm,
            "start": s, "end": e,
            "place": (x.get("opar") or "").strip(),
            "addr": addr,
            "region": sido_of(addr),
            "city": gyeonggi_slug_of(addr),
            "image": "",
            "tel": (x.get("phoneNumber") or "").strip(),
            "url": home,
            "source": "전국문화축제표준데이터",
            "src": "cltur",
            "desc": (x.get("fstvlCo") or "").strip()[:200],
        })
        seen_titles.add(nm)
        n_clt += 1
    notes["culture_festival"] = {"count": n_clt, "http": m_clt.get("http"), "error": m_clt.get("error")}

    # (c) 전국공연행사정보표준데이터
    prf, m_prf = fetch_paged(
        "https://api.data.go.kr/openapi/tn_pubr_public_pblprfr_event_info_api",
        {"type": "json"}, rows=1000)
    n_prf = 0
    for x in prf:
        nm = (x.get("eventNm") or "").strip()
        s = _norm_date(x.get("eventStartDate"))
        e = _norm_date(x.get("eventEndDate")) or s
        if not nm or not s or e < today.isoformat():
            continue
        addr = (x.get("rdnmadr") or x.get("lnmadr") or "").strip()
        home = (x.get("homepageUrl") or "").strip()
        if home and not home.startswith("http"):
            home = "http://" + home
        items.append({
            "id": "p" + str(len(items)),
            "kind": "공연",
            "title": nm,
            "start": s, "end": e,
            "place": (x.get("opar") or "").strip(),
            "addr": addr,
            "region": sido_of(addr),
            "city": gyeonggi_slug_of(addr),
            "image": "",
            "tel": (x.get("phoneNumber") or "").strip(),
            "url": home,
            "source": "전국공연행사정보표준데이터",
            "src": "perf",
            "desc": " · ".join(v for v in [(x.get("eventCo") or "").strip(), (x.get("admfee") or "").strip(),
                                            (x.get("eventStartTime") or "").strip()] if v)[:200],
        })
        n_prf += 1
    notes["performance"] = {"count": n_prf, "http": m_prf.get("http"), "error": m_prf.get("error")}

    # (d) TourAPI 키워드 검색 — 상시 전시관·박람회장(수도권)
    venues = []
    n_kw = 0
    m_kw = {}
    for kw in ("전시", "박람회"):
        kw_items, m = fetch_paged(
            "https://apis.data.go.kr/B551011/KorService2/searchKeyword2",
            {"MobileOS": "ETC", "MobileApp": "QuickToolsLocal", "_type": "json", "arrange": "C", "keyword": kw},
            rows=100)
        m_kw[kw] = {"http": m.get("http"), "error": m.get("error"), "total": m.get("total")}
        for x in kw_items:
            addr = " ".join(v for v in [(x.get("addr1") or "").strip(), (x.get("addr2") or "").strip()] if v)
            reg = sido_of(addr)
            if reg not in ("서울", "경기", "인천"):
                continue
            title = (x.get("title") or "").strip()
            if not title:
                continue
            venues.append({
                "id": "v" + str(x.get("contentid") or len(venues)),
                "title": title,
                "addr": addr,
                "region": reg,
                "city": gyeonggi_slug_of(addr),
                "image": (x.get("firstimage") or "").strip(),
                "tel": (x.get("tel") or "").strip(),
                "url": f"https://korean.visitkorea.or.kr/detail/ms_detail.do?cotid={x.get('contentid')}" if x.get("contentid") else "",
                "ct": str(x.get("contenttypeid") or ""),
                "kw": kw,
            })
            n_kw += 1
    notes["tour_venues"] = {"count": n_kw, "http": m_kw.get("전시", {}).get("http"), "error": m_kw.get("전시", {}).get("error")}

    items.sort(key=lambda x: (x["start"], x["title"]))
    payload = {
        "generated_at": iso_now(),
        "window": {"start": today.isoformat(), "end": end.isoformat()},
        "items": items,
        "venues": venues,
        "sources": {
            "tour_festival": "한국관광공사_국문 관광정보 서비스_GW (15101578)",
            "culture_festival": "전국문화축제표준데이터 (15013104)",
            "performance": "전국공연행사정보표준데이터 (15013106)",
            "venues": "한국관광공사 KorService2 searchKeyword2 (전시·박람회, 수도권)",
        },
    }
    ok = n_fest + n_clt + n_prf > 0
    return payload, {"ok": ok, "count": len(items), "venues": len(venues), "detail": notes,
                     "http": m_fest.get("http"), "error": m_fest.get("error")}


# ────────────────────────────────────────────────────── 2. 공휴일


def fetch_holidays(today, year=2027):
    data, meta = http_json("https://apis.data.go.kr/B090041/openapi/service/SpcdeInfoService/getRestDeInfo",
                           {"solYear": year, "numOfRows": 100, "_type": "json"})
    out = []
    for x in items_of(data):
        loc = str(x.get("locdate") or "")
        if len(loc) != 8:
            continue
        nm = (x.get("dateName") or "").strip()
        if not nm:
            continue
        out.append({
            "date": f"{loc[:4]}-{loc[4:6]}-{loc[6:8]}",
            "name": nm,
            "holiday": (x.get("isHoliday") or "") == "Y",
            "kind": str(x.get("dateKind") or ""),
        })
    out.sort(key=lambda x: (x["date"], x["name"]))
    payload = {
        "generated_at": iso_now(),
        "year": year,
        "items": out,
        "source": "한국천문연구원_특일 정보 SpcdeInfoService.getRestDeInfo (15012690)",
        "note": "isHoliday=Y 공휴일만 공식 목록입니다. 정부가 정하는 임시공휴일은 이 API에 별도 반영 시점에 포함됩니다.",
    }
    return payload, {"ok": len(out) > 0, "count": len(out), "http": meta.get("http"), "error": meta.get("error")}


# ────────────────────────────────────────────────────── 3. 날씨 · 미세먼지 · 특보


def latlon_to_grid(lat, lon):
    """기상청 단기예보 격자(nx, ny) 변환 (공식 Lambert 투영)."""
    RE, GRID = 6371.00877, 5.0
    SLAT1, SLAT2, OLON, OLAT, XO, YO = 30.0, 60.0, 126.0, 38.0, 43, 136
    DEG = math.pi / 180.0
    re = RE / GRID
    slat1, slat2, olon, olat = SLAT1 * DEG, SLAT2 * DEG, OLON * DEG, OLAT * DEG
    sn = math.tan(math.pi * 0.25 + slat2 * 0.5) / math.tan(math.pi * 0.25 + slat1 * 0.5)
    sn = math.log(math.cos(slat1) / math.cos(slat2)) / math.log(sn)
    sf = math.tan(math.pi * 0.25 + slat1 * 0.5)
    sf = (sf ** sn) * math.cos(slat1) / sn
    ro = math.tan(math.pi * 0.25 + olat * 0.5)
    ro = re * sf / (ro ** sn)
    ra = math.tan(math.pi * 0.25 + lat * DEG * 0.5)
    ra = re * sf / (ra ** sn)
    theta = lon * DEG - olon
    if theta > math.pi:
        theta -= 2 * math.pi
    if theta < -math.pi:
        theta += 2 * math.pi
    theta *= sn
    x = int(ra * math.sin(theta) + XO + 0.5)
    y = int(ro - ra * math.cos(theta) + YO + 0.5)
    return x, y


_VILAGE_TIMES = ["0200", "0500", "0800", "1100", "1400", "1700", "2000", "2300"]
SKY_TXT = {"1": "맑음", "3": "구름많음", "4": "흐림"}
PTY_TXT = {"0": "없음", "1": "비", "2": "비·눈", "3": "눈", "5": "빗방울", "6": "빗방울·눈날림", "7": "눈날림"}


def _latest_vilage_base(now):
    for back in (0, 1):
        d = (now - datetime.timedelta(days=back)).date()
        for t in reversed(_VILAGE_TIMES):
            cand = datetime.datetime(d.year, d.month, d.day, int(t[:2]), int(t[2:]), tzinfo=KST) + datetime.timedelta(minutes=15)
            if cand <= now:
                return d.strftime("%Y%m%d"), t
    return now.strftime("%Y%m%d"), "2300"


def _summarize_fcst(rows, day_str, now_hm):
    """단기예보 items에서 하루 요약을 만든다."""
    by_cat = collections.defaultdict(list)
    for r in rows:
        if r.get("fcstDate") != day_str:
            continue
        by_cat[r.get("category")].append((r.get("fcstTime"), r.get("fcstValue")))
    if not by_cat:
        return None

    def vals(cat):
        return [(_num(v), t) for t, v in by_cat.get(cat, []) if _num(v) is not None]

    tmps = vals("TMP")
    out = {
        "tmin": round(min(v for v, _ in tmps)) if tmps else None,
        "tmax": round(max(v for v, _ in tmps)) if tmps else None,
        "pop": max([int(v) for v, _ in vals("POP")], default=0),
        "reh": round(statistics.mean([v for v, _ in vals("REH")]), 0) if vals("REH") else None,
        "wsd": round(max([v for v, _ in vals("WSD")], default=0), 1),
    }
    # 하늘 상태: 낮 시간대(09~18시) 값을 우선 사용해 대표값을 고른다
    sky_rows = sorted(by_cat.get("SKY", []))
    day_sky = [v for t, v in sky_rows if "0900" <= t <= "1800"] or [v for _, v in sky_rows]
    pty_rows = sorted(by_cat.get("PTY", []))
    pty_vals = [v for _, v in pty_rows if v not in ("0", None, "")]
    out["sky"] = SKY_TXT.get(day_sky[len(day_sky) // 2] if day_sky else "1", "맑음")
    out["pty"] = PTY_TXT.get(pty_vals[0] if pty_vals else "0", "없음")
    out["sky_code"] = day_sky[len(day_sky) // 2] if day_sky else "1"
    # 현재(가장 가까운 시각) 값
    tmps_sorted = sorted(tmps, key=lambda x: x[1])
    near = None
    if tmps_sorted:
        near = min(tmps_sorted, key=lambda x: abs(int(x[1][:2]) * 60 - int(now_hm[:2]) * 60 - int(now_hm[2:4])))
    out["now"] = {"time": near[1] if near else "", "tmp": round(near[0]) if near else None}
    return out


def fetch_weather(today, now):
    out = {}
    metas = {}

    # 3-1) 에어코리아 경기도 실시간 측정정보
    air, m_air = http_json("https://apis.data.go.kr/B552584/ArpltnInforInqireSvc/getCtprvnRltmMesureDnsty",
                           {"sidoName": "경기", "returnType": "json", "numOfRows": 300, "pageNo": 1, "ver": "1.0"}, timeout=25)
    air_items = items_of(air)
    per_city = collections.defaultdict(list)
    for x in air_items:
        st = (x.get("stationName") or "").strip()
        slug = AIR_STATION_CITY.get(st)
        if not slug:
            continue
        per_city[slug].append({
            "station": st,
            "pm10": _num(x.get("pm10Value")),
            "pm25": _num(x.get("pm25Value")),
            "pm10Grade": str(x.get("pm10Grade") or ""),
            "pm25Grade": str(x.get("pm25Grade") or ""),
            "khai": _num(x.get("khaiValue")),
            "time": (x.get("dataTime") or "").strip(),
        })
    cities_air = {}
    for slug, sts in per_city.items():
        p10 = [s["pm10"] for s in sts if s["pm10"] is not None and s["pm10"] >= 0]
        p25 = [s["pm25"] for s in sts if s["pm25"] is not None and s["pm25"] >= 0]
        cities_air[slug] = {
            "stations": len(sts),
            "pm10": round(statistics.mean(p10), 0) if p10 else None,
            "pm25": round(statistics.mean(p25), 1) if p25 else None,
            "pm10Grade": max([int(s["pm10Grade"]) for s in sts if s["pm10Grade"].isdigit()], default=None),
            "pm25Grade": max([int(s["pm25Grade"]) for s in sts if s["pm25Grade"].isdigit()], default=None),
            "khai": round(statistics.mean([s["khai"] for s in sts if s["khai"] is not None]), 0) if any(s["khai"] is not None for s in sts) else None,
        }
    all10 = [s["pm10"] for sts in per_city.values() for s in sts if s["pm10"] is not None and s["pm10"] >= 0]
    all25 = [s["pm25"] for sts in per_city.values() for s in sts if s["pm25"] is not None and s["pm25"] >= 0]
    air_time = max((s["time"] for sts in per_city.values() for s in sts if s["time"]), default="")
    out["air"] = {
        "time": air_time,
        "stations_total": len(air_items),
        "stations_mapped": sum(len(v) for v in per_city.values()),
        "cities": cities_air,
        "gyeonggi": {
            "pm10": round(statistics.mean(all10), 0) if all10 else None,
            "pm25": round(statistics.mean(all25), 1) if all25 else None,
            "pm10Grade": _grade_from_pm10(statistics.mean(all10)) if all10 else None,
            "pm25Grade": _grade_from_pm25(statistics.mean(all25)) if all25 else None,
        },
        "stations": [{"name": s.get("stationName"), "city": AIR_STATION_CITY.get(s.get("stationName")),
                      "pm10": _num(s.get("pm10Value")), "pm25": _num(s.get("pm25Value")),
                      "g10": s.get("pm10Grade"), "g25": s.get("pm25Grade"), "t": s.get("dataTime")}
                     for s in air_items],
    }
    metas["air"] = {"ok": len(air_items) > 0, "count": len(air_items), "http": m_air.get("http"), "error": m_air.get("error")}

    # 3-2) 단기예보 — 31개 시·군 중심좌표의 격자
    base_date, base_time = _latest_vilage_base(now)
    grids = {}
    for c in CITIES:
        lat, lon = c["center"][0], c["center"][1]
        grids[c["slug"]] = latlon_to_grid(lat, lon)
    uniq = {}
    for slug, g in grids.items():
        uniq.setdefault(g, []).append(slug)
    fcst_cache = {}
    fcst_err = None
    fcst_http = None
    for g in uniq:
        rows, m = fetch_paged(
            "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst",
            {"dataType": "JSON", "base_date": base_date, "base_time": base_time, "nx": g[0], "ny": g[1]},
            rows=1000, timeout=25)
        fcst_http = m.get("http")
        if m.get("error"):
            fcst_err = m.get("error")
            continue
        fcst_cache[g] = rows
    today_s = today.strftime("%Y%m%d")
    tmrw_s = (today + datetime.timedelta(days=1)).strftime("%Y%m%d")
    now_hm = now.strftime("%H%M")
    fc_cities = {}
    for slug, g in grids.items():
        rows = fcst_cache.get(g)
        if not rows:
            continue
        t = _summarize_fcst(rows, today_s, now_hm)
        if not t:
            continue
        fc_cities[slug] = {"grid": list(g), "today": t, "tomorrow": _summarize_fcst(rows, tmrw_s, now_hm)}
    out["forecast"] = {"base_date": base_date, "base_time": base_time, "cities": fc_cities, "unique_grids": len(uniq)}
    metas["forecast"] = {"ok": len(fc_cities) > 0, "count": len(fc_cities), "http": fcst_http, "error": fcst_err}

    # 3-3) 기상특보 (stnId 108 = 서울·인천·경기)
    from_s = (today - datetime.timedelta(days=5)).strftime("%Y%m%d")
    to_s = today.strftime("%Y%m%d")
    wl, m_wl = http_json("https://apis.data.go.kr/1360000/WthrWrnInfoService/getWthrWrnList",
                         {"stnId": 108, "numOfRows": 30, "pageNo": 1, "dataType": "JSON", "fromTmFc": from_s, "toTmFc": to_s}, timeout=25)
    wl_items = items_of(wl)
    wl_items.sort(key=lambda x: str(x.get("tmFc") or ""), reverse=True)
    wm, m_wm = http_json("https://apis.data.go.kr/1360000/WthrWrnInfoService/getWthrWrnMsg",
                         {"stnId": 108, "numOfRows": 5, "pageNo": 1, "dataType": "JSON", "fromTmFc": from_s, "toTmFc": to_s}, timeout=25)
    wm_items = items_of(wm)
    wm_items.sort(key=lambda x: str(x.get("tmFc") or ""), reverse=True)
    latest_msg = wm_items[0] if wm_items else None
    t2 = (latest_msg.get("t2") or "") if latest_msg else ""
    gg_lines = [ln.strip() for ln in t2.replace("\r", "\n").split("\n") if "경기" in ln]
    out["warnings"] = {
        "stn": "서울·인천·경기 (stnId 108)",
        "list": [{"title": (x.get("title") or "").strip(), "tmFc": str(x.get("tmFc") or ""), "seq": x.get("tmSeq")} for x in wl_items[:8]],
        "latest": {
            "t1": (latest_msg.get("t1") or "").strip() if latest_msg else "",
            "t2": t2[:4000],
            "tmFc": str(latest_msg.get("tmFc") or "") if latest_msg else "",
            "gyeonggi_lines": gg_lines[:40],
        },
    }
    metas["warnings"] = {"ok": len(wl_items) > 0, "count": len(wl_items), "http": m_wl.get("http") or m_wm.get("http"),
                         "error": m_wl.get("error") or m_wm.get("error")}

    payload = {"generated_at": iso_now(), **out}
    ok = metas["air"]["ok"] or metas["forecast"]["ok"]
    return payload, {"ok": ok, "count": metas["air"]["count"] + metas["forecast"]["count"], "detail": metas}


def _grade_from_pm10(v):
    if v is None:
        return None
    return 1 if v <= 30 else 2 if v <= 80 else 3 if v <= 150 else 4


def _grade_from_pm25(v):
    if v is None:
        return None
    return 1 if v <= 15 else 2 if v <= 35 else 3 if v <= 75 else 4


# ────────────────────────────────────────────────────── 4. 아파트 실거래가


def _months_back(today, n=2):
    y, m = today.year, today.month
    out = []
    for _ in range(n):
        out.append(f"{y:04d}{m:02d}")
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return out


def _median(vals):
    vals = sorted(vals)
    if not vals:
        return None
    return vals[len(vals) // 2] if len(vals) % 2 else round((vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2)


def fetch_realestate(today):
    months = _months_back(today, 2)
    call_metas = {}

    def job(task):
        slug, lawd, ym = task
        tr, m1 = fetch_paged(
            "https://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade",
            {"LAWD_CD": lawd, "DEAL_YMD": ym, "_type": "json"}, rows=1000, timeout=30)
        tr = list(tr)
        rt, m2 = fetch_paged(
            "https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent",
            {"LAWD_CD": lawd, "DEAL_YMD": ym, "_type": "json"}, rows=1000, timeout=30)
        rt = list(rt)
        return (slug, lawd, ym, tr, rt, m1, m2)

    tasks = []
    for c in CITIES:
        for lawd in LAWD.get(c["slug"], []):
            for ym in months:
                tasks.append((c["slug"], lawd, ym))
    trades_by_city = collections.defaultdict(list)
    rents_by_city = collections.defaultdict(list)
    errs = []
    calls = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for slug, lawd, ym, tr, rt, m1, m2 in ex.map(job, tasks):
            calls += 2
            for m in (m1, m2):
                if m.get("error"):
                    errs.append(f"{slug}/{lawd}/{ym}: {m['error']}")
            for x in tr:
                if (x.get("cdealType") or "").strip():  # 해제된 거래 제외
                    continue
                amt = _num(x.get("dealAmount"))
                if amt is None or amt <= 0:
                    continue
                trades_by_city[slug].append({
                    "apt": (x.get("aptNm") or "").strip(),
                    "umd": (x.get("umdNm") or "").strip(),
                    "area": round(_num(x.get("excluUseAr")) or 0, 1),
                    "floor": x.get("floor"),
                    "amount": int(amt),
                    "date": f"{x.get('dealYear')}-{int(x.get('dealMonth', 0)):02d}-{int(x.get('dealDay', 0)):02d}",
                    "ym": ym,
                })
            for x in rt:
                dep = _num(x.get("deposit")) or 0
                mrent = _num(x.get("monthlyRent")) or 0
                rents_by_city[slug].append({
                    "apt": (x.get("aptNm") or "").strip(),
                    "umd": (x.get("umdNm") or "").strip(),
                    "area": round(_num(x.get("excluUseAr")) or 0, 1),
                    "floor": x.get("floor"),
                    "deposit": int(dep),
                    "rent": int(mrent),
                    "date": f"{x.get('dealYear')}-{int(x.get('dealMonth', 0)):02d}-{int(x.get('dealDay', 0)):02d}",
                    "ym": ym,
                })

    cities = {}
    for c in CITIES:
        slug = c["slug"]
        trades, rents = trades_by_city.get(slug, []), rents_by_city.get(slug, [])
        jeonse = [r for r in rents if r["rent"] == 0 and r["deposit"] > 0]
        wolse = [r for r in rents if r["rent"] > 0]
        top_trades = sorted(trades, key=lambda r: (-r["amount"], r["date"]))[:8]
        top_jeonse = sorted(jeonse, key=lambda r: -r["deposit"])[:6]
        top_wolse = sorted(wolse, key=lambda r: (-r["rent"], -r["deposit"]))[:6]
        amts = [t["amount"] for t in trades]
        cities[slug] = {
            "trade": {
                "count": len(trades),
                "median": _median(amts),
                "min": min(amts) if amts else None,
                "max": max(amts) if amts else None,
                "by_month": {ym: sum(1 for t in trades if t["ym"] == ym) for ym in months},
                "top": top_trades,
            },
            "rent": {
                "count": len(rents),
                "jeonse_count": len(jeonse),
                "wolse_count": len(wolse),
                "median_jeonse": _median([r["deposit"] for r in jeonse]),
                "median_wolse_deposit": _median([r["deposit"] for r in wolse]),
                "median_wolse_rent": _median([r["rent"] for r in wolse]),
                "by_month": {ym: sum(1 for r in rents if r["ym"] == ym) for ym in months},
                "top_jeonse": top_jeonse,
                "top_wolse": top_wolse,
            },
        }
    payload = {
        "generated_at": iso_now(),
        "months": months,
        "unit": "만원",
        "cities": cities,
        "source": "국토교통부_아파트 매매 실거래가(15126469) · 아파트 전월세 실거래가(15126474)",
        "note": "국토교통부 실거래가 공개시스템에 신고된 거래 중 해제(cdealType) 거래를 뺀 값입니다. 이번 달은 신고가 계속 들어오는 잠정치입니다.",
    }
    n = sum(v["trade"]["count"] + v["rent"]["count"] for v in cities.values())
    return payload, {"ok": n > 0, "count": n, "calls": calls, "errors": errs[:5], "http": 200 if n else None,
                     "error": "; ".join(errs[:2]) if errs and n == 0 else None}


# ────────────────────────────────────────────────────── 5. 나라장터 입찰공고


BID_OPS = [
    ("servc", "용역", "getBidPblancListInfoServc02"),
    ("thng", "물품", "getBidPblancListInfoThng02"),
    ("cnstwk", "공사", "getBidPblancListInfoCnstwk02"),
]


def fetch_bids(today):
    end = today
    start = today - datetime.timedelta(days=6)
    bgn = start.strftime("%Y%m%d") + "0000"
    endt = end.strftime("%Y%m%d") + "2359"
    base = "https://apis.data.go.kr/1230000/ad/BidPublicInfoService02/"
    items = []
    detail = {}
    err = None
    http = None
    for key, label, op in BID_OPS:
        rows, m = fetch_paged(base + op, {"type": "json", "inqryDiv": 1, "inqryBgnDt": bgn, "inqryEndDt": endt},
                              rows=999, max_pages=12, timeout=60)
        detail[key] = {"count": len(rows), "total": m.get("total"), "http": m.get("http"), "error": m.get("error")}
        http = m.get("http")
        if m.get("error"):
            err = m.get("error")
        for x in rows:
            inst = (x.get("ntceInsttNm") or "").strip()
            dmin = (x.get("dminsttNm") or "").strip()
            items.append({
                "no": (x.get("bidNtceNo") or "").strip(),
                "ord": str(x.get("bidNtceOrd") or "").strip(),
                "kind": label,
                "title": (x.get("bidNtceNm") or "").strip(),
                "inst": inst,
                "dmin": dmin,
                "posted": (x.get("bidNtceDt") or "").strip(),
                "begin": (x.get("bidBeginDt") or "").strip(),
                "close": (x.get("bidClseDt") or "").strip(),
                "open": (x.get("opengDt") or "").strip(),
                "price": (x.get("presmptPrce") or "").strip(),
                "budget": (x.get("asignBdgtAmt") or "").strip(),
                "method": (x.get("bidMethdNm") or "").strip(),
                "contract": (x.get("cntrctCnclsMthdNm") or "").strip(),
                "ntceKind": (x.get("ntceKindNm") or "").strip(),
                "url": (x.get("bidNtceDtlUrl") or x.get("bidNtceUrl") or "").strip(),
                "ref": (x.get("refNo") or "").strip(),
            })
    # 중복 제거 (공고번호+차수)
    uniq = {}
    for it in items:
        k = (it["no"], it["ord"])
        if k not in uniq:
            uniq[k] = it
    items = list(uniq.values())
    # 경기 관련만 (공고기관·수요기관명에 '경기' 또는 31개 시·군 이름)
    city_names = [c["short"] for c in CITIES] + [c["name"].replace("시", "").replace("군", "") for c in CITIES]

    def is_gg(it):
        blob = it["inst"] + " " + it["dmin"]
        if "경기" in blob:
            return True
        return any(nm and nm in blob for nm in city_names)

    gg = [it for it in items if is_gg(it)]
    gg.sort(key=lambda x: (x["posted"], x["no"]), reverse=True)
    payload = {
        "generated_at": iso_now(),
        "window": {"from": start.isoformat(), "to": end.isoformat()},
        "total_all": len(items),
        "count": len(gg),
        "kinds": {"servc": "용역", "thng": "물품", "cnstwk": "공사"},
        "items": gg[:2500],
        "source": "조달청_나라장터 입찰공고정보서비스 (15129394)",
        "note": "공고게시일시 기준 최근 7일(API 조회기간 제한 7일) 공고 중 공고기관·수요기관명에 경기 또는 경기도 31개 시·군 이름이 들어간 공고만 실었습니다. 원문은 나라장터(g2b.go.kr)에서 확인하세요.",
    }
    return payload, {"ok": len(gg) > 0, "count": len(gg), "detail": detail, "http": http, "error": err}


# ────────────────────────────────────────────────────── 6. 약국


def fetch_pharmacy(today):
    cities = {}
    total = 0
    err = None
    http = None
    for c in CITIES:
        rows, m = fetch_paged(
            "https://apis.data.go.kr/B552657/ErmctInsttInfoInqireService/getParmacyListInfoInqire",
            {"Q0": "경기도", "Q1": c["name"], "_type": "json"}, rows=500, timeout=25)
        http = m.get("http") or http
        if m.get("error"):
            err = m.get("error")
        items = []
        for x in rows:
            items.append({
                "name": (x.get("dutyName") or "").strip(),
                "addr": (x.get("dutyAddr") or "").strip(),
                "tel": (x.get("dutyTel1") or "").strip(),
                "lat": _num(x.get("wgs84Lat")),
                "lng": _num(x.get("wgs84Lon")),
                "hours": _pharmacy_hours(x),
            })
        items.sort(key=lambda x: x["name"])
        cities[c["slug"]] = {"count": len(items), "items": items}
        total += len(items)
    payload = {
        "generated_at": iso_now(),
        "cities": cities,
        "total": total,
        "source": "국립중앙의료원_전국 약국 정보 조회 서비스 (15000576)",
        "note": "공휴일·심야 운영 여부는 원본에 없습니다. 방문 전에 전화로 확인하세요.",
    }
    return payload, {"ok": total > 0, "count": total, "http": http, "error": err}


def _pharmacy_hours(x):
    """dutyTime1~7 (월~일) 시작·종료 시각을 HH:MM 형태로 정리."""
    out = {}
    for i, d in enumerate(["mon", "tue", "wed", "thu", "fri", "sat", "sun"], start=1):
        s = str(x.get(f"dutyTime{i}s") or "").strip()
        c = str(x.get(f"dutyTime{i}c") or "").strip()
        if s and c:
            out[d] = f"{s.zfill(4)[:2]}:{s.zfill(4)[2:4]}-{c.zfill(4)[:2]}:{c.zfill(4)[2:4]}"
    return out


# ────────────────────────────────────────────────────── 7. 어린이놀이시설


def fetch_playground(today):
    endpoint = "https://apis.data.go.kr/1741000/pfc3/getPfctInfo3"
    first, m0 = http_json(endpoint, {"pageIndex": 1, "recordCountPerPage": 1000, "type": "json"}, timeout=60)
    total = total_of(first)
    first_items = items_of(first)
    pages = max(1, math.ceil((total or len(first_items)) / 1000))
    all_items = list(first_items)

    def get_page(p):
        d, m = http_json(endpoint, {"pageIndex": p, "recordCountPerPage": 1000, "type": "json"}, timeout=60)
        return items_of(d), m

    err = m0.get("error")
    if pages > 1:
        with ThreadPoolExecutor(max_workers=6) as ex:
            for its, m in ex.map(get_page, list(range(2, pages + 1))):
                if m.get("error"):
                    err = m.get("error")
                all_items.extend(its)
    by_city = collections.defaultdict(list)
    for x in all_items:
        rgn = (x.get("rgnCdNm") or "")
        if not rgn.startswith("경기도"):
            continue
        slug = gyeonggi_slug_of(rgn)
        if not slug:
            continue
        addr = " ".join(v for v in [(x.get("ronaAddr") or "").strip(), (x.get("ronaDaddr") or "").strip()] if v)
        by_city[slug].append({
            "sn": str(x.get("pfctSn") or ""),
            "name": (x.get("pfctNm") or "").strip(),
            "addr": addr,
            "place": (x.get("instlPlaceCdNm") or "").strip(),
            "indoor": (x.get("idrodrCdNm") or "").strip(),
            "duty": (x.get("dutyCdNm") or "").strip(),
            "pub": (x.get("prvtPblcYnCdNm") or "").strip(),
            "oper": (x.get("operYnCdNm") or "").strip(),
            "ymd": str(x.get("instlYmd") or ""),
            "lat": _num(x.get("latCrtsVl")),
            "lng": _num(x.get("lotCrtsVl")),
        })
    cities = {}
    gg_total = 0
    for c in CITIES:
        rows = by_city.get(c["slug"], [])
        gg_total += len(rows)
        rows.sort(key=lambda r: (r["ymd"] or "", r["name"]), reverse=True)
        cities[c["slug"]] = {
            "count": len(rows),
            "operating": sum(1 for r in rows if r["oper"] == "운영"),
            "indoor": sum(1 for r in rows if r["indoor"] == "실내"),
            "outdoor": sum(1 for r in rows if r["indoor"] != "실내"),
            "public": sum(1 for r in rows if r["pub"] == "공공"),
            "samples": rows[:24],
        }
    payload = {
        "generated_at": iso_now(),
        "total_nation": total,
        "total_gyeonggi": gg_total,
        "cities": cities,
        "source": "행정안전부_전국어린이놀이시설정보서비스 (15139210 / apis.data.go.kr/1741000/pfc3/getPfctInfo3)",
        "note": "전국 시설 중 소재지(rgnCdNm)가 경기도인 시설만 시·군별로 집계했습니다. 시·군별 카드에는 최근 설치 순 표본만 싣습니다.",
    }
    return payload, {"ok": gg_total > 0, "count": gg_total, "total_nation": total, "pages": pages,
                     "http": m0.get("http"), "error": err}


# ────────────────────────────────────────────────────── 8. 무인민원발급기 (파일 CSV, 키 불필요)


def _url_scheme(u):
    u = (u or "").strip()
    if not u:
        return ""
    if u.startswith(("http://", "https://")):
        return u
    return "http://" + u


def fetch_kiosk(today):
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
         "Referer": "https://file.localdata.go.kr/file/kiosk_info/installation_info"}
    err = None
    http_status = None
    raw = b""
    try:
        with op.open(urllib.request.Request("https://file.localdata.go.kr/file/kiosk_info/installation_info", headers=H), timeout=30) as r:
            r.read()
            http_status = r.status
        with op.open(urllib.request.Request("https://file.localdata.go.kr/file/validate/download-count", headers=H), timeout=20) as r:
            r.read()
        with op.open(urllib.request.Request("https://file.localdata.go.kr/file/download/kiosk_info/installation_info", headers=H), timeout=90) as r:
            raw = r.read()
            http_status = r.status
    except Exception as e:  # noqa: BLE001
        err = scrub(f"{type(e).__name__}: {e}")[:160]
    cities = {}
    total_rows = 0
    if raw:
        txt = raw.decode("cp949", "replace")
        rows = list(csv.reader(io.StringIO(txt)))
        if rows:
            hdr = rows[0]
            idx = {h: i for i, h in enumerate(hdr)}

            def g(row, name):
                i = idx.get(name)
                return (row[i] if i is not None and i < len(row) else "").strip()

            by_city = collections.defaultdict(list)
            for row in rows[1:]:
                if not row:
                    continue
                mgr = g(row, "관리기관명")
                if not mgr.startswith("경기도"):
                    continue
                total_rows += 1
                slug = gyeonggi_slug_of(mgr)
                if not slug:
                    continue
                by_city[slug].append({
                    "name": g(row, "발급기명"),
                    "addr": g(row, "설치장소주소"),
                    "loc": g(row, "설치장소상세위치"),
                    "place": g(row, "설치장소위치"),
                    "w_start": g(row, "평일운영시작시각"),
                    "w_end": g(row, "평일운영종료시각"),
                    "h_start": g(row, "공휴일운영시작시각"),
                    "h_end": g(row, "공휴일운영종료시각"),
                    "time_note": g(row, "운영시간참고내용"),
                    "use": g(row, "사용여부명"),
                    "url": _url_scheme(g(row, "설치운영URL")),
                    "updated": g(row, "최종수정시점"),
                    "lat": _num(g(row, "도로건물위도")),
                })
            for c in CITIES:
                items = by_city.get(c["slug"], [])
                items.sort(key=lambda x: (x["name"], x["addr"]))
                cities[c["slug"]] = {"count": len(items), "items": items}
    payload = {
        "generated_at": iso_now(),
        "source": "행정안전부_무인민원발급기정보 (data.go.kr 15076764, file.localdata.go.kr)",
        "total_gyeonggi": total_rows,
        "cities": cities,
        "note": "관리기관명이 '경기도'로 시작하는 무인민원발급기만 정리했습니다. 운영시간은 자치단체 입력값이며 점검·고장에 따라 달라질 수 있습니다.",
    }
    return payload, {"ok": total_rows > 0, "count": total_rows, "http": http_status, "error": err}


# ────────────────────────────────────────────────────── 9. 서울 지하철 혼잡도 (파일 CSV, 선택)


def fetch_subway(today):
    """서울교통공사_지하철혼잡도정보 (15071311) — data.go.kr 파일 다운로드 흐름."""
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
    err = None
    raw = b""
    http_status = None
    try:
        with op.open(urllib.request.Request("https://www.data.go.kr/data/15071311/fileData.do", headers=H), timeout=30) as r:
            r.read()
        data = urllib.parse.urlencode({
            "publicDataPk": "15071311",
            "publicDataDetailPk": "uddi:d2686b27-90e1-4a78-98c7-b8ff59f518a3",
            "atchFileId": "", "fileDetailSn": "1", "publicDataTyCode": "PR0051"}).encode()
        req = urllib.request.Request("https://www.data.go.kr/tcs/dss/selectFileDataDownload.do", data=data,
                                     headers={**H, "X-Requested-With": "XMLHttpRequest",
                                              "Referer": "https://www.data.go.kr/data/15071311/fileData.do",
                                              "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"})
        with op.open(req, timeout=30) as r:
            j = json.loads(r.read().decode("utf-8", "replace"))
        aid = j.get("atchFileId")
        fsn = j.get("fileDetailSn")
        nm = (j.get("dataSetFileDetailInfo") or {}).get("dataNm", "")
        if not j.get("status") or not aid:
            err = "file download ticket not issued"
        else:
            u = "https://www.data.go.kr/cmm/cmm/fileDownload.do?" + urllib.parse.urlencode({"atchFileId": aid, "fileDetailSn": fsn, "dataNm": nm})
            with op.open(urllib.request.Request(u, headers={**H, "Referer": "https://www.data.go.kr/data/15071311/fileData.do"}), timeout=90) as r:
                raw = r.read()
                http_status = r.status
    except Exception as e:  # noqa: BLE001
        err = scrub(f"{type(e).__name__}: {e}")[:160]
    stations = {}
    if raw:
        txt = raw.decode("cp949", "replace")
        rows = list(csv.reader(io.StringIO(txt)))
        if rows:
            hdr = rows[0]
            slots = hdr[5:]
            for row in rows[1:]:
                if len(row) < 6:
                    continue
                day, line, code, name, direction = row[0].strip(), row[1].strip(), row[2].strip(), row[3].strip(), row[4].strip()
                key = f"{line}|{name}|{direction}"
                st = stations.setdefault(key, {"line": line, "name": name, "code": code, "dir": direction, "dirs": {}})
                vals = []
                for v in row[5:5 + len(slots)]:
                    try:
                        vals.append(int(round(float(v))))
                    except Exception:
                        vals.append(None)
                st["dirs"][day] = vals
            payload = {
                "generated_at": iso_now(),
                "slots": slots,
                "stations": list(stations.values()),
                "source": "서울교통공사_지하철혼잡도정보 (data.go.kr 15071311)",
                "note": "서울교통공사 1~8호선 30분 단위 평균 혼잡도(%)입니다. 좌석만 다 찬 경우가 34%입니다.",
            }
            return payload, {"ok": len(stations) > 0, "count": len(stations), "http": http_status, "error": err}
    return {"generated_at": iso_now(), "slots": [], "stations": []}, {"ok": False, "count": 0, "http": http_status, "error": err or "no data"}


# ────────────────────────────────────────────────────── 실행


def main():
    global LIVE
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="쉼표로 구분한 데이터셋 이름만 수집 (예: holidays,weather)")
    ap.add_argument("--out", default=str(LIVE))
    args = ap.parse_args()
    LIVE = Path(args.out).resolve()

    if not KEY:
        print("ERROR: 환경변수 DATA_GO_KR_API_KEY 가 없습니다.")
        raise SystemExit(2)

    now = now_kst()
    today = now.date()
    only = {s.strip() for s in args.only.split(",") if s.strip()}

    def want(name):
        return not only or name in only

    meta_path = LIVE / "_meta.json"
    meta = {}
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            meta = {}
    datasets = meta.get("datasets") or {}

    jobs = [
        ("holidays", lambda: fetch_holidays(today)),
        ("expo", lambda: fetch_expo(today)),
        ("weather", lambda: fetch_weather(today, now)),
        ("realestate", lambda: fetch_realestate(today)),
        ("bids", lambda: fetch_bids(today)),
        ("pharmacy", lambda: fetch_pharmacy(today)),
        ("playground", lambda: fetch_playground(today)),
        ("kiosk", lambda: fetch_kiosk(today)),
        ("subway", lambda: fetch_subway(today)),
    ]
    for name, fn in jobs:
        if not want(name):
            continue
        t0 = time.time()
        try:
            payload, m = fn()
            save(f"{name}.json", payload)
            m = dict(m or {})
            m["ok"] = bool(m.get("ok"))
            m["elapsed_s"] = round(time.time() - t0, 1)
            datasets[name] = m
            print(f"[{name}] ok={m['ok']} count={m.get('count')} http={m.get('http')} err={m.get('error')} ({m['elapsed_s']}s)")
        except Exception as e:  # noqa: BLE001
            datasets[name] = {"ok": False, "error": scrub(f"{type(e).__name__}: {e}")[:200],
                              "elapsed_s": round(time.time() - t0, 1)}
            print(f"[{name}] FAILED {datasets[name]['error']}")

    meta = {"generated_at": iso_now(), "key_source": "env:DATA_GO_KR_API_KEY",
            "datasets": datasets}
    save("_meta.json", meta)

    # 키 누출 자체 점검 (값을 출력하지 않고 boolean만)
    leaked = []
    for p in sorted(LIVE.glob("*.json")):
        try:
            txt = p.read_text(encoding="utf-8")
        except Exception:
            continue
        if KEY and (KEY in txt or "serviceKey=" in txt):
            leaked.append(p.name)
    print("KEY_LEAK_FILES:", len(leaked))
    if leaked:
        raise SystemExit(3)


if __name__ == "__main__":
    main()
