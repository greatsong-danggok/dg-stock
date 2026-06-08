import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

# ─────────────────────────────────────────────
# 페이지 기본 설정
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="한미 주식 비교 분석",
    page_icon="📈",
    layout="wide"
)

st.title("📈 한국 & 미국 주요 주식 비교 분석")
st.caption("yfinance + Plotly로 만든 주식 수익률 비교 대시보드")

# ─────────────────────────────────────────────
# 주요 종목 딕셔너리 (이름: 티커)
# 한국 주식은 코스피 '.KS', 코스닥 '.KQ' 접미사 필요
# ─────────────────────────────────────────────
KR_STOCKS = {
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "LG에너지솔루션": "373220.KS",
    "삼성바이오로직스": "207940.KS",
    "현대차": "005380.KS",
    "기아": "000270.KS",
    "NAVER": "035420.KS",
    "카카오": "035720.KS",
}

US_STOCKS = {
    "애플 (AAPL)": "AAPL",
    "마이크로소프트 (MSFT)": "MSFT",
    "엔비디아 (NVDA)": "NVDA",
    "아마존 (AMZN)": "AMZN",
    "구글 (GOOGL)": "GOOGL",
    "메타 (META)": "META",
    "테슬라 (TSLA)": "TSLA",
    "S&P500 ETF (SPY)": "SPY",
}

# 전체 종목 합치기
ALL_STOCKS = {**KR_STOCKS, **US_STOCKS}

# ─────────────────────────────────────────────
# 사이드바: 사용자 입력
# ─────────────────────────────────────────────
st.sidebar.header("⚙️ 분석 설정")

selected_names = st.sidebar.multiselect(
    "비교할 종목을 선택하세요 (2개 이상 권장)",
    options=list(ALL_STOCKS.keys()),
    default=["삼성전자", "애플 (AAPL)", "엔비디아 (NVDA)"]
)

# 기간 선택
period_options = {
    "1개월": "1mo",
    "3개월": "3mo",
    "6개월": "6mo",
    "1년": "1y",
    "2년": "2y",
    "5년": "5y",
}
selected_period_label = st.sidebar.selectbox(
    "분석 기간",
    options=list(period_options.keys()),
    index=3  # 기본값 1년
)
selected_period = period_options[selected_period_label]

# ─────────────────────────────────────────────
# 데이터 불러오기 함수 (캐시 적용)
# ─────────────────────────────────────────────
@st.cache_data(ttl=3600)  # 1시간 동안 캐시 유지
def load_data(ticker, period):
    """yfinance로 주가 데이터를 불러오는 함수"""
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        return df
    except Exception as e:
        return pd.DataFrame()

# ─────────────────────────────────────────────
# 메인 로직
# ─────────────────────────────────────────────
if not selected_names:
    st.warning("👈 사이드바에서 종목을 1개 이상 선택해주세요!")
    st.stop()

# 선택된 종목들의 데이터 수집
price_data = {}     # 종가 데이터 저장
return_data = {}    # 누적 수익률 저장

with st.spinner("주가 데이터를 불러오는 중..."):
    for name in selected_names:
        ticker = ALL_STOCKS[name]
        df = load_data(ticker, selected_period)

        # 데이터가 비어있는지 확인
        if df.empty or "Close" not in df.columns:
            st.error(f"⚠️ '{name}' 데이터를 불러오지 못했습니다.")
            continue

        price_data[name] = df["Close"]

        # 누적 수익률 계산: (현재가 / 시작가 - 1) * 100
        start_price = df["Close"].iloc[0]
        cumulative_return = (df["Close"] / start_price - 1) * 100
        return_data[name] = cumulative_return

# 유효한 데이터가 없으면 중단
if not price_data:
    st.error("불러올 수 있는 데이터가 없습니다. 종목을 다시 선택해주세요.")
    st.stop()

# ─────────────────────────────────────────────
# 1. 누적 수익률 비교 차트
# ─────────────────────────────────────────────
st.subheader(f"📊 누적 수익률 비교 ({selected_period_label})")

fig_return = go.Figure()

for name, returns in return_data.items():
    fig_return.add_trace(go.Scatter(
        x=returns.index,
        y=returns.values,
        mode="lines",
        name=name,
        line=dict(width=2)
    ))

fig_return.update_layout(
    xaxis_title="날짜",
    yaxis_title="누적 수익률 (%)",
    hovermode="x unified",
    height=500,
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0)
)
# 0% 기준선 추가
fig_return.add_hline(y=0, line_dash="dash", line_color="gray")

st.plotly_chart(fig_return, use_container_width=True)

# ─────────────────────────────────────────────
# 2. 수익률 요약 테이블
# ─────────────────────────────────────────────
st.subheader("📋 수익률 요약")

summary_list = []
for name, returns in return_data.items():
    total_return = returns.iloc[-1]  # 마지막 누적 수익률

    # 일간 변동성 (표준편차) 계산
    daily_pct = price_data[name].pct_change().dropna()
    volatility = daily_pct.std() * 100

    summary_list.append({
        "종목": name,
        f"기간 수익률(%)": round(total_return, 2),
        "일간 변동성(%)": round(volatility, 2),
        "현재가": round(price_data[name].iloc[-1], 2),
    })

summary_df = pd.DataFrame(summary_list)

# 수익률 기준으로 색상 강조
st.dataframe(
    summary_df.style.format(precision=2)
    .background_gradient(subset=["기간 수익률(%)"], cmap="RdYlGn"),
    use_container_width=True,
    hide_index=True
)

# ─────────────────────────────────────────────
# 3. 개별 종목 가격 차트 (캔들스틱)
# ─────────────────────────────────────────────
st.subheader("🕯️ 개별 종목 상세 차트")

selected_detail = st.selectbox(
    "상세 차트로 볼 종목 선택",
    options=list(price_data.keys())
)

# 상세 차트용 데이터 다시 불러오기 (OHLC 필요)
detail_df = load_data(ALL_STOCKS[selected_detail], selected_period)

if not detail_df.empty:
    fig_candle = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        row_heights=[0.7, 0.3],
        subplot_titles=(f"{selected_detail} 주가", "거래량")
    )

    # 캔들스틱
    fig_candle.add_trace(
        go.Candlestick(
            x=detail_df.index,
            open=detail_df["Open"],
            high=detail_df["High"],
            low=detail_df["Low"],
            close=detail_df["Close"],
            name="주가",
            increasing_line_color="red",   # 한국식: 상승=빨강
            decreasing_line_color="blue"   # 하락=파랑
        ),
        row=1, col=1
    )

    # 거래량 막대
    fig_candle.add_trace(
        go.Bar(
            x=detail_df.index,
            y=detail_df["Volume"],
            name="거래량",
            marker_color="lightgray"
        ),
        row=2, col=1
    )

    fig_candle.update_layout(
        height=600,
        xaxis_rangeslider_visible=False,
        showlegend=False
    )

    st.plotly_chart(fig_candle, use_container_width=True)
else:
    st.error("상세 차트 데이터를 불러올 수 없습니다.")

# ─────────────────────────────────────────────
# 푸터
# ─────────────────────────────────────────────
st.divider()
st.caption("📌 데이터 출처: Yahoo Finance (yfinance) | 투자 판단의 참고용이며 투자 책임은 본인에게 있습니다.")
