"""
서울 아파트 저평가 분석 시스템 - API 클라이언트
"""

import requests
import xml.etree.ElementTree as ET
import pandas as pd
from datetime import datetime
from dateutil.relativedelta import relativedelta
import time
from config import API_KEYS, API_ENDPOINTS, SEOUL_GU_CODES, DATA_CONFIG


def parse_xml_to_dict(xml_string):
    """XML 응답을 딕셔너리 리스트로 변환"""
    try:
        root = ET.fromstring(xml_string)
        items = root.findall('.//item')
        result = []
        for item in items:
            row = {}
            for child in item:
                row[child.tag] = child.text.strip() if child.text else None
            result.append(row)
        return result
    except Exception as e:
        print(f"XML 파싱 오류: {e}")
        return []


def get_total_count(xml_string):
    """총 데이터 수 추출"""
    try:
        root = ET.fromstring(xml_string)
        total_count = root.find('.//totalCount')
        return int(total_count.text) if total_count is not None else 0
    except:
        return 0


def fetch_apt_trade_data(lawd_cd, deal_ymd, page_no=1, num_of_rows=1000):
    """
    아파트 매매 실거래가 데이터 조회

    Args:
        lawd_cd: 지역코드 (5자리)
        deal_ymd: 계약년월 (YYYYMM)
        page_no: 페이지 번호
        num_of_rows: 한 페이지 결과 수

    Returns:
        DataFrame
    """
    params = {
        "serviceKey": API_KEYS["PUBLIC_DATA"],
        "LAWD_CD": lawd_cd,
        "DEAL_YMD": deal_ymd,
        "pageNo": page_no,
        "numOfRows": num_of_rows
    }

    try:
        response = requests.get(API_ENDPOINTS["APT_TRADE"], params=params, timeout=30)
        response.raise_for_status()

        data = parse_xml_to_dict(response.text)
        if data:
            df = pd.DataFrame(data)
            df['data_type'] = 'trade'
            return df
        return pd.DataFrame()
    except Exception as e:
        print(f"매매 데이터 조회 오류 ({lawd_cd}, {deal_ymd}): {e}")
        return pd.DataFrame()


def fetch_apt_rent_data(lawd_cd, deal_ymd, page_no=1, num_of_rows=1000):
    """
    아파트 전월세 실거래가 데이터 조회

    Args:
        lawd_cd: 지역코드 (5자리)
        deal_ymd: 계약년월 (YYYYMM)
        page_no: 페이지 번호
        num_of_rows: 한 페이지 결과 수

    Returns:
        DataFrame
    """
    params = {
        "serviceKey": API_KEYS["PUBLIC_DATA"],
        "LAWD_CD": lawd_cd,
        "DEAL_YMD": deal_ymd,
        "pageNo": page_no,
        "numOfRows": num_of_rows
    }

    try:
        response = requests.get(API_ENDPOINTS["APT_RENT"], params=params, timeout=30)
        response.raise_for_status()

        data = parse_xml_to_dict(response.text)
        if data:
            df = pd.DataFrame(data)
            df['data_type'] = 'rent'
            return df
        return pd.DataFrame()
    except Exception as e:
        print(f"전월세 데이터 조회 오류 ({lawd_cd}, {deal_ymd}): {e}")
        return pd.DataFrame()


def fetch_official_price(pnu, stdr_year, dong_nm=None, ho_nm=None):
    """
    공시가격 데이터 조회 (vworld API)

    Args:
        pnu: 고유번호 (19자리)
        stdr_year: 기준연도 (YYYY)
        dong_nm: 동명 (선택)
        ho_nm: 호명 (선택)

    Returns:
        dict
    """
    params = {
        "key": API_KEYS["VWORLD"],
        "pnu": pnu,
        "stdrYear": stdr_year,
        "format": "json",
        "numOfRows": 100,
        "pageNo": 1
    }

    if dong_nm:
        params["dongNm"] = dong_nm
    if ho_nm:
        params["hoNm"] = ho_nm

    try:
        response = requests.get(API_ENDPOINTS["APT_PRICE"], params=params, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"공시가격 조회 오류 ({pnu}): {e}")
        return None


def get_date_range(years=3):
    """최근 N년간의 년월 리스트 생성"""
    end_date = datetime.now()
    start_date = end_date - relativedelta(years=years)

    date_list = []
    current = start_date
    while current <= end_date:
        date_list.append(current.strftime("%Y%m"))
        current += relativedelta(months=1)

    return date_list


def collect_trade_data_for_gu(gu_code, years=3, progress_callback=None):
    """
    특정 구의 매매 데이터 수집

    Args:
        gu_code: 구 코드
        years: 수집 년수
        progress_callback: 진행상황 콜백 함수

    Returns:
        DataFrame
    """
    date_list = get_date_range(years)
    all_data = []

    for i, deal_ymd in enumerate(date_list):
        if progress_callback:
            progress_callback(i / len(date_list), f"매매 데이터 수집 중: {deal_ymd}")

        df = fetch_apt_trade_data(gu_code, deal_ymd)
        if not df.empty:
            all_data.append(df)

        time.sleep(0.1)  # API 호출 제한 고려

    if all_data:
        return pd.concat(all_data, ignore_index=True)
    return pd.DataFrame()


def collect_rent_data_for_gu(gu_code, years=3, progress_callback=None):
    """
    특정 구의 전월세 데이터 수집

    Args:
        gu_code: 구 코드
        years: 수집 년수
        progress_callback: 진행상황 콜백 함수

    Returns:
        DataFrame
    """
    date_list = get_date_range(years)
    all_data = []

    for i, deal_ymd in enumerate(date_list):
        if progress_callback:
            progress_callback(i / len(date_list), f"전월세 데이터 수집 중: {deal_ymd}")

        df = fetch_apt_rent_data(gu_code, deal_ymd)
        if not df.empty:
            all_data.append(df)

        time.sleep(0.1)  # API 호출 제한 고려

    if all_data:
        return pd.concat(all_data, ignore_index=True)
    return pd.DataFrame()


def collect_all_data_for_gu(gu_code, years=3, progress_callback=None):
    """
    특정 구의 매매 + 전월세 데이터 모두 수집

    Args:
        gu_code: 구 코드
        years: 수집 년수
        progress_callback: 진행상황 콜백 함수

    Returns:
        tuple (trade_df, rent_df)
    """
    trade_df = collect_trade_data_for_gu(gu_code, years, progress_callback)
    rent_df = collect_rent_data_for_gu(gu_code, years, progress_callback)

    return trade_df, rent_df
