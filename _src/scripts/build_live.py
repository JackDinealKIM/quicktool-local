#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""퀵툴즈 로컬 — 실시간 공공데이터 허브 페이지 빌더 (data/live/*.json → 정적 HTML).

build.py의 main()에서 build_live.B = build 모듈 로 주입한 뒤 build_live_hubs(out)를 호출한다.
"""
import collections
import datetime
import html
import json
import math
from pathlib import Path
from urllib.parse import quote

B = None  # build.py 모듈 (런타임 주입)
LIVE_DIR = Path(__file__).resolve().parent.parent / "data" / "live"
_CACHE = {}

WD = ["월", "화", "수", "목", "금", "토", "일"]


# ────────────────────────────────────────────────────── 공통


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def _load(name):
    if name in _CACHE:
        return _CACHE[name]
    p = LIVE_DIR / f"{name}.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    _CACHE[name] = d
    return d


def reset_cache():
    _CACHE.clear()


def today():
    return datetime.date.fromisoformat(B.CFG.BUILD_DATE)


def dparse(s):
    try:
        return datetime.date.fromisoformat(s)
    except Exception:
        return None


def md(s):
    """YYYY-MM-DD → M.D"""
    d = dparse(s)
    return f"{d.month}.{d.day}" if d else ""


def kr(s):
    """YYYY-MM-DD → YYYY.MM.DD(요일)"""
    d = dparse(s)
    return f"{d.year}.{d.month:02d}.{d.day:02d}({WD[d.weekday()]})" if d else ""


def won_man(v):
    """만원 단위 정수 → '7억 7,000만' / '4,500만'"""
    if v is None:
        return "-"
    v = int(round(v))
    if v >= 10000:
        eok, man = divmod(v, 10000)
        return f"{eok:,}억 {man:,}만" if man else f"{eok:,}억"
    return f"{v:,}만"


def won(v):
    """원 단위 숫자 문자열 → '2,351만' / '5.7억'"""
    try:
        x = int(float(str(v).replace(",", "")))
    except Exception:
        return "-"
    if x >= 100000000:
        return f"{x / 100000000:.1f}억"
    if x >= 10000:
        return f"{x // 10000:,}만"
    return f"{x:,}"


def share_btn(base, path, title=None, label="1탭 공유하기"):
    url = B.SITE + path
    t = title or B.BRAND
    return (f'<button type="button" class="btn btn--ghost share-btn lv-share" '
            f'data-share-url="{esc(url)}" data-share-title="{esc(t)}">'
            f'<span aria-hidden="true">🔗</span> {esc(label)}</button>')


def report_line(where):
    subject = f"[퀵툴즈 로컬] {where} 빠진 정보·기능 제보"
    body = ("빠진 정보 또는 고치면 좋을 내용: \n관련 시·군/지역: \n"
            "※ 보고 있는 화면 주소를 함께 적어 주시면 확인이 빠릅니다.\n")
    href = "mailto:" + B.CFG.EMAIL + "?subject=" + quote(subject) + "&body=" + quote(body)
    return (f'<p class="report-line">빠진 정보나 기능이 있나요? '
            f'<a href="{esc(href)}">빠진 정보·기능 제보하기</a>'
            f'<span class="muted"> — {esc(B.CFG.EMAIL)}로 메일이 열립니다.</span></p>')


def hero(kick, h1, lede, meta, extra=""):
    m = "".join(f'<li><b class="mono">{esc(v)}</b><span>{esc(l)}</span></li>' for v, l in meta)
    return f"""  <section class="wrap hero hero--sub">
    <p class="kick">{esc(kick)}</p>
    <h1 class="h1">{h1}</h1>
    <p class="lede">{lede}</p>
    <ul class="hero__meta">{m}</ul>
    {extra}
  </section>"""


def src_note(text):
    return f'<p class="source-note pd-src">{text}</p>'


def _finish(out, seg, title_core, title_alt, desc, body, ld_items, faqs, crumbs, extra_sections="", scripts="", ld_name=None):
    """공통 마무리: 허브 카드·제보 줄·FAQ·JSON-LD·HTML 쓰기."""
    path = f"/{seg}/"
    base = "../"
    body_full = f"""<main id="main">
  {B.crumb_html([("홈", base), (ld_name or title_core, None)])}
{body}

{extra_sections}

  <section class="wrap sec" id="faq">
    <div class="sec__head"><h2 class="h2">자주 묻는 질문</h2></div>
    {B.faq_html(faqs)}
    {report_line(ld_name or title_core)}
  </section>
</main>{scripts}"""
    title = B.title_ok(title_core, title_alt)
    desc = B.fit_desc(desc)
    ld = B.pd_page_ld(path, ld_name or title_core, desc, ld_items, crumbs, faqs)
    doc = B.page(title, desc, path, base, body_full, active=None, og="og-local", extra_ld=ld, active_live=seg)
    (out / seg).mkdir(parents=True, exist_ok=True)
    (out / seg / "index.html").write_text(doc, encoding="utf-8")
    return {"title": title, "desc": desc, "path": path}


def _other_links(cur_seg, base="../"):
    chips = [f'<a href="{base}{seg}/">{esc(nav)}</a>' for seg, nav in B.LIVE_NAV if seg != cur_seg]
    chips.append(f'<a href="{base}">지역 정보 홈</a>')
    return '<div class="chips chips--wrap pd-other-links lv-other">' + "".join(chips) + "</div>"


# ────────────────────────────────────────────────────── 1. 전시·박람회·축제·공연 (/expo/)


def _expo_status(it, t):
    s, e = dparse(it.get("start")), dparse(it.get("end")) or dparse(it.get("start"))
    if not s or not e:
        return "always"
    if s <= t <= e:
        return "ongoing"
    if s > t:
        return "upcoming"
    return "past"


def _ddays(s, e, t):
    if not s:
        return ""
    if s <= t <= e:
        d = (e - t).days
        return "오늘 마지막 날" if d == 0 else f"D-{d} · 진행 중"
    if s > t:
        return f"D-{(s - t).days}"
    return "종료"


def build_expo(out):
    d = _load("expo")
    if not d or not d.get("items"):
        return None
    t = today()
    items = [x for x in d["items"] if x.get("end", "") >= t.isoformat()]
    venues = d.get("venues") or []
    # 원본 데이터에 스킴 슬래시가 하나 빠진 주소(https:/...)가 있어 링크가 깨진다 — 바로잡는다.
    for _x in items + venues:
        _u = (_x.get("url") or "").strip()
        if _u.startswith("https:/") and not _u.startswith("https://"):
            _x["url"] = "https://" + _u[len("https:/"):].lstrip("/")
        elif _u.startswith("http:/") and not _u.startswith("http://"):
            _x["url"] = "http://" + _u[len("http:/"):].lstrip("/")
    # 진행 중 → 예정 순, 진행 중은 끝나는 날 가까운 순
    def sort_key(x):
        st = _expo_status(x, t)
        s, e = x.get("start", ""), x.get("end", "")
        return (0 if st == "ongoing" else 1, e if st == "ongoing" else s, x.get("title", ""))
    items.sort(key=sort_key)

    regions = collections.Counter(x.get("region") or "기타" for x in items)
    reg_order = [r for r in ["서울", "경기", "인천"] if regions.get(r)] + [r for r, _ in regions.most_common() if r not in ("서울", "경기", "인천")]
    reg_opts = "".join(f'<option value="{esc(r)}">{esc(r)} ({regions[r]})</option>' for r in reg_order)

    kind_counts = collections.Counter(x.get("kind") for x in items)
    kind_chips = ('<button type="button" class="chip pd-chip is-on" data-lv-chip="kind" data-lv-val="all">전체</button>' +
                  "".join(f'<button type="button" class="chip pd-chip" data-lv-chip="kind" data-lv-val="{esc(k)}">{esc(k)} {kind_counts[k]}</button>'
                          for k in ["축제·행사", "축제", "공연"] if kind_counts.get(k)))
    status_chips = ('<button type="button" class="chip pd-chip is-on" data-lv-chip="status" data-lv-val="all">전체</button>'
                    '<button type="button" class="chip pd-chip" data-lv-chip="status" data-lv-val="ongoing">진행 중</button>'
                    '<button type="button" class="chip pd-chip" data-lv-chip="status" data-lv-val="week">이번 주 시작</button>'
                    '<button type="button" class="chip pd-chip" data-lv-chip="status" data-lv-val="upcoming">예정</button>')

    cards = []
    for x in items:
        st = _expo_status(x, t)
        s, e = dparse(x.get("start")), dparse(x.get("end")) or dparse(x.get("start"))
        in_week = st == "upcoming" and s and (s - t).days <= 7
        stat = "ongoing" if st == "ongoing" else ("week" if in_week else "upcoming")
        img = x.get("image") or ""
        img_html = (f'<a class="lv-card__img" href="{esc(x.get("url") or "#")}" target="_blank" rel="noopener" tabindex="-1">'
                    f'<img src="{esc(img)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer"></a>') if img else ""
        date_txt = f'{md(x.get("start"))}' + (f'–{md(x.get("end"))}' if x.get("end") and x.get("end") != x.get("start") else "")
        place = x.get("place") or ""
        addr = x.get("addr") or ""
        src = x.get("source") or ""
        link = (f'<a class="pd-ext" href="{esc(x["url"])}" target="_blank" rel="noopener">공식 안내·원문 <span aria-hidden="true">↗</span></a>'
                if x.get("url") else "")
        desc_txt = x.get("desc") or ""
        search_txt = " ".join([x.get("title", ""), place, addr, src, x.get("kind", "")]).lower()
        cards.append(f"""      <article class="pd-card lv-card" data-lv-item data-kind="{esc(x.get('kind'))}" data-status="{stat}" data-region="{esc(x.get('region'))}" data-search="{esc(search_txt)}">
        {img_html}
        <div class="pd-card__head"><div class="pd-badges"><span class="badge lv-badge lv-badge--{esc(x.get('kind'))}">{esc(x.get('kind'))}</span><span class="badge lv-dday lv-dday--{stat}">{esc(_ddays(s, e, t))}</span></div></div>
        <h3 class="lv-card__title">{esc(x.get('title'))}</h3>
        <dl class="pd-dl"><div><dt>일정</dt><dd><b class="mono">{esc(date_txt)}</b> · {esc(yr_txt(x))}</dd></div>{"<div><dt>장소</dt><dd>" + esc(place) + "</dd></div>" if place else ""}{"<div><dt>주소</dt><dd>" + esc(addr) + "</dd></div>" if addr else ""}{"<div><dt>전화</dt><dd>" + esc(x.get('tel')) + "</dd></div>" if x.get('tel') else ""}{"<div><dt>내용</dt><dd>" + esc(desc_txt) + "</dd></div>" if desc_txt else ""}</dl>
        <div class="pd-card__foot">{link}<span class="pd-basis muted">{esc(src)}</span></div>
      </article>""")

    v_cards = []
    for v in venues:
        img = v.get("image") or ""
        v_cards.append(f"""      <article class="pd-card lv-card lv-card--venue" data-lv-item data-search="{esc((v.get('title','') + ' ' + v.get('addr','')).lower())}" data-region="{esc(v.get('region'))}">
        {f'<a class="lv-card__img" href="{esc(v.get("url") or "#")}" target="_blank" rel="noopener" tabindex="-1"><img src="{esc(img)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer"></a>' if img else ''}
        <div class="pd-card__head"><div class="pd-badges"><span class="badge lv-badge lv-badge--전시">전시·박람회장</span><span class="badge">{esc(v.get('region'))}</span></div></div>
        <h3 class="lv-card__title">{esc(v.get('title'))}</h3>
        <p class="pd-addr">{esc(v.get('addr'))}</p>
        <div class="pd-card__foot">{f'<a class="pd-ext" href="{esc(v["url"])}" target="_blank" rel="noopener">관광정보 보기 ↗</a>' if v.get('url') else ''}<span class="pd-basis muted">한국관광공사 TourAPI · 상시 운영 여부는 원문 확인</span></div>
      </article>""")

    faqs = [
        ("이 일정들은 어디에서 가져왔나요?",
         "한국관광공사 국문 관광정보 서비스(KorService2)의 축제·행사 검색 결과, 전국문화축제표준데이터, 전국공연행사정보표준데이터에서 오늘부터 4개월 안에 열리는 일정을 모았습니다. 전시관·박람회장은 한국관광공사 키워드 검색으로 찾은 수도권 시설입니다."),
        ("진행 중인 축제와 예정된 축제는 어떻게 구분하나요?",
         "오늘 날짜가 시작일과 종료일 사이에 있으면 '진행 중', 아직 시작하지 않았으면 '예정'으로 표시합니다. 남은 날짜(D-day)는 이 페이지를 만든 날짜를 기준으로 계산했습니다."),
        ("일정이 바뀌거나 취소될 수 있나요?",
         "네. 축제·공연은 주최 측 사정으로 날짜와 장소가 바뀌거나 취소될 수 있습니다. 방문 전에 카드의 '공식 안내·원문' 링크에서 꼭 다시 확인하세요."),
        ("지난 축제나 연중 계속하는 행사도 있나요?",
         "종료일이 오늘보다 이전인 일정은 뺐습니다. 다만 시작일이 몇 년 전이고 올해 말까지 이어지는 상설 공연·전시는 '진행 중'으로 남아 있습니다."),
        ("공식 사진은 자유롭게 써도 되나요?",
         "카드에 표시된 사진은 한국관광공사 관광정보의 공개 사진 주소를 그대로 불러온 것입니다. 공공누리 유형에 따라 사용 조건이 다르니 사진을 따로 쓸 때는 원문의 이용 조건을 확인하세요."),
    ]
    ld_items = [(x["title"], x.get("url") or (B.SITE + "/expo/")) for x in items[:40]]
    lede = (f'한국관광공사 관광정보·전국문화축제·전국공연행사 표준데이터에서 오늘부터 4개월 안에 열리는 '
            f'축제·공연·전시 일정 <strong>{B.comma(len(items))}건</strong>을 모았습니다. 지역·유형·진행 여부로 골라 보고, '
            f'수도권 전시관·박람회장 <strong>{B.comma(len(venues))}곳</strong>도 함께 확인하세요.')
    h = hero("전국·수도권 전시·박람회·축제·공연",
             f'이번 주말 어디 갈까 —<br><em>축제·공연·전시</em> {B.comma(len(items))}건',
             lede,
             [(B.comma(len(items)), "다가오는 축제·공연·전시"), (B.comma(len(venues)), "전시관·박람회장(수도권)"),
              ("4개월", f'{md(d["window"]["start"])}~{md(d["window"]["end"])}'), (esc(B.md(B.CFG.BUILD_DATE)), "기준일")],
             extra=f'<div class="hero__cta">{share_btn("../", "/expo/", "전국 축제·전시·공연 일정 — 퀵툴즈 로컬")}'
                   f'<a class="btn btn--ghost" href="../festivals/">경기 31개 시·군 지역 축제 달력</a>'
                   f'<a class="btn btn--ghost" href="../holidays/">2027 공휴일·황금연휴</a></div>')

    body = f"""{h}
  <section class="wrap sec" aria-label="축제·공연·전시 찾기">
    <div class="sec__head"><h2 class="h2">축제·공연·전시 일정</h2><a class="sec__more" href="#venues">수도권 전시관·박람회장 {B.comma(len(venues))}곳 ↓</a></div>
    <div class="pd-tools lv-filterbar" data-lv-filter>
      <input class="pd-search" type="search" placeholder="지역·축제 이름·장소 검색 (예: 눈꽃, 서울, 수원)" aria-label="축제·공연 검색" data-lv="q" autocomplete="off">
      <label class="sr-only" for="expo-region">지역</label>
      <select id="expo-region" class="pd-search lv-select" data-lv="region"><option value="all">전체 지역</option>{reg_opts}</select>
      <span class="pd-count" data-lv-count>전체 {B.comma(len(items))}건</span>
    </div>
    <div class="chips chips--wrap lv-chips" role="group" aria-label="유형">{kind_chips}</div>
    <div class="chips chips--wrap lv-chips" role="group" aria-label="진행 상태">{status_chips}</div>
    <div class="pd-list lv-grid" id="expo-list">
{''.join(cards)}
    </div>
    <p class="pd-empty lv-empty" data-lv-empty hidden>조건에 맞는 일정이 없습니다. 검색어나 필터를 바꿔 보세요.</p>
  </section>

  <section class="wrap sec" id="venues" aria-label="전시관·박람회장">
    <div class="sec__head"><h2 class="h2">수도권 전시관·박람회장 {B.comma(len(venues))}곳</h2><p>한국관광공사 키워드 검색(전시·박람회)에서 서울·경기·인천 소재 시설만 골랐습니다. 상시 운영 여부·관람 시간은 원문에서 확인하세요.</p></div>
    <div class="pd-tools lv-filterbar" data-lv-filter>
      <input class="pd-search" type="search" placeholder="전시관 이름·주소 검색" aria-label="전시관·박람회장 검색" data-lv="q" autocomplete="off">
      <span class="pd-count" data-lv-count>전체 {B.comma(len(venues))}곳</span>
    </div>
    <div class="pd-list lv-grid lv-grid--3" id="venue-list">
{''.join(v_cards)}
    </div>
    <p class="pd-empty lv-empty" data-lv-empty hidden>조건에 맞는 시설이 없습니다.</p>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">이렇게 씁니다</h2></div>
    <ol class="steps">
      <li><b>1</b><div><h3>진행 중·이번 주부터 먼저</h3><p>'진행 중'과 '이번 주 시작' 칩으로 지금 갈 수 있는 행사만 추려 보세요.</p></div></li>
      <li><b>2</b><div><h3>지역·유형으로 좁히기</h3><p>서울·경기·인천을 고르거나 축제·공연 유형을 눌러 목록을 좁힙니다.</p></div></li>
      <li><b>3</b><div><h3>원문에서 한 번 더 확인</h3><p>날짜·장소는 바뀔 수 있습니다. 카드의 공식 안내 링크에서 최신 공지를 확인하세요.</p></div></li>
    </ol>
  </section>

  <section class="wrap sec">
    {src_note("출처: 한국관광공사_국문 관광정보 서비스_GW(15101578) · 전국문화축제표준데이터(15013104) · 전국공연행사정보표준데이터(15013106) · 전국공연행사·문화축제 표준데이터는 지자체 등록 시점에 따라 오래된 일정이 섞여 있어 종료일이 지난 일정은 뺐습니다. 데이터 수집 " + esc((d.get("generated_at") or "")[:10]) + " · 기준일 " + esc(B.CFG.BUILD_DATE))}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 공공데이터</h2></div>
    {_other_links("expo")}
  </section>"""

    return _finish(out, "expo", "전국 축제·전시·공연 일정", "축제·전시·공연 일정 — 전국·수도권",
                   f"한국관광공사·전국 축제·공연 표준데이터에서 오늘부터 4개월 안에 열리는 축제·공연·전시 {len(items)}건을 지역·유형·진행 여부로 찾아보세요. 수도권 전시관·박람회장 {len(venues)}곳도 함께 정리했습니다.",
                   body, ld_items, faqs, [("홈", "/"), ("전시·박람회·축제·공연", "/expo/")],
                   scripts='\n<script src="../assets/js/live.js" defer></script>', ld_name="전시·박람회·축제·공연 일정")


def yr_txt(x):
    s = x.get("start") or ""
    e = x.get("end") or ""
    a, b = dparse(s), dparse(e)
    if not a:
        return ""
    if b and a.year != b.year:
        return f"{a.year}~{b.year}년"
    return f"{a.year}년"


# ────────────────────────────────────────────────────── 2. 2027 공휴일·황금연휴 (/holidays/)


def _holiday_blocks(year, holidays, t):
    """연휴 블록(주말·공휴일 연속 구간) 계산. 2026-12-28부터 스캔해 연말 연차도 고려."""
    start = datetime.date(year - 1, 12, 28) if year == 2027 else datetime.date(year, 1, 1)
    end = datetime.date(year, 12, 31)
    off = {}
    d = start
    while d <= end:
        if d.weekday() >= 5 or d in holidays:
            off[d] = holidays.get(d, "주말")
        d += datetime.timedelta(days=1)
    blocks = []
    cur = []
    for d in sorted(off):
        if cur and (d - cur[-1]).days > 1:
            blocks.append((cur[0], cur[-1]))
            cur = []
        cur.append(d)
    if cur:
        blocks.append((cur[0], cur[-1]))
    return blocks, off


def _golden_options(year, holidays, t, leave_n):
    """연차 leave_n일을 써서 만들 수 있는 가장 긴 연휴 후보."""
    blocks, off = _holiday_blocks(year, holidays, t)
    year_start, year_end = datetime.date(year, 1, 1), datetime.date(year, 12, 31)
    scan_min, scan_max = datetime.date(year - 1, 12, 28), datetime.date(year, 12, 31)

    def is_off(d):
        return d in off

    def extend(s, e, k1, k2):
        s2 = s
        for _ in range(k1):
            s2 -= datetime.timedelta(days=1)
            if is_off(s2):
                return None
        e2 = e
        for _ in range(k2):
            e2 += datetime.timedelta(days=1)
            if is_off(e2):
                return None
        if s2 < scan_min or e2 > scan_max:
            return None
        return s2, e2

    found = {}

    def add(s2, e2, leave_days):
        if (s2, e2) in found:
            return
        total = (e2 - s2).days + 1
        if total < leave_n + 3:
            return
        # 2027년 안에 들어가는 연휴만 표시
        if e2 < year_start or s2 > year_end:
            return
        found[(s2, e2)] = {"start": s2, "end": e2, "total": total, "leave": leave_days}

    for i, (s, e) in enumerate(blocks):
        for k1 in range(0, leave_n + 1):
            k2 = leave_n - k1
            r = extend(s, e, k1, k2)
            if r:
                leave_days = [r[0] + datetime.timedelta(days=j) for j in range(k1)]
                leave_days += [e + datetime.timedelta(days=j + 1) for j in range(k2)]
                add(r[0], r[1], leave_days)
        for j in range(i + 1, len(blocks)):
            s2b, e2b = blocks[j]
            gap_days = [s2b - datetime.timedelta(days=k) for k in range((s2b - e).days - 1, 0, -1)]
            gap = len(gap_days)
            if gap > leave_n:
                break
            rest = leave_n - gap
            for k1 in range(0, rest + 1):
                k2 = rest - k1
                r = extend(s, e2b, k1, k2)
                if r:
                    leave_days = [r[0] + datetime.timedelta(days=q) for q in range(k1)] + gap_days + \
                                 [e2b + datetime.timedelta(days=q + 1) for q in range(k2)]
                    add(r[0], r[1], leave_days)
    opts = sorted(found.values(), key=lambda o: (-o["total"], o["start"]))
    # 겹치는 후보 정리(같은 시작일은 가장 긴 것만)
    seen_start = set()
    out = []
    for o in opts:
        if o["start"] in seen_start:
            continue
        seen_start.add(o["start"])
        out.append(o)
        if len(out) >= 8:
            break
    return out


# ────────────────────────────────────────────────────── 2. 공휴일 페이지


def _calendar_month(year, month, hol_map, today_d):
    import calendar
    cal = calendar.Calendar(firstweekday=6)  # 일요일 시작
    weeks = cal.monthdatescalendar(year, month)
    head = "".join(f'<th scope="col" class="lv-cal__dow lv-cal__dow--{i}">{WD[(i + 6) % 7]}</th>' for i in range(7))
    rows = []
    for wk in weeks:
        tds = []
        for d in wk:
            cls = ["lv-day"]
            if d.month != month:
                cls.append("lv-day--out")
            if d.weekday() == 6:
                cls.append("lv-day--sun")
            elif d.weekday() == 5:
                cls.append("lv-day--sat")
            name = hol_map.get(d)
            if name:
                cls.append("lv-day--hol")
            if d == today_d:
                cls.append("lv-day--today")
            inner = f'<span class="lv-day__no">{d.day}</span>'
            if name and d.month == month:
                nm = name.replace("대체공휴일(", "대체·").replace(")", "")
                inner += f'<span class="lv-day__nm">{esc(nm)}</span>'
            tds.append(f'<td class="{" ".join(cls)}">{inner}</td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return f"""      <div class="pd-cal-month lv-cal-month" id="m-{month:02d}">
        <h3>{month}월 <span class="muted mono">{sum(1 for d, n in hol_map.items() if d.month == month and d.year == year)}일 공휴일</span></h3>
        <table class="lv-cal"><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>
      </div>"""


def build_holidays(out):
    d = _load("holidays")
    if not d or not d.get("items"):
        return None
    t = today()
    year = d.get("year", 2027)
    items = d["items"]
    hol = [x for x in items if x.get("holiday")]
    hol_map = {datetime.date.fromisoformat(x["date"]): x["name"] for x in hol}
    alt = [x for x in hol if x["name"].startswith("대체공휴일")]
    blocks, _ = _holiday_blocks(year, hol_map, t)
    blocks_2027 = [(a, b) for a, b in blocks if b >= datetime.date(year, 1, 1) and a <= datetime.date(year, 12, 31)]
    longest = max(blocks_2027, key=lambda ab: ((ab[1] - ab[0]).days + 1, ab[0]))

    cal_html = "".join(_calendar_month(year, m, hol_map, t) for m in range(1, 13))

    rows = []
    for x in hol:
        dt = datetime.date.fromisoformat(x["date"])
        is_alt = x["name"].startswith("대체공휴일")
        alt_badge = '<span class="badge lv-badge lv-badge--대체">대체공휴일</span>' if is_alt else ''
        rows.append(f'<tr><th scope="row" class="mono">{esc(x["date"])}</th><td>{WD[dt.weekday()]}</td>'
                    f'<td>{esc(x["name"])} {alt_badge}</td></tr>')
    hol_table = f"""    <div class="table-wrap"><table class="cat-table pd-table pd-table--narrow lv-hol-table">
      <thead><tr><th scope="col">날짜</th><th scope="col">요일</th><th scope="col">공휴일</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    # 황금연휴 탭
    tabs = []
    panels = []
    for i, n in enumerate((1, 2, 3)):
        opts = _golden_options(year, hol_map, t, n)
        tabs.append(f'<button type="button" class="chip pd-chip lv-tab{" is-on" if i == 0 else ""}" data-lv-tab="lv-panel-{n}" role="tab" aria-selected="{"true" if i == 0 else "false"}">연차 {n}일</button>')
        cards = []
        for k, o in enumerate(opts):
            leave_txt = ", ".join(f'{md(x.isoformat())}({WD[x.weekday()]})' for x in o["leave"])
            top = k == 0
            cards.append(f"""        <article class="pd-card lv-golden{' lv-golden--top' if top else ''}">
          <div class="pd-card__head"><div class="pd-badges">{'<span class="badge lv-badge lv-badge--축제">가장 긴 연휴</span>' if top else ''}<span class="badge lv-badge lv-badge--공연">연차 {n}일</span></div></div>
          <p class="lv-golden__range"><b class="mono">{kr(o['start'].isoformat())}</b> ~ <b class="mono">{kr(o['end'].isoformat())}</b></p>
          <p class="lv-golden__total"><b class="mono">{o['total']}</b>일 연휴</p>
          <p class="pd-meta">쓰는 연차: <b>{esc(leave_txt)}</b></p>
        </article>""")
        panels.append(f'<div class="lv-panel pd-list lv-grid lv-grid--3{" is-on" if i == 0 else ""}" id="lv-panel-{n}" role="tabpanel">{"".join(cards)}</div>')
    golden = (f'<div class="chips chips--wrap lv-tabs" role="tablist" aria-label="연차 일수">{"".join(tabs)}</div>' + "".join(panels))

    faqs = [
        ("2027년 공휴일은 며칠인가요?",
         f"한국천문연구원 특일 정보 기준 2027년 법정 공휴일은 모두 {len(hol)}일이고, 이 가운데 대체공휴일은 {len(alt)}일입니다. 설날 연휴는 2월 6일(토)부터 2월 9일(화)까지 4일이고, 추석은 9월 14일(화)부터 16일(목)까지 3일입니다."),
        ("대체공휴일은 어떤 기준으로 정해지나요?",
         "공휴일이 주말과 겹치거나 설·추석 연휴가 다른 공휴일과 겹칠 때 다음 첫 번째 평일이 대체공휴일이 됩니다. 2027년에는 설날(2/9), 노동절(5/3), 제헌절(7/19), 광복절(8/16), 개천절(10/4), 한글날(10/11), 기독탄신일(12/27)이 대체공휴일입니다."),
        ("황금연휴 추천은 어떻게 계산했나요?",
         "주말과 공휴일을 붙여 놓은 연속 구간을 만든 뒤, 연차 1~3일을 앞이나 뒤에 붙이거나 두 연휴 사이의 평일을 채워 만들 수 있는 가장 긴 연휴를 찾았습니다. 연차 날짜는 실제로 쉬는 평일만 골랐습니다."),
        ("임시공휴일도 반영되나요?",
         "이 달력은 한국천문연구원이 공개한 법정 공휴일만 담았습니다. 정부가 정하는 임시공휴일은 별도 발표 후 특일 정보에 반영되므로, 연차를 쓸 때는 발표를 한 번 더 확인하세요."),
        ("연휴 여행 계획은 어디서 짜나요?",
         "같은 팀이 만든 가족 여행 코스·비용표 사이트 트립브릿지(tripbridge.kr)에서 연휴 일정에 맞는 코스를 찾아볼 수 있습니다."),
    ]
    hero_html = hero(f"{year} 공휴일·대체공휴일·황금연휴",
                     f'{year}년 공휴일<br><em>{len(hol)}일</em>과 황금연휴 한눈에',
                     f'한국천문연구원 특일 정보로 {year}년 공휴일 {len(hol)}일(대체공휴일 {len(alt)}일)을 월별 달력으로 정리했습니다. '
                     f'연차 1~3일로 만들 수 있는 황금연휴도 자동 계산해 추천합니다.',
                     [(len(hol), "공휴일"), (len(alt), "대체공휴일"),
                      ((longest[1] - longest[0]).days + 1, f"최장 연휴({md(longest[0].isoformat())}~{md(longest[1].isoformat())})"),
                      (esc(B.md(B.CFG.BUILD_DATE)), "기준일")],
                     extra=f'<div class="hero__cta">{share_btn("../", "/holidays/", "2027 공휴일·대체공휴일·황금연휴 달력 — 퀵툴즈 로컬")}'
                           f'<a class="btn btn--ghost" href="https://tripbridge.kr/" rel="noopener" target="_blank">연휴 여행 코스 — 트립브릿지 ↗</a>'
                           f'<a class="btn btn--ghost" href="#golden">황금연휴 추천 보기 ↓</a></div>')

    body = f"""{hero_html}
  <section class="wrap sec" id="golden" aria-label="황금연휴 추천">
    <div class="sec__head"><h2 class="h2">연차 1~3일로 만드는 황금연휴</h2><p>주말·공휴일에 연차를 붙여 가장 길게 쉴 수 있는 조합입니다. 탭을 눌러 연차 일수별 추천을 보세요.</p></div>
    {golden}
    <p class="pd-note">연차 날짜를 어디에 붙이느냐에 따라 같은 날수로도 더 긴 연휴가 됩니다. 예를 들어 추석(9/14~16) 전 주말에 9/13(월) 연차 1일을 쓰면 9/11~9/16 6일을 쉴 수 있습니다.</p>
  </section>

  <section class="wrap sec" aria-label="2027년 월별 달력">
    <div class="sec__head"><h2 class="h2">{year}년 월별 공휴일 달력</h2><p>빨간 이름이 공휴일·대체공휴일입니다.</p></div>
    <div class="pd-cal lv-calendars">{cal_html}</div>
  </section>

  <section class="wrap sec" aria-label="공휴일 목록">
    <div class="sec__head"><h2 class="h2">공휴일 목록 ({len(hol)}일)</h2></div>
    {hol_table}
    <p class="source-note">출처: 한국천문연구원_특일 정보(SpcdeInfoService.getRestDeInfo, data.go.kr 15012690) · {esc(d.get("note", ""))}</p>
  </section>

  <section class="wrap sec">
    <div class="panel panel--accent">
      <div>
        <p class="kick">연휴가 길어지면 여행</p>
        <h2 class="h2">황금연휴 코스는 트립브릿지에서</h2>
        <p class="body-p">같은 팀이 운영하는 가족 여행 가이드 <a href="https://tripbridge.kr/" rel="noopener" target="_blank">트립브릿지(tripbridge.kr)</a>에서 연휴 일정에 맞는 가족 여행 코스와 4인 가족 비용표를 확인해 보세요.</p>
      </div>
      <a class="btn btn--primary" href="https://tripbridge.kr/" rel="noopener" target="_blank">트립브릿지 가기 <span aria-hidden="true">↗</span></a>
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 공공데이터</h2></div>
    {_other_links("holidays")}
  </section>"""

    ld_items = [(f"{x['date']} {x['name']}", B.SITE + "/holidays/") for x in hol]
    return _finish(out, "holidays", f"{year} 공휴일·대체공휴일·황금연휴 달력", f"{year} 공휴일·황금연휴 달력",
                   f"{year}년 공휴일 {len(hol)}일(대체공휴일 {len(alt)}일)을 월별 달력과 목록으로 정리했습니다. 연차 1~3일로 만드는 황금연휴를 자동 계산해 추천합니다.",
                   body, ld_items, faqs, [("홈", "/"), ("2027 공휴일·황금연휴", "/holidays/")],
                   scripts='\n<script src="../assets/js/live.js" defer></script>', ld_name=f"{year} 공휴일·대체공휴일·황금연휴")


# ────────────────────────────────────────────────────── 3. 날씨·미세먼지·기상특보 (/weather/)

AIR_GRADE_TXT = {1: "좋음", 2: "보통", 3: "나쁨", 4: "매우나쁨"}
AIR_GRADE_CLS = {1: "good", 2: "soso", 3: "bad", 4: "worst"}


def _sky_icon(code, pty):
    if pty and pty != "없음":
        return "🌨" if "눈" in pty else "🌧"
    return {"1": "☀️", "3": "⛅", "4": "☁️"}.get(str(code), "☀️")


def _air_badge(grade):
    if not grade:
        return '<span class="badge lv-air lv-air--none">-</span>'
    g = int(grade)
    return f'<span class="badge lv-air lv-air--{AIR_GRADE_CLS.get(g, "none")}">{AIR_GRADE_TXT.get(g, "-")}</span>'


def build_weather(out):
    d = _load("weather")
    if not d:
        return None
    t = today()
    air = d.get("air") or {}
    fc = d.get("forecast") or {}
    wn = d.get("warnings") or {}
    cities_fc = fc.get("cities") or {}
    cities_air = air.get("cities") or {}
    gg = air.get("gyeonggi") or {}
    gg_grade10 = gg.get("pm10Grade")
    gg_grade25 = gg.get("pm25Grade")

    def region_of(slug):
        for r in B.CFG.REGIONS:
            if slug in r["slugs"]:
                return r["name"]
        return ""

    rows = []
    for c in B.CFG.CITIES:
        slug = c["slug"]
        f = cities_fc.get(slug) or {}
        td = f.get("today") or {}
        tm = f.get("tomorrow") or {}
        a = cities_air.get(slug) or {}
        if not td and not a:
            continue
        now = td.get("now") or {}
        rows.append(
            f'<tr data-lv-row data-search="{esc((c["name"] + " " + c["short"] + " " + region_of(slug)).lower())}">'
            f'<th scope="row">{esc(c["name"])}</th>'
            f'<td class="mono">{esc(td.get("tmin", "-"))}° / <b>{esc(td.get("tmax", "-"))}°</b></td>'
            f'<td>{_sky_icon(td.get("sky_code"), td.get("pty"))} {esc(td.get("sky", "-"))}{"" if td.get("pty", "없음") == "없음" else " · " + esc(td.get("pty"))}</td>'
            f'<td class="mono">{esc(td.get("pop", 0))}%</td>'
            f'<td class="mono">{esc(a.get("pm10") if a.get("pm10") is not None else "-")} <span class="muted">㎍/㎥</span></td>'
            f'<td>{_air_badge(a.get("pm10Grade"))}</td>'
            f'<td class="mono">{esc(a.get("pm25") if a.get("pm25") is not None else "-")}</td>'
            f'<td>{_air_badge(a.get("pm25Grade"))}</td>'
            f'<td class="mono">{esc(tm.get("tmin", "-"))}° / {esc(tm.get("tmax", "-"))}°</td>'
            f'</tr>')

    table = f"""    <div class="table-wrap lv-tscroll"><table class="cat-table pd-table lv-weather-table">
      <thead><tr><th scope="col">시·군</th><th scope="col">오늘 최저/최고</th><th scope="col">오늘 날씨</th><th scope="col">강수확률</th>
      <th scope="col">미세먼지 PM10</th><th scope="col">PM10 등급</th><th scope="col">초미세 PM2.5</th><th scope="col">PM2.5 등급</th><th scope="col">내일 최저/최고</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    warn_list = wn.get("list") or []
    wl_html = "".join(
        f'<li><b>{esc(w["title"])}</b><span class="mono muted">{esc(_tmfc_fmt(w.get("tmFc")))}</span></li>'
        for w in warn_list[:6]) or '<li class="muted">최근 발표된 특보가 없습니다.</li>'
    latest = wn.get("latest") or {}
    t1_html = ('<p class="body-p"><b>' + esc(latest.get("t1")) + "</b></p>") if latest.get("t1") else "" 
    gg_lines = latest.get("gyeonggi_lines") or []
    gg_warn_html = ""
    if gg_lines:
        gg_warn_html = '<ul class="bullets">' + "".join(f"<li>{esc(x)}</li>" for x in gg_lines[:12]) + "</ul>"
    else:
        gg_warn_html = '<p class="body-p">최신 특보문에 경기도를 직접 가리키는 문구는 없습니다. 특보는 바뀔 수 있으니 <a href="https://www.weather.go.kr/w/weather/warning/now.do" rel="noopener" target="_blank">기상청 날씨누리 특보 ↗</a>에서 최신 내용을 확인하세요.</p>'

    faqs = [
        ("미세먼지 등급은 어떤 기준인가요?",
         "환경부 에어코리아가 제공하는 실시간 측정값의 등급(1 좋음, 2 보통, 3 나쁨, 4 매우나쁨)을 그대로 썼습니다. 시·군 값은 그 지역 측정소들의 PM10·PM2.5 평균이고, 등급은 측정소 중 가장 나쁜 등급을 표시했습니다."),
        ("날씨는 어디 기준인가요?",
         "기상청 단기예보(동네예보)를 시·군 중심 좌표의 예보 격자로 조회해 오늘 최저·최고기온, 하늘 상태, 강수확률을 요약했습니다. 산간 지역은 실제 기온과 차이가 날 수 있습니다."),
        ("기상특보는 어느 지역 기준인가요?",
         "기상청 특보 서비스의 서울·인천·경기 권역(stnId 108) 통보문을 가져옵니다. 특보문에 '경기'가 포함된 문구가 있으면 이 페이지에 함께 표시합니다."),
        ("경기도 버스 도착 시간은 왜 없나요?",
         "경기도 버스도착정보 API는 호출 시점의 실시간 도착 정보만 제공해서 하루 한 번 갱신되는 정적 페이지에는 맞지 않습니다. 실시간 버스 도착은 경기버스정보(gbis.go.kr)나 경기버스정보 앱에서 확인하세요."),
        ("데이터는 언제 갱신되나요?",
         f"매일 낮 12시 자동 루틴으로 새로 받습니다. 이 페이지의 날씨 예보 기준시각은 {esc(_dt_fmt(fc.get('base_date'), fc.get('base_time')))}이고, 대기질 측정시각은 {esc(air.get('time') or '-')}입니다."),
    ]

    lede = (f'기상청 단기예보로 경기 31개 시·군의 오늘 날씨(최저·최고기온, 하늘, 강수확률)를 정리했고, '
            f'에어코리아 실시간 측정값으로 미세먼지(PM10)와 초미세먼지(PM2.5) 등급을 시·군별로 보여 드립니다. '
            f'기상특보와 서울·인천·경기 권역 최신 통보문도 함께 실었습니다.')
    h = hero("경기 31개 시·군 · 오늘 날씨와 대기질",
             f'경기 31개 시·군<br><em>오늘 날씨·미세먼지</em> 한눈에',
             lede,
             [(esc(fc.get("base_time", "-")[:2] + ":" + fc.get("base_time", "-")[2:]), "단기예보 기준시각"),
              (esc((air.get("time") or "-")[5:16]), "대기질 측정시각"),
              (f'{esc(air.get("stations_total", 0))}', "대기 측정소(경기)"),
              (esc(gg.get("pm10") if gg.get("pm10") is not None else "-"), "경기 평균 PM10")],
             extra=f'<div class="hero__cta">{share_btn("../", "/weather/", "경기 31개 시·군 오늘 날씨·미세먼지 — 퀵툴즈 로컬")}'
                   f'<a class="btn btn--ghost" href="../compare/">31개 시·군 비교표</a>'
                   f'<a class="btn btn--ghost" href="../holidays/">2027 공휴일·황금연휴</a></div>')

    body = f"""{h}
  <section class="wrap sec" aria-label="경기 31개 시·군 날씨와 미세먼지">
    <div class="sec__head"><h2 class="h2">경기 31개 시·군 오늘 날씨·미세먼지</h2><p>시·군 이름으로 검색해 해당 지역만 볼 수 있습니다.</p></div>
    <div class="pd-tools lv-filterbar" data-lv-table>
      <input class="pd-search" type="search" placeholder="시·군 이름 검색 (예: 구리, 수원, 남양주)" aria-label="시·군 검색" data-lv="q" autocomplete="off">
      <span class="pd-count" data-lv-count>31개 시·군</span>
    </div>
    {table}
    <p class="source-note">출처: 기상청_단기예보 조회서비스(15084084) · 한국환경공단_에어코리아_대기오염정보(15073861) · 대기질 등급은 측정소 최댓값, 수치는 시·군 평균입니다.</p>
  </section>

  <section class="wrap sec" aria-label="기상특보">
    <div class="sec__head"><h2 class="h2">기상특보 <span class="muted mono lv-small">서울·인천·경기 권역</span></h2>
      <a class="sec__more" href="https://www.weather.go.kr/w/weather/warning/now.do" rel="noopener" target="_blank">기상청 특보 원문 ↗</a></div>
    <div class="info-grid">
      <div class="panel">
        <h3>최근 특보 발표 (제목)</h3>
        <ul class="news-mini lv-warn-list">{wl_html}</ul>
      </div>
      <div class="panel">
        <h3>최신 통보문 요약</h3>
        {t1_html}
        {gg_warn_html}
      </div>
    </div>
  </section>

  <section class="wrap sec">
    <div class="panel">
      <h3>경기도 버스 도착 정보는 실시간으로</h3>
      <p class="body-p">경기도_버스도착정보 조회(15080346)는 호출 시점의 도착 예정 정보만 제공하는 실시간 API입니다. 정적 페이지에는 실시간 도착을 담을 수 없어서 이 사이트에서는 다루지 않습니다. 실시간 버스 도착은 <a href="https://www.gbis.go.kr" rel="noopener" target="_blank">경기버스정보(gbis.go.kr)</a> 또는 경기버스정보 앱에서 확인하세요.</p>
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 공공데이터</h2></div>
    {_other_links("weather")}
  </section>"""

    ld_items = [(f"{c['name']} 오늘 날씨", B.SITE + "/weather/") for c in B.CFG.CITIES[:10]]
    return _finish(out, "weather", "경기 날씨·미세먼지·기상특보 — 31개 시·군", "경기 날씨·미세먼지 — 31개 시·군",
                   f"기상청 단기예보로 경기 31개 시·군 오늘 날씨를, 에어코리아 실시간 측정값으로 미세먼지(PM10·PM2.5) 등급과 기상특보를 정리했습니다.",
                   body, ld_items, faqs, [("홈", "/"), ("날씨·미세먼지", "/weather/")],
                   scripts='\n<script src="../assets/js/live.js" defer></script>', ld_name="경기 31개 시·군 오늘 날씨·미세먼지·기상특보")


def _tmfc_fmt(s):
    s = str(s or "")
    if len(s) >= 12:
        return f"{s[4:6]}.{s[6:8]} {s[8:10]}:{s[10:12]}"
    return s


def _dt_fmt(d, tm):
    if not d:
        return "-"
    return f"{d[:4]}.{d[4:6]}.{d[6:8]} {str(tm or '')[:2]}:{str(tm or '')[2:]}"


# ────────────────────────────────────────────────────── 4. 아파트 실거래가 (/real-estate/)


def build_realestate(out):
    d = _load("realestate")
    if not d or not d.get("cities"):
        return None
    cities = d["cities"]
    months = d.get("months") or []
    mtxt = "·".join(f"{m[:4]}년 {int(m[4:6])}월" for m in months[::-1])

    def mm(y):
        return f"{int(y[4:6])}월"

    rows = []
    details = []
    total_trade = total_rent = 0
    for c in B.CFG.CITIES:
        slug = c["slug"]
        cd = cities.get(slug) or {}
        tr = cd.get("trade") or {}
        rt = cd.get("rent") or {}
        n1, n2 = tr.get("count", 0), rt.get("count", 0)
        total_trade += n1
        total_rent += n2
        rows.append(
            f'<tr data-lv-row data-search="{esc(c["name"])}">'
            f'<th scope="row"><a href="#city-{slug}">{esc(c["name"])}</a></th>'
            f'<td class="num mono">{B.comma(n1)}</td>'
            f'<td class="num mono"><b>{esc(won_man(tr.get("median")))}</b></td>'
            f'<td class="num mono">{esc(won_man(tr.get("max")))}</td>'
            f'<td class="num mono">{B.comma(rt.get("jeonse_count", 0))}</td>'
            f'<td class="num mono">{esc(won_man(rt.get("median_jeonse")))}</td>'
            f'<td class="num mono">{B.comma(rt.get("wolse_count", 0))}</td>'
            f'<td class="num mono">{esc(won_man(rt.get("median_wolse_deposit")))} / {B.comma(rt.get("median_wolse_rent") or 0)}만</td>'
            f'</tr>')

        top_rows = "".join(
            f'<tr><td>{esc(x["apt"])}</td><td>{esc(x["umd"])}</td><td class="num mono">{esc(x["area"])}㎡</td>'
            f'<td class="num mono">{esc(x["floor"])}층</td><td class="num mono"><b>{esc(won_man(x["amount"]))}</b></td>'
            f'<td class="mono">{esc(md(x["date"]))}</td></tr>' for x in (tr.get("top") or [])[:5])
        jeonse_rows = "".join(
            f'<tr><td>{esc(x["apt"])}</td><td>{esc(x["umd"])}</td><td class="num mono">{esc(x["area"])}㎡</td>'
            f'<td class="num mono">{esc(x["floor"])}층</td><td class="num mono"><b>{esc(won_man(x["deposit"]))}</b></td>'
            f'<td class="mono">{esc(md(x["date"]))}</td></tr>' for x in (rt.get("top_jeonse") or [])[:4])
        wolse_rows = "".join(
            f'<tr><td>{esc(x["apt"])}</td><td>{esc(x["umd"])}</td><td class="num mono">{esc(x["area"])}㎡</td>'
            f'<td class="num mono">{esc(x["floor"])}층</td><td class="num mono"><b>{esc(won_man(x["deposit"]))} / {B.comma(x["rent"])}만</b></td>'
            f'<td class="mono">{esc(md(x["date"]))}</td></tr>' for x in (rt.get("top_wolse") or [])[:4])
        details.append(f"""      <details class="lv-city" id="city-{slug}" data-lv-row data-search="{esc(c['name'])}">
        <summary><b>{esc(c['name'])}</b> <span class="muted mono">매매 {B.comma(n1)}건 · 전월세 {B.comma(n2)}건 · 매매 중위 {esc(won_man(tr.get('median')))}</span></summary>
        <div class="lv-city__body">
          <h4>매매 대표 거래 (금액 높은 순)</h4>
          <div class="table-wrap"><table class="cat-table pd-table pd-table--narrow"><thead><tr><th>단지</th><th>동네</th><th>면적</th><th>층</th><th>거래금액</th><th>계약일</th></tr></thead><tbody>{top_rows or '<tr><td colspan="6">거래 없음</td></tr>'}</tbody></table></div>
          <h4>전세 대표 거래</h4>
          <div class="table-wrap"><table class="cat-table pd-table pd-table--narrow"><thead><tr><th>단지</th><th>동네</th><th>면적</th><th>층</th><th>보증금</th><th>계약일</th></tr></thead><tbody>{jeonse_rows or '<tr><td colspan="6">거래 없음</td></tr>'}</tbody></table></div>
          <h4>월세 대표 거래</h4>
          <div class="table-wrap"><table class="cat-table pd-table pd-table--narrow"><thead><tr><th>단지</th><th>동네</th><th>면적</th><th>층</th><th>보증금 / 월세</th><th>계약일</th></tr></thead><tbody>{wolse_rows or '<tr><td colspan="6">거래 없음</td></tr>'}</tbody></table></div>
        </div>
      </details>""")

    table = f"""    <div class="table-wrap lv-tscroll"><table class="cat-table pd-table lv-re-table">
      <thead><tr><th scope="col">시·군</th><th scope="col">매매 건수</th><th scope="col">매매 중위가</th><th scope="col">최고가</th>
      <th scope="col">전세 건수</th><th scope="col">전세 중위 보증금</th><th scope="col">월세 건수</th><th scope="col">월세 중위 보증금 / 월세</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    faqs = [
        ("실거래가는 어디에서 가져왔나요?",
         "국토교통부_아파트 매매 실거래가 자료(15126469)와 아파트 전월세 실거래가 자료(15126474)에서 최근 2개월 계약분을 국토교통부 실거래가 공개시스템(rt.molit.go.kr)에 신고된 대로 정리했습니다. 해제된 거래는 뺐습니다."),
        ("이번 달 거래 건수가 적은 이유는 무엇인가요?",
         "실거래가는 계약 후 30일 안에 신고하게 되어 있어서 이번 달은 아직 신고가 들어오는 중입니다. 다음 달에 이 데이터를 다시 받으면 이번 달 거래가 더 늘어날 수 있습니다."),
        ("중위가격은 어떻게 계산했나요?",
         "그 시·군에서 이 기간에 거래된 아파트 매매금액을 줄 세워 한가운데 값을 씁니다. 평균보다 이상하게 비싼 거래가 섞였을 때 덜 흔들리는 값입니다. 단위는 만원입니다."),
        ("전세·월세는 어떻게 나눴나요?",
         "월세가 0이면 전세로, 월세가 있으면 월세로 나눴습니다. 월세의 중위 보증금과 중위 월세는 각각 따로 계산했기 때문에 두 값을 합친 금액이 실제 한 건의 조건이라고 보기는 어렵습니다."),
        ("집을 사거나 빌릴 때 어떤 계산기를 함께 쓰나요?",
         "전세와 월세를 비교하려면 월세 vs 전세 총주거비 계산기, 집을 살 때는 부동산 취득세 계산기, 대출 한도는 DSR 한도 계산기를 함께 써 보세요."),
    ]

    lede = (f'국토교통부 실거래가 자료로 경기 31개 시·군의 최근 2개월({esc(mtxt)}) 아파트 매매·전월세 실거래 '
            f'<strong>{B.comma(total_trade)}건(매매)</strong>, <strong>{B.comma(total_rent)}건(전월세)</strong>을 '
            f'시·군별 건수·중위가격·대표 거래로 요약했습니다. 이번 달은 아직 신고가 들어오는 중인 잠정치입니다.')
    h = hero("경기 31개 시·군 · 아파트 실거래가",
             f'경기 아파트 실거래가<br><em>31개 시·군</em> 매매·전월세 요약',
             lede,
             [(esc(mtxt), "조회 기간"), (B.comma(total_trade), "매매 거래(건)"), (B.comma(total_rent), "전월세 거래(건)"),
              (esc(B.md(B.CFG.BUILD_DATE)), "기준일")],
             extra=f'<div class="hero__cta">{share_btn("../", "/real-estate/", "경기 아파트 실거래가 — 퀵툴즈 로컬")}'
                   f'<a class="btn btn--primary" href="https://quicktool.kr/38-jeonse-vs-wolse/" rel="noopener">월세 vs 전세 총주거비 계산</a>'
                   f'<a class="btn btn--ghost" href="https://quicktool.kr/25-house-acquisition-tax/" rel="noopener">부동산 취득세 계산</a>'
                   f'<a class="btn btn--ghost" href="https://quicktool.kr/34-dsr-limit-calc/" rel="noopener">DSR 한도 계산</a></div>')

    body = f"""{h}
  <section class="wrap sec" aria-label="경기 31개 시·군 실거래가 요약">
    <div class="sec__head"><h2 class="h2">31개 시·군 실거래가 요약</h2><p>금액 단위는 만원입니다. 시·군 이름을 누르면 대표 거래를 볼 수 있습니다.</p></div>
    <div class="pd-tools lv-filterbar" data-lv-table>
      <input class="pd-search" type="search" placeholder="시·군 이름 검색 (예: 구리, 수원, 남양주)" aria-label="시·군 검색" data-lv="q" autocomplete="off">
      <span class="pd-count" data-lv-count>31개 시·군</span>
    </div>
    {table}
    <p class="source-note">출처: 국토교통부_아파트 매매 실거래가 자료(15126469) · 아파트 전월세 실거래가 자료(15126474) · {esc(d.get("note", ""))}</p>
  </section>

  <section class="wrap sec" aria-label="시·군별 대표 거래">
    <div class="sec__head"><h2 class="h2">시·군별 대표 거래</h2><p>시·군을 누르면 매매·전세·월세 대표 거래가 열립니다.</p></div>
    <div class="lv-city-list">
{''.join(details)}
    </div>
  </section>

  <section class="wrap sec">
    <div class="panel panel--accent">
      <div>
        <p class="kick">집을 구하기 전에</p>
        <h2 class="h2">전세·월세·취득세·대출 한도를 바로 계산</h2>
        <p class="body-p">같은 시·군 실거래가를 보고 있다면 퀵툴즈 계산기로 이어서 확인해 보세요. <a href="https://quicktool.kr/38-jeonse-vs-wolse/" rel="noopener">월세 vs 전세 총주거비</a> · <a href="https://quicktool.kr/25-house-acquisition-tax/" rel="noopener">부동산 취득세</a> · <a href="https://quicktool.kr/34-dsr-limit-calc/" rel="noopener">스트레스 DSR 한도</a></p>
      </div>
      <a class="btn btn--primary" href="https://quicktool.kr/38-jeonse-vs-wolse/" rel="noopener">월세 vs 전세 계산기 <span aria-hidden="true">↗</span></a>
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 공공데이터</h2></div>
    {_other_links("real-estate")}
  </section>"""

    ld_items = [(f"{c['name']} 아파트 실거래가", B.SITE + "/real-estate/") for c in B.CFG.CITIES[:10]]
    return _finish(out, "real-estate", "경기 아파트 실거래가 — 31개 시·군", "경기 아파트 실거래가 요약",
                   f"국토교통부 실거래가로 경기 31개 시·군 아파트 매매·전월세 최근 2개월 거래를 건수·중위가격·대표 거래로 요약했습니다.",
                   body, ld_items, faqs, [("홈", "/"), ("아파트 실거래가", "/real-estate/")],
                   scripts='\n<script src="../assets/js/live.js" defer></script>', ld_name="경기 아파트 실거래가 — 31개 시·군")


# ────────────────────────────────────────────────────── 5. 나라장터 입찰공고 (/bids/)


def _bid_card(x):
    kind_cls = {"용역": "servc", "물품": "thng", "공사": "cnstwk"}.get(x.get("kind"), "")
    close = (x.get("close") or "").strip()
    price = x.get("price") or ""
    price_txt = f"{won(price)}원" if price else ""
    budget = x.get("budget") or ""
    return f"""      <article class="pd-card lv-bid" data-kind="{esc(x.get('kind'))}">
        <div class="pd-card__head"><div class="pd-badges"><span class="badge lv-badge lv-badge--{kind_cls}">{esc(x.get('kind'))}</span>{'<span class="badge lv-badge--대체">' + esc(x.get('ntceKind')) + '</span>' if x.get('ntceKind') and x.get('ntceKind') != '등록공고' else ''}</div><span class="mono muted lv-bid__close">{esc(close[:16] if close else '마감일 미상')}</span></div>
        <h3 class="lv-card__title">{esc(x.get('title'))}</h3>
        <dl class="pd-dl"><div><dt>기관</dt><dd>{esc(x.get('inst'))}{' / ' + esc(x.get('dmin')) if x.get('dmin') and x.get('dmin') != x.get('inst') else ''}</dd></div><div><dt>공고</dt><dd class="mono">{esc((x.get('posted') or '')[:16])}</dd></div>{'<div><dt>추정가격</dt><dd class="mono">' + esc(price_txt) + (' <span class="muted">(예산 ' + esc(won(budget)) + '원)</span>' if budget else '') + '</dd></div>' if price_txt else ''}{'<div><dt>방식</dt><dd>' + esc(x.get('method') or '-') + (' · ' + esc(x.get('contract')) if x.get('contract') else '') + '</dd></div>' if (x.get('method') or x.get('contract')) else ''}</dl>
        <div class="pd-card__foot">{'<a class="pd-ext" href="' + esc(x.get('url')) + '" target="_blank" rel="noopener">나라장터 공고 원문 ↗</a>' if x.get('url') else ''}<span class="pd-basis muted mono">{esc(x.get('no'))}</span></div>
      </article>"""


def build_bids(out):
    d = _load("bids")
    if not d or not d.get("items"):
        return None
    t = today()
    items = d["items"]
    active = [x for x in items if "취소" not in (x.get("ntceKind") or "")]
    active.sort(key=lambda x: (x.get("posted") or "", x.get("no") or ""), reverse=True)
    kinds = collections.Counter(x.get("kind") for x in active)
    t0 = t.isoformat()
    top = active[:24]
    chips = ('<button type="button" class="chip pd-chip is-on" data-bids-kind="all">전체</button>' +
             "".join(f'<button type="button" class="chip pd-chip" data-bids-kind="{esc(k)}">{esc(k)} {kinds[k]}</button>'
                     for k in ["용역", "물품", "공사"] if kinds.get(k)))

    faqs = [
        ("입찰공고는 어디서 가져왔나요?",
         "조달청_나라장터 입찰공고정보서비스(15129394)에서 공고게시일시 기준 최근 7일(API 조회기간 제한)에 올라온 용역·물품·공사 공고를 받아, 공고기관이나 수요기관 이름에 '경기' 또는 경기도 31개 시·군 이름이 들어간 공고만 추렸습니다."),
        ("왜 최근 7일만 보이나요?",
         "조달청이 2026년 11월 10일부터 API 조회기간을 1개월에서 7일로 줄였습니다. 매일 낮 12시 갱신 루틴이 최근 7일을 다시 받아 덮어씁니다."),
        ("추정가격과 예산은 무엇이 다른가요?",
         "추정가격은 발주기관이 사업 수행에 적정하다고 보는 가격이고, 배정예산은 그 공고에 배정된 예산 금액입니다. 공고에 따라 한쪽만 표시되거나 둘 다 없을 수 있습니다."),
        ("취소된 공고도 있나요?",
         "공고 종류가 '취소공고'인 항목은 목록에서 뺐습니다. 같은 사업이 차수(ord)를 바꿔 다시 올라올 수 있으니 공고번호와 차수를 함께 확인하세요."),
        ("입찰에 참여하려면 무엇을 확인해야 하나요?",
         "나라장터 공고 원문에서 참가 자격, 면허·업종 제한, 지역 제한, 입찰 마감 일시를 확인해야 합니다. 이 페이지는 공고를 빠르게 찾는 용도이고, 자격·서류 요건은 원문 공고문이 기준입니다."),
    ]

    lede = (f'조달청 나라장터 입찰공고정보에서 최근 7일({esc(d["window"]["from"][5:])}~{esc(d["window"]["to"][5:])})에 올라온 '
            f'용역·물품·공사 공고 중 공고기관·수요기관이 경기도나 경기도 31개 시·군인 공고 '
            f'<strong>{B.comma(len(active))}건</strong>을 모았습니다. 전체 7일 공고 {B.comma(d.get("total_all", 0))}건에서 추렸습니다.')
    h = hero("조달청 나라장터 · 경기 관련 입찰공고",
             f'나라장터 입찰공고<br><em>경기</em> 최근 7일 {B.comma(len(active))}건',
             lede,
             [(B.comma(len(active)), "경기 관련 공고"), (B.comma(d.get("total_all", 0)), "전국 7일 공고"),
              (esc(f'{d["window"]["from"][5:]}~{d["window"]["to"][5:]}'), "공고게시일 기준"), (esc(B.md(B.CFG.BUILD_DATE)), "기준일")],
             extra=f'<div class="hero__cta">{share_btn("../", "/bids/", "나라장터 입찰공고 — 경기 최근 7일 — 퀵툴즈 로컬")}'
                   f'<a class="btn btn--ghost" href="https://www.g2b.go.kr/" rel="noopener" target="_blank">나라장터 국가종합전자조달 ↗</a>'
                   f'<a class="btn btn--ghost" href="#faq">자주 묻는 질문</a></div>')

    body = f"""{h}
  <section class="wrap sec" id="bids-app" aria-label="입찰공고 검색">
    <div class="sec__head"><h2 class="h2">나라장터 입찰공고 검색</h2><p>물품·용역·공사로 걸러 보거나 'SW·인테리어·시설·청소'처럼 키워드로 찾아보세요.</p></div>
    <div class="pd-tools lv-filterbar lv-bid-tools">
      <input class="pd-search" type="search" id="bids-q" placeholder="공고명·기관·키워드 검색 (예: SW, 인테리어, 시설, 청소)" aria-label="입찰공고 검색" autocomplete="off">
      <label class="sr-only" for="bids-sort">정렬</label>
      <select id="bids-sort" class="pd-search lv-select">
        <option value="posted">최근 공고순</option>
        <option value="close">마감 임박순</option>
        <option value="price">추정가격 높은순</option>
      </select>
      <label class="lv-check"><input type="checkbox" id="bids-hide-closed" checked> 마감된 공고 제외</label>
      <span class="pd-count" id="bids-count">상위 {len(top)}건 표시 중</span>
    </div>
    <div class="chips chips--wrap lv-chips" role="group" aria-label="업무구분">{chips}</div>
    <div class="pd-list lv-grid" id="bids-list">
{''.join(_bid_card(x) for x in top)}
    </div>
    <p class="pd-empty lv-empty" id="bids-empty" hidden>조건에 맞는 입찰공고가 없습니다.</p>
    <noscript><p class="pd-note">JavaScript를 켜면 전체 {B.comma(len(active))}건을 검색·정렬할 수 있습니다. 아래 목록은 최신 {len(top)}건입니다.</p></noscript>
    <p class="source-note">출처: 조달청_나라장터 입찰공고정보서비스(15129394, apis.data.go.kr/1230000/ad/BidPublicInfoService02) · {esc(d.get("note", ""))} · 데이터 수집 {esc((d.get("generated_at") or "")[:16].replace("T", " "))}</p>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 공공데이터</h2></div>
    {_other_links("bids")}
  </section>"""

    ld_items = [(x["title"], x.get("url") or B.SITE + "/bids/") for x in active[:20]]
    return _finish(out, "bids", "나라장터 입찰공고 — 경기 최근 7일", "나라장터 입찰공고 — 경기 최근 7일 용역·물품·공사",
                   f"조달청 나라장터 입찰공고 최근 7일 공고 중 공고기관·수요기관이 경기도·경기 31개 시·군인 {len(active)}건을 물품·용역·공사 필터와 키워드 검색으로 찾아보세요.",
                   body, ld_items, faqs, [("홈", "/"), ("나라장터 입찰공고", "/bids/")],
                   scripts='\n<script src="../assets/js/live.js" defer></script>', ld_name="나라장터 입찰공고 — 경기 최근 7일")


# ────────────────────────────────────────────────────── 6. 무인민원발급기 (/kiosk/)


def build_kiosk(out):
    d = _load("kiosk")
    if not d or not d.get("cities"):
        return None
    cities = d["cities"]
    total = sum(v.get("count", 0) for v in cities.values())
    rows = []
    blocks = []
    for c in B.CFG.CITIES:
        cs = cities.get(c["slug"]) or {}
        n = cs.get("count", 0)
        items = cs.get("items") or []
        rows.append(f'<tr data-lv-row data-search="{esc(c["name"])}"><th scope="row"><a href="#kiosk-{c["slug"]}">{esc(c["name"])}</a></th><td class="num mono">{B.comma(n)}</td>'
                    f'<td class="num mono">{B.comma(sum(1 for x in items if x.get("h_start")))}</td>'
                    f'<td class="num mono">{B.comma(sum(1 for x in items if x.get("time_note")))}</td></tr>')
        lis = []
        for x in items:
            hours = ""
            if x.get("w_start") and x.get("w_end"):
                hours = f"평일 {x['w_start']}~{x['w_end']}"
            if x.get("h_start") and x.get("h_end"):
                hours += f" · 공휴일 {x['h_start']}~{x['h_end']}"
            note = x.get("time_note") or ""
            use = x.get("use") or ""
            use_badge = f'<span class="badge lv-badge--{("good" if use == "사용" else "대체")}">{esc(use)}</span>' if use else ""
            q = quote((x.get("name") or x.get("addr") or "").strip())
            city_url = (x.get("url") or "").strip()
            city_link = f'<a class="pd-ext" href="{esc(city_url)}" target="_blank" rel="noopener">시청 안내 ↗</a>' if city_url else ""
            loc_txt = (" · " + esc(x.get("loc"))) if x.get("loc") else ""
            note_txt = (" · " + esc(note)) if note else ""
            lis.append(
                f'<li class="lv-fac">'
                f'<div class="lv-fac__head"><b>{esc(x.get("name"))}</b> {use_badge}<span class="badge">{esc(x.get("place") or "설치장소")}</span></div>'
                f'<p class="pd-addr">{esc(x.get("addr"))}{loc_txt}</p>'
                f'<p class="pd-meta"><span class="mono">{esc(hours or "운영시간 미입력")}</span>{note_txt}</p>'
                f'<p class="lv-fac__links"><a class="pd-ext" href="https://map.naver.com/p/search/{q}" target="_blank" rel="noopener">네이버지도 ↗</a>'
                f'{city_link}</p>'
                f'</li>')
        blocks.append(f"""      <details class="lv-city" id="kiosk-{c['slug']}" data-lv-row data-search="{esc(c['name'])}">
        <summary><b>{esc(c['name'])}</b> <span class="muted mono">{B.comma(n)}대</span></summary>
        <ul class="lv-fac-list">{''.join(lis) or '<li class="muted">등록된 발급기가 없습니다.</li>'}</ul>
      </details>""")

    table = f"""    <div class="table-wrap lv-tscroll"><table class="cat-table pd-table lv-re-table">
      <thead><tr><th scope="col">시·군</th><th scope="col">무인민원발급기</th><th scope="col">공휴일 운영</th><th scope="col">운영 참고문구 있음</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    faqs = [
        ("무인민원발급기란 무엇인가요?",
         "행정복지센터·역·공공시설 등에 설치되어 주민등록등본, 가족관계증명서, 인감증명서 같은 민원서류를 시간 제한 없이 직접 발급받는 자동 발급기입니다."),
        ("어떤 서류를 뽑을 수 있나요?",
         "발급기마다 다릅니다. 발급기 카드의 네이버지도·카카오맵 링크로 위치를 확인하고, 발급 가능한 서류는 정부24(gov.kr)에서 확인하거나 해당 시청 안내를 보세요. 등기사항증명서·가족관계등록부 발급 여부도 발급기마다 다릅니다."),
        ("운영시간은 실제와 같나요?",
         "지자체가 등록한 평일·공휴일 운영 시작·종료 시각을 그대로 표시했습니다. 기기 점검·고장·교체로 실제 운영시간이 다를 수 있으니 방문 전에 시청 안내를 확인하세요."),
        ("데이터는 언제 기준인가요?",
         "행정안전부가 매일 갱신하는 무인민원발급기정보(2025년 11월 개편본)를 매일 낮 12시에 다시 받습니다. 이번 수집 기준은 " + (d.get("generated_at") or "")[:10] + "입니다."),
        ("우리 동네 발급기가 목록에 없어요.",
         "관리기관명이 '경기도'로 시작하는 발급기만 실었습니다. 국가기관·병원·대학교 등 다른 기관이 관리하는 발급기는 빠져 있을 수 있어요. 빠진 곳은 페이지 아래 '빠진 정보·기능 제보하기'로 알려 주세요."),
    ]

    lede = (f'행정안전부 무인민원발급기정보(파일데이터, data.go.kr 15076764)에서 관리기관이 경기도인 무인민원발급기 '
            f'<strong>{B.comma(total)}대</strong>를 31개 시·군별로 정리했습니다. 발급기별 위치·평일/공휴일 운영시간과 지도 링크를 확인하세요.')
    h = hero("경기 31개 시·군 · 무인민원발급기",
             f'경기 무인민원발급기<br><em>{B.comma(total)}대</em> 설치장소·운영시간',
             lede,
             [(B.comma(total), "무인민원발급기(경기도)"), ("31", "시·군"),
              (B.comma(sum(1 for v in cities.values() for x in v.get("items", []) if x.get("h_start"))), "공휴일 운영"),
              (esc(B.md(B.CFG.BUILD_DATE)), "기준일")],
             extra=f'<div class="hero__cta">{share_btn("../", "/kiosk/", "경기 무인민원발급기 — 퀵툴즈 로컬")}'
                   f'<a class="btn btn--ghost" href="../pharmacy/">경기 약국 찾기</a>'
                   f'<a class="btn btn--ghost" href="../compare/">31개 시·군 비교</a></div>')

    body = f"""{h}
  <section class="wrap sec" aria-label="시·군별 무인민원발급기">
    <div class="sec__head"><h2 class="h2">시·군별 무인민원발급기</h2><p>시·군 이름으로 검색하거나 아래에서 시·군을 눌러 발급기 목록을 여세요.</p></div>
    <div class="pd-tools lv-filterbar" data-lv-table>
      <input class="pd-search" type="search" placeholder="시·군 이름 검색 (예: 구리, 수원, 하남)" aria-label="시·군 검색" data-lv="q" autocomplete="off">
      <span class="pd-count" data-lv-count>31개 시·군</span>
    </div>
    {table}
    <p class="source-note">출처: 행정안전부_무인민원발급기정보(data.go.kr 15076764, file.localdata.go.kr) · {esc(d.get("note", ""))}</p>
  </section>

  <section class="wrap sec" aria-label="시·군별 발급기 목록">
    <div class="sec__head"><h2 class="h2">시·군별 발급기 목록 <span class="muted mono lv-small">({B.comma(total)}대)</span></h2>
      <p>발급기 이름을 누르면 지도에서 위치를 볼 수 있습니다.</p></div>
    <div class="lv-city-list">
{''.join(blocks)}
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 공공데이터</h2></div>
    {_other_links("kiosk")}
  </section>"""

    ld_items = [(f"{c['name']} 무인민원발급기", B.SITE + "/kiosk/") for c in B.CFG.CITIES[:10]]
    return _finish(out, "kiosk", "경기 무인민원발급기 — 31개 시·군", "경기 무인민원발급기 설치장소",
                   f"행정안전부 무인민원발급기정보로 경기 31개 시·군 무인민원발급기 {total}대의 설치장소, 평일·공휴일 운영시간, 지도 링크를 정리했습니다.",
                   body, ld_items, faqs, [("홈", "/"), ("무인민원발급기", "/kiosk/")],
                   scripts='\n<script src="../assets/js/live.js" defer></script>', ld_name="경기 무인민원발급기 — 31개 시·군")


# ────────────────────────────────────────────────────── 7. 약국 (/pharmacy/)

WD_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _pharm_stats(items):
    sun = sum(1 for x in items if (x.get("hours") or {}).get("sun"))
    sat = sum(1 for x in items if (x.get("hours") or {}).get("sat"))
    late = 0
    for x in items:
        h = x.get("hours") or {}
        closes = []
        for k in WD_KEYS:
            v = h.get(k)
            if v and "-" in v:
                try:
                    closes.append(int(v.split("-")[1][:2]))
                except Exception:
                    pass
        if closes and max(closes) >= 21:
            late += 1
    return {"sun": sun, "sat": sat, "late": late}


def build_pharmacy(out):
    d = _load("pharmacy")
    if not d or not d.get("cities"):
        return None
    cities = d["cities"]
    total = sum(v.get("count", 0) for v in cities.values())
    rows = []
    blocks = []
    for c in B.CFG.CITIES:
        cs = cities.get(c["slug"]) or {}
        items = cs.get("items") or []
        st = _pharm_stats(items)
        rows.append(f'<tr data-lv-row data-search="{esc(c["name"])}"><th scope="row"><a href="#pharm-{c["slug"]}">{esc(c["name"])}</a></th>'
                    f'<td class="num mono">{B.comma(len(items))}</td><td class="num mono">{B.comma(st["sun"])}</td>'
                    f'<td class="num mono">{B.comma(st["sat"])}</td><td class="num mono">{B.comma(st["late"])}</td></tr>')
        # 표본: 일요일 영업 → 토요일 영업 → 이름순 상위 20곳
        ordered = sorted(items, key=lambda x: (0 if (x.get("hours") or {}).get("sun") else 1,
                                               0 if (x.get("hours") or {}).get("sat") else 1, x.get("name") or ""))[:20]
        lis = []
        for x in ordered:
            h = x.get("hours") or {}
            wk = h.get("mon") or h.get("tue") or ""
            parts = []
            if wk:
                parts.append(f"평일 {wk}")
            if h.get("sat"):
                parts.append(f"토 {h['sat']}")
            if h.get("sun"):
                parts.append(f"일 {h['sun']}")
            tel = x.get("tel") or ""
            tel_html = f'<a href="tel:{esc(tel)}" class="pd-ext">{esc(tel)}</a>' if tel else '<span class="muted">전화번호 없음</span>'
            sun_badge = ' <span class="badge lv-badge--good">일요일 영업</span>' if h.get("sun") else ""
            hours_txt = " · ".join(parts) or "영업시간 미입력"
            lis.append(f'<li class="lv-fac">'
                       f'<div class="lv-fac__head"><b>{esc(x.get("name"))}</b>{sun_badge}</div>'
                       f'<p class="pd-addr">{esc(x.get("addr"))}</p>'
                       f'<p class="pd-meta">{tel_html} <span class="mono muted">{esc(hours_txt)}</span></p></li>')
        blocks.append(f"""      <details class="lv-city" id="pharm-{c['slug']}" data-lv-row data-search="{esc(c['name'])}">
        <summary><b>{esc(c['name'])}</b> <span class="muted mono">{B.comma(len(items))}곳 · 일요일 {st['sun']}곳 · 야간(21시 이후) {st['late']}곳</span></summary>
        <p class="pd-subhead">전체 {B.comma(len(items))}곳 중 표본 {len(ordered)}곳(일요일 영업 우선, 이름순)입니다.</p>
        <ul class="lv-fac-list">{''.join(lis) or '<li class="muted">등록된 약국이 없습니다.</li>'}</ul>
      </details>""")

    table = f"""    <div class="table-wrap lv-tscroll"><table class="cat-table pd-table lv-re-table">
      <thead><tr><th scope="col">시·군</th><th scope="col">약국</th><th scope="col">일요일 영업</th><th scope="col">토요일 영업</th><th scope="col">야간(21시 이후) 영업</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    faqs = [
        ("약국 정보는 어디에서 가져왔나요?",
         "국립중앙의료원_전국 약국 정보 조회 서비스(15000576)에서 경기도 31개 시·군 약국을 모두 받아 정리했습니다. 매일 낮 12시 갱신 루틴이 새로 받습니다."),
        ("공휴일에 여는 약국도 찾을 수 있나요?",
         "이 API에는 공휴일·심야 운영 여부가 없습니다. 대신 일요일 영업 여부를 요일별 영업시간에서 계산해 표시했고, 일요일 영업 약국은 시·군 목록 맨 위에 먼저 나옵니다. 공휴일에는 119나 야간·휴일 운영 약국 안내(예: 응급의료포털 e-gen.or.kr)를 확인하세요."),
        ("영업시간이 실제와 다를 수 있나요?",
         "네. 약국 영업시간은 자주 바뀝니다. 방문 전에 전화번호로 한 번 더 확인하는 것이 좋습니다."),
        ("약국 수는 왜 시·군마다 차이가 크나요?",
         "인구와 동네 수에 따라 약국 수가 달라집니다. 시·군별 약국 수가 아니라 인구 대비 약국 수를 보려면 31개 시·군 비교 페이지를 함께 보세요."),
        ("약국별로 개인정보를 수집하나요?",
         "아니요. 약국 목록은 공공데이터를 그대로 정리한 것이고, 방문 기록이나 위치를 저장하지 않습니다."),
    ]

    lede = (f'국립중앙의료원 전국 약국 정보 조회 서비스로 경기도 31개 시·군 약국 <strong>{B.comma(total)}곳</strong>을 정리했습니다. '
            f'시·군별 약국 수와 일요일·토요일·야간 영업 약국 수를 보여 주고, 각 시·군의 대표 약국(일요일 영업 우선)을 이름·주소·전화·영업시간과 함께 실었습니다.')
    h = hero("경기 31개 시·군 · 약국 찾기",
             f'경기 약국<br><em>{B.comma(total)}곳</em> 주소·전화·영업시간',
             lede,
             [(B.comma(total), "경기도 약국"), ("31", "시·군"),
              (B.comma(sum(_pharm_stats(v.get("items") or [])["sun"] for v in cities.values())), "일요일 영업"),
              (esc(B.md(B.CFG.BUILD_DATE)), "기준일")],
             extra=f'<div class="hero__cta">{share_btn("../", "/pharmacy/", "경기 약국 — 31개 시·군 — 퀵툴즈 로컬")}'
                   f'<a class="btn btn--ghost" href="../night-clinic/">달빛어린이병원</a>'
                   f'<a class="btn btn--ghost" href="../compare/">31개 시·군 비교</a></div>')

    body = f"""{h}
  <section class="wrap sec" aria-label="시·군별 약국 수">
    <div class="sec__head"><h2 class="h2">시·군별 약국 수와 영업일</h2><p>요일별 영업시간이 입력된 약국만 계산했습니다. 야간은 평일 마감이 21시 이후인 약국입니다.</p></div>
    <div class="pd-tools lv-filterbar" data-lv-table>
      <input class="pd-search" type="search" placeholder="시·군 이름 검색 (예: 구리, 수원, 남양주)" aria-label="시·군 검색" data-lv="q" autocomplete="off">
      <span class="pd-count" data-lv-count>31개 시·군</span>
    </div>
    {table}
    <p class="source-note">출처: 국립중앙의료원_전국 약국 정보 조회 서비스(15000576) · {esc(d.get("note", ""))}</p>
  </section>

  <section class="wrap sec" aria-label="시·군별 약국 목록">
    <div class="sec__head"><h2 class="h2">시·군별 약국 표본 <span class="muted mono lv-small">(시·군마다 최대 20곳)</span></h2></div>
    <div class="lv-city-list">
{''.join(blocks)}
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 공공데이터</h2></div>
    {_other_links("pharmacy")}
  </section>"""

    ld_items = [(f"{c['name']} 약국", B.SITE + "/pharmacy/") for c in B.CFG.CITIES[:10]]
    return _finish(out, "pharmacy", "경기 약국 — 31개 시·군 영업시간", "경기 약국 — 31개 시·군",
                   f"국립중앙의료원 약국 정보로 경기 31개 시·군 약국 {total}곳을 정리했습니다. 시·군별 약국 수, 일요일·야간 영업 약국 수와 표본 약국의 주소·전화·영업시간을 볼 수 있습니다.",
                   body, ld_items, faqs, [("홈", "/"), ("약국", "/pharmacy/")],
                   scripts='\n<script src="../assets/js/live.js" defer></script>', ld_name="경기도 약국 — 31개 시·군")


# ────────────────────────────────────────────────────── 8. 어린이놀이시설 (/playground/)


def build_playground(out):
    d = _load("playground")
    if not d or not d.get("cities"):
        return None
    cities = d["cities"]
    gg = sum(v.get("count", 0) for v in cities.values())
    rows = []
    blocks = []
    for c in B.CFG.CITIES:
        cs = cities.get(c["slug"]) or {}
        rows.append(f'<tr data-lv-row data-search="{esc(c["name"])}"><th scope="row"><a href="#pg-{c["slug"]}">{esc(c["name"])}</a></th>'
                    f'<td class="num mono">{B.comma(cs.get("count", 0))}</td><td class="num mono">{B.comma(cs.get("operating", 0))}</td>'
                    f'<td class="num mono">{B.comma(cs.get("indoor", 0))}</td><td class="num mono">{B.comma(cs.get("outdoor", 0))}</td>'
                    f'<td class="num mono">{B.comma(cs.get("public", 0))}</td></tr>')
        lis = []
        for x in cs.get("samples") or []:
            ymd = x.get("ymd") or ""
            ymd_txt = f"{ymd[:4]}.{ymd[4:6]}.{ymd[6:8]}" if len(ymd) == 8 else ymd
            q = quote((x.get("name") or x.get("addr") or "").strip())
            lis.append(f'<li class="lv-fac">'
                       f'<div class="lv-fac__head"><b>{esc(x.get("name"))}</b><span class="badge">{esc(x.get("indoor") or "-")}</span><span class="badge">{esc(x.get("place") or "설치장소")}</span><span class="badge">{esc(x.get("duty") or "")}</span></div>'
                       f'<p class="pd-addr">{esc(x.get("addr"))}</p>'
                       f'<p class="pd-meta"><span class="mono muted">설치 {esc(ymd_txt)}</span> <span class="muted">{esc(x.get("pub") or "")} · {esc(x.get("oper") or "")}</span> '
                       f'<a class="pd-ext" href="https://map.naver.com/p/search/{q}" target="_blank" rel="noopener">네이버지도 ↗</a></p></li>')
        blocks.append(f"""      <details class="lv-city" id="pg-{c['slug']}" data-lv-row data-search="{esc(c['name'])}">
        <summary><b>{esc(c['name'])}</b> <span class="muted mono">{B.comma(cs.get('count', 0))}곳 · 최근 설치 24곳 표본</span></summary>
        <ul class="lv-fac-list">{''.join(lis) or '<li class="muted">등록된 시설이 없습니다.</li>'}</ul>
      </details>""")

    table = f"""    <div class="table-wrap lv-tscroll"><table class="cat-table pd-table lv-re-table">
      <thead><tr><th scope="col">시·군</th><th scope="col">놀이시설</th><th scope="col">운영 중</th><th scope="col">실내</th><th scope="col">실외</th><th scope="col">공공</th></tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    faqs = [
        ("어린이놀이시설 정보는 어디에서 가져왔나요?",
         "행정안전부_전국어린이놀이시설정보서비스(15139210, 어린이놀이시설 안전관리시스템)에서 전국 시설을 받아 소재지가 경기도인 시설만 31개 시·군으로 나눴습니다. 전국 85,549곳 가운데 경기도가 " + f"{gg:,}곳입니다."),
        ("시·군별 목록에는 왜 24곳만 보이나요?",
         "시·군마다 시설이 수백~1천 곳이 넘어 페이지가 너무 커지지 않도록, 최근에 설치된 순서로 24곳만 표본으로 실었습니다. 전체 목록은 어린이놀이시설 안전관리시스템(cpf.go.kr)에서 시·군 이름으로 검색하세요."),
        ("실내·실외는 어떻게 나눴나요?",
         "원본 데이터의 실내외 구분(실내/실외)을 그대로 썼습니다. 실내 시설은 날씨와 상관없이 이용할 수 있습니다."),
        ("의무·임의는 무엇인가요?",
         "어린이놀이시설 안전관리법에 따라 정기검사를 의무적으로 받아야 하는 시설(의무)과 그렇지 않은 시설(임의)을 구분한 것입니다."),
        ("빠진 놀이터가 있어요.",
         "지자체가 행정안전부 시스템에 등록한 시설만 나옵니다. 새로 생긴 시설이나 등록 전 시설은 빠져 있을 수 있습니다. 빠진 곳은 페이지 아래 '빠진 정보·기능 제보하기'로 알려 주세요."),
    ]

    lede = (f'행정안전부 전국어린이놀이시설정보서비스에서 소재지가 경기도인 어린이놀이시설 <strong>{B.comma(gg)}곳</strong>을 '
            f'31개 시·군별로 세었습니다. 시·군마다 운영 여부, 실내·실외, 공공·민간 비율과 최근 설치된 놀이터 표본을 확인하세요.')
    h = hero("경기 31개 시·군 · 어린이놀이시설",
             f'경기 어린이놀이시설<br><em>{B.comma(gg)}곳</em> 시·군별로 찾기',
             lede,
             [(B.comma(gg), "경기도 놀이시설"), (B.comma(d.get("total_nation", 0)), "전국 놀이시설"),
              ("31", "시·군"), (esc(B.md(B.CFG.BUILD_DATE)), "기준일")],
             extra=f'<div class="hero__cta">{share_btn("../", "/playground/", "경기 어린이놀이시설 — 퀵툴즈 로컬")}'
                   f'<a class="btn btn--ghost" href="../parking/">공영주차장·EV</a>'
                   f'<a class="btn btn--ghost" href="../compare/">31개 시·군 비교</a></div>')

    body = f"""{h}
  <section class="wrap sec" aria-label="시·군별 어린이놀이시설">
    <div class="sec__head"><h2 class="h2">시·군별 어린이놀이시설</h2><p>시·군 이름으로 검색할 수 있습니다.</p></div>
    <div class="pd-tools lv-filterbar" data-lv-table>
      <input class="pd-search" type="search" placeholder="시·군 이름 검색 (예: 구리, 수원, 고양)" aria-label="시·군 검색" data-lv="q" autocomplete="off">
      <span class="pd-count" data-lv-count>31개 시·군</span>
    </div>
    {table}
    <p class="source-note">출처: 행정안전부_전국어린이놀이시설정보서비스(15139210, apis.data.go.kr/1741000/pfc3/getPfctInfo3) · {esc(d.get("note", ""))}</p>
  </section>

  <section class="wrap sec" aria-label="시·군별 놀이시설 표본">
    <div class="sec__head"><h2 class="h2">시·군별 최근 설치 놀이시설 표본</h2><p>시·군을 누르면 최근 설치된 24곳이 열립니다.</p></div>
    <div class="lv-city-list">
{''.join(blocks)}
    </div>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 공공데이터</h2></div>
    {_other_links("playground")}
  </section>"""

    ld_items = [(f"{c['name']} 어린이놀이시설", B.SITE + "/playground/") for c in B.CFG.CITIES[:10]]
    return _finish(out, "playground", "경기 어린이놀이시설 — 31개 시·군", "경기 어린이놀이시설 찾기",
                   f"행정안전부 전국어린이놀이시설정보서비스로 경기 31개 시·군 어린이놀이시설 {gg}곳을 집계하고 시·군별 표본을 정리했습니다.",
                   body, ld_items, faqs, [("홈", "/"), ("어린이놀이시설", "/playground/")],
                   scripts='\n<script src="../assets/js/live.js" defer></script>', ld_name="경기 어린이놀이시설 — 31개 시·군")


# ────────────────────────────────────────────────────── 9. 31개 시·군 비교 (/compare/)

CITY_TOTALS = {}


def set_city_totals(d):
    global CITY_TOTALS
    CITY_TOTALS = d or {}


def _compare_rows():
    pub = B.PUBLIC_SUMMARY or {}
    re_d = _load("realestate") or {}
    wx = _load("weather") or {}
    ph = _load("pharmacy") or {}
    ks = _load("kiosk") or {}
    pg = _load("playground") or {}

    def num(d, *path):
        node = d
        for p in path:
            if not isinstance(node, dict):
                return None
            node = node.get(p)
        return node

    cols = [
        ("goodprice", "착한가격업소", lambda s: num(pub, "goodprice", "cities", s, "total") or 0),
        ("library", "도서관", lambda s: num(pub, "library", "cities", s, "total") or 0),
        ("night", "달빛어린이병원", lambda s: num(pub, "night-clinic", "cities", s, "own") or 0),
        ("parking", "공영주차장", lambda s: num(pub, "parking", "cities", s, "total") or 0),
        ("apt", "매매 중위가(만원)", lambda s: num(re_d, "cities", s, "trade", "median")),
        ("pm10", "미세먼지 PM10", lambda s: num(wx, "air", "cities", s, "pm10")),
        ("pharmacy", "약국", lambda s: num(ph, "cities", s, "count") or 0),
        ("kiosk", "무인민원발급기", lambda s: num(ks, "cities", s, "count") or 0),
        ("playground", "어린이놀이시설", lambda s: num(pg, "cities", s, "count") or 0),
        ("festivals", "지역 축제", lambda s: num(pub, "festivals", "cities", s, "total") or 0),
    ]
    return cols


def build_compare(out):
    cols = _compare_rows()
    head_cells = ['<th scope="col" data-sort="text">시·군</th>'] + [
        f'<th scope="col" data-sort="num" title="{esc(label)}로 정렬">{esc(label)}</th>' for _, label, _ in cols]
    rows = []
    for c in B.CFG.CITIES:
        slug = c["slug"]
        tds = [f'<th scope="row" data-v="{esc(c["name"])}"><a href="#cmp-row">{esc(c["name"])}</a></th>']
        for key, label, fn in cols:
            v = fn(slug)
            if v is None:
                tds.append('<td class="num mono" data-v="-1">-</td>')
            elif key == "apt":
                tds.append(f'<td class="num mono" data-v="{v}">{esc(won_man(v))}</td>')
            elif key == "pm10":
                tds.append(f'<td class="num mono" data-v="{v}">{esc(v)}</td>')
            else:
                tds.append(f'<td class="num mono" data-v="{v}">{B.comma(v)}</td>')
        rows.append("<tr>" + "".join(tds) + "</tr>")
    table = f"""    <div class="table-wrap lv-tscroll"><table class="cat-table pd-table lv-compare" id="compare-table">
      <thead><tr>{''.join(head_cells)}</tr></thead>
      <tbody>{''.join(rows)}</tbody>
    </table></div>"""

    faqs = [
        ("이 표의 숫자는 어디에서 가져왔나요?",
         "착한가격업소·도서관·공영주차장·달빛어린이병원·지역 축제는 시·군별 생활 공공데이터 6종, 아파트 매매 중위가는 국토교통부 실거래가, 미세먼지는 에어코리아 실시간 측정값, 약국은 국립중앙의료원 약국 정보, 무인민원발급기는 행정안전부 무인민원발급기정보, 어린이놀이시설은 행정안전부 어린이놀이시설정보에서 가져왔습니다."),
        ("어떤 기준으로 정렬되나요?",
         "표의 열 제목을 누르면 그 열의 숫자로 큰 순서와 작은 순서를 오갑니다. '-'는 그 시·군의 자료가 없거나 값이 비어 있다는 뜻입니다."),
        ("시·군마다 기준일이 다른가요?",
         "네. 데이터마다 갱신 주기가 달라서 도서관·축제 등은 시·군별 기준일이 다르고, 실거래가·날씨·미세먼지·약국·민원발급기·놀이시설은 매일 낮 12시에 새로 받습니다. 각 항목의 기준일은 해당 페이지에서 확인하세요."),
        ("빠진 항목이나 틀린 숫자가 있나요?",
         "페이지 아래 '빠진 정보·기능 제보하기'로 알려 주세요. 공공데이터 원본이 비어 있는 경우는 '-'로 표시했습니다."),
    ]

    lede = ("경기 31개 시·군을 착한가격업소, 도서관, 달빛어린이병원, 공영주차장, 아파트 매매 중위가, "
            "미세먼지, 약국, 무인민원발급기, 어린이놀이시설, 지역 축제까지 한 표에서 비교합니다. 열 제목을 누르면 정렬됩니다.")
    h = hero("경기 31개 시·군 · 한눈에 비교",
             '경기 31개 시·군<br><em>한눈에 비교</em>·랭킹 표',
             lede,
             [("31", "시·군"), (str(len(cols)), "비교 지표"), (esc(B.md(B.CFG.BUILD_DATE)), "기준일")],
             extra=f'<div class="hero__cta">{share_btn("../", "/compare/", "경기 31개 시·군 한눈에 비교 — 퀵툴즈 로컬", "맘카페·단톡방에 1탭 공유")}'
                   f'<a class="btn btn--ghost" href="../">지역 정보 홈</a>'
                   f'<a class="btn btn--ghost" href="mailto:{esc(B.CFG.EMAIL)}?subject={quote("[퀵툴즈 로컬] 31개 시·군 비교표 빠진 정보 제보")}">빠진 정보 제보</a></div>')

    body = f"""{h}
  <section class="wrap sec" aria-label="31개 시·군 비교표">
    <div class="sec__head"><h2 class="h2">경기 31개 시·군 비교표</h2><p>열 제목을 누르면 그 항목으로 정렬됩니다. 맘카페·단톡방에 공유할 때는 위의 '1탭 공유하기' 버튼을 쓰세요.</p></div>
    <div class="pd-tools lv-filterbar" data-lv-table>
      <input class="pd-search" type="search" placeholder="시·군 이름 검색 (예: 구리, 수원, 남양주)" aria-label="시·군 검색" data-lv="q" autocomplete="off">
      <span class="pd-count" data-lv-count>31개 시·군</span>
    </div>
    {table}
    <p class="source-note">지표 출처: 행정안전부 착한가격업소·달빛어린이병원·도서관·공영주차장·축제(시·군별 기준일) · 국토교통부 실거래가 · 에어코리아 · 국립중앙의료원 약국 · 행정안전부 무인민원발급기·어린이놀이시설. '-'는 자료 없음.</p>
    <p class="pd-note">이 표는 공공데이터를 시·군 단위로 단순 집계한 참고 자료입니다. 한 칸의 숫자만 보고 순위를 매기기보다는, 시·군 규모(인구·면적)와 함께 살펴보세요. 항목 이름을 누르면 항목별 상세 페이지로 이동합니다.</p>
    <div class="chips chips--wrap lv-other">
      <a href="../expo/">전시·박람회·축제·공연</a>
      <a href="../holidays/">2027 공휴일·황금연휴</a>
      <a href="../weather/">날씨·미세먼지</a>
      <a href="../real-estate/">아파트 실거래가</a>
      <a href="../bids/">나라장터 입찰공고</a>
      <a href="../pharmacy/">약국</a>
      <a href="../kiosk/">무인민원발급기</a>
      <a href="../playground/">어린이놀이시설</a>
    </div>
    {report_line("31개 시·군 비교표")}
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 공공데이터</h2></div>
    {_other_links("compare")}
  </section>"""

    ld_items = [(f"{c['name']} 비교", B.SITE + "/compare/") for c in B.CFG.CITIES[:10]]
    return _finish(out, "compare", "경기 31개 시·군 한눈에 비교", "경기 31개 시·군 비교·랭킹",
                   "경기 31개 시·군을 착한가격업소, 도서관, 아파트 매매 중위가, 미세먼지, 약국, 무인민원발급기, 어린이놀이시설 등으로 비교하는 표입니다.",
                   body, ld_items, faqs, [("홈", "/"), ("31개 시·군 비교", "/compare/")],
                   scripts='\n<script src="../assets/js/live.js" defer></script>', ld_name="경기 31개 시·군 한눈에 비교")


# ────────────────────────────────────────────────────── 10. 서울 지하철 혼잡도 (/subway/)


def build_subway(out):
    d = _load("subway")
    if not d or not d.get("stations"):
        return None
    stations = d["stations"]
    slots = d.get("slots") or []
    names = sorted({s["name"] for s in stations})

    faqs = [
        ("이 혼잡도는 어떤 기준인가요?",
         "서울교통공사가 교통카드 데이터로 계산한 1~8호선 30분 단위 평균 혼잡도(%)입니다. 정원 대비 실제 승차 인원 비율이며, 좌석만 모두 찬 경우가 34%입니다."),
        ("언제 기준 데이터인가요?",
         "서울교통공사_지하철혼잡도정보(data.go.kr 15071311)의 최근 분기 파일입니다. 실제 운행 간격·행사·폭우·파업 등은 반영되지 않습니다."),
        ("경기도 지하철도 있나요?",
         "이 자료는 서울교통공사가 운영하는 1~8호선만 담고 있어 별내선·신분당선 등 다른 기관 노선은 빠져 있습니다."),
        ("어느 시간대가 가장 붐비나요?",
         "평일 7시 30분~8시 30분과 18시~19시가 가장 높게 나옵니다. 검색창에 역 이름을 넣고 요일(평일·토요일·일요일)을 골라 표를 확인하세요."),
    ]

    lede = (f'서울교통공사 지하철 혼잡도 정보로 1~8호선 역 {B.comma(len(stations))}곳(이름 {B.comma(len(names))}곳)의 '
            f'30분 단위 평균 혼잡도(%)를 정리했습니다. 역 이름을 검색하고 요일(평일·토요일·일요일)을 골라 시간대별 혼잡도를 확인하세요.')
    h = hero("서울교통공사 1~8호선 · 지하철 혼잡도",
             '서울 지하철 혼잡도<br><em>역별·시간대별</em> 한눈에',
             lede,
             [(B.comma(len(names)), "역 이름"), (B.comma(len(stations)), "호선·방향별 표"), (str(len(slots)), "30분 구간"),
              (esc(B.md(B.CFG.BUILD_DATE)), "기준일")],
             extra=f'<div class="hero__cta">{share_btn("../", "/subway/", "서울 지하철 혼잡도 — 퀵툴즈 로컬")}'
                   f'<a class="btn btn--ghost" href="../weather/">오늘 날씨·미세먼지</a>'
                   f'<a class="btn btn--ghost" href="../compare/">31개 시·군 비교</a></div>')

    opts = "".join(f'<option value="{esc(n)}">{esc(n)}</option>' for n in names)
    body = f"""{h}
  <section class="wrap sec" id="subway-app" aria-label="지하철 혼잡도 검색">
    <div class="sec__head"><h2 class="h2">역별 시간대 혼잡도</h2><p>역 이름을 검색하거나 목록에서 고르면 시간대별 혼잡도 표가 나옵니다.</p></div>
    <div class="pd-tools lv-filterbar">
      <input class="pd-search" type="search" id="sub-q" placeholder="역 이름 검색 (예: 서울역, 강남, 잠실)" aria-label="역 이름 검색" autocomplete="off" list="sub-list">
      <datalist id="sub-list">{opts}</datalist>
      <label class="sr-only" for="sub-station">역 선택</label>
      <select id="sub-station" class="pd-search lv-select"><option value="">역을 고르세요</option>{opts}</select>
      <span class="pd-count" id="sub-count">{B.comma(len(names))}개 역</span>
    </div>
    <div id="sub-out" class="lv-sub-out"><p class="pd-empty">위에서 역 이름을 검색하거나 골라 주세요.</p></div>
    <p class="source-note">출처: 서울교통공사_지하철혼잡도정보(data.go.kr 15071311) · {esc(d.get("note", ""))}</p>
  </section>

  <section class="wrap sec">
    <div class="sec__head"><h2 class="h2">다른 공공데이터</h2></div>
    {_other_links("subway")}
  </section>"""

    script = f'\n<script id="subway-data" type="application/json">{json.dumps({"slots": slots, "stations": stations}, ensure_ascii=False, separators=(",", ":"))}</script>\n<script src="../assets/js/live.js" defer></script>'
    return _finish(out, "subway", "서울 지하철 혼잡도 — 역별 시간대", "서울 지하철 혼잡도 검색",
                   f"서울교통공사 지하철 혼잡도 정보로 1~8호선 역 {len(names)}곳의 평일·토요일·일요일 30분 단위 혼잡도를 찾아보세요.",
                   body, [(f"{n} 지하철 혼잡도", B.SITE + "/subway/") for n in names[:10]], faqs,
                   [("홈", "/"), ("서울 지하철 혼잡도", "/subway/")], scripts=script, ld_name="서울 지하철 혼잡도 — 역별 시간대")


# ────────────────────────────────────────────────────── 허브 등록 · 홈 카드 · llms


def build_live_hubs(out):
    ents = []
    for fn in (build_expo, build_holidays, build_weather, build_realestate, build_bids, build_compare,
               build_pharmacy, build_kiosk, build_playground, build_subway):
        try:
            e = fn(out)
        except Exception as ex:  # noqa: BLE001
            print(f"[live] {fn.__name__} failed: {type(ex).__name__}: {ex}")
            e = None
        if e:
            ents.append(e)
    return ents


def home_cards(base):
    """`/local/` 홈 · 퀵툴즈 루트에서 쓰는 실시간 공공데이터 허브 카드."""
    expo = _load("expo") or {}
    hol = _load("holidays") or {}
    wx = _load("weather") or {}
    re_d = _load("realestate") or {}
    bids = _load("bids") or {}
    ph = _load("pharmacy") or {}
    ks = _load("kiosk") or {}
    pg = _load("playground") or {}
    sub = _load("subway") or {}

    t = today()
    hol_items = [x for x in (hol.get("items") or []) if x.get("holiday")]
    hol_map = {datetime.date.fromisoformat(x["date"]): x["name"] for x in hol_items}
    best3 = _golden_options(hol.get("year", 2027), hol_map, t, 3) if hol_map else []
    best_txt = f"연차 3일 → {best3[0]['total']}일 연휴" if best3 else "공휴일 달력"
    air_gg = (wx.get("air") or {}).get("gyeonggi") or {}
    pm10 = air_gg.get("pm10")
    pm_txt = f"경기 평균 PM10 {pm10}" if pm10 is not None else "경기 31개 시·군"
    trade_total = sum((v.get("trade") or {}).get("count", 0) for v in (re_d.get("cities") or {}).values()) if re_d else 0
    rent_total = sum((v.get("rent") or {}).get("count", 0) for v in (re_d.get("cities") or {}).values()) if re_d else 0

    cards = []
    def card(seg, kick, big, desc, go, href=None):
        if href is None:
            href = f"{base}{seg}/"
        cards.append(f"""
      <a class="pd-link-card" href="{href}">
        <span class="kick">{esc(kick)}</span>
        <b>{esc(big)}</b>
        <span class="pd-link-card__desc">{esc(desc)}</span>
        <span class="pd-link-card__go">{esc(go)} <span aria-hidden="true">→</span></span>
      </a>""")

    if expo.get("items"):
        card("expo", "전시·박람회·축제·공연", f"축제·공연·전시 {B.comma(len(expo['items']))}건",
             "한국관광공사·전국 축제·공연 표준데이터에서 오늘부터 4개월 일정", "전시·박람회·축제·공연")
    if hol_items:
        card("holidays", "2027 공휴일·황금연휴", f"공휴일 {len(hol_items)}일 · {best_txt}",
             "2027년 대체공휴일 달력과 연차 1~3일 황금연휴 추천", "2027 공휴일·황금연휴")
    if wx.get("forecast"):
        card("weather", "날씨·미세먼지", pm_txt if pm10 is not None else "경기 31개 시·군 오늘 날씨",
             "시·군별 오늘 기온·하늘·미세먼지 등급과 기상특보", "오늘 날씨·미세먼지")
    if re_d.get("cities"):
        card("real-estate", "아파트 실거래가", f"매매 {B.comma(trade_total)}건 · 전월세 {B.comma(rent_total)}건",
             "경기 31개 시·군 최근 2개월 실거래가 요약과 중위가격", "아파트 실거래가")
    if bids.get("items"):
        card("bids", "나라장터 입찰공고", f"경기 관련 최근 7일 {B.comma(bids.get('count', 0))}건",
             "조달청 나라장터 용역·물품·공사 공고를 키워드로 검색", "나라장터 입찰공고")
    if re_d.get("cities") and wx.get("forecast"):
        card("compare", "31개 시·군 비교", "도서관·실거래가·미세먼지 비교표",
             "경기 31개 시·군을 한 표에서 정렬해 비교하고 공유", "31개 시·군 한눈에 비교")

    extra = []
    if ph.get("total"):
        extra.append(f'<a href="{base}pharmacy/">약국 {B.comma(ph["total"])}곳</a>')
    if ks.get("total_gyeonggi"):
        extra.append(f'<a href="{base}kiosk/">무인민원발급기 {B.comma(ks["total_gyeonggi"])}대</a>')
    if pg.get("total_gyeonggi"):
        extra.append(f'<a href="{base}playground/">어린이놀이시설 {B.comma(pg["total_gyeonggi"])}곳</a>')
    if sub.get("stations"):
        extra.append(f'<a href="{base}subway/">서울 지하철 혼잡도</a>')
    extra_html = ('<div class="chips chips--wrap lv-home-extra">' + "".join(extra) + "</div>") if extra else ""
    return '<div class="pd-link-grid">' + "".join(cards) + "</div>" + extra_html


def root_local_cards():
    """퀵툴즈 루트(index.html) #local-info용 — 새로 연 핵심 3개 링크."""
    links = []
    if (_load("holidays") or {}).get("items"):
        links.append('<a href="/local/holidays/">2027 공휴일·황금연휴 달력</a>')
    if (_load("expo") or {}).get("items"):
        links.append('<a href="/local/expo/">전국 전시·박람회·축제·공연 일정</a>')
    if (_load("realestate") or {}).get("cities"):
        links.append('<a href="/local/real-estate/">경기 31개 시·군 아파트 실거래가</a>')
    return links


def llms_lines():
    """build_llms()에 끼워 넣을 라이브 공공데이터 목록 줄."""
    L = []
    expo = _load("expo") or {}
    hol = _load("holidays") or {}
    wx = _load("weather") or {}
    re_d = _load("realestate") or {}
    bids = _load("bids") or {}
    ph = _load("pharmacy") or {}
    ks = _load("kiosk") or {}
    pg = _load("playground") or {}
    sub = _load("subway") or {}
    if expo.get("items"):
        L.append(f"- [전시·박람회·축제·공연]({B.SITE}/expo/): 오늘부터 4개월 축제·공연·전시 {B.comma(len(expo['items']))}건과 수도권 전시관·박람회장 {B.comma(len(expo.get('venues') or []))}곳 — 지역·유형·진행 여부 필터 (한국관광공사 KorService2 15101578 · 문화축제 15013104 · 공연행사 15013106)")
    if hol.get("items"):
        L.append(f"- [2027 공휴일·대체공휴일·황금연휴 달력]({B.SITE}/holidays/): 2027년 공휴일 {len([x for x in hol['items'] if x.get('holiday')])}일(대체공휴일 포함) 월별 달력과 연차 1~3일 황금연휴 추천 (한국천문연구원 특일 정보 15012690)")
    if wx.get("forecast"):
        L.append(f"- [경기 날씨·미세먼지·기상특보]({B.SITE}/weather/): 경기 31개 시·군 오늘 단기예보(기상청 15084084)와 에어코리아 실시간 PM10·PM2.5 등급(15073861), 기상특보(15000415)")
    if re_d.get("cities"):
        L.append(f"- [경기 아파트 실거래가]({B.SITE}/real-estate/): 경기 31개 시·군 최근 2개월 아파트 매매·전월세 실거래 건수·중위가격·대표 거래 (국토교통부 15126469 · 15126474)")
    if bids.get("items"):
        L.append(f"- [나라장터 입찰공고]({B.SITE}/bids/): 최근 7일 경기 관련 입찰공고 {B.comma(bids.get('count', 0))}건 — 물품·용역·공사 필터와 키워드 검색, 공고 원문 링크 (조달청 15129394)")
    if re_d.get("cities"):
        L.append(f"- [경기 31개 시·군 한눈에 비교]({B.SITE}/compare/): 착한가격업소·도서관·달빛어린이병원·공영주차장·실거래가·미세먼지·약국·무인민원발급기·어린이놀이시설·축제 비교표(정렬·공유)")
    if ph.get("total"):
        L.append(f"- [경기 약국]({B.SITE}/pharmacy/): 경기 31개 시·군 약국 {B.comma(ph['total'])}곳 — 시·군별 약국 수, 일요일·야간 영업 약국 수와 표본 (국립중앙의료원 15000576)")
    if ks.get("total_gyeonggi"):
        L.append(f"- [경기 무인민원발급기]({B.SITE}/kiosk/): 경기 31개 시·군 무인민원발급기 {B.comma(ks['total_gyeonggi'])}대 설치장소·평일/공휴일 운영시간 (행정안전부 15076764 파일데이터)")
    if pg.get("total_gyeonggi"):
        L.append(f"- [경기 어린이놀이시설]({B.SITE}/playground/): 경기 31개 시·군 어린이놀이시설 {B.comma(pg['total_gyeonggi'])}곳 집계와 최근 설치 표본 (행정안전부 15139210)")
    if sub.get("stations"):
        L.append(f"- [서울 지하철 혼잡도]({B.SITE}/subway/): 서울교통공사 1~8호선 역별 30분 단위 평균 혼잡도 — 평일·토요일·일요일 (서울교통공사 15071311)")
    return L


def llms_full_section():
    L = []
    expo = _load("expo") or {}
    hol = _load("holidays") or {}
    wx = _load("weather") or {}
    re_d = _load("realestate") or {}
    bids = _load("bids") or {}
    ph = _load("pharmacy") or {}
    ks = _load("kiosk") or {}
    pg = _load("playground") or {}
    sub = _load("subway") or {}
    if not (expo or hol or wx or re_d or bids or ph or ks or pg or sub):
        return L
    L.append(f"## 실시간 공공데이터 허브 (data.go.kr 승인 API 13종 · 사이트 빌드 {B.CFG.BUILD_DATE})")
    L.append("")
    L.append("퀵툴즈 로컬은 data.go.kr 공공데이터 API와 무료 파일데이터를 매일 낮 12시 자동 루틴으로 새로 받아 정적 페이지로 보여 줍니다. "
             "수집 시각·건수·성공 여부는 /local/data/live/_meta.json에 기록하며, 인증키는 서버 밖으로 나가지 않고 페이지·JSON 어디에도 포함되지 않습니다.")
    L.append("")
    if expo.get("items"):
        kinds = collections.Counter(x.get("kind") for x in expo["items"])
        L.append(f"- [전시·박람회·축제·공연]({B.SITE}/expo/): {expo['window']['start']}~{expo['window']['end']} 축제·공연·전시 {B.comma(len(expo['items']))}건"
                 f"({', '.join(f'{k} {v}' for k, v in kinds.items())}) + 수도권 전시관·박람회장 {B.comma(len(expo.get('venues') or []))}곳. "
                 "출처: 한국관광공사 국문 관광정보 서비스(15101578), 전국문화축제표준데이터(15013104), 전국공연행사정보표준데이터(15013106)")
    if hol.get("items"):
        items = hol["items"]
        hh = [x for x in items if x.get("holiday")]
        gmap = {datetime.date.fromisoformat(x["date"]): x["name"] for x in hh}
        opts = _golden_options(hol.get("year", 2027), gmap, today(), 1)
        L.append(f"- [2027 공휴일·대체공휴일·황금연휴]({B.SITE}/holidays/): 2027년 공휴일 {len(hh)}일(대체공휴일 {sum(1 for x in hh if x['name'].startswith('대체공휴일'))}일). "
                 + (f"연차 1일 최장 연휴 {opts[0]['total']}일({opts[0]['start']}~{opts[0]['end']}). " if opts else "")
                 + "출처: 한국천문연구원 특일 정보(15012690). 임시공휴일은 미포함.")
    if wx.get("forecast"):
        fc = wx["forecast"]; air = wx.get("air") or {}
        gg = air.get("gyeonggi") or {}
        L.append(f"- [경기 날씨·미세먼지·기상특보]({B.SITE}/weather/): 단기예보 기준 {_dt_fmt(fc.get('base_date'), fc.get('base_time'))}, "
                 f"대기질 측정 {air.get('time', '-')} — 경기 평균 PM10 {gg.get('pm10', '-')}㎍/㎥, PM2.5 {gg.get('pm25', '-')}㎍/㎥. "
                 f"31개 시·군 표 + 기상특보 {len((wx.get('warnings') or {}).get('list') or [])}건. 출처: 기상청(15084084·15000415), 에어코리아(15073861)")
    if re_d.get("cities"):
        tt = sum((v.get("trade") or {}).get("count", 0) for v in re_d["cities"].values())
        rt = sum((v.get("rent") or {}).get("count", 0) for v in re_d["cities"].values())
        L.append(f"- [경기 아파트 실거래가]({B.SITE}/real-estate/): 최근 2개월({', '.join(re_d.get('months') or [])}) 매매 {B.comma(tt)}건·전월세 {B.comma(rt)}건. "
                 "시·군별 건수·중위가격·대표 거래, 전세 vs 월세·취득세·DSR 계산기로 연결. 출처: 국토교통부(15126469·15126474)")
    if bids.get("items"):
        L.append(f"- [나라장터 입찰공고]({B.SITE}/bids/): {bids['window']['from']}~{bids['window']['to']} 경기 관련 공고 {B.comma(bids.get('count', 0))}건"
                 f"(전국 7일 {B.comma(bids.get('total_all', 0))}건 중). 용역·물품·공사 필터·키워드 검색·마감 임박순. 출처: 조달청(15129394)")
    if ph.get("total"):
        L.append(f"- [경기 약국]({B.SITE}/pharmacy/): 31개 시·군 약국 {B.comma(ph['total'])}곳. 시·군별 약국 수·일요일/야간 영업 약국 수와 표본(시·군마다 최대 20곳). 출처: 국립중앙의료원(15000576)")
    if ks.get("total_gyeonggi"):
        L.append(f"- [경기 무인민원발급기]({B.SITE}/kiosk/): 경기도 무인민원발급기 {B.comma(ks['total_gyeonggi'])}대. 시·군별 목록·평일/공휴일 운영시간. 출처: 행정안전부(15076764 파일데이터)")
    if pg.get("total_gyeonggi"):
        L.append(f"- [경기 어린이놀이시설]({B.SITE}/playground/): 경기도 {B.comma(pg['total_gyeonggi'])}곳(전국 {B.comma(pg.get('total_nation', 0))}곳 중). 시·군별 운영·실내외·공공 집계와 최근 설치 표본. 출처: 행정안전부(15139210)")
    if sub.get("stations"):
        L.append(f"- [서울 지하철 혼잡도]({B.SITE}/subway/): 서울교통공사 1~8호선 {B.comma(len({s['name'] for s in sub['stations']}))}개 역 30분 단위 혼잡도(평일·토요일·일요일). 출처: 서울교통공사(15071311)")
    L.append(f"- [경기 31개 시·군 한눈에 비교]({B.SITE}/compare/): 착한가격업소·도서관·달빛어린이병원·공영주차장·매매 중위가·미세먼지·약국·무인민원발급기·어린이놀이시설·축제를 31개 시·군 한 표에서 비교.")
    L.append("")
    return L
