# -*- coding: utf-8 -*-
"""퀵툴즈 로컬 (quicktool.kr/local) 사이트 설정.

시·군을 추가하려면 CITIES에 항목을 하나 더 넣고, data.gg.go.kr의
「지역화폐 가맹점 현황」 파일을 받아 `python3 scripts/build.py --csv <파일>`을
다시 돌리면 됩니다. (CSV 시군명 = name 값)
"""

SITE = "https://quicktool.kr/local"
HOST = "https://quicktool.kr"
BRAND = "퀵툴즈 로컬"
BRAND_EN = "QuickTools Local"
SITE_DESC = "경기도 31개 시·군 지역화폐 혜택과 사용 안내, 생활 정보를 정리한 지역 정보 사이트"
EMAIL = "longsnake.kr@gmail.com"
MAIN_SITE = "https://quicktool.kr/"
MAIN_SITE_NAME = "퀵툴즈"

# 공공데이터 출처
DATA_SOURCE = {
    "title": "지역화폐 가맹점 현황",
    "provider": "경기도 (경기데이터드림, 제공 부서 지역금융과)",
    "page_url": "https://data.gg.go.kr/portal/data/service/selectServicePage.do"
                "?infId=3NPA52LBMO36CQEQ1GMY28894927&infSeq=1",
    "dataset_id": "3NPA52LBMO36CQEQ1GMY28894927",
    "file": "지역화폐 가맹점 현황_26년1분기.zip",
    "csv": "지역화폐 가맹점 현황_20260519.csv",
    "data_date": "2026-03-31",        # CSV의 데이터기준일자
    "page_updated": "2026-12-02",     # 경기데이터드림 최종 수정일자
    "license": "상업적이용허용 및 콘텐츠변경허용",
    "note": "휴업(02)·폐업(03) 업소와 휴폐업 상태가 비어 있는 업소는 뺐습니다. "
            "계속사업자(01)로 확인된 가맹점만 실었습니다.",
}

BUILD_DATE = "2027-01-02"             # 사이트 빌드·확인일 (KST)

# 사이트맵·RSS 공통 기준 시각 (KST)
BUILD_DT = "2026-12-29T12:20:00+09:00"

# 소식 전용 '경기도 공통' 가상 지역. CITIES(31개 시·군)에는 넣지 않고
# /gyeonggi/news/ 목록·/{id}/ 상세와 소식 허브 칩에만 사용한다.
NEWS_EXTRA_CITIES = {
    "gyeonggi": {
        "slug": "gyeonggi",
        "name": "경기도",
        "short": "경기도",
        "currency": "경기지역화폐",
        "currency_alt": "경기지역화폐",
        "_extra_news": True,
    },
}

CITIES = [
    {
        "slug": "guri",
        "name": "구리시",
        "short": "구리",
        "currency": "구리사랑카드",
        "currency_alt": "구리사랑상품권",
        "center": [37.5943, 127.1296],
        "zoom": 12,
        "intro": "구리사랑카드는 구리시가 발행하는 카드형 지역화폐(구리사랑상품권)입니다. "
                 "구리시 안의 가맹점에서 현금처럼 결제할 수 있고, 충전할 때 인센티브와 소득공제 혜택이 붙습니다.",
        "benefits": [
            ("충전 인센티브", "상시 8% (월 50만 원 충전 한도, 최대 4만 원) · 특별 10% (월 70만 원 한도, 최대 7만 원). "
                             "특별 인센티브는 가정의 달·추석 등에 운영되며 예산이 소진되면 일찍 끝날 수 있습니다."),
            ("소득공제", "30%. 카드를 쓰기 전에 경기지역화폐 앱에서 소득공제를 신청해야 하며, 신청 전 결제분은 소급 적용되지 않습니다."),
            ("카드", "연회비 없음 · 유효기간 5년 · 재발급 시 3,000원."),
            ("신청 대상", "본인 명의 은행 계좌가 있는 만 14세 이상이면 누구나(거주 지역 관계없음). "
                        "경기지역화폐 앱에서 카드를 신청하거나 구리시 안 금융기관을 방문하면 됩니다."),
        ],
        "limits": [
            "백화점, 대형마트, 기업형 슈퍼마켓(SSM), 프랜차이즈 직영점, 유흥·사행업소 등은 사용할 수 없습니다.",
            "구리시 밖에서는 결제되지 않습니다.",
            "가맹점 등록 기준은 연매출 15억 원 이하 소상공인입니다(2026-03-09부터 적용). "
            "전통시장·골목형 상점가 안 사업자는 연매출 30억 원까지 등록할 수 있습니다.",
        ],
        "contacts": [
            ("구리시 일자리경제과 소상공인지원팀", "031-550-2275, 2446"),
            ("경기지역화폐 고객센터", "1899-7997"),
        ],
        "links": [
            ("구리시청 구리사랑카드 안내", "https://www.guri.go.kr/www/contents.do?key=615"),
            ("경기지역화폐 가맹점 찾기", "https://www.gmoney.or.kr/base/gmoney/map/list?menuLevel=2&menuNo=4"),
        ],
        "official_updated": "2026-07-20",
        "culture_links": [
            ("구리문화재단 (구리아트홀)", "https://www.guriart.or.kr/"),
            ("구리시립도서관", "https://www.gurilib.go.kr/"),
        ],
        "gift_page_note": "",
    },
    {
        "slug": "namyangju",
        "name": "남양주시",
        "short": "남양주",
        "currency": "남양주사랑상품권",
        "currency_alt": "Thank You Pay-N",
        "center": [37.6360, 127.2165],
        "zoom": 11,
        "intro": "남양주사랑상품권(Thank You Pay-N)은 남양주시가 발행하는 충전식 카드형 지역화폐입니다. "
                 "남양주시 안 가맹점에서 결제할 수 있고, 충전할 때 10% 인센티브와 소득공제 혜택이 있습니다.",
        "benefits": [
            ("충전 인센티브", "상시 10% (월 30만 원 충전 한도) · 설·추석 명절에는 월 50만 원 한도. "
                             "인센티브 예산이 소진되면 일찍 끝날 수 있습니다."),
            ("소득공제", "30%. 경기지역화폐 앱에서 충전계좌를 연결하면 자동 신청됩니다."),
            ("보유 한도", "최대 200만 원(경기지역화폐 앱에서 충전계좌를 연결한 경우). "
                         "관내 공영주차장 요금 50% 감면 혜택도 있습니다."),
            ("신청 대상", "만 14세 이상이면 누구나(거주 지역 관계없음). 경기지역화폐 앱 또는 관내 농·축협 9곳에서 카드를 만들 수 있습니다. "
                        "유효기간은 5년입니다."),
        ],
        "limits": [
            "대형마트, 기업형 슈퍼마켓(SSM), 연매출 12억 원 초과 점포, 유흥·사행업소, 온라인 거래, "
            "본사 직영 프랜차이즈점(스타벅스·맥도날드 등)에서는 사용할 수 없습니다.",
            "남양주시 밖에서는 결제되지 않습니다.",
            "가맹점 등록 기준은 연매출 12억 원 이하 소상공인(상시 근로자 5인 미만)입니다.",
            "가맹점이 3%·5%·10% 할인을 직접 정하는 '특별할인가맹점'이 있습니다. 이곳에서는 인센티브 10%와 매장 할인이 함께 붙어 체감 혜택이 13~20%가 됩니다.",
        ],
        "contacts": [
            ("남양주시 지역경제과 소비자경제팀", "031-590-8731, 8623"),
            ("남양주사랑상품권 가맹점 등록 문의", "031-590-2289"),
            ("경기지역화폐 고객센터(코나아이)", "1899-7997"),
        ],
        "links": [
            ("남양주시청 남양주사랑상품권 소개", "https://www.nyj.go.kr/www/contents.do?key=2961"),
            ("남양주시청 가맹점 등록 신청", "https://www.nyj.go.kr/www/contents.do?key=2962"),
            ("남양주시청 특별할인가맹점 안내", "https://www.nyj.go.kr/www/contents.do?key=2965"),
            ("경기지역화폐 가맹점 찾기", "https://www.gmoney.or.kr/base/gmoney/map/list?menuLevel=2&menuNo=4"),
        ],
        "official_updated": "2026-03-05",
        "culture_links": [
            ("남양주문화재단", "https://www.nyjcf.or.kr/"),
            ("남양주시도서관", "https://lib.nyj.go.kr/"),
            ("실학박물관", "https://silhak.ggcf.kr/"),
        ],
        "gift_page_note": "",
    },
    {
        "slug": "hanam",
        "name": "하남시",
        "short": "하남",
        "currency": "하머니",
        "currency_alt": "하남 지역화폐",
        "center": [37.5393, 127.2148],
        "zoom": 12,
        "intro": "하머니는 하남시가 발행하는 충전식 카드형 지역화폐입니다. "
                 "하남시 안 가맹점에서 결제할 수 있고, 충전할 때 할인(인센티브)과 소득공제 혜택이 있습니다.",
        "benefits": [
            ("충전 할인", "6~10% 할인(인센티브). 달마다 할인율과 예산이 달라지므로 충전 전에 시 홈페이지 '하머니 알림판'이나 경기지역화폐 앱 공지를 확인하세요."),
            ("소득공제", "30%. 앱 또는 고객센터(1899-7997)에서 신청합니다."),
            ("카드", "연회비 없음 · 잔액 보유 한도 최대 200만 원."),
            ("신청 대상", "만 14세 이상이면 누구나. 경기지역화폐 앱에서 신청하거나 관내 농협·새마을금고·신협 등 35개 영업점에서 현금으로 살 수 있습니다."),
        ],
        "limits": [
            "연매출 30억 원 초과 가맹점, 유흥·사행업소, 귀금속, 상품권 판매업 등에서는 사용할 수 없습니다.",
            "하남시 밖에서는 결제되지 않습니다.",
            "가맹점 등록 기준은 연매출 30억 원까지입니다(소유주 단위 합산).",
        ],
        "contacts": [
            ("하남시 지역경제과 상권지원팀", "031-790-6197, 6034"),
            ("경기지역화폐 콜센터", "1899-7997"),
        ],
        "links": [
            ("하남시청 하머니 소개", "https://www.hanam.go.kr/www/contents.do?key=3781"),
            ("하남시청 하머니 사용처", "https://www.hanam.go.kr/www/contents.do?key=12436"),
            ("하남시청 하머니 알림판", "https://www.hanam.go.kr/www/contents.do?key=3782"),
            ("경기지역화폐 가맹점 찾기", "https://www.gmoney.or.kr/base/gmoney/map/list?menuLevel=2&menuNo=4"),
        ],
        "official_updated": "2026-11-24",
        "culture_links": [
            ("하남문화재단 (하남문화예술회관)", "https://www.hnart.or.kr/"),
            ("하남시청 문화행사", "https://www.hanam.go.kr/sosik/selectClturEventWebList.do?key=10059&pageIndex=1&pageUnit=10&searchCnd=all"),
        ],
        "gift_page_note": "하남시 공지에 따르면 2026년 12월 충전 할인은 예산이 다 되어 종료되었고(12-07 공지), "
                          "2027년 1월 할인 안내가 12-23에 올라왔습니다. 달마다 할인율이 달라지니 충전 전에 확인하세요.",
    },
]

# ── 경기 31개 시·군 (2026-12-24 확장) ───────────────────────────────────────
# 시·군 지역화폐 공식 명칭·운영 형태는 경기지역화폐 포털(gmoney.or.kr)의
# 「경기지역화폐란?」 시군별 현황과 각 시청 안내를 대조해 확인했다.
# 인센티브율·월 한도·문의처는 경기지역화폐 포털 「인센티브 현황」(2026년 12월)을
# 2026-12-24에 확인한 값이다. 달마다·예산에 따라 바뀐다.
GMONE_CITY_MAP = "https://www.gmoney.or.kr/base/gmoney/map/list?menuLevel=2&menuNo=4"
GMONE_INCENTIVE = "https://gmoney.or.kr/base/gmoney/insentive/index?menuLevel=2&menuNo=72"
GMONE_INCENTIVE_NAME = "경기지역화폐 인센티브 현황 (2026년 12월)"
INCENTIVE_CHECKED = "2026-12-24"

# 권역 구분: 행정 구역이 아니라 지도를 펼쳐 볼 때 찾기 쉽게 묶은 참고 구분이다.
REGIONS = [
    {"slug": "dongbuk", "name": "동북부",
     "desc": "구리·남양주·하남·의정부·양주·포천·동두천·가평·연천",
     "slugs": ["guri", "namyangju", "hanam", "uijeongbu", "yangju", "pocheon", "dongducheon", "gapyeong", "yeoncheon"]},
    {"slug": "seobuk", "name": "서북부", "desc": "고양·파주·김포",
     "slugs": ["goyang", "paju", "gimpo"]},
    {"slug": "seonam", "name": "서남부", "desc": "부천·광명·시흥·안산·화성",
     "slugs": ["bucheon", "gwangmyeong", "siheung", "ansan", "hwaseong"]},
    {"slug": "jungbu", "name": "중부", "desc": "수원·성남·안양·과천·의왕·군포",
     "slugs": ["suwon", "seongnam", "anyang", "gwacheon", "uiwang", "gunpo"]},
    {"slug": "namdong", "name": "남동부", "desc": "용인·광주·이천·여주·양평",
     "slugs": ["yongin", "gwangju", "icheon", "yeoju", "yangpyeong"]},
    {"slug": "nambu", "name": "남부", "desc": "평택·오산·안성",
     "slugs": ["pyeongtaek", "osan", "anseong"]},
]

_DEFAULT_RULE = "연매출 30억 원 이하 소상공인(경기지역화폐 안내 기준, 시·군별 기준은 시청 공식 안내 확인)"

# (slug, name, short, currency, currency_alt, (lat, lng), zoom,
#  rate(%), limit(원), max(원), method, phone, city_hall_url, types, app, note, register_rule)
# center 좌표는 경기데이터드림 CSV의 계속사업자 좌표 중앙값으로 계산했다.
_EXTRA_CITY_ROWS = [
    ("suwon", "수원시", "수원", "수원페이", "경기지역화폐 카드형", (37.2732, 127.0193), 11,
     10, 500000, 50000, "추가형", "031-5191-3893",
     "https://www.suwon.go.kr/sw-www/deptHome/dep_eco/eco11/eco11_01.jsp",
     "카드형(정책·일반)", "default", "수원시 제8회 새빛세일페스타 2026/12/04~2026/12/10", None),
    ("yongin", "용인시", "용인", "용인와이페이", "용인 지역화폐", (37.2778, 127.1201), 11,
     10, 300000, 30000, "추가형", "031-6193-3529",
     "https://www.yongin.go.kr/home/www/www08/www08_03/www08_03_07.jsp",
     "카드형(정책·일반)", "default", None, None),
    ("seongnam", "성남시", "성남", "성남사랑상품권", "성남사랑카드", (37.4135, 127.1268), 11,
     8, 300000, 24000, "할인형", "031-729-2593", "https://www.seongnam.go.kr/ec010200",
     "카드형(정책)·모바일형(정책·일반)·지류형(정책·일반)", "chak",
     "모바일 할인 판매는 2026-12-02 07:00, 지류는 2026-12-01 09:00 시작", None),
    ("bucheon", "부천시", "부천", "부천페이", "부천 지역화폐", (37.4955, 126.7810), 12,
     10, 300000, 30000, "추가형", "032-625-2729",
     "https://www.bucheon.go.kr/site/homepage/menu/viewMenu?menuid=148006004013001",
     "카드형(정책·일반)", "default", None, None),
    ("ansan", "안산시", "안산", "안산화폐 다온", "다온", (37.3134, 126.8365), 11,
     10, 300000, 30000, "추가형", "031-481-2921",
     "https://www.ansan.go.kr/www/common/cntnts/selectContents.do?cntnts_id=C0001274",
     "카드형(정책·일반)·지류형(정책·일반)", "ansan", None,
     "연매출 12억 원 이하 소상공인(병원·약국은 30억 원 이하, 안산시 제한업종 별도)"),
    ("hwaseong", "화성시", "화성", "희망화성지역화폐", "화성페이", (37.2022, 127.0388), 10,
     10, 500000, 50000, "추가형", "031-5189-3519",
     "https://www.hscity.go.kr/www/information/ntcnInfo/hhcLocal/localInfo.jsp",
     "카드형(정책·일반)", "default",
     "코리요 그랜드 페스티벌(2026) 10% 캐시백 2026/12/01~2026/12/31",
     "연매출 12억 원 이하 소상공인(병원·약국은 30억 원 이하)"),
    ("anyang", "안양시", "안양", "안양사랑상품권", "안양사랑페이", (37.3961, 126.9500), 12,
     8, 200000, 16000, "추가형", "031-8045-2955",
     "https://www.anyang.go.kr/main/contents.do?key=367",
     "카드형(정책·일반)·지류형(일반)", "default", None, None),
    ("pyeongtaek", "평택시", "평택", "평택사랑상품권", "평택 지역화폐", (37.0039, 127.0640), 11,
     8, 500000, 40000, "추가형", "031-8024-3542",
     "https://www.pyeongtaek.go.kr/depart/contents.do?mid=1305010000",
     "카드형(정책)·지류형(정책·일반)", "default", None, None),
    ("siheung", "시흥시", "시흥", "시흥화폐 시루", "시루", (37.3773, 126.7840), 11,
     8, 200000, 16000, "할인형", "031-310-3547", "https://www.si-ru.kr/",
     "모바일형(정책·일반)·지류형(정책·일반)", "chak", None, None),
    ("gimpo", "김포시", "김포", "김포페이", "김포 지역화폐", (37.6426, 126.6728), 11,
     8, 200000, 16000, "할인형", "031-980-2892",
     "https://www.gimpo.go.kr/portal/contents.do?key=1281",
     "카드형(정책·일반)·모바일형(정책·일반)", "gimpo", None, None),
    ("gwangmyeong", "광명시", "광명", "광명사랑화폐", "광명페이", (37.4672, 126.8696), 12,
     10, 300000, 30000, "추가형", "02-2680-6326",
     "https://www.gm.go.kr/pt/partInfo/re/gmPay/gmPay1.jsp",
     "카드형(정책·일반)", "default", None, None),
    ("gwangju", "광주시", "광주", "광주사랑카드", "광주 지역화폐", (37.3925, 127.2548), 11,
     10, 500000, 50000, "추가형", "031-760-4733",
     "https://www.gjcity.go.kr/depart/contents.do?mId=0106010000",
     "카드형(정책·일반)", "default", None, None),
    ("gunpo", "군포시", "군포", "군포애머니", "군포愛머니", (37.3589, 126.9376), 12,
     8, 400000, 32000, "추가형", "031-390-0267",
     "https://www.gunpo.go.kr/www/contents.do?key=1005979",
     "카드형(정책·일반)", "default", None, None),
    ("icheon", "이천시", "이천", "이천사랑지역화폐", "이천 지역화폐", (37.2794, 127.4480), 10,
     10, 1000000, 100000, "추가형", "031-644-4178",
     "https://www.icheon.go.kr/biz/contents.do?mid=0300000000",
     "카드형(정책·일반)", "default", None, None),
    ("osan", "오산시", "오산", "오산화폐 오색전", "오색전", (37.1524, 127.0683), 12,
     8, 500000, 40000, "추가형", "031-8036-7558",
     "https://www.osan.go.kr/money/front/main.do",
     "카드형(정책·일반)", "default", None, None),
    ("anseong", "안성시", "안성", "안성사랑카드", "안성 지역화폐", (37.0080, 127.2599), 10,
     10, 2000000, 200000, "추가형", "031-678-2435",
     "https://www.anseong.go.kr/depart/contents.do?mId=0108000000",
     "카드형(정책·일반)", "default", None, None),
    ("uiwang", "의왕시", "의왕", "의왕사랑상품권", "의왕 지역화폐", (37.3698, 126.9740), 12,
     8, 300000, 24000, "할인형", "031-345-2354",
     "https://www.uiwang.go.kr/UWKORECO0801",
     "카드형(정책·일반)·지류형(일반)", "default", None, None),
    ("yeoju", "여주시", "여주", "여주사랑카드", "여주 지역화폐", (37.2955, 127.6354), 11,
     8, 1000000, 80000, "추가형", "031-887-2274",
     "https://www.yeoju.go.kr/www/selectBbsNttList.do?bbsNo=71&key=1974",
     "카드형(정책·일반)", "default", None, None),
    ("yangpyeong", "양평군", "양평", "양평통보", "양평 지역화폐", (37.4923, 127.4940), 10,
     8, 500000, 40000, "추가형", "031-770-2636",
     "https://www.yp21.go.kr/www/contents.do?key=1506",
     "카드형(정책·일반)", "default", None, None),
    ("gwacheon", "과천시", "과천", "과천화폐 과천토리", "과천토리", (37.4273, 126.9925), 12,
     8, 400000, 32000, "추가형", "02-3677-2445",
     "https://www.gccity.go.kr/dept/contents.do?mId=0104010100",
     "카드형(정책·일반)·지류형(일반)", "default", None, None),
    ("goyang", "고양시", "고양", "고양페이", "고양페이카드", (37.6615, 126.7909), 11,
     8, 400000, 32000, "추가형", "031-8075-3728",
     "https://www.goyang.go.kr/www/www03/www03_4/www03_4_12/www03_4_12_tab1.jsp",
     "카드형(정책·일반)", "default",
     "고양시는 2026년 12월 한 달만 인센티브 지급 한도를 월 40만 원으로 확대했다고 밝혔습니다(고양시 시정회의 보도, 2026-12-02)",
     "연매출 12억 원 이하 소상공인(고양시 보도 기준)"),
    ("uijeongbu", "의정부시", "의정부", "의정부사랑카드", "의정부 지역화폐", (37.7406, 127.0512), 12,
     10, 300000, 30000, "추가형", "031-828-2853",
     "https://www.ui4u.go.kr/depart/contents.do?mId=0408000000",
     "카드형(정책·일반)", "default",
     "2026년 의정부 소비자의 날 5% 캐시백 2026/12/01~2026/12/05", None),
    ("paju", "파주시", "파주", "파주페이", "파주Pay", (37.7452, 126.7635), 11,
     10, 500000, 50000, "추가형", "031-940-4522",
     "https://www.paju.go.kr/www/www_02/industry/industry_01/industry_01_06.jsp",
     "카드형(정책·일반)", "default",
     "2026년 전통시장 5% 캐시백 2026/12/01~2026/12/31", None),
    ("yangju", "양주시", "양주", "양주사랑카드", "양주사랑상품권", (37.8190, 127.0678), 11,
     8, 200000, 16000, "추가형", "031-8082-6033",
     "https://www.yangju.go.kr/www/contents.do?key=2643",
     "카드형(정책·일반)", "default", None, None),
    ("pocheon", "포천시", "포천", "포천사랑상품권", "포천 지역화폐", (37.8849, 127.1983), 10,
     10, 800000, 80000, "추가형", "031-538-3200",
     "https://www.pocheon.go.kr/www/contents.do?key=3881",
     "카드형(정책)·지류형(일반)", "default",
     "2026년 12월 포천시 소비지원금 10% 캐시백 리워드 2026/12/01~2026/12/31", None),
    ("dongducheon", "동두천시", "동두천", "동두천사랑카드", "동두천 지역화폐", (37.8996, 127.0542), 12,
     8, 1000000, 80000, "추가형", "031-860-2319",
     "https://www.ddc.go.kr/ddc/selectBbsNttView.do?key=104&bbsNo=24&nttNo=93422",
     "카드형(정책·일반)", "default", None, None),
    ("gapyeong", "가평군", "가평", "가평GP페이", "가평사랑상품권", (37.8164, 127.4867), 11,
     12, 1000000, 120000, "추가형", "031-580-2953",
     "https://www.gp.go.kr/portal/selectBbsNttList.do?bbsNo=528&key=2141",
     "카드형(정책·일반)", "default",
     "가평군은 2026년 3월부터 연말까지 충전 혜택을 12%로 상향했습니다(연합뉴스 2026-02-25)", None),
    ("yeoncheon", "연천군", "연천", "연천사랑상품권", "연천 지역화폐", (38.0278, 127.0690), 11,
     12, 2000000, 240000, "추가형", "031-839-2384",
     "https://www.yeoncheon.go.kr/www/contents.do?key=3517",
     "카드형(정책·일반)", "default",
     "2026 연천군 통큰세일 2026/12/04~2026/12/10", None),
]

_APP_TEXT = {
    "default": "경기지역화폐 앱에서 카드를 신청하고 충전합니다.",
    "chak": "모바일 상품권은 지역상품권 chak 앱에서 구매·충전합니다.",
    "gimpo": "김포페이 전용 앱에서 신청·충전합니다.",
    "ansan": "경기지역화폐 앱에서 카드를 신청하고 충전합니다. 지류형은 안산시 안내 기준 2023-01-01부터 신규 발행이 중단됐습니다.",
}


def _iga(name):
    """받침에 맞는 주격 조사(군 → 이, 그 밖의 시 → 가)."""
    return "이" if name.endswith("군") else "가"


for _row in _EXTRA_CITY_ROWS:
    (slug, name, short, currency, alt, center, zoom, rate, limit, mx, method,
     phone, link, types, app, note, rule) = _row
    _rule = rule or _DEFAULT_RULE
    _app = _APP_TEXT[app]
    if app == "chak" and slug == "seongnam":
        _app = "모바일 상품권은 지역상품권 chak 앱에서 사고, 카드는 경기지역화폐 앱과 NH농협은행 등에서 신청합니다."
    _benefits = [
        ("충전 할인" if method == "할인형" else "충전 인센티브",
         f"2026년 12월 기준 {rate:g}% · 월 {limit:,}원 한도(최대 {mx:,}원). "
         + ("상품권을 할인된 가격에 사는 할인형입니다. " if method == "할인형"
            else "충전한 금액에 비율만큼 인센티브가 더해지는 추가형입니다. ")
         + "예산이 소진되면 조기에 끝날 수 있습니다."),
    ]
    if note:
        _benefits.append(("2026년 12월 추가 혜택", note + "."))
    if "카드" in types:
        _benefits.append(("소득공제", "카드형으로 결제한 금액은 연말정산 소득공제 30%를 받을 수 있습니다. 신청 방법과 적용 시점은 앱·시청 공식 안내를 확인하세요."))
    else:
        _benefits.append(("소득공제", "모바일형·지류형은 카드형과 소득공제 적용 방식이 다를 수 있으니 시청 공식 안내를 확인하세요."))
    _benefits.append(("운영 형태", types + ". " + _app))
    _benefits.append(("신청 대상", "만 14세 이상이면 누구나 신청할 수 있습니다(거주 지역 관계없음). " + _app))
    CITIES.append({
        "slug": slug,
        "name": name,
        "short": short,
        "currency": currency,
        "currency_alt": alt,
        "center": list(center),
        "zoom": zoom,
        "intro": (f"{currency}는 {name}{_iga(name)} 발행하는 지역화폐입니다. "
                  f"{name} 안의 가맹점에서 현금처럼 결제할 수 있고, 충전(구매)할 때 "
                  "인센티브(할인)와 소득공제 혜택이 있습니다."),
        "benefits": _benefits,
        "limits": [
            "백화점, 대형마트, 기업형 슈퍼마켓(SSM), 프랜차이즈 직영점, 유흥·사행업소 등에서는 사용할 수 없습니다.",
            f"{short} 밖에서는 결제되지 않습니다.",
            f"가맹점 등록 기준은 {_rule}.",
        ],
        "contacts": [
            (f"{name} 지역화폐 문의처", phone),
            ("경기지역화폐 고객센터", "1899-7997"),
        ],
        "links": [
            (f"{name}청 {currency} 안내", link),
            ("경기지역화폐 가맹점 찾기", GMONE_CITY_MAP),
            ("경기지역화폐 인센티브 현황", GMONE_INCENTIVE),
        ],
        "official_updated": BUILD_DATE,
        "culture_links": [],
        "gift_page_note": "",
        "_extra": {"rate": float(rate), "limit": limit, "max": mx, "method": method,
                   "phone": phone, "link": link, "note": note, "rule": _rule},
    })

CITY_BY_SLUG = {c["slug"]: c for c in CITIES}
CITY_REGION = {slug: r["slug"] for r in REGIONS for slug in r["slugs"]}

# 2027-01-01 수원페이 개편(수원시 보도자료 2026-12-28)을 수원시 안내에 먼저 반영
_SUWON = CITY_BY_SLUG["suwon"]
_SUWON["benefits"] = [
    ("충전 인센티브", "2027년 1월 1일부터 10% · 월 30만 원 한도(최대 3만 원), 연중 유지. "
                    "매월 30만 원을 충전하면 연 36만 원의 인센티브를 받습니다. 예산이 소진되면 조기에 끝날 수 있습니다."),
    ("특별 소비촉진 기간 캐시백", "2월(설)·5월(가정의 달)·9월(추석)·11월(소비촉진기)에는 결제액의 10%를 "
                              "캐시백으로 돌려줍니다. 이 기간에 30만 원을 충전해 전액 결제하면 인센티브 3만 원과 "
                              "캐시백 3만 원을 합쳐 최대 6만 원의 혜택을 받을 수 있습니다."),
] + [b for b in _SUWON["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027-01-01 가평GP페이 인센티브 인상(가평군 보도자료 2026-12-30)을 가평군 안내에 먼저 반영
_GAPYEONG = CITY_BY_SLUG["gapyeong"]
_GAPYEONG["benefits"] = [
    ("충전 인센티브", "2027년 1월 1일 충전분부터 13% · 월 60만 원 한도(최대 7만 8,000원)로 인상. "
                    "60만 원을 충전하면 인센티브 7만 8,000원이 더해져 67만 8,000원을 사용할 수 있습니다. "
                    "예산이 소진되면 조기에 끝날 수 있습니다."),
    ("명절·축제 캐시백", "설·추석 명절과 코리아그랜드페스티벌 기간에는 월 충전 한도가 100만 원으로 확대되고 "
                       "본인 충전금으로 결제한 금액의 5%를 캐시백(최대 5만 원)으로 돌려줍니다. "
                       "100만 원을 충전해 전액 결제하면 인센티브 13만 원과 캐시백 5만 원으로 최대 18% 혜택입니다."),
] + [b for b in _GAPYEONG["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027-01-01 양평통보 인센티브 인상(경강일보·중도일보 2026-12-31)
_YANGPYEONG = CITY_BY_SLUG["yangpyeong"]
_YANGPYEONG["benefits"] = [
    ("충전 인센티브", "2027년 1월 1일~12월 31일 11% · 월 30만 원 한도(최대 3만 3,000원)로 인상. "
                    "2026년에는 8%가 적용됐습니다. 예산이 소진되면 조기에 끝날 수 있습니다."),
] + [b for b in _YANGPYEONG["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027년 김포페이 개편(김포시 보도자료 2026-12-31)
_GIMPO = CITY_BY_SLUG["gimpo"]
_GIMPO["benefits"] = [
    ("충전 할인", "2027년 1월부터 평월 8% · 명절 15% 할인, 월 50만 원 한도(평월 최대 4만 원, 명절 최대 7만 5,000원). "
               "2026년에는 평월 8%·명절 10%, 월 20만 원 한도였습니다. 예산이 소진되면 조기에 끝날 수 있습니다."),
    ("보유 한도·충전", "충전금 보유 한도는 200만 원에서 100만 원으로 줄고 자동충전(충전예약) 기능은 폐지됩니다. "
                    "보유잔액이 100만 원을 넘으면 100만 원 이하로 줄 때까지 추가 충전이 제한됩니다."),
    ("가맹점 기준", "가맹점 등록 기준이 연매출 12억 원 이하에서 15억 원 이하로 완화되고, 가맹점에는 통일된 신규 스티커가 배부됩니다."),
] + [b for b in _GIMPO["benefits"] if b[0] not in ("충전 할인", "2026년 12월 추가 혜택")]

# 2027년 광명사랑화폐 10% 유지·발행 확대(뉴시스 2026-12-31)
_GWANGMYEONG = CITY_BY_SLUG["gwangmyeong"]
_GWANGMYEONG["benefits"] = [
    ("충전 인센티브", "2027년 1월 10% · 월 50만 원 한도(최대 5만 원). 1월 1~3일은 충전이 중단되고 "
                    "1월 4일 0시부터 충전과 인센티브 지급이 재개됩니다. 예산이 소진되면 조기에 끝날 수 있습니다."),
    ("캐시백·발행 규모", "2027년 발행 규모를 2,500억 원으로 확대하고, 명절·가정의 달 등에는 특별 캐시백을 지급합니다. "
                      "착한가격업소 캐시백도 이어갑니다. 2027년 1월부터 1인당 보유 한도는 150만 원입니다."),
] + [b for b in _GWANGMYEONG["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027년 안산화폐 다온 10% 유지(뉴스다컴·브릿지경제 2026-12-31)
_ANSAN = CITY_BY_SLUG["ansan"]
_ANSAN["benefits"] = [
    ("충전 인센티브", "2027년에도 10% · 월 30만 원 한도(최대 3만 원) 유지. 2027년 충전은 1월 4일 0시부터 시작합니다. "
                    "예산이 소진되면 조기에 끝날 수 있습니다."),
    ("2027년 제도 변경", "1월 4일부터 카드 재발급 비용 3,000원은 사용자가 부담합니다. 대규모점포(대형마트·쇼핑센터·백화점) "
                       "내 입점 개별 점포도 매출 기준(일반 업종 연 12억 원 미만, 도소매·병원·약국·학원 등 연 30억 원 미만)을 "
                       "충족하면 가맹점 등록이 가능해집니다."),
] + [b for b in _ANSAN["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027-01-06 부천페이 결제 캐시백 전환(부천시 새소식 2026-12-30·머니투데이 2026-12-31)
_BUCHEON = CITY_BY_SLUG["bucheon"]
_BUCHEON["benefits"] = [
    ("결제 캐시백(2027년 1월 6일~)", "2027년 1월 6일 오전 9시부터 충전 인센티브 대신 결제 후캐시백 방식으로 바뀝니다. "
                                   "1월·3~6월은 월 결제액 30만 원까지 10%(최대 3만 원), 설 명절이 있는 2월은 월 50만 원까지 13%(최대 6만 5,000원) 적립됩니다."),
    ("전환 일정", "충전은 2026년 12월 28일 0시부터 2027년 1월 6일 오전 9시까지, 결제 취소·환불은 2027년 1월 4일 오전 9시부터 "
               "6일 오전 9시까지 중단됩니다. 기존 충전금과 인센티브 잔액은 '전환캐시'로 옮겨집니다."),
] + [b for b in _BUCHEON["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027-01-01 시흥화폐 시루 개편(시흥시 2026-12-16 발표·시흥신문·노컷뉴스)
_SIHEUNG = CITY_BY_SLUG["siheung"]
_SIHEUNG["benefits"] = [
    ("할인 혜택(2027년 1월 1일~)", "평시 8% · 월 20만 원 한도(최대 1만 6,000원). 2026년에는 8% · 월 30만 원(최대 2만 4,000원)이었습니다. "
                              "설·추석이 포함된 달에는 기존처럼 월 30만 원까지 구매할 수 있습니다. 예산이 소진되면 조기에 끝날 수 있습니다."),
    ("충전·선물 한도", "모바일 시루 충전 시작 시각이 매월 1일 오전 0시 30분에서 오전 9시로 바뀝니다(토요일·공휴일 포함). "
                  "모바일 시루 이용자 간 월 선물 한도는 20만 원에서 10만 원으로 줄어듭니다. 지류 시루는 은행 영업일 기준 매월 1일 오전 9시 판매입니다."),
    ("발행 규모", "월 발행 규모는 평시 100억 원, 설·추석이 포함된 달에는 200억 원으로 확대됩니다(2026년 하반기 70억 원)."),
] + [b for b in _SIHEUNG["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027-01-01 파주페이 월 충전한도 조정(파주시 새소식 2026-12-15)
_PAJU = CITY_BY_SLUG["paju"]
_PAJU["benefits"] = [
    ("충전 혜택(2027년 1월 1일~)", "혜택률 10% 유지 · 평달 월 50만 원 한도(최대 5만 원), 명절·가정의 달(2·5·9월)은 월 70만 원 한도(최대 7만 원). "
                              "2026년에는 평달 70만 원, 명절·가정의 달 100만 원이었습니다. 1인 보유 한도 200만 원은 그대로입니다. 예산이 소진되면 조기에 끝날 수 있습니다."),
] + [b for b in _PAJU["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027년 희망화성지역화폐 상시 10% 확대(아시아투데이 2026-12-27)
_HWASEONG = CITY_BY_SLUG["hwaseong"]
_HWASEONG["benefits"] = [
    ("충전 인센티브", "2027년부터 상시 10% · 월 50만 원 한도(최대 5만 원). 2026년에는 7~10%가 적용됐습니다. "
                    "2027년 발행 목표는 1조 원(2026년 7,700억 원)입니다. 예산이 소진되면 조기에 끝날 수 있습니다."),
] + [b for b in _HWASEONG["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027-01-01 안성사랑카드 인센티브 11% 상향(이뉴스투데이·시민일보 2026-12-31)
_ANSEONG = CITY_BY_SLUG["anseong"]
_ANSEONG["benefits"] = [
    ("충전 인센티브", "2027년 1월 1일부터 11% · 월 200만 원 한도(최대 22만 원)로 인상. "
                    "2026년에는 10%가 적용됐습니다. 예산이 소진되면 조기에 끝날 수 있습니다."),
] + [b for b in _ANSEONG["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027-01-01 동두천사랑카드 인센티브 13%(동두천시 공식 블로그 2026-12-30)
_DONGDUCHEON = CITY_BY_SLUG["dongducheon"]
_DONGDUCHEON["benefits"] = [
    ("충전 인센티브", "2027년 1월 1일부터 13% · 월 100만 원 한도(최대 13만 원)로 인상. "
                    "2026년에는 8%가 적용됐습니다. 예산이 소진되면 조기에 끝날 수 있습니다."),
    ("명절 캐시백", "설·추석 명절 기간에는 추가 캐시백 5%가 지급됩니다. 지급 한도·기간은 경기지역화폐 앱 공지를 확인하세요."),
] + [b for b in _DONGDUCHEON["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 2027-01-01 연천사랑상품권 인센티브 13%(경인일보 2026-12-28)
_YEONCHEON = CITY_BY_SLUG["yeoncheon"]
_YEONCHEON["benefits"] = [
    ("충전 인센티브", "2027년 1월 1일부터 13%로 인상. 2026년에는 12%가 적용됐고, 2027년 일반발행 규모는 300억 원입니다. "
                    "월 충전 한도는 경기지역화폐 앱에서 확인하세요. 예산이 소진되면 조기에 끝날 수 있습니다."),
] + [b for b in _YEONCHEON["benefits"] if b[0] not in ("충전 인센티브", "2026년 12월 추가 혜택")]

# 업종 분류 (순서 = 화면 노출 순서)
#   match_keys: CSV '업종명(종목명)'에서 '/' 앞부분을 정리한 값과 정확히 같을 때
#   name_keys : 상호명에 이 단어가 있으면 학원 세부 분류
CATEGORIES = [
    {"slug": "pediatrics", "label": "소아과", "exact": ["소아과"],
     "phrase": "아이 진료를 보는 소아과 의원"},
    {"slug": "internal", "label": "내과", "exact": ["내과"],
     "phrase": "내과 의원"},
    {"slug": "ent", "label": "이비인후과", "exact": ["이비인후과"],
     "phrase": "이비인후과 의원"},
    {"slug": "derm", "label": "피부과", "exact": ["피부과"],
     "phrase": "피부과 의원"},
    {"slug": "ortho", "label": "정형외과", "exact": ["정형외과"],
     "phrase": "정형외과 의원"},
    {"slug": "eye", "label": "안과", "exact": ["안과"],
     "phrase": "안과 의원"},
    {"slug": "dental", "label": "치과", "exact": ["치과"],
     "phrase": "치과 의원"},
    {"slug": "oriental", "label": "한의원", "exact": ["한의원"],
     "phrase": "한의원"},
    {"slug": "pharmacy", "label": "약국", "exact": ["약국"],
     "phrase": "약국"},
    {"slug": "optical", "label": "안경점", "exact": ["안경.광학제품"],
     "phrase": "안경·광학제품 매장"},
    {"slug": "english", "label": "영어학원", "academy": True,
     "name_keys": ["영어", "잉글리시", "잉글리쉬", "잉글", "english", "어학원", "리딩", "파닉스", "스피킹", "토익", "토플", "toeic"],
     "phrase": "영어 학원·교습소"},
    {"slug": "math", "label": "수학학원", "academy": True,
     "name_keys": ["수학", "매쓰", "math", "연산", "시매쓰", "쎈수학", "사고력"],
     "phrase": "수학 학원·교습소"},
    {"slug": "art", "label": "미술학원", "academy": True,
     "name_keys": ["미술", "아트", "화가", "화실", "드로잉", "공예", "도예", "만화", "웹툰"],
     "phrase": "미술 학원·교습소"},
    {"slug": "music", "label": "음악·피아노학원", "academy": True,
     "name_keys": ["음악", "피아노", "바이올린", "첼로", "드럼", "뮤직", "플룻", "성악", "국악", "기타학원"],
     "phrase": "음악·피아노 학원·교습소"},
    {"slug": "taekwondo", "label": "태권도·무술", "academy": True,
     "name_keys": ["태권도", "합기도", "유도", "무술", "주짓수", "킥복싱", "검도", "태권"],
     "phrase": "태권도·무술 도장"},
    {"slug": "academy", "label": "학원·교습소", "academy": True,
     "name_keys": [],
     "phrase": "그 밖의 학원·교습소"},
    {"slug": "books", "label": "서점", "exact": ["서적(출판)"],
     "phrase": "서점·출판 매장"},
    {"slug": "convenience", "label": "편의점", "exact": ["편의점"],
     "phrase": "편의점"},
    {"slug": "mart", "label": "마트·슈퍼", "exact": ["슈퍼마켓.마트"],
     "phrase": "동네 마트·슈퍼마켓"},
    {"slug": "cafe", "label": "카페·베이커리", "exact": ["커피전문점", "제과.제빵"],
     "phrase": "카페·베이커리"},
    {"slug": "hair", "label": "미용실", "exact": ["미용실(두발전문)"],
     "phrase": "미용실"},
    {"slug": "food", "label": "음식점",
     "exact": ["일반음식점", "중식전문점", "일식전문점", "서양식전문점", "치킨전문점",
               "패스트푸드점", "뷔페", "기타음식점", "일반주점"],
     "phrase": "식당·분식·치킨·카페 외 음식점"},
    {"slug": "fitness", "label": "헬스장", "exact": ["헬스클럽"],
     "phrase": "헬스·피트니스 시설"},
    {"slug": "laundry", "label": "세탁소", "exact": ["세탁업"],
     "phrase": "세탁소"},
    {"slug": "flower", "label": "꽃집·화원", "exact": ["화원.화초"],
     "phrase": "꽃집·화원"},
    {"slug": "vet", "label": "동물병원", "exact": ["동물병원"],
     "phrase": "동물병원"},
    {"slug": "stationery", "label": "문구점", "exact": ["문구,사무용품"],
     "phrase": "문구·사무용품점"},
    {"slug": "photo", "label": "사진관", "exact": ["사진관.현상소"],
     "phrase": "사진관·현상소"},
]

# 학원으로 볼 업종명
ACADEMY_EXACT = {"입시학원,보습학원", "외국어학원", "예체능계열학원", "기타교육.교습.학원",
                 "무수도장 등(학원)", "기술.직업훈련학원"}

# ── 행사·공연·전시 (공식 누리집·보도에서 확인한 것만) ────────────────────────────
# type: 공연 / 전시 / 도서관 / 대회
EVENTS = {
    "guri": [
        {
            "type": "공연",
            "title": "국클음악회 — 국악과 클래식이 만나는 음악여행",
            "start": "2026-12-23", "end": "2026-12-29",
            "time": "기간 중 공연 시간은 예매처에서 확인",
            "place": "구리아트홀", "address": "경기도 구리시 아차산로 453",
            "fee": "전석 20,000원 (가족할인 2인 20%, 3인 이상 30%)",
            "age": "전체 관람가",
            "source_name": "문화체육관광부 문화예술공연",
            "source_url": "https://www.mcst.go.kr/site/s_culture/culture/cultureView.jsp?pRo=717&pSeq=76257",
            "verified": "2026-12-24",
        },
        {
            "type": "공연",
            "title": "발레뮤지컬 <미녀와 야수>",
            "start": "2026-12-25", "end": "2026-12-26",
            "time": "금·토 오후 3시 (60분)",
            "place": "구리아트홀 코스모스대극장", "address": "경기도 구리시 아차산로 453",
            "fee": "전석 20,000원",
            "age": "만 4세 이상",
            "source_name": "구리문화재단",
            "source_url": "https://www.guriart.or.kr/",
            "source_name2": "지역공연 ON (한국문화정보원)",
            "source_url2": "https://www.culture.go.kr/localperform/amateur/perform/view.do?menuNo=400013&pblprfrSn=4104",
            "verified": "2026-12-24",
        },
        {
            "type": "전시",
            "title": "이영란의 감성체험 <가루나무모래흙>",
            "start": "2026-12-19", "end": "2027-03-01",
            "time": "10:00 ~ 18:00",
            "place": "구리아트홀 아트갤러리", "address": "경기도 구리시 아차산로 453",
            "fee": "", "age": "",
            "source_name": "구리문화재단",
            "source_url": "https://www.guriart.or.kr/",
            "verified": "2026-12-24",
        },
        {
            "type": "전시",
            "title": "시민참여형 갤러리 이음 — 고광준 초청전 <생명의 숨결, 자연의 노래>",
            "start": "2026-12-23", "end": "2027-01-10",
            "time": "10:00 ~ 18:00",
            "place": "구리문화재단 갤러리 이음", "address": "경기도 구리시 아차산로 453",
            "fee": "무료", "age": "",
            "source_name": "구리문화재단",
            "source_url": "https://www.guriart.or.kr/",
            "verified": "2026-12-24",
        },
        {
            "type": "공연",
            "title": "박창근 장르 2026 — Good to See You [구리]",
            "start": "2026-12-30", "end": "2026-12-31",
            "time": "저녁 7시 (150분)",
            "place": "구리아트홀 코스모스대극장", "address": "경기도 구리시 아차산로 453",
            "fee": "VIP 154,000원 · R 132,000원 · S 110,000원",
            "age": "만 7세 이상",
            "source_name": "구리문화재단",
            "source_url": "https://www.guriart.or.kr/",
            "verified": "2026-12-24",
        },
        {
            "type": "도서관",
            "title": "구리시립도서관 겨울방학 독서교실 (갈매·인창·토평도서관)",
            "start": "2027-01-11", "end": "2027-01-15",
            "time": "운영 1월 11~15일 · 접수: 갈매 12-23~, 인창 12-29~, 토평 12-30~",
            "place": "갈매도서관 · 인창도서관 · 토평도서관", "address": "",
            "fee": "", "age": "초등 3~5학년(도서관별 상이)",
            "note": "인창도서관 '동구릉 탐험대, 조선을 만나다', 토평도서관 '타임슬립! 조선 왕실 대탐험', 갈매도서관 '문해력을 깨우는 오감 독서 체험'. 신청은 구리시립도서관 누리집 '문화행사신청'에서 받습니다.",
            "source_name": "구리시립도서관",
            "source_url": "https://www.gurilib.go.kr/",
            "source_name2": "뉴스미터 (2026-12-23)",
            "source_url2": "https://newsmeter.co.kr/article/1007066",
            "verified": "2026-12-24",
        },
        {
            "type": "공연",
            "title": "2027 구리문화재단 신년음악회 <만남, 새로운 시작>",
            "start": "2027-01-15", "end": "2027-01-15",
            "time": "저녁 7시 30분",
            "place": "구리아트홀", "address": "경기도 구리시 아차산로 453",
            "fee": "", "age": "",
            "note": "구리시민 1+1 할인 (12.22.~1.5.).",
            "source_name": "구리문화재단",
            "source_url": "https://www.guriart.or.kr/",
            "verified": "2026-12-24",
        },
    ],
    "namyangju": [
        {
            "type": "전시",
            "title": "대화가 시작되는 전시_말 걸어도 될까요?展 (엔엔알 nnr)",
            "start": "2026-12-14", "end": "2026-12-27",
            "time": "10:00 ~ 17:30 · 12월 25일(금) 휴관",
            "place": "더나르떼", "address": "경기도 남양주시 조안면 북한강로 881",
            "fee": "무료", "age": "",
            "source_name": "남양주문화재단",
            "source_url": "https://www.nyjcf.or.kr/www/44?action=read&action-value=436&cates=27",
            "verified": "2026-12-24",
        },
        {
            "type": "전시",
            "title": "킴킴+친구들: 생명의 물, 2026 (실학박물관 지역연계 틈새전시)",
            "start": "2026-11-03", "end": "2026-12-31",
            "time": "10:00 ~ 18:00 (입장 마감 17:30) · 월요일 휴관",
            "place": "실학박물관 2층 2·3전시실 사이", "address": "경기도 남양주시 조안면 다산로747번길 16",
            "fee": "무료", "age": "",
            "source_name": "실학박물관",
            "source_url": "https://silhak.ggcf.kr/exhibitions/72",
            "verified": "2026-12-24",
        },
        {
            "type": "전시",
            "title": "책이 있는 일상 — 정약용도서관 기획전시",
            "start": "2026-12-03", "end": "2026-12-31",
            "time": "도서관 운영 시간 중",
            "place": "정약용도서관 1층 어린이자료실", "address": "",
            "fee": "무료", "age": "어린이와 가족",
            "note": "지역 가구디자인 기업 ㈜라이브러리엔과 함께 '도서관에서 집으로, 일상 속 작은 서재'를 주제로 꾸민 전시입니다.",
            "source_name": "남양주시 보도자료 (2026-12-03)",
            "source_url": "https://withnews.co.kr/%eb%82%a8%ec%96%91%ec%a3%bc%ec%8b%9c-%ec%a0%95%ec%95%bd%ec%9a%a9%eb%8f%84%ec%84%9c%ea%b4%80-%ec%a7%80%ec%97%ad%ea%b8%b0%ec%97%85-%e3%88%9c%eb%9d%bc%ec%9d%b4%eb%b8%8c%eb%9f%ac%eb%a6%ac%ec%97%94/",
            "verified": "2026-12-24",
        },
        {
            "type": "공연",
            "title": "2026 <나윤선 크리스마스 재즈콘서트>",
            "start": "2026-12-26", "end": "2026-12-26",
            "time": "오후 5시 (90분)",
            "place": "다산아트홀", "address": "경기도 남양주시 다산중앙로 7",
            "fee": "1층 60,000원 · 2층 40,000원",
            "age": "초등학생 이상",
            "note": "문의: 남양주문화재단 공연전시팀 031-511-6780",
            "source_name": "남양주문화재단",
            "source_url": "https://www.nyjcf.or.kr/www/19?date=20261201&show=all&action=read&action-value=109",
            "verified": "2026-12-24",
        },
        {
            "type": "공연",
            "title": "국악과 재즈, 풍류를 만나다 <송년풍류 送年風流>",
            "start": "2026-12-26", "end": "2026-12-26",
            "time": "저녁 7시 ~ 8시 10분",
            "place": "이석영뉴미디어도서관 1층 계단존", "address": "경기도 남양주시 화도읍 맷돌로 84",
            "fee": "무료", "age": "초등 ~ 성인",
            "note": "국악·재즈 밴드 아트쿠도(ARTKUDO)가 연주자 10명과 함께 10곡을 선보입니다. 사전 신청: 남양주시도서관 누리집 · 문의 031-595-8392",
            "source_name": "이석영뉴미디어도서관",
            "source_url": "https://lib.nyj.go.kr/lsy/index.do",
            "source_name2": "아지뉴스 (2026-12-23)",
            "source_url2": "https://aginews.kr/?p=48668",
            "verified": "2026-12-24",
        },
        {
            "type": "대회",
            "title": "제21회 달마배 스노보드 대회",
            "start": "2026-12-26", "end": "2026-12-26",
            "time": "시간은 주최 측 안내 확인",
            "place": "봉선사 경내 특설 슬로프", "address": "경기도 남양주시 진접읍 봉선사길 32",
            "fee": "", "age": "참가 선수 초·중·고·대학·일반부 100여 명",
            "note": "천년 고찰 봉선사 경내에 만든 특설 슬로프에서 레일잼 방식으로 경기합니다.",
            "source_name": "연합뉴스 (2026-12-21)",
            "source_url": "https://www.yna.co.kr/view/AKR20261221092300007",
            "verified": "2026-12-24",
        },
        {
            "type": "공연",
            "title": "2026 <굿바이 2026! 감사의 선율, 희망의 울림> 송년콘서트",
            "start": "2026-12-29", "end": "2026-12-29",
            "time": "저녁 7시 30분 (70분)",
            "place": "다산아트홀", "address": "경기도 남양주시 다산중앙로 7",
            "fee": "1층 20,000원 · 2층 10,000원",
            "age": "만 5세 이상",
            "note": "문의: 남양주문화재단 공연전시팀 031-511-6780",
            "source_name": "남양주문화재단",
            "source_url": "https://www.nyjcf.or.kr/www/19?action=read&action-value=108&date=2026-12-29",
            "verified": "2026-12-24",
        },
    ],
    "hanam": [
        {
            "type": "전시",
            "title": "생활문화센터 미사 마주침갤러리 <묵향서화전>",
            "start": "2026-12-21", "end": "2026-12-31",
            "time": "센터 운영 시간 중 (평일 09:00~18:00, 공휴일 휴관)",
            "place": "생활문화센터 미사 마주침갤러리", "address": "경기도 하남시 미사강변대로 100 (미사노인복지관 4층)",
            "fee": "", "age": "",
            "source_name": "하남문화재단 생활문화센터",
            "source_url": "https://www.hnart.or.kr/space/index.do",
            "verified": "2026-12-24",
        },
        {
            "type": "공연",
            "title": "2026 송년음악회 vol.2 <가장 완벽한 엔딩>",
            "start": "2026-12-26", "end": "2026-12-26",
            "time": "오후 5시 (110분, 인터미션 없음)",
            "place": "하남문화예술회관 대극장(검단홀)", "address": "경기도 하남시 신평로 125 (덕풍동)",
            "fee": "R석 80,000원 · S석 70,000원 · A석 50,000원",
            "age": "초등학생 이상",
            "note": "출연: 포르테나, 뮤지컬 배우 박소연·이지수. 문의 031-790-7979",
            "source_name": "하남문화재단",
            "source_url": "https://www.hnart.or.kr/artcenter/showView.do?key=183&programId=artcenter&shNo=3491&cal=1",
            "verified": "2026-12-24",
        },
        {
            "type": "공연",
            "title": "2026 김숙진의 송년음악회 (청소년과 함께하는)",
            "start": "2026-12-28", "end": "2026-12-28",
            "time": "저녁 7시 30분 (100분)",
            "place": "하남문화예술회관 검단홀(대극장)", "address": "경기도 하남시 신평로 125 (덕풍동)",
            "fee": "전석 10,000원",
            "age": "만 8세 이상",
            "note": "문의 031-790-7979",
            "source_name": "하남문화재단",
            "source_url": "https://www.hnart.or.kr/artcenter/showView.do?key=183&programId=artcenter&shNo=3505&cal=1",
            "verified": "2026-12-24",
        },
        {
            "type": "공연",
            "title": "KBS교향악단과 함께하는 2027 신년음악회",
            "start": "2027-01-30", "end": "2027-01-30",
            "time": "오후 5시",
            "place": "하남문화예술회관", "address": "경기도 하남시 신평로 125 (덕풍동)",
            "fee": "", "age": "",
            "note": "출연: 여자경 · 이혜진 · 길병민. 문의 031-790-7979",
            "source_name": "하남문화재단",
            "source_url": "https://www.hnart.or.kr/artcenter/showView.do?key=183&programId=artcenter&shNo=3503&cal=1",
            "verified": "2026-12-24",
        },
    ],
}

# ── 업종별 안내 (이용 팁 · 맞춤 FAQ · 관련 업종) ─────────────────────────────
# 업종 페이지마다 고유한 실용 정보를 붙인다. {currency}·{city}·{short}·{label}은 빌드 때 치환.
# 모든 문구는 '가맹점이라면 쓸 수 있다'는 일반 원칙 + '매장별로 다를 수 있다'는 확인 안내만 담는다.
CATEGORY_GROUPS = [
    ("생활·쇼핑", ["convenience", "mart", "cafe", "hair", "food", "fitness", "laundry", "flower", "photo"]),
    ("의료·건강", ["pediatrics", "internal", "ent", "derm", "ortho", "eye", "dental", "oriental", "pharmacy", "optical", "vet"]),
    ("교육·학원", ["english", "math", "art", "music", "taekwondo", "academy", "books", "stationery"]),
]

CATEGORY_DETAIL = {
    "pediatrics": {
        "group": "의료·건강",
        "related": ["internal", "ent", "derm", "dental", "pharmacy"],
        "tips": [
            "가맹점으로 등록된 소아과라면 아이 진료를 보고 수납할 때 {currency}로 낼 수 있습니다.",
            "예방접종·영유아 검진처럼 자주 가는 진료가 많으니, 단골 소아과가 목록에 있는지 먼저 확인해 보세요.",
            "비급여 진료나 건강기능식품은 병원마다 결제 방법이 달라 수납 전에 확인하는 게 좋습니다.",
            "아이가 아플 때를 대비해 밤·휴일 진료 여부도 알아 두면 좋습니다.",
            "소아과는 예약 후 방문하는 곳이 많으니 방문 전에 진료 시간을 확인하세요.",],
        "faq_q": "아이 진료비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 소아과라면 진료 수납 때 {currency}로 결제할 수 있습니다. 예방접종·영유아 검진도 진료비에 포함되지만 비급여 항목은 병원마다 다를 수 있으니 접수·수납 전에 확인하세요.",
    },
    "internal": {
        "group": "의료·건강",
        "related": ["pediatrics", "ent", "ortho", "derm", "pharmacy"],
        "tips": [
            "가맹점 내과에서는 외래 진료를 보고 수납할 때 {currency}로 결제할 수 있습니다.",
            "고혈압·당뇨처럼 정기적으로 다니는 병원이 있다면 가맹 여부를 미리 확인해 두세요.",
            "건강검진·내시경·영양 주사 같은 비급여 항목은 결제 방법이 다를 수 있습니다.",
            "진료 뒤 받은 처방전은 약국에서 조제하고 약값을 따로 냅니다. 약국 가맹 여부도 확인하세요.",
            "검진 결과 상담이나 예방접종은 예약이 필요한 경우가 있어 전화로 확인하는 게 좋습니다.",],
        "faq_q": "내과 진료비와 건강검진도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 내과라면 외래 진료 수납 때 {currency}로 결제할 수 있습니다. 건강검진이나 비급여 항목은 병원마다 결제 방법이 다르니 예약·수납 전에 확인하는 게 좋습니다.",
    },
    "ent": {
        "group": "의료·건강",
        "related": ["pediatrics", "internal", "derm", "ortho", "pharmacy"],
        "tips": [
            "감기·비염·중이염처럼 아이와 함께 가는 일이 많은 이비인후과입니다. 가맹점이면 수납 때 {currency}로 결제할 수 있습니다.",
            "청각검사·비염 치료·수술 상담 같은 비급여 항목은 병원 정책에 따라 다를 수 있습니다.",
            "코 안을 보며 하는 치료는 예약 시간이 정해져 있는 곳이 많으니 방문 전에 확인하세요.",
            "아이 감기와 중이염이 잦은 환절기에는 미리 진료 시간을 확인해 두면 좋습니다.",
            "수술 상담을 받으면 입원·수술 비용을 먼저 안내받고 결제 방법을 정하세요.",],
        "faq_q": "이비인후과 진료비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 이비인후과라면 진료 수납 때 {currency}로 결제할 수 있습니다. 비급여 시술이나 검사는 병원마다 결제 방법이 다르니 접수·수납 전에 확인하세요.",
    },
    "derm": {
        "group": "의료·건강",
        "related": ["internal", "ortho", "dental", "oriental", "pharmacy"],
        "tips": [
            "피부과는 보험 진료와 비급여 피부 시술이 함께 있어, 시술 전에 {currency} 사용 가능 여부를 확인해야 합니다.",
            "여드름·기미·제모처럼 미용 목적의 시술은 비급여인 경우가 많습니다.",
            "가맹점으로 등록된 곳이면 진료 수납 때 지역화폐로 결제할 수 있습니다.",
            "피부과는 예약제로 운영하는 곳이 많아 방문 전에 예약 시간을 확인하세요.",
            "시술 가격은 횟수와 부위에 따라 달라지니 견적을 먼저 받아 보세요.",],
        "faq_q": "피부과 시술비도 {currency}로 낼 수 있나요?",
        "faq_a": "진료 수납은 가맹점이면 {currency}로 결제할 수 있지만, 미용 목적의 피부 시술은 비급여라서 병원 정책에 따라 결제 방법이 다를 수 있습니다. 시술을 예약할 때 미리 물어보세요.",
    },
    "ortho": {
        "group": "의료·건강",
        "related": ["internal", "ent", "derm", "oriental", "pediatrics"],
        "tips": [
            "정형외과는 물리치료·도수치료처럼 횟수로 끊어 내는 비급여 치료가 많습니다.",
            "가맹점이면 진료·치료 수납 때 {currency}로 결제할 수 있지만, 비급여 항목은 먼저 확인하세요.",
            "허리·무릎·어깨 통증으로 정기 방문하는 곳이라면 가맹 여부를 미리 챙겨 두면 좋습니다.",
            "치료 계획(주 몇 회, 총 몇 회)을 먼저 확인하고 결제 일정을 정하세요.",
            "X-ray·MRI 같은 영상 검사 비용은 검사 항목에 따라 다를 수 있습니다.",],
        "faq_q": "물리치료·도수치료비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 정형외과라면 진료와 급여 치료 수납 때 {currency}로 결제할 수 있습니다. 도수치료 같은 비급여 항목은 병원 정책에 따라 다를 수 있으니 치료 전에 확인하세요.",
    },
    "eye": {
        "group": "의료·건강",
        "related": ["optical", "internal", "pediatrics", "derm", "pharmacy"],
        "tips": [
            "가맹점 안과에서는 시력검사·진료를 보고 수납할 때 {currency}로 결제할 수 있습니다.",
            "안경·콘택트렌즈 구입은 안경점 업종이라 따로 확인해야 합니다.",
            "라식·라섹·백내장 수술 같은 비급여 항목은 병원마다 결제 방법이 다르니 상담할 때 물어보세요.",
            "가게 수가 적은 편이라, 가까운 안과가 목록에 있는지 지도에서 먼저 찾아보세요.",
            "시력이 갑자기 변하거나 눈이 건조할 때는 가까운 안과를 먼저 찾아보세요.",
            "진료 예약이 필요한지 확인하고 방문하면 기다리는 시간을 줄일 수 있습니다.",],
        "faq_q": "안과 진료비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 안과라면 진료 수납 때 {currency}로 결제할 수 있습니다. 라식·라섹 같은 비급여 수술은 병원마다 다를 수 있으니 상담 전에 확인하세요. 안경·렌즈는 안경점 가맹점에서 따로 확인합니다.",
    },
    "dental": {
        "group": "의료·건강",
        "related": ["oriental", "internal", "ortho", "pediatrics", "pharmacy"],
        "tips": [
            "치과는 예약제로 운영하는 곳이 많아 방문 전에 가맹 여부와 예약 시간을 확인하는 게 좋습니다.",
            "보험 진료(충치 치료·스케일링 등)는 가맹점이면 {currency}로 낼 수 있지만, 임플란트·교정·미백 같은 비급여는 치과마다 다를 수 있습니다.",
            "치료 계획과 비용을 먼저 안내받은 뒤 결제 수단을 정하세요.",
            "정기 검진·스케일링은 보험이 되는 경우가 많아 비용을 미리 확인하면 좋습니다.",
            "교정·임플란트처럼 진료 과목이 나뉜 치과도 있으니 상담 전에 확인하세요.",],
        "faq_q": "치과 치료비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 치과라면 진료 수납 때 {currency}로 결제할 수 있습니다. 임플란트·교정·미백처럼 비급여 항목은 치과 정책에 따라 다를 수 있으니 예약·상담 전에 확인하세요.",
    },
    "oriental": {
        "group": "의료·건강",
        "related": ["dental", "internal", "ortho", "pharmacy", "pediatrics"],
        "tips": [
            "한의원은 보험 진료(침·뜸 등)와 비급여 진료(첩약·추나 등)의 결제 기준이 다를 수 있습니다.",
            "가맹점이면 진료 수납 때 {currency}로 결제할 수 있습니다. 한약 처방 전에 약값을 미리 확인하세요.",
            "첩약·약재는 비급여인 경우가 많으니 결제 수단을 먼저 물어보는 게 좋습니다.",
            "첩약은 보통 1~2주 단위로 처방되니 총 비용을 먼저 확인하세요.",
            "진료 예약 후 방문하는 곳이 많아 전화로 확인하는 게 좋습니다.",],
        "faq_q": "한의원 진료비·한약값도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 한의원이라면 진료 수납 때 {currency}로 결제할 수 있습니다. 첩약·추나 같은 비급여 항목은 한의원마다 결제 방법이 다를 수 있으니 처방 전에 확인하세요.",
    },
    "pharmacy": {
        "group": "의료·건강",
        "related": ["internal", "dental", "oriental", "pediatrics", "convenience"],
        "tips": [
            "가맹점 약국이면 처방전을 조제하고 약값을 낼 때 {currency}로 결제할 수 있습니다.",
            "같은 브랜드 약국이라도 매장마다 가맹 여부가 다르므로 지도에서 한 번 더 확인하세요.",
            "일반 의약품이나 건기식 등 일부 품목은 사용이 제한될 수 있으니 계산대에서 확인하는 게 좋습니다.",
            "처방전 없이 사는 일반 의약품도 가맹점이면 결제할 수 있습니다.",
            "영수증과 처방전은 나중에 확인할 수 있게 챙겨 두세요.",],
        "faq_q": "약국 약값도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 약국이라면 처방전 조제 약값을 {currency}로 낼 수 있습니다. 같은 브랜드 약국도 매장마다 가맹 여부가 다르고 일부 품목은 사용이 제한될 수 있으니 계산 전에 확인하세요.",
    },
    "optical": {
        "group": "의료·건강",
        "related": ["eye", "dental", "pharmacy", "pediatrics"],
        "tips": [
            "가맹점 안경점에서는 안경테·렌즈·선글라스·콘택트렌즈를 살 때 {currency}로 결제할 수 있습니다.",
            "같은 체인점이라도 매장별 가맹 여부가 다를 수 있으니 방문 전에 확인하세요.",
            "시력검사가 필요한 경우 안과에서 받은 처방전을 가져가면 좋습니다.",
            "렌즈를 살 때는 시력검사와 처방전이 필요한지 확인하세요.",
            "매장마다 취급 브랜드와 가격이 달라 여러 곳을 비교해 보면 좋습니다.",],
        "faq_q": "안경이나 콘택트렌즈도 {currency}로 살 수 있나요?",
        "faq_a": "가맹점으로 등록된 안경점이라면 안경·선글라스·콘택트렌즈 구입에 {currency}를 쓸 수 있습니다. 매장마다 가맹 여부가 다르니 방문 전에 확인하세요.",
    },
    "vet": {
        "group": "의료·건강",
        "related": ["pediatrics", "internal", "pharmacy", "mart", "flower"],
        "tips": [
            "가맹점 동물병원에서는 진료·예방접종 비용을 {currency}로 낼 수 있습니다.",
            "밤·휴일 진료가 되는 곳인지 미리 알아 두면 좋습니다.",
            "간식·사료 같은 일부 품목은 사용이 제한될 수 있습니다.",
            "예방접종 시기를 놓치지 않도록 접종 내역을 챙겨 두세요.",
            "수술·입원 비용은 미리 견적을 받아 확인하는 게 좋습니다.",],
        "faq_q": "동물병원 진료비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 동물병원이라면 진료·예방접종 수납 때 {currency}로 결제할 수 있습니다. 비급여 항목이나 일부 상품은 제한될 수 있으니 접수 전에 확인하세요.",
    },
    "english": {
        "group": "교육·학원",
        "related": ["math", "art", "music", "taekwondo", "academy"],
        "tips": [
            "영어학원은 수강료를 보통 월 단위로 내므로, 결제일 전에 충전해 두면 편합니다.",
            "수강료와 교재비·재료비를 따로 받는 곳이 많으니 결제 항목을 미리 확인하세요.",
            "중도에 그만둘 때의 환불 규정도 등록 전에 확인하는 게 좋습니다.",
            "레벨 테스트를 먼저 보는 곳이 많으니 상담할 때 일정을 물어보세요.",
            "여러 과목을 함께 들으면 할인이 있는지도 확인하세요.",],
        "faq_q": "영어학원 수강료도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 영어학원·교습소라면 수강료와 교재비 등을 {currency}로 낼 수 있습니다. 다만 환불 규정과 결제 항목은 학원마다 다르니 등록 전에 확인하세요.",
    },
    "math": {
        "group": "교육·학원",
        "related": ["english", "art", "music", "taekwondo", "academy"],
        "tips": [
            "수학학원은 월 수강료를 미리 내는 곳이 많아, 결제일을 맞춰 충전해 두면 편합니다.",
            "단과·종합반이나 교재비까지 포함한 금액인지 미리 확인하세요.",
            "환불 규정은 학원마다 다르니 등록 전에 꼭 봐 두세요.",
            "아이 수준에 맞는 반을 고르려면 상담과 테스트가 필요할 수 있습니다.",
            "형제 할인이나 다자녀 할인이 있는지 확인해 보세요.",],
        "faq_q": "수학학원 수강료도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 수학학원·교습소라면 수강료와 교재비를 {currency}로 낼 수 있습니다. 교습비 항목과 환불 규정은 학원마다 다르니 등록 전에 확인하세요.",
    },
    "art": {
        "group": "교육·학원",
        "related": ["music", "english", "math", "taekwondo", "academy"],
        "tips": [
            "미술학원은 수강료 외에 재료비·화지비를 따로 받는 곳이 많습니다.",
            "체험 수업을 먼저 받아 보고 결정하면 아이에게 맞는 곳을 찾기 쉽습니다.",
            "가맹점이면 수강료와 재료비를 {currency}로 낼 수 있습니다.",
            "학년별로 반이 나뉘는지, 체험 수업이 있는지 확인해 보세요.",
            "작품 전시회 참가비가 따로 있는지도 물어보세요.",],
        "faq_q": "미술학원 수강료·재료비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 미술학원·교습소라면 수강료와 재료비를 {currency}로 낼 수 있습니다. 재료비가 포함인지 별도인지는 학원마다 다르니 등록 전에 확인하세요.",
    },
    "music": {
        "group": "교육·학원",
        "related": ["art", "english", "math", "taekwondo", "academy"],
        "tips": [
            "음악·피아노학원은 레슨을 월 단위로 끊어 내는 곳이 많아, 결제일 전에 충전해 두면 편합니다.",
            "피아노·바이올린 같은 악기는 대여비가 따로 있는지 미리 확인하세요.",
            "발표회나 콩쿠르 참가비는 수강료와 따로 내는 경우가 많습니다.",
            "방음 시설과 연습실 사용 가능 여부를 확인해 보세요.",
            "그룹 레슨과 개인 레슨의 가격 차이를 비교해 보세요.",],
        "faq_q": "피아노·음악학원 레슨비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 음악·피아노학원이라면 레슨비와 교재비를 {currency}로 낼 수 있습니다. 악기 대여비나 발표회 참가비는 학원마다 다르니 미리 확인하세요.",
    },
    "taekwondo": {
        "group": "교육·학원",
        "related": ["academy", "fitness", "english", "math", "art"],
        "tips": [
            "태권도·무술 도장은 월 수련비를 내는 곳이 많고, 도복·심사비는 따로 낼 수 있습니다.",
            "가맹점이면 수련비를 {currency}로 낼 수 있습니다.",
            "형제 할인이나 장기 등록 할인이 있는지도 물어보세요.",
            "승단 심사 일정과 비용을 미리 확인하세요.",
            "체험 수업이 있는지, 형제 할인이 되는지 물어보세요.",],
        "faq_q": "태권도 수련비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 태권도·무술 도장이라면 월 수련비를 {currency}로 낼 수 있습니다. 도복·승단 심사비가 따로인지 도장마다 다를 수 있으니 등록 전에 확인하세요.",
    },
    "academy": {
        "group": "교육·학원",
        "related": ["english", "math", "art", "music", "taekwondo"],
        "tips": [
            "그 밖의 학원·교습소는 과목과 운영 방식이 다양해, 수강료에 무엇이 포함되는지 먼저 확인하세요.",
            "월 단위로 내는 곳이 많으니 결제일 전에 {currency} 잔액을 채워 두면 편합니다.",
            "수강을 그만둘 때의 환불 규정은 등록 전에 확인하는 게 좋습니다.",
            "수업 일정과 담당 선생님을 미리 확인해 보세요.",
            "등록 전에 환불 규정과 수강 기간을 꼼꼼히 확인하세요.",],
        "faq_q": "다른 학원·교습소 수강료도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 학원·교습소라면 수강료와 교재비를 {currency}로 낼 수 있습니다. 과목과 수업 방식이 다양하니 수강료 항목과 환불 규정을 등록 전에 확인하세요.",
    },
    "books": {
        "group": "교육·학원",
        "related": ["stationery", "english", "math", "academy", "convenience"],
        "tips": [
            "서점·출판 매장에서는 책과 교재를 살 때 {currency}로 결제할 수 있습니다.",
            "온라인 주문은 사용이 제한될 수 있으니 매장에서 직접 결제하세요.",
            "학교·학원 교재를 미리 예약해 두면 찾기 편합니다.",
            "학교 교재나 참고서는 주문하면 며칠 걸릴 수 있으니 미리 문의하세요.",
            "책을 반품·교환할 때의 조건을 확인하세요.",],
        "faq_q": "책이나 교재도 {currency}로 살 수 있나요?",
        "faq_a": "가맹점으로 등록된 서점·출판 매장이라면 책과 교재 구입에 {currency}를 쓸 수 있습니다. 온라인 주문은 사용이 제한될 수 있으니 매장 결제 전에 확인하세요.",
    },
    "stationery": {
        "group": "교육·학원",
        "related": ["books", "convenience", "mart", "english", "academy"],
        "tips": [
            "문구점에서는 학용품·사무용품을 살 때 {currency}로 결제할 수 있습니다.",
            "새 학기처럼 문구 수요가 많은 시기에는 미리 들러 두면 좋습니다.",
            "복사·제본 같은 서비스는 가게마다 결제 방법이 다를 수 있습니다.",
            "이름표·도장처럼 주문 제작이 필요한 품목은 시간이 걸릴 수 있습니다.",
            "선물 포장이 가능한지 확인해 보세요.",],
        "faq_q": "학용품·문구도 {currency}로 살 수 있나요?",
        "faq_a": "가맹점으로 등록된 문구점이라면 학용품과 사무용품 구입에 {currency}를 쓸 수 있습니다. 복사·제본은 가게마다 다를 수 있으니 계산 전에 확인하세요.",
    },
    "convenience": {
        "group": "생활·쇼핑",
        "related": ["mart", "cafe", "pharmacy", "stationery", "food"],
        "tips": [
            "편의점은 24시간 문을 여는 곳이 많아 소액 결제에 쓰기 좋습니다.",
            "같은 브랜드라도 매장마다 가맹 여부가 다르니 지도에서 확인하세요.",
            "담배·주류 등 일부 품목은 사용이 제한될 수 있으니 계산대에서 확인하세요.",
            "교통카드 충전이나 택배 접수 같은 서비스는 매장마다 다를 수 있습니다.",
            "야식·음료처럼 소액을 자주 쓸 때 특히 편합니다.",],
        "faq_q": "편의점에서도 {currency}를 쓸 수 있나요?",
        "faq_a": "가맹점으로 등록된 편의점에서는 {currency}를 쓸 수 있습니다. 같은 브랜드라도 매장마다 가맹 여부가 다르고 일부 품목은 제한될 수 있으니 계산 전에 확인하세요.",
    },
    "mart": {
        "group": "생활·쇼핑",
        "related": ["convenience", "food", "cafe", "flower", "stationery"],
        "tips": [
            "동네 마트·슈퍼에서는 장을 볼 때 {currency}로 결제할 수 있습니다.",
            "대형마트·기업형 슈퍼마켓(SSM)·프랜차이즈 직영점은 사용할 수 없습니다.",
            "가게마다 등록 기준(연매출)이 있어 같은 동네에서도 다를 수 있습니다.",
            "신선식품·채소는 매일 들어오는 시간이 있어 오전에 가면 고르기 좋습니다.",
            "소량 구매도 되니 필요한 만큼만 사서 결제할 수 있습니다.",],
        "faq_q": "동네 마트·슈퍼에서도 {currency}를 쓸 수 있나요?",
        "faq_a": "가맹점으로 등록된 동네 마트·슈퍼에서는 장을 볼 때 {currency}를 쓸 수 있습니다. 대형마트·SSM·프랜차이즈 직영점은 사용할 수 없으니 결제 전에 확인하세요.",
    },
    "cafe": {
        "group": "생활·쇼핑",
        "related": ["food", "convenience", "mart", "flower", "books"],
        "tips": [
            "개인 카페·베이커리는 음료·빵·케이크를 살 때 {currency}로 결제할 수 있는 곳이 많습니다.",
            "프랜차이즈 직영점은 사용할 수 없고, 가맹점으로 등록된 매장은 사용할 수 있습니다.",
            "포장 주문도 매장 결제와 같은 방식으로 낼 수 있는지 확인하세요.",
            "케이크·빵은 조기 품절될 수 있으니 오전에 가거나 예약하세요.",
            "테이크아웃 할인이 있는지도 확인해 보세요.",],
        "faq_q": "카페·베이커리에서도 {currency}를 쓸 수 있나요?",
        "faq_a": "가맹점으로 등록된 카페·베이커리라면 음료와 빵을 살 때 {currency}를 쓸 수 있습니다. 프랜차이즈 직영점은 사용할 수 없으니 매장에서 확인하세요.",
    },
    "hair": {
        "group": "생활·쇼핑",
        "related": ["fitness", "laundry", "cafe", "derm", "photo"],
        "tips": [
            "미용실은 커트·펌·염색 등 시술을 마친 뒤 결제할 때 {currency}를 쓸 수 있습니다.",
            "예약금을 먼저 받는 곳은 예약금도 지역화폐로 낼 수 있는지 확인하세요.",
            "시술 전에 가격과 환불 규정을 안내받고 시작하는 게 좋습니다.",
            "시술 전에 원하는 스타일 사진을 보여 주면 결과를 맞추기 쉽습니다.",
            "커트·펌 가격은 디자이너에 따라 다를 수 있어 예약할 때 확인하세요.",],
        "faq_q": "미용실 시술비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 미용실이라면 커트·펌·염색 시술비를 {currency}로 낼 수 있습니다. 예약금이나 추가 시술비가 있는지 예약할 때 확인하세요.",
    },
    "food": {
        "group": "생활·쇼핑",
        "related": ["cafe", "convenience", "mart", "laundry", "hair"],
        "tips": [
            "가맹점 음식점에서는 식사와 포장 주문을 매장에서 결제할 때 {currency}를 쓸 수 있습니다.",
            "배달 앱 주문처럼 온라인으로 결제하는 경우에는 사용이 제한될 수 있습니다.",
            "유흥·사행업소와 프랜차이즈 직영점은 사용할 수 없습니다.",
            "가게 수가 가장 많은 업종이라, 동네와 업종을 함께 골라 지도에서 찾으면 빠릅니다.",
            "점심 시간대에는 자리가 없을 수 있으니 포장 주문을 활용하세요.",
            "모임 음식점은 예약할 때 인원과 메뉴를 미리 정하면 결제가 편합니다.",],
        "faq_q": "음식점에서도 {currency}를 쓸 수 있나요?",
        "faq_a": "가맹점으로 등록된 음식점이라면 매장에서 식사·포장 결제 시 {currency}를 쓸 수 있습니다. 배달 앱처럼 온라인 결제나 프랜차이즈 직영점은 사용이 제한될 수 있으니 확인하세요.",
    },
    "fitness": {
        "group": "생활·쇼핑",
        "related": ["taekwondo", "hair", "laundry", "academy", "photo"],
        "tips": [
            "헬스장은 월 이용권·기간권을 끊을 때 {currency}로 결제할 수 있습니다.",
            "이용권 가격이 넓은 편이라, 결제 전에 기간과 금액을 꼼꼼히 비교해 보세요.",
            "중도 해지·환불 규정은 등록 전에 확인하세요.",
            "등록 전에 운동 기구와 수업 시간표를 둘러보세요.",
            "개인 사물함 이용료가 따로 있는지 확인하세요.",],
        "faq_q": "헬스장 이용권도 {currency}로 살 수 있나요?",
        "faq_a": "가맹점으로 등록된 헬스장이라면 이용권 결제에 {currency}를 쓸 수 있습니다. 기간권·횟수권의 환불 규정은 시설마다 다르니 등록 전에 확인하세요.",
    },
    "laundry": {
        "group": "생활·쇼핑",
        "related": ["food", "hair", "mart", "convenience", "fitness"],
        "tips": [
            "세탁소에서는 세탁·수선을 맡기고 찾을 때 {currency}로 결제할 수 있습니다.",
            "정장·이불처럼 금액이 큰 세탁은 미리 가격을 확인하세요.",
            "급한 옷은 당일 찾기가 되는지도 물어보세요.",
            "명품·모피처럼 특수한 옷은 별도 요금인지 확인하세요.",
            "세탁물을 맡길 때 영수증을 받아 두면 찾을 때 편합니다.",],
        "faq_q": "세탁비도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 세탁소라면 세탁·수선 비용을 {currency}로 낼 수 있습니다. 옷 종류에 따라 가격이 다르니 맡기기 전에 확인하세요.",
    },
    "flower": {
        "group": "생활·쇼핑",
        "related": ["cafe", "mart", "photo", "food", "stationery"],
        "tips": [
            "꽃집·화원에서는 꽃다발·꽃바구니·화분을 살 때 {currency}로 결제할 수 있습니다.",
            "졸업·입학·어버이날처럼 꽃이 필요한 날에는 미리 예약하는 게 좋습니다.",
            "배달비가 있는지, 배달 주문도 같은 방식으로 결제되는지 확인하세요.",
            "시즌 꽃은 미리 주문하면 원하는 색으로 맞추기 좋습니다.",
            "화분은 키우는 방법을 물어보고 사면 관리가 쉽습니다.",],
        "faq_q": "꽃다발이나 화분도 {currency}로 살 수 있나요?",
        "faq_a": "가맹점으로 등록된 꽃집·화원이라면 꽃다발·화분 구입에 {currency}를 쓸 수 있습니다. 배달 주문은 결제 방법이 다를 수 있으니 매장에 확인하세요.",
    },
    "photo": {
        "group": "생활·쇼핑",
        "related": ["flower", "hair", "stationery", "cafe", "academy"],
        "tips": [
            "사진관·현상소에서는 증명사진·가족사진·인화를 할 때 {currency}로 결제할 수 있습니다.",
            "증명사진은 규격(여권·운전면허 등)을 말해 두면 다시 찍지 않아도 됩니다.",
            "사진 파일을 받는 방법과 추가 비용을 미리 확인하세요.",
            "증명사진은 여권·운전면허 등 용도별 규격이 다르니 미리 말하세요.",
            "가족사진은 촬영 후 보정 기간이 며칠 걸리는지 확인하세요.",],
        "faq_q": "증명사진이나 사진 인화도 {currency}로 낼 수 있나요?",
        "faq_a": "가맹점으로 등록된 사진관·현상소라면 증명사진·인화 비용을 {currency}로 낼 수 있습니다. 규격과 파일 수령 방법을 미리 확인하세요.",
    },
}

# 시별 가맹점 등록 기준 — 업종 페이지용 한 줄 요약 (자세한 내용은 도시 페이지에 있음)
CITY_REGISTER_RULE = {
    "guri": "연매출 15억 원 이하 소상공인(2026-03-09부터), 전통시장·골목형 상점가 안 사업자는 30억 원까지",
    "namyangju": "연매출 12억 원 이하(상시 근로자 5인 미만) 소상공인, 특별할인가맹점은 매장 할인 추가",
    "hanam": "연매출 30억 원 이하(소유주 단위 합산)",
}

# 이번 주(빌드일 기준) 기간
THIS_WEEK_START = "2026-12-24"
THIS_WEEK_END = "2026-12-30"

# ── 지역화폐 인센티브 프리셋 (절약 계산기용) ──────────────────────────────────
# 2026-12-24 기준 공식 안내·보도를 확인한 값이다. 달마다·예산에 따라 바뀌므로
# 계산기에서는 사용자가 직접 고쳐 쓸 수 있게 두고, 확인 불가한 값은 넣지 않는다.
INCENTIVES = [
    {
        "slug": "guri",
        "name": "구리사랑카드",
        "city": "guri",
        "rate": 8.0,
        "limit": 500000,
        "special_rate": 10.0,
        "special_limit": 700000,
        "basis": "상시 8% · 월 50만 원 한도(최대 4만 원). 가정의 달·명절 등 특별 기간에는 "
                 "10% · 월 70만 원 한도(최대 7만 원)가 운영됩니다. 2026년 12월은 상시 8%가 적용됐습니다.",
        "verified": "2026-12-24",
        "source_name": "구리시청 구리사랑카드 안내",
        "source_url": "https://www.guri.go.kr/www/contents.do?key=615",
    },
    {
        "slug": "namyangju",
        "name": "남양주사랑상품권",
        "city": "namyangju",
        "rate": 10.0,
        "limit": 300000,
        "special_rate": None,
        "special_limit": 500000,
        "basis": "상시 10% · 월 30만 원 한도(최대 3만 원). 설·추석이 있는 달에는 월 50만 원 한도로 올라갑니다. "
                 "2026년 12월은 10% · 월 30만 원이 적용됐습니다. 특별할인가맹점에서는 매장 할인이 따로 붙습니다.",
        "verified": "2026-12-24",
        "source_name": "남양주시청 남양주사랑상품권 소개",
        "source_url": "https://www.nyj.go.kr/www/contents.do?key=2961",
    },
    {
        "slug": "hanam",
        "name": "하머니",
        "city": "hanam",
        "rate": 8.0,
        "limit": 200000,
        "special_rate": None,
        "special_limit": None,
        "basis": "2027년 1월 할인 8% · 월 20만 원 한도(최대 1만 6천 원), 1월 4일 오전 9시 시작. "
                 "2026년 12월은 예산이 소진돼 할인이 조기 종료됐습니다. 달마다 할인율·한도가 달라집니다.",
        "verified": "2026-12-24",
        "source_name": "하남시청 하머니 알림판 (2026-12-23)",
        "source_url": "https://www.hanam.go.kr/www/selectBbsNttView.do?key=3782&bbsNo=964&nttNo=505138&searchCtgry=&searchCnd=all&searchKrwd=&pageIndex=1&integrDeptCode=&selectPageUnit=",
    },
]

# 확장한 28개 시·군의 인센티브 프리셋과 업종 페이지용 등록 기준을 채운다.
for _c in CITIES:
    _ex = _c.get("_extra")
    if not _ex:
        continue
    CITY_REGISTER_RULE[_c["slug"]] = _ex["rule"]
    _basis = (f"2026년 12월 기준 {_ex['rate']:g}% · 월 {_ex['limit']:,}원 한도"
              f"(최대 {_ex['max']:,}원). "
              + ("할인된 가격으로 구매하는 할인형입니다. " if _ex["method"] == "할인형"
                 else "충전하면 비율만큼 추가로 지급되는 추가형입니다. ")
              + "예산이 소진되면 조기에 끝날 수 있습니다.")
    if _ex["note"]:
        _basis += f" 같은 달 추가 혜택: {_ex['note']}."
    INCENTIVES.append({
        "slug": _c["slug"],
        "name": _c["currency"],
        "city": _c["slug"],
        "rate": float(_ex["rate"]),
        "limit": _ex["limit"],
        "special_rate": None,
        "special_limit": None,
        "basis": _basis,
        "verified": INCENTIVE_CHECKED,
        "source_name": GMONE_INCENTIVE_NAME,
        "source_url": GMONE_INCENTIVE,
    })

# 수원페이 2027년 1월 개편 (수원시 보도자료 2026-12-28 확인)
for _inc in INCENTIVES:
    if _inc["slug"] == "suwon":
        _inc["rate"] = 10.0
        _inc["limit"] = 300000
        _inc["special_rate"] = None
        _inc["special_limit"] = None
        _inc["basis"] = ("2027년 1월 1일부터 10% · 월 30만 원 한도(최대 3만 원), 연중 유지. "
                         "2·5·9·11월 특별 소비촉진 기간에는 결제액의 10%를 캐시백으로 지급해 "
                         "30만 원 충전·전액 결제 시 최대 6만 원 혜택. 2027년 예산 500억 원·발행 4,200억 원.")
        _inc["verified"] = "2026-12-29"
        _inc["source_name"] = "수원시청 보도자료 (2026-12-28)"
        _inc["source_url"] = "https://www.suwon.go.kr/web/board/BD_board.view.do?bbsCd=1043&seq=20261228161520521"

# 가평GP페이 2027년 1월 인센티브 인상 (가평군 보도자료 2026-12-30 확인)
for _inc in INCENTIVES:
    if _inc["slug"] == "gapyeong":
        _inc["rate"] = 13.0
        _inc["limit"] = 600000
        _inc["special_rate"] = None
        _inc["special_limit"] = None
        _inc["basis"] = ("2027년 1월 1일 충전분부터 13% · 월 60만 원 한도(최대 7만 8,000원). "
                         "설·추석·코리아그랜드페스티벌 기간에는 월 100만 원 한도에 결제액의 5% 캐시백(최대 5만 원)을 "
                         "더해 최대 18% 혜택. 2026년 12월까지는 한시적으로 12%·월 100만 원 한도였습니다.")
        _inc["verified"] = "2026-12-30"
        _inc["source_name"] = "가평군 보도자료 (2026-12-30)"
        _inc["source_url"] = "https://www.gp.go.kr/portal/selectBbsNttView.do?key=787&bbsNo=127&nttNo=291329&searchCtgry=&searchCnd=all&searchKrwd=&pageIndex=1&integrDeptCode="

# 2027년 지역화폐 개편 (2026-12-31 확인분)
for _inc in INCENTIVES:
    if _inc["slug"] == "yangpyeong":
        _inc["rate"] = 11.0
        _inc["limit"] = 300000
        _inc["special_rate"] = None
        _inc["special_limit"] = None
        _inc["basis"] = ("2027년 1월 1일~12월 31일 11% · 월 30만 원 한도(최대 3만 3,000원). "
                         "2026년에는 8%가 적용됐습니다. 예산이 소진되면 조기 종료될 수 있습니다.")
        _inc["verified"] = "2026-12-31"
        _inc["source_name"] = "경강일보·중도일보 (2026-12-31)"
        _inc["source_url"] = "https://ggilbo.kr/View.aspx?No=4381352"

for _inc in INCENTIVES:
    if _inc["slug"] == "gimpo":
        _inc["rate"] = 8.0
        _inc["limit"] = 500000
        _inc["special_rate"] = 15.0
        _inc["special_limit"] = 500000
        _inc["basis"] = ("2027년 1월부터 평월 8% · 명절 15% 할인, 월 50만 원 한도"
                         "(평월 최대 4만 원, 명절 최대 7만 5,000원). 보유 한도 200만→100만 원, "
                         "자동충전 폐지, 가맹점 기준 연매출 15억 원 이하로 완화.")
        _inc["verified"] = "2026-12-31"
        _inc["source_name"] = "김포시뉴스포털 보도자료 (2026-12-31)"
        _inc["source_url"] = "https://www.gimpo.go.kr/news/selectBbsNttView.do?key=9377&bbsNo=466&nttNo=1041470&pageUnit=10&pageIndex=1&searchCnd=all"

for _inc in INCENTIVES:
    if _inc["slug"] == "gwangmyeong":
        _inc["rate"] = 10.0
        _inc["limit"] = 500000
        _inc["special_rate"] = None
        _inc["special_limit"] = None
        _inc["basis"] = ("2027년 1월 10% · 월 50만 원 한도(최대 5만 원). 1월 1~3일 충전 중단 후 "
                         "1월 4일 0시 재개. 2027년 발행 2,500억 원, 1인당 보유 한도 150만 원. "
                         "명절·가정의 달 특별 캐시백 별도.")
        _inc["verified"] = "2026-12-31"
        _inc["source_name"] = "뉴시스 (2026-12-31)"
        _inc["source_url"] = "https://www.newsis.com/view/NISX20261231_0003931054"

for _inc in INCENTIVES:
    if _inc["slug"] == "ansan":
        _inc["rate"] = 10.0
        _inc["limit"] = 300000
        _inc["special_rate"] = None
        _inc["special_limit"] = None
        _inc["basis"] = ("2027년에도 10% · 월 30만 원 한도(최대 3만 원) 유지. 1월 4일 0시 충전 시작, "
                         "카드 재발급 3,000원 사용자 부담, 대규모점포 내 입점 개별 점포 가맹 등록 허용.")
        _inc["verified"] = "2026-12-31"
        _inc["source_name"] = "뉴스다컴 (2026-12-31)"
        _inc["source_url"] = "https://www.newsdacom.com/news/view/1065572472334553"

for _inc in INCENTIVES:
    if _inc["slug"] == "bucheon":
        _inc["rate"] = 10.0
        _inc["limit"] = 300000
        _inc["special_rate"] = 13.0
        _inc["special_limit"] = 500000
        _inc["basis"] = ("2027년 1월 6일 9시부터 충전 인센티브 대신 결제 캐시백. 1월·3~6월 월 결제액 30만 원까지 "
                         "10%(최대 3만 원), 2월은 월 50만 원까지 13%(최대 6만 5,000원). 기존 충전금·인센티브는 "
                         "전환캐시로 전환.")
        _inc["verified"] = "2026-12-31"
        _inc["source_name"] = "부천시청 새소식·머니투데이 (2026-12-31)"
        _inc["source_url"] = "https://www.mt.co.kr/policy/2026/12/31/2026123110324610375"

# 2027-01-01 시흥화폐 시루 개편 (시흥시 2026-12-16 발표)
for _inc in INCENTIVES:
    if _inc["slug"] == "siheung":
        _inc["rate"] = 8.0
        _inc["limit"] = 200000
        _inc["special_rate"] = None
        _inc["special_limit"] = 300000
        _inc["basis"] = ("2027년 1월 1일부터 평시 8% · 월 20만 원 한도(최대 1만 6,000원). "
                         "설·추석이 포함된 달은 월 30만 원 한도(최대 2만 4,000원) 유지. 모바일 충전은 매월 1일 "
                         "오전 9시 시작, 선물 한도 월 10만 원. 월 발행 평시 100억·명절 달 200억 원.")
        _inc["verified"] = "2027-01-01"
        _inc["source_name"] = "시흥신문·노컷뉴스 (2026-12-16)"
        _inc["source_url"] = "https://www.shnews.net/news/articleView.html?idxno=60667"

# 2027-01-01 파주페이 월 충전한도 조정 (파주시 새소식 2026-12-15)
for _inc in INCENTIVES:
    if _inc["slug"] == "paju":
        _inc["rate"] = 10.0
        _inc["limit"] = 500000
        _inc["special_rate"] = 10.0
        _inc["special_limit"] = 700000
        _inc["basis"] = ("2027년 1월 1일부터 평달 10% · 월 50만 원 한도(최대 5만 원), 명절·가정의 달(2·5·9월)은 "
                         "월 70만 원 한도(최대 7만 원). 2026년에는 평달 70만 원·특별기간 100만 원. 1인 보유 한도 200만 원 유지.")
        _inc["verified"] = "2027-01-01"
        _inc["source_name"] = "파주시 새소식 (2026-12-15)"
        _inc["source_url"] = "https://www.paju.go.kr/user/industry_04/board/BD_board.view.do?bbsCd=2001&q_ctgCd=1005&seq=20261215091919473"

# 2027년 희망화성지역화폐 상시 10% 확대 (아시아투데이 2026-12-27)
for _inc in INCENTIVES:
    if _inc["slug"] == "hwaseong":
        _inc["rate"] = 10.0
        _inc["limit"] = 500000
        _inc["special_rate"] = None
        _inc["special_limit"] = None
        _inc["basis"] = ("2027년부터 상시 10% · 월 50만 원 한도(최대 5만 원). 2026년에는 7~10% 적용, "
                         "2027년 발행 목표 1조 원(2026년 7,700억 원).")
        _inc["verified"] = "2027-01-01"
        _inc["source_name"] = "아시아투데이 (2026-12-27)"
        _inc["source_url"] = "https://www.asiatoday.co.kr/kn/view.php?key=20261227010010511"

# 2027-01-01 안성사랑카드 인센티브 11% 상향 (이뉴스투데이·시민일보 2026-12-31)
for _inc in INCENTIVES:
    if _inc["slug"] == "anseong":
        _inc["rate"] = 11.0
        _inc["limit"] = 2000000
        _inc["special_rate"] = None
        _inc["special_limit"] = None
        _inc["basis"] = ("2027년 1월 1일부터 11% · 월 200만 원 한도(최대 22만 원). "
                         "2026년에는 10%가 적용됐습니다. 예산이 소진되면 조기 종료될 수 있습니다.")
        _inc["verified"] = "2027-01-02"
        _inc["source_name"] = "이뉴스투데이 (2026-12-31)"
        _inc["source_url"] = "http://www.enewstoday.co.kr/news/articleView.html?idxno=2510832"

# 2027-01-01 동두천사랑카드 인센티브 13% (동두천시 공식 블로그 2026-12-30)
for _inc in INCENTIVES:
    if _inc["slug"] == "dongducheon":
        _inc["rate"] = 13.0
        _inc["limit"] = 1000000
        _inc["special_rate"] = None
        _inc["special_limit"] = None
        _inc["basis"] = ("2027년 1월 1일부터 13% · 월 100만 원 한도(최대 13만 원). "
                         "2026년에는 8%가 적용됐고, 설·추석 명절에는 추가 캐시백 5%가 지급됩니다. "
                         "예산이 소진되면 조기 종료될 수 있습니다.")
        _inc["verified"] = "2027-01-02"
        _inc["source_name"] = "동두천시 공식 블로그 (2026-12-30)"
        _inc["source_url"] = "https://www.welfarehello.com/community/hometownNews/2027%EB%85%84-%EB%8F%99%EB%91%90%EC%B2%9C%EC%82%AC%EB%9E%91%EC%B9%B4%EB%93%9C-%ED%98%9C%ED%83%9D%EC%9D%B4-%EC%BB%A4%EC%A7%91%EB%8B%88%EB%8B%A4--ff40d171-2d30-49e4-8a2f-3ad6241f034c"

# 2027-01-01 연천사랑상품권 인센티브 13% (경인일보 2026-12-28)
for _inc in INCENTIVES:
    if _inc["slug"] == "yeoncheon":
        _inc["rate"] = 13.0
        _inc["limit"] = 2000000
        _inc["special_rate"] = None
        _inc["special_limit"] = None
        _inc["basis"] = ("2027년 1월 1일부터 13%(2026년 12%). 일반발행 규모 300억 원으로 확대. "
                         "월 충전 한도는 경기지역화폐 앱에서 확인. 예산이 소진되면 조기 종료될 수 있습니다.")
        _inc["verified"] = "2027-01-02"
        _inc["source_name"] = "경인일보 (2026-12-28)"
        _inc["source_url"] = "https://www.kyeongin.com/article/1777712"

# 소식 상세 기준 공통 문구
NEWS_SOURCE_NOTE = ("모든 소식은 시청·공공기관 공식 누리집 또는 언론 보도를 직접 확인해 정리했고, "
                    "카드마다 출처 링크와 확인일을 붙였습니다. 혜택·일정은 바뀔 수 있으니 이용 전에 공식 안내를 다시 확인하세요.")
