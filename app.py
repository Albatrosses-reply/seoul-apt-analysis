"""
서울 아파트 저평가 분석 시스템 - Streamlit 대시보드
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from config import SEOUL_GU_CODES, SEOUL_GU_NAMES
from api_client import collect_trade_data_for_gu, collect_rent_data_for_gu
from analysis import (
    preprocess_trade_data,
    preprocess_rent_data,
    calculate_apt_statistics,
    calculate_undervalue_score,
    get_price_trend,
    get_top_undervalued,
    get_dong_comparison,
    get_tier_comparison,
    get_area_group_summary,
    get_dong_summary,
    filter_data_by_period,
    filter_data_by_area,
    filter_data_by_price,
    filter_stats_by_area_group,
    filter_stats_by_tier,
    AREA_GROUPS
)

# 페이지 설정
st.set_page_config(
    page_title="서울 아파트 저평가 분석",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 세션 상태 초기화
if 'trade_data' not in st.session_state:
    st.session_state.trade_data = None
if 'rent_data' not in st.session_state:
    st.session_state.rent_data = None
if 'apt_stats' not in st.session_state:
    st.session_state.apt_stats = None
if 'selected_gu' not in st.session_state:
    st.session_state.selected_gu = None


def format_price(price):
    """가격 포맷팅 (억/만원)"""
    if price is None or pd.isna(price):
        return "-"
    price = float(price)
    if price >= 10000:
        억 = int(price // 10000)
        만 = int(price % 10000)
        if 만 > 0:
            return f"{억}억 {만:,}만"
        return f"{억}억"
    return f"{int(price):,}만"


def format_ppp(ppp):
    """평당가 포맷팅"""
    if ppp is None or pd.isna(ppp):
        return "-"
    return f"{int(ppp):,}만/평"


def format_percent(value, suffix="%"):
    """퍼센트 포맷팅"""
    if value is None or pd.isna(value):
        return "-"
    return f"{value:+.1f}{suffix}"


def main():
    # 헤더
    st.title("🏠 서울 아파트 저평가 분석 시스템")
    st.markdown("---")

    # 사이드바 - 설정
    with st.sidebar:
        st.header("⚙️ 설정")

        # 지역 선택
        st.subheader("📍 지역 선택")
        selected_gu_name = st.selectbox(
            "구 선택",
            options=list(SEOUL_GU_NAMES.keys()),
            index=list(SEOUL_GU_NAMES.keys()).index("강남구") if "강남구" in SEOUL_GU_NAMES else 0
        )
        selected_gu_code = SEOUL_GU_NAMES[selected_gu_name]

        # 데이터 수집 기간
        st.subheader("📅 데이터 기간")
        years_option = st.radio(
            "수집 기간",
            options=[1, 2, 3],
            index=2,
            format_func=lambda x: f"최근 {x}년",
            horizontal=True
        )

        # 데이터 수집 버튼
        st.markdown("---")
        if st.button("🔄 데이터 수집", type="primary", use_container_width=True):
            with st.spinner(f"{selected_gu_name} 데이터 수집 중..."):
                progress_bar = st.progress(0)
                status_text = st.empty()

                status_text.text("매매 데이터 수집 중...")
                trade_df = collect_trade_data_for_gu(selected_gu_code, years_option)
                progress_bar.progress(0.5)

                status_text.text("전월세 데이터 수집 중...")
                rent_df = collect_rent_data_for_gu(selected_gu_code, years_option)
                progress_bar.progress(1.0)

                st.session_state.trade_data = trade_df
                st.session_state.rent_data = rent_df
                st.session_state.selected_gu = selected_gu_name

                status_text.text("데이터 수집 완료!")
                st.success(f"✅ {selected_gu_name} 데이터 수집 완료!")
                st.rerun()

        # 필터링 옵션
        st.markdown("---")
        st.subheader("🔍 필터링")

        # 분석 기간 필터
        period_filter = st.selectbox(
            "분석 기간",
            options=["전체", "최근 1개월", "최근 3개월", "최근 6개월", "최근 1년", "최근 2년"],
            index=3
        )

        period_map = {
            "전체": relativedelta(years=10),
            "최근 1개월": relativedelta(months=1),
            "최근 3개월": relativedelta(months=3),
            "최근 6개월": relativedelta(months=6),
            "최근 1년": relativedelta(years=1),
            "최근 2년": relativedelta(years=2),
        }
        end_date = datetime.now()
        start_date = end_date - period_map.get(period_filter, relativedelta(months=6))

        # 평형 그룹 필터
        st.markdown("##### 평형 그룹")
        area_group_options = list(AREA_GROUPS.keys())
        selected_area_groups = st.multiselect(
            "선택 (전체 선택 시 비워두세요)",
            options=area_group_options,
            default=[]
        )

        # 급지 필터
        st.markdown("##### 급지")
        tier_options = {1: "1급지 (강남핵심)", 2: "2급지 (강남권/마용성)", 3: "3급지 (기타)"}
        selected_tiers = st.multiselect(
            "선택 (전체 선택 시 비워두세요)",
            options=list(tier_options.keys()),
            format_func=lambda x: tier_options[x],
            default=[]
        )

        # 가격 필터
        st.markdown("##### 가격 (만원)")
        price_col1, price_col2 = st.columns(2)
        with price_col1:
            min_price = st.number_input("최소", value=0, min_value=0, step=10000, key="min_price")
        with price_col2:
            max_price = st.number_input("최대", value=500000, min_value=0, step=10000, key="max_price")

    # 메인 컨텐츠
    if st.session_state.trade_data is not None and not st.session_state.trade_data.empty:
        trade_df = st.session_state.trade_data
        rent_df = st.session_state.rent_data if st.session_state.rent_data is not None else pd.DataFrame()

        # 데이터 전처리
        trade_df = preprocess_trade_data(trade_df)
        rent_df = preprocess_rent_data(rent_df) if not rent_df.empty else rent_df

        # 필터링 적용
        filtered_trade = filter_data_by_period(trade_df, start_date, end_date)
        filtered_trade = filter_data_by_price(filtered_trade,
                                               min_price if min_price > 0 else None,
                                               max_price if max_price < 500000 else None)

        filtered_rent = filter_data_by_period(rent_df, start_date, end_date) if not rent_df.empty else rent_df

        # 통계 계산
        apt_stats = calculate_apt_statistics(filtered_trade, filtered_rent)
        apt_stats = calculate_undervalue_score(apt_stats)

        # 평형/급지 필터 적용
        if selected_area_groups:
            apt_stats = filter_stats_by_area_group(apt_stats, selected_area_groups)
        if selected_tiers:
            apt_stats = filter_stats_by_tier(apt_stats, selected_tiers)

        st.session_state.apt_stats = apt_stats

        # 상단 요약 지표
        st.subheader(f"📊 {st.session_state.selected_gu} 요약")

        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric("총 거래 건수", f"{len(filtered_trade):,}건")
        with col2:
            avg_price = filtered_trade['dealAmount_clean'].mean()
            st.metric("평균 거래가", format_price(avg_price))
        with col3:
            avg_ppp = filtered_trade['price_per_pyeong'].mean()
            st.metric("평균 평당가", format_ppp(avg_ppp))
        with col4:
            st.metric("분석 단지 수", f"{len(apt_stats):,}개")
        with col5:
            undervalued_count = len(apt_stats[apt_stats['total_score'] >= 70]) if not apt_stats.empty else 0
            st.metric("저평가 단지 (B↑)", f"{undervalued_count}개")

        st.markdown("---")

        # 탭 구성
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "🏆 저평가 순위", "📈 시세 분석", "🏘️ 동별 비교", "📊 평형별 분석", "📋 전체 데이터"
        ])

        with tab1:
            st.subheader("🏆 저평가 아파트 TOP 20")

            if not apt_stats.empty:
                top_undervalued = get_top_undervalued(apt_stats, 20)

                # 테이블 표시
                display_df = top_undervalued[[
                    'aptNm', 'umdNm', 'area_group', 'tier_label',
                    'latest_price', 'latest_ppp', 'vs_dong_avg', 'vs_tier_avg',
                    'jeonse_ratio', 'total_score', 'grade'
                ]].copy()

                display_df.columns = [
                    '아파트명', '법정동', '평형', '급지',
                    '최근거래가', '평당가', '동평균대비', '급지평균대비',
                    '전세가율', '종합점수', '등급'
                ]

                display_df['최근거래가'] = display_df['최근거래가'].apply(format_price)
                display_df['평당가'] = display_df['평당가'].apply(format_ppp)
                display_df['동평균대비'] = display_df['동평균대비'].apply(lambda x: format_percent(x))
                display_df['급지평균대비'] = display_df['급지평균대비'].apply(lambda x: format_percent(x))
                display_df['전세가율'] = display_df['전세가율'].apply(lambda x: f"{x:.1f}%" if pd.notna(x) else "-")
                display_df['종합점수'] = display_df['종합점수'].apply(lambda x: f"{x:.1f}")

                st.dataframe(display_df, use_container_width=True, hide_index=True)

                # 점수 구성 설명
                st.markdown("---")
                st.markdown("""
                **📌 저평가 점수 구성**
                | 지표 | 가중치 | 설명 |
                |------|--------|------|
                | 단지 평균 대비 | 25% | 같은 단지+평형 최근 평균 평당가 대비 |
                | 신고가 대비 | 20% | 역대 최고 평당가 대비 하락률 |
                | 전세가율 | 20% | 전세가/매매가 비율 (높을수록 안전) |
                | **동 평균 대비** | 15% | 같은 동 같은 평형 평균 대비 |
                | **급지 평균 대비** | 10% | 같은 급지 같은 평형 평균 대비 |
                | 층수 보정 | 10% | 고층인데 저가면 보너스 |
                """)

                # 등급 분포 차트
                st.markdown("---")
                col1, col2 = st.columns(2)

                with col1:
                    grade_counts = apt_stats['grade'].value_counts().reset_index()
                    grade_counts.columns = ['등급', '개수']
                    fig_grade = px.pie(grade_counts, values='개수', names='등급',
                                       title='등급별 분포',
                                       color_discrete_sequence=px.colors.qualitative.Set3)
                    st.plotly_chart(fig_grade, use_container_width=True)

                with col2:
                    fig_score = px.histogram(apt_stats, x='total_score', nbins=20,
                                             title='점수 분포',
                                             labels={'total_score': '종합점수', 'count': '개수'})
                    fig_score.add_vline(x=70, line_dash="dash", line_color="red",
                                        annotation_text="저평가 기준 (70점)")
                    st.plotly_chart(fig_score, use_container_width=True)

        with tab2:
            st.subheader("📈 아파트 시세 분석")

            if not apt_stats.empty:
                # 아파트 + 평형 선택
                col1, col2 = st.columns(2)
                with col1:
                    apt_list = apt_stats.sort_values('total_score', ascending=False)['aptNm'].unique().tolist()
                    selected_apt = st.selectbox("아파트 선택", options=apt_list)

                with col2:
                    if selected_apt:
                        apt_area_groups = apt_stats[apt_stats['aptNm'] == selected_apt]['area_group'].unique().tolist()
                        selected_area = st.selectbox("평형 선택", options=apt_area_groups)

                if selected_apt and selected_area:
                    apt_info = apt_stats[(apt_stats['aptNm'] == selected_apt) &
                                         (apt_stats['area_group'] == selected_area)].iloc[0]
                    apt_seq = apt_info['aptSeq']
                    area_simple = apt_info['area_group_simple']

                    # 상세 정보
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("종합점수", f"{apt_info['total_score']:.1f}")
                        st.metric("등급", str(apt_info['grade']))
                    with col2:
                        st.metric("최근거래가", format_price(apt_info['latest_price']))
                        st.metric("평당가", format_ppp(apt_info['latest_ppp']))
                    with col3:
                        st.metric("동 평균 대비", format_percent(apt_info.get('vs_dong_avg')))
                        st.metric("급지 평균 대비", format_percent(apt_info.get('vs_tier_avg')))
                    with col4:
                        jeonse_str = f"{apt_info['jeonse_ratio']:.1f}%" if pd.notna(apt_info.get('jeonse_ratio')) else "-"
                        st.metric("전세가율", jeonse_str)
                        st.metric("급지", apt_info.get('tier_label', '-'))

                    # 가격 추이 차트
                    st.markdown("---")
                    trend_data = get_price_trend(trade_df, apt_seq, area_simple)

                    if not trend_data.empty:
                        fig_trend = go.Figure()
                        fig_trend.add_trace(go.Scatter(
                            x=trend_data['year_month'], y=trend_data['avg_ppp'],
                            mode='lines+markers', name='평당가 (평균)',
                            line=dict(color='blue', width=2)
                        ))
                        fig_trend.add_trace(go.Scatter(
                            x=trend_data['year_month'], y=trend_data['max_ppp'],
                            mode='lines', name='평당가 (최고)',
                            line=dict(color='red', dash='dash')
                        ))
                        fig_trend.add_trace(go.Scatter(
                            x=trend_data['year_month'], y=trend_data['min_ppp'],
                            mode='lines', name='평당가 (최저)',
                            line=dict(color='green', dash='dash')
                        ))
                        fig_trend.update_layout(
                            title=f'{selected_apt} ({selected_area}) 평당가 추이',
                            xaxis_title='기간', yaxis_title='평당가 (만원/평)',
                            hovermode='x unified'
                        )
                        st.plotly_chart(fig_trend, use_container_width=True)

                        # 거래량 차트
                        fig_volume = px.bar(trend_data, x='year_month', y='trade_count',
                                           title='월별 거래량',
                                           labels={'year_month': '기간', 'trade_count': '거래 건수'})
                        st.plotly_chart(fig_volume, use_container_width=True)

        with tab3:
            st.subheader("🏘️ 동별 비교")

            if not apt_stats.empty:
                # 동별 요약
                dong_summary = get_dong_summary(apt_stats)

                if not dong_summary.empty:
                    col1, col2 = st.columns([1, 2])

                    with col1:
                        st.markdown("##### 동별 평균 평당가")
                        display_dong = dong_summary.copy()
                        display_dong['tier_label'] = display_dong['tier'].map(
                            {1: '1급지', 2: '2급지', 3: '3급지'})
                        display_dong['avg_ppp'] = display_dong['avg_ppp'].apply(lambda x: f"{int(x):,}")
                        display_dong = display_dong[['umdNm', 'tier_label', 'avg_ppp', 'count']]
                        display_dong.columns = ['법정동', '급지', '평균평당가', '거래수']
                        st.dataframe(display_dong, use_container_width=True, hide_index=True)

                    with col2:
                        # 동별 평당가 차트
                        fig_dong = px.bar(
                            dong_summary.head(15),
                            x='umdNm', y='avg_ppp',
                            color='tier',
                            title='동별 평균 평당가 (상위 15개 동)',
                            labels={'umdNm': '법정동', 'avg_ppp': '평균 평당가', 'tier': '급지'},
                            color_continuous_scale='RdYlGn_r'
                        )
                        st.plotly_chart(fig_dong, use_container_width=True)

                # 동 선택하여 상세 비교
                st.markdown("---")
                dong_list = apt_stats['umdNm'].unique().tolist()
                selected_dong = st.selectbox("동 선택하여 상세 비교", options=dong_list)

                if selected_dong:
                    dong_comparison = get_dong_comparison(apt_stats, selected_dong)

                    if not dong_comparison.empty:
                        st.markdown(f"##### {selected_dong} 아파트 평당가 비교")

                        display_comp = dong_comparison[[
                            'aptNm', 'area_group', 'latest_ppp', 'vs_dong_avg', 'total_score', 'grade'
                        ]].copy()
                        display_comp.columns = ['아파트명', '평형', '평당가', '동평균대비', '점수', '등급']
                        display_comp['평당가'] = display_comp['평당가'].apply(format_ppp)
                        display_comp['동평균대비'] = display_comp['동평균대비'].apply(format_percent)
                        display_comp['점수'] = display_comp['점수'].apply(lambda x: f"{x:.1f}")

                        st.dataframe(display_comp, use_container_width=True, hide_index=True)

        with tab4:
            st.subheader("📊 평형별 분석")

            if not apt_stats.empty:
                # 평형 그룹별 요약
                area_summary = get_area_group_summary(apt_stats)

                if not area_summary.empty:
                    col1, col2 = st.columns(2)

                    with col1:
                        st.markdown("##### 평형별 평당가 통계")
                        display_area = area_summary.copy()
                        display_area['avg_ppp'] = display_area['avg_ppp'].apply(lambda x: f"{int(x):,}")
                        display_area['median_ppp'] = display_area['median_ppp'].apply(lambda x: f"{int(x):,}")
                        display_area['avg_score'] = display_area['avg_score'].apply(lambda x: f"{x:.1f}")
                        display_area = display_area[['area_group', 'avg_ppp', 'median_ppp', 'count', 'avg_score']]
                        display_area.columns = ['평형', '평균평당가', '중간평당가', '거래수', '평균점수']
                        st.dataframe(display_area, use_container_width=True, hide_index=True)

                    with col2:
                        # 평형별 평당가 분포
                        fig_area = px.box(
                            apt_stats, x='area_group', y='latest_ppp',
                            title='평형별 평당가 분포',
                            labels={'area_group': '평형', 'latest_ppp': '평당가 (만원/평)'}
                        )
                        st.plotly_chart(fig_area, use_container_width=True)

                # 급지별 평형 비교
                st.markdown("---")
                st.markdown("##### 급지별 평형 평당가 비교")

                tier_area_stats = apt_stats.groupby(['tier_label', 'area_group']).agg({
                    'latest_ppp': 'mean'
                }).reset_index()

                if not tier_area_stats.empty:
                    fig_tier_area = px.bar(
                        tier_area_stats,
                        x='area_group', y='latest_ppp',
                        color='tier_label',
                        barmode='group',
                        title='급지별 평형 평당가 비교',
                        labels={'area_group': '평형', 'latest_ppp': '평균 평당가', 'tier_label': '급지'}
                    )
                    st.plotly_chart(fig_tier_area, use_container_width=True)

        with tab5:
            st.subheader("📋 전체 거래 데이터")

            if not filtered_trade.empty:
                display_cols = ['dealDate', 'aptNm', 'umdNm', 'area_group', 'excluUseAr_clean',
                               'floor_clean', 'dealAmount_clean', 'price_per_pyeong', 'tier', 'dealingGbn']
                display_trade = filtered_trade[display_cols].copy()
                display_trade.columns = ['거래일', '아파트명', '법정동', '평형그룹', '전용면적(㎡)',
                                        '층', '거래금액(만원)', '평당가', '급지', '거래유형']

                display_trade = display_trade.sort_values('거래일', ascending=False)
                display_trade['거래금액(만원)'] = display_trade['거래금액(만원)'].apply(
                    lambda x: f"{int(x):,}" if pd.notna(x) else "-"
                )
                display_trade['평당가'] = display_trade['평당가'].apply(
                    lambda x: f"{int(x):,}" if pd.notna(x) else "-"
                )

                st.dataframe(display_trade, use_container_width=True, hide_index=True, height=500)

                csv = filtered_trade.to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    label="📥 CSV 다운로드",
                    data=csv,
                    file_name=f"apt_trade_{st.session_state.selected_gu}_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )

    else:
        # 데이터 없음 안내
        st.info("👈 왼쪽 사이드바에서 지역을 선택하고 '데이터 수집' 버튼을 클릭해주세요.")

        st.markdown("---")
        st.subheader("📖 사용 가이드")

        st.markdown("""
        ### 1. 데이터 수집
        - 사이드바에서 분석할 **구**를 선택합니다.
        - **수집 기간**(1년/2년/3년)을 선택합니다.
        - **데이터 수집** 버튼을 클릭합니다.

        ### 2. 필터링
        - **분석 기간**: 원하는 기간의 데이터만 필터링
        - **평형 그룹**: 원하는 평형대만 선택
        - **급지**: 1급지(강남핵심), 2급지(강남권/마용성), 3급지(기타)

        ### 3. 분석 결과 확인
        - **저평가 순위**: 종합 점수 기준 상위 아파트
        - **시세 분석**: 개별 아파트의 평당가 추이
        - **동별 비교**: 같은 동 내 아파트 비교
        - **평형별 분석**: 평형 그룹별 시세 비교

        ### 4. 저평가 점수 구성
        | 지표 | 가중치 | 설명 |
        |------|--------|------|
        | 단지 평균 대비 | 25% | 같은 단지+평형 평균 대비 |
        | 신고가 대비 | 20% | 역대 최고가 대비 하락률 |
        | 전세가율 | 20% | 전세가/매매가 비율 |
        | **동 평균 대비** | 15% | 같은 동 평균 평당가 대비 |
        | **급지 평균 대비** | 10% | 같은 급지 평균 평당가 대비 |
        | 층수 보정 | 10% | 고층인데 저가면 보너스 |

        ### 5. 급지 분류
        - **1급지**: 강남핵심 (압구정/청담/삼성/대치/반포/잠실 등)
        - **2급지**: 강남권 외곽 + 마용성 (개포/일원/목동/여의도/성수 등)
        - **3급지**: 기타 지역
        """)


if __name__ == "__main__":
    main()
