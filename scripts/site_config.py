# -*- coding: utf-8 -*-
"""퀵툴즈 로컬 (local.quicktool.kr) 사이트 설정.

시·군을 추가하려면 CITIES에 항목을 하나 더 넣고, data.gg.go.kr의
「지역화폐 가맹점 현황」 파일을 받아 `python3 scripts/build.py --csv <파일>`을
다시 돌리면 됩니다. (CSV 시군명 = name 값)
"""

SITE = "https://local.quicktool.kr"
BRAND = "퀵툴즈 로컬"
BRAND_EN = "QuickTools Local"
SITE_DESC = "경기 구리·남양주·하남 지역화폐 가맹점을 동네·업종별 지도에서 찾는 지역 정보 사이트"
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

BUILD_DATE = "2026-12-24"             # 사이트 빌드·확인일 (KST)

# 사이트맵·RSS 공통 기준 시각 (KST)
BUILD_DT = "2026-12-24T08:30:00+09:00"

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

# 이번 주(빌드일 기준) 기간
THIS_WEEK_START = "2026-12-24"
THIS_WEEK_END = "2026-12-30"
