import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ─────────────────────────────────────────────
# 페이지 기본 설정
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="AI 관련주 비교 대시보드",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 AI 관련 주식 비교 대시보드")
st.caption("AI 산업 핵심 종목들의 수익률과 차트를 한눈에 비교하세요")

# ─────────────────────────────────────────────
# AI 관련 종목 분류 (카테고리별 정리)
# ─────────────────────────────────────────────
AI_STOCKS = {
    # --- AI 반도체 (미국) ---
    "엔비디아 (NVDA)": "NVDA",
    "AMD (AMD)": "AMD",
    "브로드컴 (AVGO)": "AVGO",
    "TSMC (TSM)": "TSM",
    "마이크론 (MU)": "MU",
    # --- AI 빅테크/소프트웨어 (미국) ---
    "마이크로소프트 (MSFT)": "MSFT",
    "구글 (GOOGL)": "GOOGL",
    "메타 (META)": "META",
    "팔란티어 (PLTR)": "PLTR",
    # --- AI 반도체/소부장 (한국) ---
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "한미반도체": "042700.KS",
    "리노공업": "058470.KQ",
}

# 카테고리 정보 (테이블 표시용)
CATEGORY = {
    "엔비디아 (NVDA)": "AI반도체(美)",
    "AMD (AMD)": "AI반도체(美)",
    "브로드컴 (AVGO)": "AI반도체(美)",
    "TSMC (TSM)": "AI반도체(美)",
    "마이크론 (MU)": "AI반도체(美)",
    "마이크로소프트 (MSFT)": "AI빅테크(美)",
    "구글 (GOOGL)": "AI빅테크(美)",
    "메타 (META)": "AI빅테크(美)",
    "팔란티어 (PLTR)": "AI소프트웨어(美)",
    "삼성전자": "AI반도체(韓)",
    "SK하이닉스": "AI반도체(韓)",
    "한미반도체": "AI장비(韓)",
    "리노공업": "AI장비(韓)",
}

# ─────────────────────────────────────────────
# 사이드바: 사용자 입력
# ─────────────────────────────────────────────
st.sidebar.header("⚙️ 분석 설정")

selected_names = st.sidebar.multiselect(
    "비교할 AI 종목 선택",
    options=list(AI_STOCKS.keys()),
    default=["엔비디아 (NVDA)", "SK하이닉스", "팔란티어 (PLTR)", "TSMC (TSM)"]
)

period_options = {
    "1개월": "1mo", "3개월": "3mo", "6개월": "6mo",
    "1년": "1y", "2년": "2y", "5년": "5y",
}
selected_period_label = st.sidebar.selectbox(
    "분석 기간", options=list(period_options.keys()), index=3
)
selected_period = period_options[selected_period_label]

# 빠른 선택 버튼
st.sidebar.divider()
st.sidebar.caption("💡 빠른 선택")
if st.sidebar.button("미국 AI 반도체만 보기"):
    st.session_state["quick"] = ["엔비디아 (NVDA)", "AMD (AMD)", "브로드컴 (AVGO)", "TSMC (TSM)"]
if st.sidebar.button("한국 AI 종목만 보기"):
    st.session_state["quick"] = ["삼성전자", "SK하이닉스", "한미반도체", "리노공업"]

# ─────────────────────────────────────────────
# 데이터 불러오기 함수 (캐시 적용)
# ─────────────────────────────────────────────
@st.cache_data(ttl=3600)
def load_data(ticker, period):
    """yfinance로 주가 데이터를 불러오는 함수"""
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        return df
    except Exception:
        return pd.DataFrame()

# ─────────────────────────────────────────────
# 메인 로직
# ─────────────────────────────────────────────
if not selected_names:
    st.warning("👈 사이드바에서 AI 종목을 1개 이상 선택해주세요!")
    st.stop()

price_data = {}
return_data = {}

with st.spinner("AI 종목 데이터를 불러오는 중..."):
    for name in selected_names:
        ticker = AI_STOCKS[name]
        df = load_data(ticker, selected_period)

        if df.empty or "Close" not in df.columns:
            st.error(f"⚠️ '{name}' 데이터를 불러오지 못했습니다.")
            continue

        price_data[name] = df["Close"]
        start_price = df["Close"].iloc[0]
        return_data[name] = (df["Close"] / start_price - 1) * 100

if not price_data:
    st.error("불러올 수 있는 데이터가 없습니다.")
    st.stop()

# ─────────────────────────────────────────────
# 핵심 지표 카드 (상단 요약)
# ─────────────────────────────────────────────
st.subheader("📌 핵심 요약")

cols = st.columns(len(price_data))
for col, (name, returns) in zip(cols, return_data.items()):
    total_return = returns.iloc[-1]
    current_price = price_data[name].iloc[-1]
    col.metric(
        label=name,
        value=f"{current_price:,.2f}",
        delta=f"{total_return:+.2f}%"  # +/- 자동 표시, 색상 자동
    )

# ─────────────────────────────────────────────
# 1. 누적 수익률 비교 차트
# ─────────────────────────────────────────────
st.subheader(f"📊 누적 수익률 비교 ({selected_period_label})")

fig_return = go.Figure()
for name, returns in return_data.items():
    fig_return.add_trace(go.Scatter(
        x=returns.index, y=returns.values,
        mode="lines", name=name, line=dict(width=2)
    ))

fig_return.update_layout(
    xaxis_title="날짜", yaxis_title="누적 수익률 (%)",
    hovermode="x unified", height=500,
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0)
)
fig_return.add_hline(y=0, line_dash="dash", line_color="gray")
st.plotly_chart(fig_return, use_container_width=True)

# ─────────────────────────────────────────────
# 2. 수익률 요약 테이블 (카테고리 포함)
# ─────────────────────────────────────────────
st.subheader("📋 AI 종목 분석표")

summary_list = []
for name in price_data.keys():
    close = price_data[name]
    daily_ret = close.pct_change().dropna()
    total_return = (close.iloc[-1] / close.iloc[0] - 1) * 100
    volatility = daily_ret.std() * np.sqrt(252) * 100  # 연환산 변동성

    summary_list.append({
        "종목": name,
        "분류": CATEGORY.get(name, "-"),
        "기간 수익률(%)": round(total_return, 2),
        "연변동성(%)": round(volatility, 2),
        "현재가": round(close.iloc[-1], 2),
    })

summary_df = pd.DataFrame(summary_list).sort_values("기간 수익률(%)", ascending=False)

st.dataframe(
    summary_df.style.format(precision=2)
    .background_gradient(subset=["기간 수익률(%)"], cmap="RdYlGn"),
    use_container_width=True, hide_index=True
)

# ─────────────────────────────────────────────
# 3. 종목 간 상관관계 히트맵 (2개 이상일 때)
# ─────────────────────────────────────────────
if len(price_data) >= 2:
    st.subheader("🔗 종목 간 수익률 상관관계")
    st.caption("1에 가까울수록 함께 움직이고, 0에 가까울수록 따로 움직여요 (분산투자 참고)")

    # 일간 수익률 데이터프레임 구성
    ret_df = pd.DataFrame({name: price_data[name].pct_change()
                           for name in price_data.keys()}).dropna()
    corr = ret_df.corr()

    fig_corr = go.Figure(data=go.Heatmap(
        z=corr.values,
        x=corr.columns,
        y=corr.columns,
        colorscale="RdBu_r",
        zmin=-1, zmax=1,
        text=np.round(corr.values, 2),
        texttemplate="%{text}",
        colorbar=dict(title="상관계수")
    ))
    fig_corr.update_layout(height=500)
    st.plotly_chart(fig_corr, use_container_width=True)

# ─────────────────────────────────────────────
# 4. 개별 종목 캔들스틱 차트
# ─────────────────────────────────────────────
st.subheader("🕯️ 개별 종목 상세 차트")

selected_detail = st.selectbox("상세 차트로 볼 종목 선택", options=list(price_data.keys()))
detail_df = load_data(AI_STOCKS[selected_detail], selected_period)

if not detail_df.empty:
    # 이동평균선 추가
    detail_df["MA20"] = detail_df["Close"].rolling(20).mean()
    detail_df["MA60"] = detail_df["Close"].rolling(60).mean()

    fig_candle = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        vertical_spacing=0.05, row_heights=[0.7, 0.3],
        subplot_titles=(f"{selected_detail} 주가", "거래량")
    )

    fig_candle.add_trace(go.Candlestick(
        x=detail_df.index, open=detail_df["Open"], high=detail_df["High"],
        low=detail_df["Low"], close=detail_df["Close"], name="주가",
        increasing_line_color="red", decreasing_line_color="blue"
    ), row=1, col=1)

    # 이동평균선
    fig_candle.add_trace(go.Scatter(
        x=detail_df.index, y=detail_df["MA20"],
        name="20일선", line=dict(color="orange", width=1)
    ), row=1, col=1)
    fig_candle.add_trace(go.Scatter(
        x=detail_df.index, y=detail_df["MA60"],
        name="60일선", line=dict(color="purple", width=1)
    ), row=1, col=1)

    fig_candle.add_trace(go.Bar(
        x=detail_df.index, y=detail_df["Volume"],
        name="거래량", marker_color="lightgray"
    ), row=2, col=1)

    fig_candle.update_layout(
        height=600, xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0)
    )
    st.plotly_chart(fig_candle, use_container_width=True)
else:
    st.error("상세 차트 데이터를 불러올 수 없습니다.")

# ─────────────────────────────────────────────
# 푸터
# ─────────────────────────────────────────────
st.divider()
st.caption("📌 데이터 출처: Yahoo Finance | AI 관련주 분류는 산업 특성에 따른 참고용입니다. 투자 책임은 본인에게 있습니다.")
