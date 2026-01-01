"""
서울 아파트 저평가 분석 시스템 - 분석 로직
"""

import pandas as pd
import numpy as np
from datetime import datetime
from config import SCORE_WEIGHTS


# ============================================
# 평형 그룹 정의
# ============================================
AREA_GROUPS = {
    '소형 (49㎡ 이하)': (0, 49),
    '중소형 (50-59㎡)': (50, 59),
    '중형 (60-74㎡)': (60, 74),
    '중대형 (75-84㎡)': (75, 84),
    '대형 (85-99㎡)': (85, 99),
    '초대형 (100㎡+)': (100, 9999),
}


# ============================================
# 서울 동별 급지 분류
# ============================================
DONG_TIER = {
    # 1급지: 강남 핵심
    '압구정동': 1, '청담동': 1, '삼성동': 1, '대치동': 1, '도곡동': 1,
    '반포동': 1, '잠원동': 1, '서초동': 1, '방배동': 1,
    '잠실동': 1, '신천동': 1, '송파동': 1,
    '한남동': 1, '이태원동': 1,
    '성수동1가': 1, '성수동2가': 1,

    # 2급지: 강남권 외곽 + 마용성
    '개포동': 2, '일원동': 2, '수서동': 2, '자곡동': 2, '율현동': 2,
    '문정동': 2, '가락동': 2, '오금동': 2, '방이동': 2,
    '역삼동': 2, '논현동': 2, '신사동': 2,
    '옥수동': 2, '금호동1가': 2, '금호동2가': 2, '금호동3가': 2, '금호동4가': 2,
    '용산동': 2, '이촌동': 2, '동빙고동': 2, '서빙고동': 2,
    '행당동': 2, '응봉동': 2, '왕십리동': 2,
    '연남동': 2, '연희동': 2, '망원동': 2, '합정동': 2, '상수동': 2, '서교동': 2,
    '아현동': 2, '공덕동': 2, '대흥동': 2, '마포동': 2,
    '목동': 2, '신정동': 2,
    '여의도동': 2, '당산동': 2,
    '흑석동': 2, '노량진동': 2, '상도동': 2,
    '신림동': 2, '봉천동': 2,
    '화곡동': 2, '등촌동': 2, '가양동': 2,
    '천호동': 2, '강일동': 2, '고덕동': 2, '암사동': 2, '명일동': 2,

    # 3급지: 기타 지역
}


# ============================================
# 구별 기본 급지 (동 정보 없을 때 사용)
# ============================================
GU_DEFAULT_TIER = {
    '강남구': 1, '서초구': 1, '송파구': 2, '용산구': 2,
    '성동구': 2, '광진구': 2, '마포구': 2, '영등포구': 2,
    '양천구': 2, '강동구': 2, '동작구': 2,
    '종로구': 3, '중구': 3, '성북구': 3, '강북구': 3,
    '도봉구': 3, '노원구': 3, '동대문구': 3, '중랑구': 3,
    '서대문구': 3, '은평구': 3, '구로구': 3, '금천구': 3,
    '관악구': 3, '강서구': 3,
}


def clean_price(price_str):
    """가격 문자열을 숫자로 변환 (만원 단위)"""
    if price_str is None or pd.isna(price_str):
        return None
    try:
        return int(str(price_str).replace(",", "").replace(" ", ""))
    except:
        return None


def clean_area(area_str):
    """면적 문자열을 숫자로 변환"""
    if area_str is None or pd.isna(area_str):
        return None
    try:
        return float(str(area_str).replace(" ", ""))
    except:
        return None


def get_area_group(area):
    """전용면적을 평형 그룹으로 분류"""
    if area is None or pd.isna(area):
        return '미분류'

    for group_name, (min_area, max_area) in AREA_GROUPS.items():
        if min_area <= area <= max_area:
            return group_name
    return '미분류'


def get_area_group_simple(area):
    """전용면적을 간단한 평형대로 분류 (국민평형 기준)"""
    if area is None or pd.isna(area):
        return None

    # 국민평형 기준 (±3㎡ 허용)
    if area <= 52:
        return 50  # 소형
    elif area <= 62:
        return 59  # 국민평형 (20평대)
    elif area <= 77:
        return 74  # 중형 (25평대)
    elif area <= 87:
        return 84  # 국민평형 (34평대)
    elif area <= 102:
        return 99  # 대형 (40평대)
    else:
        return 115  # 초대형


def get_dong_tier(dong_name, gu_name=None):
    """동 이름으로 급지 반환"""
    if dong_name and dong_name in DONG_TIER:
        return DONG_TIER[dong_name]
    if gu_name and gu_name in GU_DEFAULT_TIER:
        return GU_DEFAULT_TIER[gu_name]
    return 3  # 기본값


def get_gu_name_from_code(sgg_cd):
    """지역코드에서 구 이름 추출"""
    from config import SEOUL_GU_CODES
    return SEOUL_GU_CODES.get(str(sgg_cd), '알수없음')


def preprocess_trade_data(df):
    """매매 데이터 전처리"""
    if df.empty:
        return df

    df = df.copy()

    # 가격 정제
    df['dealAmount_clean'] = df['dealAmount'].apply(clean_price)

    # 면적 정제
    df['excluUseAr_clean'] = df['excluUseAr'].apply(clean_area)

    # 날짜 생성
    df['dealDate'] = pd.to_datetime(
        df['dealYear'].astype(str) + '-' +
        df['dealMonth'].astype(str).str.zfill(2) + '-' +
        df['dealDay'].astype(str).str.zfill(2),
        errors='coerce'
    )

    # 평당가 계산 (만원/㎡)
    df['price_per_sqm'] = df.apply(
        lambda x: x['dealAmount_clean'] / x['excluUseAr_clean']
        if x['excluUseAr_clean'] and x['excluUseAr_clean'] > 0 else None,
        axis=1
    )

    # 평당가 (평 단위, 1평 = 3.3058㎡)
    df['price_per_pyeong'] = df.apply(
        lambda x: x['price_per_sqm'] * 3.3058 if x['price_per_sqm'] else None,
        axis=1
    )

    # 평형 그룹
    df['area_group'] = df['excluUseAr_clean'].apply(get_area_group)
    df['area_group_simple'] = df['excluUseAr_clean'].apply(get_area_group_simple)

    # 층수 정제
    df['floor_clean'] = pd.to_numeric(df['floor'], errors='coerce')

    # 건축년도 정제
    df['buildYear_clean'] = pd.to_numeric(df['buildYear'], errors='coerce')

    # 구 이름 추가
    df['guNm'] = df['sggCd'].apply(get_gu_name_from_code)

    # 급지 분류
    df['tier'] = df.apply(
        lambda x: get_dong_tier(x.get('umdNm'), x.get('guNm')),
        axis=1
    )

    # 해제 거래 제외
    df = df[df['cdealType'].isna() | (df['cdealType'] == '') | (df['cdealType'] == ' ')]

    return df


def preprocess_rent_data(df):
    """전월세 데이터 전처리"""
    if df.empty:
        return df

    df = df.copy()

    # 보증금 정제
    df['deposit_clean'] = df['deposit'].apply(clean_price)

    # 월세 정제
    df['monthlyRent_clean'] = df['monthlyRent'].apply(clean_price)

    # 면적 정제
    df['excluUseAr_clean'] = df['excluUseAr'].apply(clean_area)

    # 날짜 생성
    df['dealDate'] = pd.to_datetime(
        df['dealYear'].astype(str) + '-' +
        df['dealMonth'].astype(str).str.zfill(2) + '-' +
        df['dealDay'].astype(str).str.zfill(2),
        errors='coerce'
    )

    # 전세 여부
    df['is_jeonse'] = df['monthlyRent_clean'] == 0

    # 평형 그룹
    df['area_group_simple'] = df['excluUseAr_clean'].apply(get_area_group_simple)

    return df


def calculate_dong_statistics(trade_df, months=6):
    """동별 평당가 통계 계산"""
    if trade_df.empty:
        return pd.DataFrame()

    cutoff_date = datetime.now() - pd.DateOffset(months=months)
    recent = trade_df[trade_df['dealDate'] >= cutoff_date]

    if recent.empty:
        recent = trade_df

    # 동 + 평형그룹별 평당가 통계
    dong_stats = recent.groupby(['umdNm', 'area_group_simple']).agg({
        'price_per_pyeong': ['mean', 'median', 'std', 'count'],
        'tier': 'first'
    }).reset_index()
    dong_stats.columns = ['umdNm', 'area_group_simple', 'dong_avg_ppp', 'dong_median_ppp',
                          'dong_std_ppp', 'dong_trade_count', 'tier']

    return dong_stats


def calculate_tier_statistics(trade_df, months=6):
    """급지별 평당가 통계 계산"""
    if trade_df.empty:
        return pd.DataFrame()

    cutoff_date = datetime.now() - pd.DateOffset(months=months)
    recent = trade_df[trade_df['dealDate'] >= cutoff_date]

    if recent.empty:
        recent = trade_df

    # 급지 + 평형그룹별 평당가 통계
    tier_stats = recent.groupby(['tier', 'area_group_simple']).agg({
        'price_per_pyeong': ['mean', 'median', 'std', 'count']
    }).reset_index()
    tier_stats.columns = ['tier', 'area_group_simple', 'tier_avg_ppp', 'tier_median_ppp',
                          'tier_std_ppp', 'tier_trade_count']

    return tier_stats


def calculate_apt_statistics(trade_df, rent_df, months=6):
    """
    아파트별 통계 계산 (평형 그룹별)
    """
    if trade_df.empty:
        return pd.DataFrame()

    cutoff_date = datetime.now() - pd.DateOffset(months=months)

    # 동별, 급지별 통계 미리 계산
    dong_stats = calculate_dong_statistics(trade_df, months)
    tier_stats = calculate_tier_statistics(trade_df, months)

    # 아파트 + 평형그룹별 그룹화
    apt_stats = []

    for (apt_seq, area_group), group in trade_df.groupby(['aptSeq', 'area_group_simple']):
        if apt_seq is None or area_group is None:
            continue

        # 기본 정보
        latest = group.sort_values('dealDate').iloc[-1]
        apt_info = {
            'aptSeq': apt_seq,
            'aptNm': latest.get('aptNm'),
            'umdNm': latest.get('umdNm'),
            'guNm': latest.get('guNm'),
            'sggCd': latest.get('sggCd'),
            'area_group': latest.get('area_group'),
            'area_group_simple': area_group,
            'excluUseAr': latest.get('excluUseAr_clean'),
            'buildYear': latest.get('buildYear_clean'),
            'tier': latest.get('tier'),
        }

        # 전체 기간 통계
        apt_info['total_trades'] = len(group)
        apt_info['max_price'] = group['dealAmount_clean'].max()
        apt_info['min_price'] = group['dealAmount_clean'].min()
        apt_info['max_ppp'] = group['price_per_pyeong'].max()  # 최고 평당가
        apt_info['min_ppp'] = group['price_per_pyeong'].min()  # 최저 평당가

        # 최근 거래
        recent = group[group['dealDate'] >= cutoff_date]
        if len(recent) > 0:
            apt_info['recent_trades'] = len(recent)
            apt_info['recent_avg_price'] = recent['dealAmount_clean'].mean()
            apt_info['recent_avg_ppp'] = recent['price_per_pyeong'].mean()

            latest_trade = recent.sort_values('dealDate').iloc[-1]
        else:
            apt_info['recent_trades'] = 0
            apt_info['recent_avg_price'] = group['dealAmount_clean'].mean()
            apt_info['recent_avg_ppp'] = group['price_per_pyeong'].mean()
            latest_trade = group.sort_values('dealDate').iloc[-1]

        apt_info['latest_price'] = latest_trade['dealAmount_clean']
        apt_info['latest_ppp'] = latest_trade['price_per_pyeong']
        apt_info['latest_date'] = latest_trade['dealDate']
        apt_info['latest_floor'] = latest_trade['floor_clean']
        apt_info['latest_dealing_type'] = latest_trade.get('dealingGbn')

        apt_stats.append(apt_info)

    apt_stats_df = pd.DataFrame(apt_stats)

    if apt_stats_df.empty:
        return apt_stats_df

    # 동별 통계 병합
    if not dong_stats.empty:
        apt_stats_df = apt_stats_df.merge(
            dong_stats[['umdNm', 'area_group_simple', 'dong_avg_ppp', 'dong_median_ppp', 'dong_trade_count']],
            on=['umdNm', 'area_group_simple'],
            how='left'
        )

    # 급지별 통계 병합
    if not tier_stats.empty:
        apt_stats_df = apt_stats_df.merge(
            tier_stats[['tier', 'area_group_simple', 'tier_avg_ppp', 'tier_median_ppp', 'tier_trade_count']],
            on=['tier', 'area_group_simple'],
            how='left'
        )

    # 동 평균 대비 비율
    apt_stats_df['vs_dong_avg'] = apt_stats_df.apply(
        lambda x: ((x['latest_ppp'] / x['dong_avg_ppp']) - 1) * 100
        if x.get('dong_avg_ppp') and x.get('latest_ppp') else None,
        axis=1
    )

    # 급지 평균 대비 비율
    apt_stats_df['vs_tier_avg'] = apt_stats_df.apply(
        lambda x: ((x['latest_ppp'] / x['tier_avg_ppp']) - 1) * 100
        if x.get('tier_avg_ppp') and x.get('latest_ppp') else None,
        axis=1
    )

    # 전세가율 계산
    if not rent_df.empty:
        apt_stats_df = calculate_jeonse_ratio(apt_stats_df, rent_df, months)

    return apt_stats_df


def calculate_jeonse_ratio(apt_stats_df, rent_df, months=6):
    """전세가율 계산 (평형 그룹별)"""
    if rent_df.empty:
        apt_stats_df['jeonse_avg'] = None
        apt_stats_df['jeonse_ratio'] = None
        return apt_stats_df

    cutoff_date = datetime.now() - pd.DateOffset(months=months)
    jeonse_df = rent_df[rent_df['is_jeonse'] == True].copy()

    if jeonse_df.empty:
        apt_stats_df['jeonse_avg'] = None
        apt_stats_df['jeonse_ratio'] = None
        return apt_stats_df

    # 아파트 + 평형그룹별 전세 평균
    recent_jeonse = jeonse_df[jeonse_df['dealDate'] >= cutoff_date]
    if recent_jeonse.empty:
        recent_jeonse = jeonse_df

    jeonse_stats = recent_jeonse.groupby(['aptSeq', 'area_group_simple']).agg({
        'deposit_clean': 'mean'
    }).reset_index()
    jeonse_stats.columns = ['aptSeq', 'area_group_simple', 'jeonse_avg']

    apt_stats_df = apt_stats_df.merge(jeonse_stats, on=['aptSeq', 'area_group_simple'], how='left')

    apt_stats_df['jeonse_ratio'] = apt_stats_df.apply(
        lambda x: (x['jeonse_avg'] / x['latest_price'] * 100)
        if x.get('jeonse_avg') and x.get('latest_price') and x['latest_price'] > 0 else None,
        axis=1
    )

    return apt_stats_df


def calculate_undervalue_score(apt_stats_df):
    """
    저평가 종합 점수 계산

    점수 구성:
    - A. 단지 평균 대비 (25%): 최근 평균가 대비 현재가
    - B. 신고가 대비 (20%): 역대 최고가 대비 하락률
    - C. 전세가율 (20%): 전세가율이 높을수록 안전
    - D. 동 평균 대비 (15%): 같은 동 평균 평당가 대비
    - E. 급지 평균 대비 (10%): 같은 급지 평균 평당가 대비
    - F. 층수 보정 (10%): 고층인데 저가면 보너스
    """
    if apt_stats_df.empty:
        return apt_stats_df

    df = apt_stats_df.copy()

    # A. 단지 평균 대비 점수 (0-100)
    df['score_apt_avg'] = df.apply(
        lambda x: max(0, min(100, (x['recent_avg_ppp'] - x['latest_ppp']) / x['recent_avg_ppp'] * 100 * 2 + 50))
        if x.get('recent_avg_ppp') and x.get('latest_ppp') and x['recent_avg_ppp'] > 0 else 50,
        axis=1
    )

    # B. 신고가 대비 점수 (0-100)
    df['score_from_peak'] = df.apply(
        lambda x: max(0, min(100, (x['max_ppp'] - x['latest_ppp']) / x['max_ppp'] * 100 * 1.5 + 30))
        if x.get('max_ppp') and x.get('latest_ppp') and x['max_ppp'] > 0 else 30,
        axis=1
    )

    # C. 전세가율 점수 (0-100)
    df['score_jeonse'] = df.apply(
        lambda x: min(100, max(0, (x['jeonse_ratio'] - 50) * 2))
        if x.get('jeonse_ratio') else 50,
        axis=1
    )

    # D. 동 평균 대비 점수 (0-100)
    # vs_dong_avg가 음수면 평균보다 저렴 = 높은 점수
    df['score_dong'] = df.apply(
        lambda x: max(0, min(100, 50 - x['vs_dong_avg'] * 2))
        if x.get('vs_dong_avg') is not None else 50,
        axis=1
    )

    # E. 급지 평균 대비 점수 (0-100)
    df['score_tier'] = df.apply(
        lambda x: max(0, min(100, 50 - x['vs_tier_avg'] * 2))
        if x.get('vs_tier_avg') is not None else 50,
        axis=1
    )

    # F. 층수 보정 점수 (0-100)
    avg_floor = df['latest_floor'].median() if df['latest_floor'].notna().any() else 10
    df['score_floor'] = df.apply(
        lambda x: 50 + (x['latest_floor'] - avg_floor) * 2
        if x.get('latest_floor') else 50,
        axis=1
    )
    df['score_floor'] = df['score_floor'].clip(0, 100)

    # 종합 점수 계산 (가중치 적용)
    df['total_score'] = (
        df['score_apt_avg'] * 0.25 +
        df['score_from_peak'] * 0.20 +
        df['score_jeonse'] * 0.20 +
        df['score_dong'] * 0.15 +
        df['score_tier'] * 0.10 +
        df['score_floor'] * 0.10
    )

    # 직거래 보너스
    df['total_score'] = df.apply(
        lambda x: min(100, x['total_score'] + 3) if x.get('latest_dealing_type') == '직거래' else x['total_score'],
        axis=1
    )

    df['total_score'] = df['total_score'].clip(0, 100)

    # 등급 부여
    df['grade'] = pd.cut(
        df['total_score'],
        bins=[0, 40, 55, 70, 85, 100],
        labels=['E (고평가)', 'D (보통)', 'C (적정)', 'B (저평가)', 'A (강력추천)']
    )

    # 급지 라벨
    df['tier_label'] = df['tier'].map({1: '1급지 (강남핵심)', 2: '2급지 (강남권/마용성)', 3: '3급지 (기타)'})

    return df


def filter_data_by_period(df, start_date=None, end_date=None):
    """기간별 데이터 필터링"""
    if df.empty:
        return df

    filtered = df.copy()

    if start_date:
        filtered = filtered[filtered['dealDate'] >= pd.to_datetime(start_date)]
    if end_date:
        filtered = filtered[filtered['dealDate'] <= pd.to_datetime(end_date)]

    return filtered


def filter_data_by_area(df, min_area=None, max_area=None):
    """면적별 데이터 필터링"""
    if df.empty:
        return df

    filtered = df.copy()

    if min_area:
        filtered = filtered[filtered['excluUseAr_clean'] >= min_area]
    if max_area:
        filtered = filtered[filtered['excluUseAr_clean'] <= max_area]

    return filtered


def filter_data_by_price(df, min_price=None, max_price=None):
    """가격별 데이터 필터링"""
    if df.empty:
        return df

    filtered = df.copy()

    if min_price:
        filtered = filtered[filtered['dealAmount_clean'] >= min_price]
    if max_price:
        filtered = filtered[filtered['dealAmount_clean'] <= max_price]

    return filtered


def filter_stats_by_area_group(apt_stats_df, area_groups=None):
    """평형 그룹별 필터링"""
    if apt_stats_df.empty or not area_groups:
        return apt_stats_df

    return apt_stats_df[apt_stats_df['area_group'].isin(area_groups)]


def filter_stats_by_tier(apt_stats_df, tiers=None):
    """급지별 필터링"""
    if apt_stats_df.empty or not tiers:
        return apt_stats_df

    return apt_stats_df[apt_stats_df['tier'].isin(tiers)]


def get_price_trend(trade_df, apt_seq, area_group_simple=None):
    """특정 아파트의 가격 추이 (평형 그룹별)"""
    if trade_df.empty:
        return pd.DataFrame()

    apt_data = trade_df[trade_df['aptSeq'] == apt_seq].copy()

    if area_group_simple:
        apt_data = apt_data[apt_data['area_group_simple'] == area_group_simple]

    if apt_data.empty:
        return pd.DataFrame()

    apt_data['year_month'] = apt_data['dealDate'].dt.to_period('M')
    trend = apt_data.groupby('year_month').agg({
        'dealAmount_clean': ['mean', 'min', 'max', 'count'],
        'price_per_pyeong': ['mean', 'min', 'max']
    }).reset_index()
    trend.columns = ['year_month', 'avg_price', 'min_price', 'max_price', 'trade_count',
                     'avg_ppp', 'min_ppp', 'max_ppp']
    trend['year_month'] = trend['year_month'].astype(str)

    return trend


def get_dong_comparison(apt_stats_df, dong_name, area_group_simple=None):
    """같은 동 내 아파트 비교"""
    if apt_stats_df.empty:
        return pd.DataFrame()

    filtered = apt_stats_df[apt_stats_df['umdNm'] == dong_name]

    if area_group_simple:
        filtered = filtered[filtered['area_group_simple'] == area_group_simple]

    return filtered.sort_values('latest_ppp')


def get_tier_comparison(apt_stats_df, tier, area_group_simple=None):
    """같은 급지 내 아파트 비교"""
    if apt_stats_df.empty:
        return pd.DataFrame()

    filtered = apt_stats_df[apt_stats_df['tier'] == tier]

    if area_group_simple:
        filtered = filtered[filtered['area_group_simple'] == area_group_simple]

    return filtered.sort_values('latest_ppp')


def get_top_undervalued(apt_stats_df, top_n=20):
    """저평가 상위 아파트 추출"""
    if apt_stats_df.empty:
        return pd.DataFrame()

    return apt_stats_df.nlargest(top_n, 'total_score')


def get_area_group_summary(apt_stats_df):
    """평형 그룹별 요약 통계"""
    if apt_stats_df.empty:
        return pd.DataFrame()

    summary = apt_stats_df.groupby('area_group').agg({
        'latest_ppp': ['mean', 'median', 'min', 'max', 'count'],
        'total_score': 'mean'
    }).reset_index()
    summary.columns = ['area_group', 'avg_ppp', 'median_ppp', 'min_ppp', 'max_ppp',
                       'count', 'avg_score']

    return summary


def get_dong_summary(apt_stats_df):
    """동별 요약 통계"""
    if apt_stats_df.empty:
        return pd.DataFrame()

    summary = apt_stats_df.groupby(['umdNm', 'tier']).agg({
        'latest_ppp': ['mean', 'median', 'count'],
        'total_score': 'mean'
    }).reset_index()
    summary.columns = ['umdNm', 'tier', 'avg_ppp', 'median_ppp', 'count', 'avg_score']

    return summary.sort_values('avg_ppp', ascending=False)
