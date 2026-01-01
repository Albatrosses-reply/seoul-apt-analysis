"""
서울 아파트 저평가 분석 시스템 - 설정 파일
"""

import os

def get_api_keys():
    """
    API 키를 가져옵니다.
    우선순위: Streamlit secrets > 환경 변수 > 기본값 (로컬 테스트용)
    """
    try:
        # Streamlit Cloud 환경
        import streamlit as st
        return {
            "PUBLIC_DATA": st.secrets["API_KEYS"]["PUBLIC_DATA"],
            "VWORLD": st.secrets["API_KEYS"]["VWORLD"]
        }
    except:
        pass

    # 환경 변수에서 읽기
    public_data_key = os.environ.get("PUBLIC_DATA_API_KEY")
    vworld_key = os.environ.get("VWORLD_API_KEY")

    if public_data_key and vworld_key:
        return {
            "PUBLIC_DATA": public_data_key,
            "VWORLD": vworld_key
        }

    # 로컬 개발용 기본값 (배포 시 삭제하거나 빈 값으로)
    return {
        "PUBLIC_DATA": "INdR3oJStElWPPdSMmPYlVzl/BiNlX5NTSVgYr+UTxOaHoyj7tfnRvRLkHeq2R4ENxl1Bo4dNGmznk2ZscNmzQ==",
        "VWORLD": "1ADEAAE6-C133-3815-968D-73952E339E90"
    }

# API 키 로드
API_KEYS = get_api_keys()

# API Endpoints
API_ENDPOINTS = {
    "APT_TRADE": "https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev",
    "APT_RENT": "https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent",
    "APT_PRICE": "http://api.vworld.kr/ned/data/getApartHousingPriceAttr"
}

# 서울 25개 구 지역코드
SEOUL_GU_CODES = {
    "11110": "종로구",
    "11140": "중구",
    "11170": "용산구",
    "11200": "성동구",
    "11215": "광진구",
    "11230": "동대문구",
    "11260": "중랑구",
    "11290": "성북구",
    "11305": "강북구",
    "11320": "도봉구",
    "11350": "노원구",
    "11380": "은평구",
    "11410": "서대문구",
    "11440": "마포구",
    "11470": "양천구",
    "11500": "강서구",
    "11530": "구로구",
    "11545": "금천구",
    "11560": "영등포구",
    "11590": "동작구",
    "11620": "관악구",
    "11650": "서초구",
    "11680": "강남구",
    "11710": "송파구",
    "11740": "강동구"
}

# 역순 매핑 (구 이름 -> 코드)
SEOUL_GU_NAMES = {v: k for k, v in SEOUL_GU_CODES.items()}

# 저평가 점수 가중치
SCORE_WEIGHTS = {
    "avg_price_diff": 0.35,      # 단지 평균가 대비
    "from_peak": 0.25,           # 신고가 대비 하락률
    "jeonse_ratio": 0.25,        # 전세가율
    "official_price": 0.15       # 공시가격 대비
}

# 데이터 수집 설정
DATA_CONFIG = {
    "years_to_collect": 3,       # 수집할 년수
    "num_of_rows": 1000,         # API 호출당 최대 행 수
}
