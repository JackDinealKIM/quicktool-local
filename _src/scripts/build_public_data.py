#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""퀵툴즈 로컬(quicktool.kr/local) 생활 공공데이터 6종 — 도시별 JSON 생성 스크립트.

입력(기본 `/workspace/qlocal/data-research`):
  - raw/standard_parking_full.json   전국주차장정보표준데이터 (15012896)
  - raw/standard_15013109.json       전국도서관표준데이터 (15013109)
  - raw/standard_15013104.json       전국문화축제표준데이터 (15013104)
  - raw/standard_15139214.json       전국의류수거함표준데이터 (15139214)
  - raw/standard_15114146.json       전국대형폐기물수거수수료정보표준데이터 (15114146)
  - raw/waste_localdata_download.bin 생활쓰레기배출정보 (localdata.go.kr, CP949)
  - raw/kepco_ev.csv                 한국전력공사 충전소 위치·현황 (15039545)
  - raw/ev_chargers_15119741.csv     한국환경공단 전기차 충전소 위치·운영정보 (15119741)
  - raw/moonlight_gg.json            국립중앙의료원 달빛어린이병원 목록(경기, nmc.or.kr)
  - ../goodprice_20260930.csv        행정안전부 착한가격업소 현황 (3045247)
  - raw/gp_coords_gg.json            goodprice.go.kr 지도 좌표(경기)

출력: 저장소 `data/public/<섹션>/<city>.json` (도시별 분할) + data/public/sources.json
"""
import argparse
import collections
import csv
import io
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_config as CFG  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SECTIONS = ["goodprice", "parking", "night-clinic", "library", "waste", "festivals"]
DEFAULT_SRC = Path("/workspace/qlocal/data-research")


def city_lookup():
    """긴 이름(구리시) 우선, 짧은 이름(구리)은 한글 경계로 판정."""
    names = [(c["name"], c["slug"]) for c in CFG.CITIES]
    shorts = [(c["short"], c["slug"]) for c in CFG.CITIES]

    def find(text, require_gg=False):
        t = (text or "").strip()
        if not t:
            return None
        if require_gg and "경기" not in t:
            return None
        for nm, slug in names:
            if nm in t:
                return slug
        for sh, slug in shorts:
            if re.search(r"(?<![가-힣])" + sh + r"(?![가-힣])", t):
                return slug
        return None

    return find


CITY_OF = city_lookup()
SLUG_TO_NAME = {c["slug"]: c["name"] for c in CFG.CITIES}


def norm_name(s):
    s = (s or "").lower()
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]", "", s)
    return re.sub(r"[^0-9a-z가-힣]", "", s)


def norm_name_keep(s):
    return re.sub(r"[^0-9a-z가-힣]", "", (s or "").lower())


def road_token(addr):
    for t in (addr or "").split():
        if t.endswith(("로", "길")) and len(t) >= 3:
            return t
    return ""


def num(v, nd=None):
    try:
        x = float(str(v).strip().replace(",", ""))
    except (TypeError, ValueError):
        return None
    if nd is not None:
        x = round(x, nd)
    if x == int(x):
        return int(x)
    return x


def coord(lat, lng):
    try:
        la = float(str(lat).strip())
        lo = float(str(lng).strip())
    except (TypeError, ValueError):
        return None, None
    if not (33.0 < la < 39.5 and 124.0 < lo < 132.0):
        return None, None
    return round(la, 6), round(lo, 6)


def hm(t):
    """HHMM 또는 HH:MM → 'HH:MM'"""
    s = (t or "").strip().replace(":", "")
    if len(s) == 4 and s.isdigit():
        return f"{s[:2]}:{s[2:]}"
    if re.fullmatch(r"\d{1,2}:\d{2}", (t or "").strip()):
        return (t or "").strip()
    return ""


def span(o, c):
    o, c = hm(o), hm(c)
    if not o and not c:
        return None
    if o == "00:00" and c in ("23:59", "24:00"):
        return ["24시간", ""]
    if o == c == "00:00":
        return None
    return [o or "", c or ""]


def clean(x):
    return re.sub(r"\s+", " ", str(x or "").replace("\r", " ").replace("\n", " ")).strip()


def phone_ok(s):
    """기관 대표번호만 남긴다(개인 휴대폰 010/01x 제외)."""
    s = clean(s)
    if not s:
        return ""
    d = re.sub(r"\D", "", s)
    if d.startswith(("010", "011", "016", "017", "018", "019")):
        return ""
    if len(d) == 10 and d.startswith("02"):
        return f"02-{d[2:6]}-{d[6:]}"
    if len(d) == 10 and d.startswith(("031", "032", "033", "041", "043", "051", "053", "054", "055", "061", "063", "064")):
        return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    if len(d) == 11 and d.startswith("0"):
        return f"{d[:3]}-{d[3:7]}-{d[7:]}"
    if len(d) == 8:
        return f"{d[:4]}-{d[4:]}"
    return s


def haversine_km(a, b):
    R = 6371.0
    la1, lo1 = math.radians(a[0]), math.radians(a[1])
    la2, lo2 = math.radians(b[0]), math.radians(b[1])
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(d))


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def latest_date(dates):
    ds = [d for d in dates if d]
    return max(ds) if ds else ""


# ────────────────────────────────────────────────────── 착한가격업소

def build_goodprice(src, out):
    rows = [r for r in csv.DictReader(io.StringIO((src / "goodprice_20260930.csv").read_text(encoding="utf-8-sig")))
            if (r.get("시도") or "").strip() == "경기도"]
    pts = read_json(src / "raw" / "gp_coords_gg.json")
    pt_by_city = collections.defaultdict(list)
    for p in pts:
        slug = CITY_OF(p.get("addr", ""), True)
        if slug:
            pt_by_city[slug].append(p)

    # 지역화폐 가맹점 JSON(저장소 data/<slug>/all.json) 불러오기
    lc = {}
    for c in CFG.CITIES:
        f = REPO / "data" / c["slug"] / "all.json"
        if not f.exists():
            continue
        d = read_json(f)
        lc[c["slug"]] = [(r[2], r[5] or "") for r in d["i"]]

    out_dir = out / "goodprice"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for cfg in CFG.CITIES:
        slug, name = cfg["slug"], cfg["name"]
        city_rows = [r for r in rows if (r.get("시군") or "").strip() == name]
        used = set()
        items = []
        lc_stores = lc.get(slug, [])
        lc_norm = collections.defaultdict(list)
        for nm, addr in lc_stores:
            lc_norm[norm_name(nm)].append((nm, addr))
            k2 = norm_name_keep(nm)
            if k2 != norm_name(nm):
                lc_norm[k2].append((nm, addr))
        # 좌표 후보
        cand_pts = pt_by_city.get(slug, [])
        for r in city_rows:
            nm = clean(r.get("업소명"))
            ind = clean(r.get("업종"))
            addr = clean(r.get("주소"))
            menus = []
            for i in range(1, 5):
                mn = clean(r.get(f"메뉴{i}"))
                mp = clean(r.get(f"가격{i}"))
                if mn or mp:
                    pv = num(mp)
                    menus.append([mn, int(pv) if pv is not None and pv == int(pv) else (pv if pv is not None else mp)])
            nn = norm_name(nm)
            nnk = norm_name_keep(nm)
            rt = road_token(addr)
            # 1차: 이름이 정확히 같은 곳(도로명이 맞으면 우선) → 2차: 이름이 서로 포함 + 도로명 일치
            exact = []
            fuzzy = []
            for p in cand_pts:
                if p.get("sn") in used:
                    continue
                pn = norm_name(p.get("name", ""))
                pnk = norm_name_keep(p.get("name", ""))
                pa = p.get("addr") or ""
                if pn == nn or pnk == nnk:
                    exact.append(p)
                elif nn and rt and rt in pa and (nn in pn or pn in nn) and min(len(nn), len(pn)) >= 3:
                    fuzzy.append(p)
            best = None
            if exact:
                with_road = [p for p in exact if rt and rt in (p.get("addr") or "")]
                best = with_road[0] if with_road else exact[0]
            elif fuzzy:
                best = fuzzy[0]
            la = ln = None
            if best:
                la, ln = coord(best.get("lat"), best.get("lng"))
                if la is not None:
                    used.add(best.get("sn"))
            # 지역화폐 가맹점 매칭(정확히 같은 이름 + 주소 도로명 또는 유일 후보)
            lc_hit = 0
            cands = lc_norm.get(nn, []) or lc_norm.get(nnk, [])
            if cands:
                if len(cands) == 1:
                    lc_hit = 1
                elif rt and any(rt in (a or "") for _, a in cands):
                    lc_hit = 1
            items.append({
                "n": nm, "i": ind, "a": addr, "m": menus,
                "la": la, "ln": ln, "lc": lc_hit,
            })
        items.sort(key=lambda x: (x["i"], x["n"], x["a"]))
        payload = {
            "section": "goodprice", "city": slug, "name": name,
            "basis": "2026-09-30", "checked": CFG.BUILD_DATE,
            "items": items,
        }
        (out_dir / f"{slug}.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        summary[slug] = {
            "total": len(items),
            "with_coord": sum(1 for x in items if x["la"] is not None),
            "lc_matched": sum(x["lc"] for x in items),
            "induty": dict(collections.Counter(x["i"] for x in items)),
        }
    return {"basis": "2026-09-30", "cities": summary, "total": sum(v["total"] for v in summary.values()),
            "with_coord": sum(v["with_coord"] for v in summary.values()),
            "lc_matched": sum(v["lc_matched"] for v in summary.values())}


# ────────────────────────────────────────────────────── 공영주차장 · EV

def build_parking(src, out):
    d = read_json(src / "raw" / "standard_parking_full.json")
    best = {}
    for r in d["rows"]:
        k = r.get("PRKPLCE_NO") or (r.get("PRKPLCE_NM"), r.get("RDNMADR"))
        if k not in best or (r.get("REFERENCE_DATE") or "") > (best[k].get("REFERENCE_DATE") or ""):
            best[k] = r
    gg = [r for r in best.values() if (r.get("INSTT_NM") or "").startswith("경기도")]
    pub = [r for r in gg if r.get("PRKPLCE_SE") == "공영"]
    n_min = len(gg) - len(pub)

    # 한전 EV
    ktxt = (src / "raw" / "kepco_ev.csv").read_bytes().decode("cp949", "replace")
    krows = list(csv.DictReader(io.StringIO(ktxt)))
    k_by_city = collections.defaultdict(list)
    k_seen = collections.defaultdict(set)
    for r in krows:
        slug = CITY_OF(r.get("충전소주소", ""), True)
        if not slug:
            continue
        la, ln = coord(r.get("위도"), r.get("경도"))
        key = (r.get("충전소 아이디") or r.get("충전소아이디"), r.get("충전소명"))
        if key in k_seen[slug]:
            continue
        k_seen[slug].add(key)
        k_by_city[slug].append({
            "n": clean(r.get("충전소명")), "a": clean(r.get("충전소주소")), "d": clean(r.get("상세주소")),
            "h": clean(r.get("이용가능시간")), "tel": phone_ok(r.get("연락처")),
            "reg": clean(r.get("등록일자")).split(" ")[0].replace("/", "-"), "la": la, "ln": ln,
        })

    # 환경공단 EV 파일(20만행 상한)
    etxt = (src / "raw" / "ev_chargers_15119741.csv").read_bytes().decode("utf-8-sig", "replace")
    env = collections.defaultdict(lambda: {"chargers": 0, "fast": 0, "slow": 0, "st": set()})
    for r in csv.DictReader(io.StringIO(etxt)):
        slug = CITY_OF(r.get("군구", ""), False) or CITY_OF(r.get("주소", ""), True)
        if not slug:
            continue
        e = env[slug]
        e["chargers"] += 1
        if "급속" in ((r.get("기종(대)") or "") + (r.get("기종(소)") or "")):
            e["fast"] += 1
        else:
            e["slow"] += 1
        e["st"].add((clean(r.get("충전소명")), clean(r.get("주소"))))

    out_dir = out / "parking"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for cfg in CFG.CITIES:
        slug, name = cfg["slug"], cfg["name"]
        rows = [r for r in pub if CITY_OF(r.get("INSTT_NM", ""), True) == slug]
        items = []
        for r in rows:
            la, ln = coord(r.get("LATITUDE"), r.get("LONGITUDE"))
            items.append({
                "n": clean(r.get("PRKPLCE_NM")), "ty": clean(r.get("PRKPLCE_TYPE")),
                "fee": clean(r.get("PARKINGCHRGE_INFO")), "day": clean(r.get("OPER_DAY")),
                "wd": span(r.get("WEEKDAY_OPER_OPEN_HHMM"), r.get("WEEKDAY_OPER_COLSE_HHMM")),
                "sat": span(r.get("SAT_OPER_OPER_OPEN_HHMM"), r.get("SAT_OPER_CLOSE_HHMM")),
                "hol": span(r.get("HOLIDAY_OPER_OPEN_HHMM"), r.get("HOLIDAY_CLOSE_OPEN_HHMM")),
                "bt": num(r.get("BASIC_TIME")), "bc": num(r.get("BASIC_CHARGE")),
                "at": num(r.get("ADD_UNIT_TIME")), "ac": num(r.get("ADD_UNIT_CHARGE")),
                "daytk": num(r.get("DAY_CMMTKT")), "month": num(r.get("MONTH_CMMTKT")),
                "pay": clean(r.get("METPAY")), "note": clean(r.get("SPCMNT")),
                "org": clean(r.get("INSTITUTION_NM")), "tel": phone_ok(r.get("PHONE_NUMBER")),
                "sp": num(r.get("PRKCMPRT")), "a": clean(r.get("RDNMADR") or r.get("LNMADR")),
                "la": la, "ln": ln, "basis": clean(r.get("REFERENCE_DATE")),
            })
        items.sort(key=lambda x: ({"무료": 0, "혼합": 1, "유료": 2}.get(x["fee"], 3), x["n"]))
        e = env.get(slug, {"chargers": 0, "fast": 0, "slow": 0, "st": set()})
        kp = sorted(k_by_city.get(slug, []), key=lambda x: (x["n"], x["a"]))
        payload = {
            "section": "parking", "city": slug, "name": name,
            "parking": {"basis": latest_date([x["basis"] for x in items]), "items": items},
            "ev": {
                "kepco": {"basis": "2025-12-31", "items": kp},
                "env": {"basis": "2022-10-27", "chargers": e["chargers"], "fast": e["fast"],
                        "slow": e["slow"], "stations": len(e["st"])},
            },
        }
        (out_dir / f"{slug}.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        summary[slug] = {
            "total": len(items),
            "free": sum(1 for x in items if x["fee"] == "무료"),
            "paid": sum(1 for x in items if x["fee"] == "유료"),
            "mixed": sum(1 for x in items if x["fee"] == "혼합"),
            "with_coord": sum(1 for x in items if x["la"] is not None),
            "basis": payload["parking"]["basis"],
            "ev_kepco": len(kp), "ev_kepco_coord": sum(1 for x in kp if x["la"] is not None),
            "ev_env_chargers": e["chargers"], "ev_env_fast": e["fast"],
            "ev_env_slow": e["slow"], "ev_env_stations": len(e["st"]),
        }
    return {"basis_by_city": {s: v["basis"] for s, v in summary.items()},
            "cities": summary, "total": sum(v["total"] for v in summary.values()),
            "free": sum(v["free"] for v in summary.values()),
            "excluded_private": n_min}


# ────────────────────────────────────────────────────── 달빛어린이병원

def build_night_clinic(src, out):
    hosp = read_json(src / "raw" / "moonlight_gg.json")
    for h in hosp:
        h["slug"] = CITY_OF(h.get("addr", ""), True)
        h["la"], h["ln"] = coord(h.get("lat"), h.get("lon"))
    out_dir = out / "night-clinic"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for cfg in CFG.CITIES:
        slug, name = cfg["slug"], cfg["name"]
        center = cfg["center"]
        own = [h for h in hosp if h["slug"] == slug]
        others = [h for h in hosp if h["slug"] != slug and h["la"] is not None]
        items = []
        for h in own:
            km = round(haversine_km(center, (h["la"], h["ln"])), 1) if h["la"] else None
            items.append({"n": h["name"], "g": h["gubun"], "tel": phone_ok(h["phone"]), "a": h["addr"],
                          "la": h["la"], "ln": h["ln"], "city": SLUG_TO_NAME[h["slug"]], "own": 1, "km": km})
        near = []
        if not own:
            for h in others:
                near.append((round(haversine_km(center, (h["la"], h["ln"])), 1), h))
            near.sort(key=lambda x: (x[0], x[1]["name"]))
            for km, h in near[:4]:
                items.append({"n": h["name"], "g": h["gubun"], "tel": phone_ok(h["phone"]), "a": h["addr"],
                              "la": h["la"], "ln": h["ln"], "city": SLUG_TO_NAME[h["slug"]], "own": 0, "km": km})
        payload = {"section": "night-clinic", "city": slug, "name": name, "checked": CFG.BUILD_DATE,
                   "own": len(own), "items": items}
        (out_dir / f"{slug}.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        summary[slug] = {"own": len(own), "listed": len(items),
                         "near": [[x["n"], x["city"], x["km"]] for x in items if not x["own"]][:2]}
    return {"checked": CFG.BUILD_DATE, "total": len(hosp), "own_cities": sum(1 for v in summary.values() if v["own"]),
            "cities": summary}


# ────────────────────────────────────────────────────── 도서관

def build_library(src, out):
    d = read_json(src / "raw" / "standard_15013109.json")
    rows = [r for r in d["rows"] if r.get("CTPRVN_NM") == "경기도"]
    out_dir = out / "library"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for cfg in CFG.CITIES:
        slug, name = cfg["slug"], cfg["name"]
        rs = [r for r in rows if (r.get("SIGNGU_NM") or "").strip() == name]
        items = []
        for r in rs:
            la, ln = coord(r.get("LATITUDE"), r.get("LONGITUDE"))
            home = clean(r.get("HOMEPAGE_URL"))
            if home and not home.startswith("http"):
                home = "https://" + home if "." in home and " " not in home else ""
            items.append({
                "n": clean(r.get("LBRRY_NM")), "ty": clean(r.get("LBRRY_SE")),
                "closed": clean(r.get("CLOSE_DAY")),
                "wd": span(r.get("WEEKDAY_OPER_OPEN_HHMM"), r.get("WEEKDAY_OPER_COLSE_HHMM")),
                "sat": span(r.get("SAT_OPER_OPER_OPEN_HHMM"), r.get("SAT_OPER_CLOSE_HHMM")),
                "hol": span(r.get("HOLIDAY_OPER_OPEN_HHMM"), r.get("HOLIDAY_CLOSE_OPEN_HHMM")),
                "seats": num(r.get("SEAT_CO")), "books": num(r.get("BOOK_CO")),
                "lon": num(r.get("LON_CO")), "londays": num(r.get("LON_DAYCNT")),
                "a": clean(r.get("RDNMADR")), "org": clean(r.get("OPER_INSTITUTION_NM")),
                "tel": phone_ok(r.get("PHONE_NUMBER")), "home": home,
                "la": la, "ln": ln, "basis": clean(r.get("REFERENCE_DATE")),
            })
        items.sort(key=lambda x: ({"공공도서관": 0, "어린이도서관": 1, "작은도서관": 2}.get(x["ty"], 3), x["n"]))
        payload = {"section": "library", "city": slug, "name": name,
                   "basis": latest_date([x["basis"] for x in items]), "items": items}
        (out_dir / f"{slug}.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        summary[slug] = {"total": len(items),
                         "public": sum(1 for x in items if x["ty"] == "공공도서관"),
                         "small": sum(1 for x in items if x["ty"] == "작은도서관"),
                         "other": sum(1 for x in items if x["ty"] not in ("공공도서관", "작은도서관")),
                         "with_coord": sum(1 for x in items if x["la"] is not None),
                         "basis": payload["basis"],
                         "dates": dict(collections.Counter(x["basis"] for x in items))}
    return {"cities": summary, "total": sum(v["total"] for v in summary.values()),
            "public": sum(v["public"] for v in summary.values()),
            "small": sum(v["small"] for v in summary.values())}


# ────────────────────────────────────────────────────── 생활쓰레기·대형폐기물·의류수거함

def build_waste(src, out):
    txt = (src / "raw" / "waste_localdata_download.bin").read_bytes().decode("cp949", "replace")
    wrows = [r for r in csv.DictReader(io.StringIO(txt)) if (r.get("시도명") or "").strip() == "경기도"]

    d = read_json(src / "raw" / "standard_15114146.json")
    brows = [r for r in d["rows"] if r.get("CTPV_NM") == "경기도"]

    d = read_json(src / "raw" / "standard_15139214.json")
    binrows = [r for r in d["rows"] if r.get("CTPV_NM") == "경기도"]

    out_dir = out / "waste"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for cfg in CFG.CITIES:
        slug, name = cfg["slug"], cfg["name"]
        # 배출요일
        ws = [r for r in wrows if CITY_OF(r.get("시군구명", ""), False) == slug]
        witems = []
        for r in ws:
            witems.append({
                "g": clean(r.get("관리구역명")), "t": clean(r.get("관리구역대상지역명")),
                "pt": clean(r.get("배출장소유형")), "ps": clean(r.get("배출장소")),
                "ld": clean(r.get("생활쓰레기배출요일")), "fd": clean(r.get("음식물쓰레기배출요일")),
                "rd": clean(r.get("재활용품배출요일")),
                "lt": (clean(r.get("생활쓰레기배출시작시각")) + "~" + clean(r.get("생활쓰레기배출종료시각"))).strip("~"),
                "ft": (clean(r.get("음식물쓰레기배출시작시각")) + "~" + clean(r.get("음식물쓰레기배출종료시각"))).strip("~"),
                "rt": (clean(r.get("재활용품배출시작시각")) + "~" + clean(r.get("재활용품배출종료시각"))).strip("~"),
                "no": clean(r.get("미수거일")), "dept": clean(r.get("관리부서명")),
                "tel": phone_ok(r.get("관리부서전화번호")), "basis": clean(r.get("데이터기준일자")),
                "meth": clean(r.get("생활쓰레기배출방법")), "fmeth": clean(r.get("음식물쓰레기배출방법")),
                "rmeth": clean(r.get("재활용품배출방법")),
            })
        witems.sort(key=lambda x: (x["g"], x["t"], x["ld"]))
        # 대형폐기물
        bs = [r for r in brows if CITY_OF(r.get("SGG_NM", ""), False) == slug]
        bitems = []
        for r in bs:
            fee = num(r.get("FEE"))
            bitems.append({
                "n": clean(r.get("LAR_WAS_NM")), "c": clean(r.get("LAR_WAS_SE_NM")),
                "s": clean(r.get("LAR_WAS_SPCFCT")), "fee": int(fee) if fee is not None else None,
                "free": clean(r.get("PAID_FREE_YN")) == "무료",
                "basis": clean(r.get("CRTR_YMD")),
            })
        bitems.sort(key=lambda x: (x["c"], x["n"], x["s"]))
        # 의류수거함
        cbs = [r for r in binrows if CITY_OF(r.get("SGG_NM", ""), False) == slug]
        cb = []
        for r in cbs:
            la, ln = coord(r.get("LAT"), r.get("LOT"))
            cb.append({"n": clean(r.get("INSTL_PLC_NM")), "a": clean(r.get("LCTN_ROAD_NM_ADDR") or r.get("LCTN_LOTNO_ADDR")),
                       "lot": clean(r.get("LCTN_LOTNO_ADDR")), "dtl": clean(r.get("DTL_PSTN")),
                       "org": clean(r.get("MNG_INST_NM")), "tel": phone_ok(r.get("MNG_INST_TELNO")),
                       "la": la, "ln": ln, "basis": clean(r.get("DATA_CRTR_YMD"))})
        cb.sort(key=lambda x: (x["a"], x["n"]))
        payload = {
            "section": "waste", "city": slug, "name": name,
            "discharge": {"basis": latest_date([x["basis"] for x in witems]),
                          "dates": dict(collections.Counter(x["basis"] for x in witems)),
                          "items": witems},
            "bulky": {"basis": latest_date([x["basis"] for x in bitems]) if bs else "",
                      "items": bitems},
            "bins": {"basis": latest_date([x["basis"] for x in cb]) if cb else "", "items": cb},
        }
        # 대형폐기물 기준일은 표준데이터 CRTR_YMD 별도
        if bs:
            payload["bulky"]["basis"] = latest_date([clean(r.get("CRTR_YMD")) for r in bs])
        (out_dir / f"{slug}.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        summary[slug] = {
            "discharge": len(witems), "discharge_basis": payload["discharge"]["basis"],
            "bulky": len(bitems), "bulky_basis": payload["bulky"]["basis"],
            "bins": len(cb), "bins_basis": payload["bins"]["basis"],
        }
    return {"cities": summary,
            "total_discharge": sum(v["discharge"] for v in summary.values()),
            "total_bulky": sum(v["bulky"] for v in summary.values()),
            "total_bins": sum(v["bins"] for v in summary.values()),
            "bulky_cities": sum(1 for v in summary.values() if v["bulky"]),
            "bins_cities": sum(1 for v in summary.values() if v["bins"])}


# ────────────────────────────────────────────────────── 지역 축제

def build_festivals(src, out):
    d = read_json(src / "raw" / "standard_15013104.json")
    rows = []
    for r in d["rows"]:
        addr = (r.get("RDNMADR") or "") + " " + (r.get("LNMADR") or "")
        slug = CITY_OF(r.get("INSTT_NM", ""), True) or CITY_OF(addr, True)
        if not slug:
            continue
        rows.append((slug, r))
    out_dir = out / "festivals"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for cfg in CFG.CITIES:
        slug, name = cfg["slug"], cfg["name"]
        rs = [r for s, r in rows if s == slug]
        items = []
        for r in rs:
            la, ln = coord(r.get("LATITUDE"), r.get("LONGITUDE"))
            s, e = clean(r.get("FSTVL_START_DATE")), clean(r.get("FSTVL_END_DATE"))
            home = clean(r.get("HOMEPAGE_URL"))
            if home and not home.startswith("http"):
                home = ("https://" + home) if re.fullmatch(r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/.*)?", home) else ""
            items.append({
                "n": clean(r.get("FSTVL_NM")), "place": clean(r.get("OPAR")), "start": s, "end": e,
                "c": clean(r.get("FSTVL_CO")), "host": clean(r.get("MNNST_NM") or r.get("AUSPC_INSTT_NM")),
                "suprt": clean(r.get("SUPRT_INSTT_NM")),
                "tel": phone_ok(r.get("PHONE_NUMBER")), "home": home,
                "a": clean(r.get("RDNMADR") or r.get("LNMADR")), "la": la, "ln": ln,
                "basis": clean(r.get("REFERENCE_DATE")), "se": clean(r.get("LAR_WAS_SE_NM")),
            })
        items.sort(key=lambda x: (x["start"], x["end"], x["n"]), reverse=True)
        payload = {"section": "festivals", "city": slug, "name": name,
                   "basis": latest_date([x["basis"] for x in items]), "items": items}
        (out_dir / f"{slug}.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        years = collections.Counter((x["start"] or "")[:4] for x in items)
        summary[slug] = {"total": len(items), "years": dict(sorted(years.items())),
                         "basis": payload["basis"],
                         "latest": max((x["start"] for x in items), default="")}
    return {"cities": summary, "total": sum(v["total"] for v in summary.values())}


# ────────────────────────────────────────────────────── sources

def build_sources(out):
    src = {
        "goodprice": {
            "title": "착한가격업소", "provider": "행정안전부",
            "dataset": "착한가격업소 현황 (파일데이터, data.go.kr 3045247)",
            "url": "https://www.data.go.kr/data/3045247/fileData.do",
            "basis": "2026-09-30", "page_updated": "2026-10-16",
            "license": "이용허락 제한 없음",
            "coord": "goodprice.go.kr 착한가격업소 지도(selectMapData.json) · 2026-12-24 조회",
            "note": "대표 메뉴와 가격은 지자체가 등록한 값이며 실제와 다를 수 있습니다. 전화번호는 원본에 없어 싣지 않았습니다.",
        },
        "parking": {
            "title": "공영주차장", "provider": "국토교통부·지방자치단체",
            "dataset": "전국주차장정보표준데이터 (data.go.kr 15012896)",
            "url": "https://www.data.go.kr/data/15012896/standard.do",
            "basis": "시·군별 상이 (항목별 표시)", "page_updated": "2026-04-20",
            "license": "공공누리 제1유형(출처표시)",
            "note": "공영 주차장만 실었습니다. 같은 주차장이 여러 번 등록된 경우 데이터 기준일이 가장 최신인 행만 남겼습니다.",
        },
        "ev_kepco": {
            "title": "전기차 충전소(한전)", "provider": "한국전력공사",
            "dataset": "충전소의 위치 및 현황 정보 (파일데이터, data.go.kr 15039545)",
            "url": "https://www.data.go.kr/data/15039545/fileData.do",
            "basis": "2025-12-31", "page_updated": "2026-06-29",
            "license": "이용허락 제한 없음",
            "note": "한국전력공사가 운영하는 충전소만 들어 있습니다. 실시간 충전 가능 여부는 제공하지 않습니다.",
        },
        "ev_env": {
            "title": "전기차 충전기 현황(환경공단)", "provider": "한국환경공단",
            "dataset": "전기차 충전소 위치 및 운영정보 (파일데이터, data.go.kr 15119741)",
            "url": "https://www.data.go.kr/data/15119741/fileData.do",
            "basis": "2022-10-27", "page_updated": "2026-08-21",
            "license": "이용허락 제한 없음",
            "note": "파일은 200,000행에서 잘려 있어 전국 실제 충전기 수보다 적습니다. 좌표가 없어 충전기 수 요약만 제공합니다.",
        },
        "night-clinic": {
            "title": "달빛어린이병원", "provider": "국립중앙의료원",
            "dataset": "달빛어린이병원 목록 (nmc.or.kr, 경기도)",
            "url": "https://www.nmc.or.kr/nmc/babyList?region=%EA%B2%BD%EA%B8%B0%EB%8F%84",
            "basis": "2026-12-24 확인", "page_updated": "2026-12-24",
            "license": "공개 누리집 안내 정보(출처 표시)",
            "note": "달빛어린이병원은 응급실이 아닙니다. 숨쉬기 힘들거나 의식이 없는 등 응급 증상이면 119에 연락하세요. 병원별 진료시간은 국립중앙의료원 목록에 없어 전화로 확인해야 합니다.",
        },
        "library": {
            "title": "도서관", "provider": "문화체육관광부·한국도서관협회·지방자치단체",
            "dataset": "전국도서관표준데이터 (data.go.kr 15013109)",
            "url": "https://www.data.go.kr/data/15013109/standard.do",
            "basis": "시·군별 상이 (항목별 표시)", "page_updated": "2026-05-11",
            "license": "공공누리 제1유형(출처표시)",
            "note": "각 시·군이 표준데이터에 등록한 도서관만 있습니다. 작은도서관 일부는 시·군이 등록하지 않아 빠져 있을 수 있습니다.",
        },
        "waste_discharge": {
            "title": "생활쓰레기 배출요일", "provider": "행정안전부·지방자치단체",
            "dataset": "생활쓰레기배출정보 (localdata.go.kr, data.go.kr 15075534)",
            "url": "https://file.localdata.go.kr/",
            "basis": "시·군별 상이 (항목별 표시)", "page_updated": "매일 갱신",
            "license": "이용허락 제한 없음",
            "note": "지자체가 등록한 기준일이 오래된 곳이 있습니다. 기준일을 함께 표시했으니 최신 안내는 시청 누리집에서 확인하세요.",
        },
        "bulky": {
            "title": "대형폐기물 수수료", "provider": "환경부·지방자치단체",
            "dataset": "전국대형폐기물수거수수료정보표준데이터 (data.go.kr 15114146)",
            "url": "https://www.data.go.kr/data/15114146/standard.do",
            "basis": "시·군별 상이 (항목별 표시)", "page_updated": "2026-12-14",
            "license": "공공누리 제1유형(출처표시)",
            "note": "기준일이 오래된 시·군이 있습니다. 실제 신고 전에 시청 안내와 수수료를 다시 확인하세요.",
        },
        "bins": {
            "title": "의류수거함", "provider": "환경부·지방자치단체",
            "dataset": "전국의류수거함표준데이터 (data.go.kr 15139214)",
            "url": "https://www.data.go.kr/data/15139214/standard.do",
            "basis": "시·군별 상이 (항목별 표시)", "page_updated": "2026-12-21",
            "license": "공공누리 제1유형(출처표시)",
            "note": "표준데이터에 등록된 시·군만 있습니다. 수거함 위치는 수시로 바뀔 수 있습니다.",
        },
        "festivals": {
            "title": "지역 축제", "provider": "문화체육관광부·한국관광공사·지방자치단체",
            "dataset": "전국문화축제표준데이터 (data.go.kr 15013104)",
            "url": "https://www.data.go.kr/data/15013104/standard.do",
            "basis": "시·군별 상이 (항목별 표시)", "page_updated": "2026-08-20",
            "license": "공공누리 제1유형(출처표시)",
            "note": "지난 연도 축제가 포함되어 있어 지난 축제(연례 참고)와 예정 축제를 구분해 표시했습니다. 다음 해 일정은 시·문화재단 공지로 확인하세요.",
        },
    }
    (out / "sources.json").write_text(json.dumps(src, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(DEFAULT_SRC))
    ap.add_argument("--out", default=str(REPO / "data" / "public"))
    args = ap.parse_args()
    src = Path(args.src)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    summary = {}
    summary["goodprice"] = build_goodprice(src, out)
    summary["parking"] = build_parking(src, out)
    summary["night-clinic"] = build_night_clinic(src, out)
    summary["library"] = build_library(src, out)
    summary["waste"] = build_waste(src, out)
    summary["festivals"] = build_festivals(src, out)
    summary["build_date"] = CFG.BUILD_DATE
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False), encoding="utf-8")
    build_sources(out)
    print("goodprice", summary["goodprice"]["total"], "coord", summary["goodprice"]["with_coord"], "lc", summary["goodprice"]["lc_matched"])
    print("parking", summary["parking"]["total"], "free", summary["parking"]["free"], "excluded_private", summary["parking"]["excluded_private"])
    print("night-clinic", summary["night-clinic"]["total"], "own cities", summary["night-clinic"]["own_cities"])
    print("library", summary["library"]["total"], "public", summary["library"]["public"], "small", summary["library"]["small"])
    print("waste", summary["waste"]["total_discharge"], summary["waste"]["total_bulky"], summary["waste"]["total_bins"],
          "bulky cities", summary["waste"]["bulky_cities"], "bins cities", summary["waste"]["bins_cities"])
    print("festivals", summary["festivals"]["total"])
    for sec in SECTIONS:
        files = list((out / sec).glob("*.json"))
        print(f"  {sec}: {len(files)} files, {sum(f.stat().st_size for f in files)/1024:.0f} KB")


if __name__ == "__main__":
    main()
