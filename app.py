import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(page_title="個股量價與基本面分析儀表板", layout="wide")

# 自訂深色漸層卡片樣式
st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(circle at top left, #172554 0%, #090d16 55%, #05070d 100%);
        color: #f8fafc;
    }
    .hero-card {
        background: linear-gradient(120deg, rgba(30, 58, 138, 0.75), rgba(88, 28, 135, 0.55));
        border: 1px solid rgba(255, 255, 255, 0.14);
        border-radius: 18px;
        padding: 24px 28px;
        margin-bottom: 18px;
    }
    .panel-card {
        background: rgba(15, 23, 42, 0.78);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 16px;
        padding: 20px;
        margin-bottom: 16px;
    }
    .tag-pill {
        display: inline-block;
        padding: 4px 12px;
        margin-right: 8px;
        margin-top: 6px;
        border-radius: 999px;
        background: rgba(56, 189, 248, 0.16);
        border: 1px solid rgba(56, 189, 248, 0.35);
        color: #7dd3fc;
        font-size: 0.85rem;
    }
    .big-price {
        font-size: 3rem;
        font-weight: 800;
        line-height: 1.1;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def build_sample_data(stock_id: str = "6245"):
    """建立範例日K與融資資料（實務上可改為讀取 TWSE / TPEX / FinMind / 自建資料庫）"""
    dates = pd.bdate_range(start="2023-11-01", end="2026-12-09")
    rng = np.random.default_rng(42)

    # 模擬走勢並貼近範例關鍵節點（2026/02/11 低點 59.10、2026/11/18 約 84.50、2026/12/08 約 113.00、2026/12/09 收 115.00）
    n = len(dates)
    close = np.linspace(72.0, 115.0, n) + rng.normal(0, 1.4, n).cumsum() * 0.08
    close = np.clip(close, 59.10, 124.00)

    # 錨定關鍵日期數列
    anchor_map = {
        "2023-12-04": 124.00,
        "2026-02-11": 59.10,
        "2026-11-18": 84.50,
        "2026-12-08": 113.00,
        "2026-12-09": 115.00,
    }
    date_strs = dates.strftime("%Y-%m-%d")
    for d_str, val in anchor_map.items():
        if d_str in date_strs.values:
            idx = int(np.where(date_strs.values == d_str)[0][0])
            close[idx] = val

    # 讓最近幾日均線與截圖接近（5MA~104.20, 10MA~90.56, 13MA~87.01, 20MA~85.73, 60MA~87.23）
    if n >= 60:
        close[-1] = 115.00
        close[-2] = 113.00
        close[-5:-1] = np.linspace(100.0, 110.5, 4)

    open_p = np.roll(close, 1)
    open_p[0] = close[0]
    high_p = np.maximum(open_p, close) * (1 + rng.uniform(0.002, 0.025, n))
    low_p = np.minimum(open_p, close) * (1 - rng.uniform(0.002, 0.025, n))

    volume_shares = rng.integers(3500, 12000, n)  # 張數
    if n >= 22:
        avg_20_vol = volume_shares[-22:-2].mean()
        volume_shares[-2] = 41137  # 2026/12/08 成交量
        volume_shares[-1] = int(round(avg_20_vol * 6.63))  # 2026/12/09 放大約 6.63 倍

    margin_balance = np.clip(2600 + rng.normal(0, 180, n).cumsum() * 0.35, 1800, 7000).astype(int)
    if n >= 10:
        idx_1118 = int(np.where(date_strs.values == "2026-11-18")[0][0]) if "2026-11-18" in date_strs.values else n - 16
        margin_balance[idx_1118] = 2626
        margin_balance[-6] = 6282 - 3949
        margin_balance[-2] = 6282 - 1431
        margin_balance[-1] = 6282

    df = pd.DataFrame(
        {
            "date": dates,
            "open": np.round(open_p, 2),
            "high": np.round(high_p, 2),
            "low": np.round(low_p, 2),
            "close": np.round(close, 2),
            "volume": volume_shares,
            "margin_balance": margin_balance,
        }
    )
    df["margin_diff"] = df["margin_balance"].diff().fillna(0).astype(int)
    if n >= 10:
        idx_1118 = int(np.where(date_strs.values == "2026-11-18")[0][0]) if "2026-11-18" in date_strs.values else n - 16
        df.loc[df.index[idx_1118], "margin_diff"] = -87
        df.loc[df.index[-1], "margin_diff"] = 1431

    # 大盤加權指數範例（站上 0/3 條均線）
    idx_close = np.linspace(23000, 35750, n) + rng.normal(0, 120, n).cumsum() * 0.2
    idx_close[-1] = idx_close[-20:].mean() * 0.975  # 低於 5/10/20MA
    df["index_close"] = np.round(idx_close, 2)

    fundamentals = {
        "stock_name": "立端" if stock_id == "6245" else "自選個股",
        "latest_price": 115.00,
        "change_pct": 1.77,
        "revenue_month": "2026年10月",
        "revenue_billion": 8.96,
        "mom_pct": 12.02,
        "yoy_pct": 23.85,
        "eps_ytd": 3.60,
        "gross_margin_pct": 29.41,
        "gross_profit_billion": 18.01,
        "net_income_billion": 5.28,
        "pe_ratio": 22.55,
        "pb_ratio": 2.72,
        "dividend_yield_pct": 3.30,
        "cash_dividend": 3.80,
        "foreign_net_buy_lots": 1513,
    }
    return df, fundamentals


def compute_indicators(df: pd.DataFrame) -> dict:
    """計算均線、多頭排列、量能倍數、歷史位階與觀察價位"""
    out = df.copy()
    for w in [5, 10, 13, 20, 60]:
        out[f"ma{w}"] = out["close"].rolling(w).mean()
        out[f"idx_ma{w}"] = out["index_close"].rolling(w).mean()

    latest = out.iloc[-1]
    prev = out.iloc[-2]
    price = float(latest["close"])
    pct_chg = round((price - float(prev["close"])) / float(prev["close"]) * 100, 2) if float(prev["close"]) else 0.0

    # 三線多頭排列：5MA > 10MA > 20MA
    ma_bullish = bool(latest["ma5"] > latest["ma10"] > latest["ma20"])
    stock_above_3ma = sum(
        [price > float(latest["ma5"]), price > float(latest["ma10"]), price > float(latest["ma20"])]
    )
    idx_price = float(latest["index_close"])
    idx_above_3ma = sum(
        [
            idx_price > float(latest["idx_ma5"]),
            idx_price > float(latest["idx_ma10"]),
            idx_price > float(latest["idx_ma20"]),
        ]
    )

    # 歷史區間位置（收錄期間）
    hist_low = float(out["low"].min())
    hist_high = float(out["high"].max())
    hist_pos_pct = (
        round((price - hist_low) / (hist_high - hist_low) * 100, 2) if hist_high > hist_low else 0.0
    )
    diff_from_high_pct = round((price - hist_high) / hist_high * 100, 2)
    diff_from_low_pct = round((price - hist_low) / hist_low * 100, 2)

    # 成交量與近 20 日均量比
    vol_20_avg = float(out["volume"].iloc[-21:-1].mean()) if len(out) >= 21 else float(out["volume"].mean())
    vol_ratio = round(float(latest["volume"]) / vol_20_avg, 2) if vol_20_avg > 0 else 0.0

    # 融資統計
    margin_latest = int(latest["margin_balance"])
    margin_1d = int(latest["margin_diff"])
    margin_5d = int(out["margin_balance"].iloc[-1] - out["margin_balance"].iloc[-6]) if len(out) >= 6 else 0

    # 觀察價位結構（可依真實成交量分佈/擺動高低點替換）
    zones = {
        "support_1": 114.00,
        "support_1_band": "113.00 - 114.00",
        "support_2": 110.00,
        "breakout_watch": 117.50,
        "extension_2": 123.50,
    }

    return {
        "df": out,
        "price": price,
        "pct_chg": pct_chg,
        "ma_bullish": ma_bullish,
        "stock_above_3ma": stock_above_3ma,
        "idx_above_3ma": idx_above_3ma,
        "hist_low": hist_low,
        "hist_high": hist_high,
        "hist_pos_pct": hist_pos_pct,
        "diff_from_high_pct": diff_from_high_pct,
        "diff_from_low_pct": diff_from_low_pct,
        "vol_ratio": vol_ratio,
        "margin_latest": margin_latest,
        "margin_1d": margin_1d,
        "margin_5d": margin_5d,
        "zones": zones,
    }


def compute_scores(metrics: dict, fund: dict) -> dict:
    """計算量價觀察分數與五維雷達分數"""
    tech_score = 65 if metrics["ma_bullish"] else 35
    # 營收月增、年增且毛利率為正的基礎基本面給分
    fund_sub = 20 if (fund["mom_pct"] > 0 and fund["gross_margin_pct"] > 0) else 10
    obs_total = tech_score + fund_sub  # 範例為 65 + 20 = 85

    radar = {
        "趨勢": 100 if (metrics["ma_bullish"] and metrics["stock_above_3ma"] == 3) else 60,
        "籌碼": 68 if fund["foreign_net_buy_lots"] > 0 else 45,
        "量價": obs_total,
        "公司": 68,
        "基本面": 50 if (fund["mom_pct"] > 0 and fund["yoy_pct"] > 0) else 30,
    }
    return {"obs_total": obs_total, "tech_score": tech_score, "fund_sub": fund_sub, "radar": radar}


# --- 側邊欄控制 ---
with st.sidebar:
    st.header("查詢設定")
    stock_id = st.text_input("股票代號", value="6245")
    margin_window = st.radio("融資圖表區間", options=["20日", "60日"], index=0, horizontal=True)
    st.caption("提示：目前使用範例行情與基本面資料，可串接證交所／櫃買中心／FinMind API。")

raw_df, fund = build_sample_data(stock_id)
m = compute_indicators(raw_df)
scores = compute_scores(m, fund)
df_calc = m["df"]

# --- 1. 頂部主卡 ---
st.markdown(
    f"""
    <div class="hero-card">
        <div style="font-size:0.9rem; opacity:0.8;">← 重新查詢 &nbsp;|&nbsp; 資料更新至 2026/12/09 收盤</div>
        <div style="font-size:1.6rem; font-weight:700; margin-top:6px;">{stock_id} {fund["stock_name"]}</div>
        <div style="display:flex; align-items:baseline; gap:14px; margin-top:8px;">
            <span class="big-price">{m["price"]:.2f}</span>
            <span style="font-size:1.35rem; font-weight:700; color:#4ade80;">+{fund["change_pct"]:.2f}%</span>
        </div>
        <div style="font-size:0.82rem; opacity:0.82; margin-top:12px;">
            行情：2026/12/09 ｜ 公司：2026/12/09 ｜ 籌碼：2026/12/08 ｜ 基本面：2026/12/09 ｜ 月營收：{fund["revenue_month"]}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- 2. 量價觀察 + 結構價位觀察區 ---
col_obs, col_zones = st.columns([1.15, 1.85])

with col_obs:
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader("量價觀察")
    c1, c2 = st.columns([1, 1.5])
    with c1:
        st.metric("自選評分", f"{scores['obs_total']} 分", delta="綜合評分：高")
    with c2:
        st.write(f"技術面：**{scores['tech_score']}/70**")
        st.write(f"基本面：**{scores['fund_sub']}/30**")
        st.markdown(
            """
            <span class="tag-pill">站上三線</span>
            <span class="tag-pill">營收月增</span>
            <span class="tag-pill">有獲利</span>
            <span class="tag-pill">三線多頭排列</span>
            """,
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)

with col_zones:
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader("接下來看哪裡？（結構觀察價位）")
    z = m["zones"]
    z1, z2, z3 = st.columns(3)
    with z1:
        st.markdown("**常見接手區**")
        st.metric("近端接手區", f"{z['support_1']:.2f}", delta=f"區間 {z['support_1_band']}")
        st.metric("第二常見接手區", f"{z['support_2']:.2f}", delta="近端結構支撐")
    with z2:
        st.markdown("**突破觀察**")
        st.metric(
            "關鍵突破／壓力共振",
            f"{z['breakout_watch']:.2f}",
            delta=f"距現價 +{(z['breakout_watch'] - m['price']) / m['price'] * 100:.1f}%",
        )
    with z3:
        st.markdown("**近端擴展**")
        st.metric(
            "第二近端擴展",
            f"{z['extension_2']:.2f}",
            delta=f"距現價 +{(z['extension_2'] - m['price']) / m['price'] * 100:.1f}%",
        )
    st.markdown("</div>", unsafe_allow_html=True)

# --- 3. 技術面關鍵均線 & 歷史區間位置 ---
col_ma, col_hist = st.columns([1.3, 1])

with col_ma:
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader("技術面｜關鍵均線與量能")
    latest = df_calc.iloc[-1]
    st.write(f"三線多頭排列（5MA > 10MA > 20MA）：**{'是' if m['ma_bullish'] else '否'}**")
    ma_cols = st.columns(5)
    for idx_col, w in enumerate([5, 10, 13, 20, 60]):
        val = float(latest[f"ma{w}"])
        diff_pct = (m["price"] - val) / val * 100
        with ma_cols[idx_col]:
            st.metric(f"{w}日均線", f"{val:.2f}", delta=f"較均線 +{diff_pct:.1f}%")

    st.divider()
    v1, v2 = st.columns(2)
    with v1:
        st.metric("今日量能放大倍數", f"{m['vol_ratio']:.2f} 倍", delta="相較近 20 日均量")
    with v2:
        st.metric("外資買賣超（參考）", f"{fund['foreign_net_buy_lots']:,} 張")
    st.markdown("</div>", unsafe_allow_html=True)

with col_hist:
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader("歷史股價位置")
    st.caption("收錄期間：2023/11/01 ～ 2026/12/09（原始成交價）")
    st.metric("歷史區間位置", f"{m['hist_pos_pct']:.2f}%", delta=f"現價 {m['price']:.2f} 元")
    st.slider(
        "區間位階視覺化",
        min_value=0.0,
        max_value=100.0,
        value=float(np.clip(m["hist_pos_pct"], 0.0, 100.0)),
        disabled=True,
    )
    h1, h2, h3 = st.columns(3)
    h1.metric("歷史低點", f"{m['hist_low']:.2f}")
    h2.metric("距離歷史高點", f"{m['diff_from_high_pct']:.2f}%")
    h3.metric("距離歷史低點", f"+{m['diff_from_low_pct']:.2f}%")
    st.markdown("</div>", unsafe_allow_html=True)

# --- 4. 五維雷達指標 + 個股與大盤均線站上比例 ---
col_radar, col_breadth = st.columns([1.4, 1])

with col_radar:
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader("多維指標雷達分數")
    for dim, sc in scores["radar"].items():
        st.write(f"**{dim}**：{sc} / 100")
        st.progress(min(max(int(sc), 0), 100))
    st.markdown("</div>", unsafe_allow_html=True)

with col_breadth:
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.subheader("個股與大盤｜均線站上比例")
    st.metric(f"{stock_id} {fund['stock_name']}", f"站上 {m['stock_above_3ma']} / 3 條均線", delta="5/10/20MA")
    st.metric("加權指數", f"站上 {m['idx_above_3ma']} / 3 條均線", delta="均線位階強於大盤")
    st.markdown("</div>", unsafe_allow_html=True)

# --- 5. 融資變化雙軸圖 ---
st.markdown('<div class="panel-card">', unsafe_allow_html=True)
st.subheader("融資變化（融資增減張數 vs 收盤價）")
m1, m2, m3 = st.columns(3)
m1.metric("最新融資餘額", f"{m['margin_latest']:,} 張", delta="資料日期：2026/12/08")
m2.metric("單日增減", f"{m['margin_1d']:+,} 張")
m3.metric("近 5 日增減", f"{m['margin_5d']:+,} 張")

days_n = 20 if margin_window == "20日" else 60
sub_df = df_calc.tail(days_n)

fig_margin = make_subplots(specs=[[{"secondary_y": True}]])
colors = ["#a78bfa" if v >= 0 else "#38bdf8" for v in sub_df["margin_diff"]]
fig_margin.add_trace(
    go.Bar(
        x=sub_df["date"].dt.strftime("%m/%d"),
        y=sub_df["margin_diff"],
        name="融資增減（張）",
        marker_color=colors,
    ),
    secondary_y=False,
)
fig_margin.add_trace(
    go.Scatter(
        x=sub_df["date"].dt.strftime("%m/%d"),
        y=sub_df["close"],
        name="收盤價（元）",
        mode="lines+markers",
        line=dict(color="#22d3ee", width=2.5),
    ),
    secondary_y=True,
)
fig_margin.update_layout(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(15,23,42,0.4)",
    font=dict(color="#e2e8f0"),
    height=320,
    margin=dict(l=20, r=20, t=20, b=20),
    legend=dict(orientation="h", y=1.12),
)
fig_margin.update_yaxes(title_text="融資增減（張）", secondary_y=False)
fig_margin.update_yaxes(title_text="收盤價（元）", secondary_y=True)
st.plotly_chart(fig_margin, use_container_width=True)
st.markdown("</div>", unsafe_allow_html=True)

# --- 6. 基本面與獲利 ---
st.markdown('<div class="panel-card">', unsafe_allow_html=True)
st.subheader("基本面與獲利")
f1, f2, f3 = st.columns(3)
f1.metric(f"最新月營收（{fund['revenue_month']}）", f"{fund['revenue_billion']:.2f} 億元")
f2.metric("月增率（MoM）", f"+{fund['mom_pct']:.2f}%")
f3.metric("年增率（YoY）", f"+{fund['yoy_pct']:.2f}%")

p1, p2, p3 = st.columns(3)
p1.metric("累計 EPS（2026 前三季）", f"{fund['eps_ytd']:.2f} 元")
p2.metric("最新已公佈毛利率", f"{fund['gross_margin_pct']:.2f}%", delta=f"營業毛利 {fund['gross_profit_billion']:.2f} 億")
p3.metric("歸屬母公司淨利（累計）", f"獲利 {fund['net_income_billion']:.2f} 億元")

v_col1, v_col2, v_col3, v_col4 = st.columns(4)
v_col1.metric("本益比", f"{fund['pe_ratio']:.2f} 倍")
v_col2.metric("股價淨值比", f"{fund['pb_ratio']:.2f} 倍")
v_col3.metric("現金殖利率", f"{fund['dividend_yield_pct']:.2f}%")
v_col4.metric("每股現金股利", f"{fund['cash_dividend']:.2f} 元")
st.markdown("</div>", unsafe_allow_html=True)
