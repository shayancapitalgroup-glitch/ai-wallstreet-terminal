import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from groq import Groq
from quant import get_quant_data

st.set_page_config(page_title="SHAYAN BLOOMBERG TERMINAL", layout="wide", page_icon="🟧")

st.markdown("""
<style>
    html, body, [class*="css"], .stApp { background-color: #000000 !important; color: #FF9900 !important; font-family: 'Courier New', monospace !important; }
    .bb-bar { background: #111; border-top: 2px solid #FF9900; border-bottom: 2px solid #FF9900; padding: 8px 14px; margin-bottom: 10px; font-weight: bold; }
    .bb-head { background: #FF9900; color: #000; font-weight: bold; padding: 4px 10px; font-size: 13px; margin-bottom: 8px; }
    div[data-testid="stMetric"] { background: #080808; border: 1px solid #262626; border-left: 3px solid #FF9900; padding: 8px; }
    div[data-testid="stMetricValue"] { color: #FFFFFF !important; font-size: 19px !important; }
    .stTextInput input, .stSelectbox div[data-baseweb="select"] { background: #111 !important; color: #FF9900 !important; border: 1px solid #FF9900 !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("<div class='bb-bar'>🟧 BBG-PRO // SHAYAN INSTITUTIONAL BLOOMBERG TERMINAL &nbsp;&nbsp;<span style='color:#00FF66;float:right;'>● LIVE FEED</span></div>", unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns([2, 2.2, 1.3, 2.5])
with c1:
    ticker = st.text_input("SECURITY <TICKER>", value="NVDA").upper().strip()
with c2:
    mode = st.selectbox("FUNCTION <GO>", [
        "ALL - 4-PANEL WORKSTATION",
        "QUANT - BACKTEST & MONTE CARLO",
        "WEI - WORLD INDICES & FX",
        "FA - FINANCIAL STATEMENTS"
    ])
with c3:
    period = st.selectbox("RANGE", ["3mo", "6mo", "1y", "2y", "5y"], index=2)
with c4:
    default_key = st.secrets.get("GROQ_API_KEY", "") if hasattr(st, "secrets") else ""
    api_key = st.text_input("GROQ API KEY", value=default_key, type="password", placeholder="gsk_...")

func = mode.split(" - ")[0]

if func == "WEI":
    st.markdown("<div class='bb-head'>WEI // WORLD EQUITY INDICES, GOLD & FX MONITOR</div>", unsafe_allow_html=True)
    assets = {"S&P 500": "^GSPC", "NASDAQ": "^IXIC", "GOLD SPOT": "GC=F", "CRUDE OIL": "CL=F", "BITCOIN": "BTC-USD", "USD / PKR": "PKR=X"}
    rows = []
    for name, sym in assets.items():
        d = yf.download(sym, period="5d", progress=False)
        if isinstance(d.columns, pd.MultiIndex):
            d.columns = d.columns.get_level_values(0)
        if len(d) >= 2:
            last, prev = float(d['Close'].iloc[-1]), float(d['Close'].iloc[-2])
            pct = ((last - prev) / prev) * 100
            rows.append({"ASSET": name, "TICKER": sym, "LAST": f"{last:,.2f}", "CHANGE %": f"{pct:+.2f}%"})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

elif func == "FA":
    st.markdown(f"<div class='bb-head'>FA // FINANCIAL STATEMENTS: {ticker}</div>", unsafe_allow_html=True)
    tk = yf.Ticker(ticker)
    t1, t2, t3 = st.tabs(["INCOME STATEMENT", "BALANCE SHEET", "CASH FLOW"])
    with t1: st.dataframe(tk.financials, use_container_width=True)
    with t2: st.dataframe(tk.balance_sheet, use_container_width=True)
    with t3: st.dataframe(tk.cashflow, use_container_width=True)

elif func == "QUANT":
    st.markdown(f"<div class='bb-head'>QUANT // COLAB STRATEGY BACKTEST & MONTE CARLO: {ticker}</div>", unsafe_allow_html=True)
    df, fig_bt, fig_mc, stats = get_quant_data(ticker, period)
    if df is None:
        st.error("TICKER NOT FOUND.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("BUY & HOLD", f"{stats['bh_ret']:+.2f}%")
        m2.metric("QUANT STRATEGY", f"{stats['st_ret']:+.2f}%")
        m3.metric("SHARPE RATIO", f"{stats['sharpe']:.2f}")
        m4.metric("30D AI TARGET", f"${stats['target']:,.2f}")
        q1, q2 = st.columns(2)
        q1.plotly_chart(fig_bt, use_container_width=True)
        q2.plotly_chart(fig_mc, use_container_width=True)

else:
    df, _, _, stats = get_quant_data(ticker, period)
    tk = yf.Ticker(ticker)
    if df is None:
        st.error("TICKER NOT FOUND.")
    else:
        curr = float(df['Close'].iloc[-1])
        start = float(df['Close'].iloc[0])
        pct = ((curr - start) / start) * 100
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        df['RSI'] = 100 - (100 / (1 + (gain / loss)))

        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("LAST PRICE", f"${curr:,.2f}", f"{pct:+.2f}%")
        k2.metric("HIGH", f"${float(df['High'].max()):,.2f}")
        k3.metric("LOW", f"${float(df['Low'].min()):,.2f}")
        k4.metric("QUANT RETURN", f"{stats['st_ret']:+.2f}%")
        k5.metric("30D TARGET", f"${stats['target']:,.2f}")

        left, right = st.columns([1.35, 1])
        with left:
            st.markdown(f"<div class='bb-head'>PANEL 1 [GP] // {ticker} PRICE & TECHNICALS</div>", unsafe_allow_html=True)
            fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[0.72, 0.28])
            fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], increasing_line_color='#00FF66', decreasing_line_color='#FF3B30', name="OHLC"), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['EMA20'], line=dict(color='#FF9900', width=1.4), name="EMA20"), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['SMA50'], line=dict(color='#00BFFF', width=1.4), name="SMA50"), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], line=dict(color='#FF9900', width=1.4), name="RSI"), row=2, col=1)
            fig.update_layout(template="plotly_dark", paper_bgcolor="#000", plot_bgcolor="#050505", xaxis_rangeslider_visible=False, height=440, margin=dict(l=5, r=5, t=10, b=5))
            st.plotly_chart(fig, use_container_width=True)

            st.markdown("<div class='bb-head'>PANEL 3 [MATRIX] // RECENT DATA</div>", unsafe_allow_html=True)
            st.dataframe(df[['Open', 'High', 'Low', 'Close', 'EMA20', 'RSI']].tail(5).iloc[::-1].style.format("{:.2f}"), use_container_width=True)

        with right:
            st.markdown("<div class='bb-head'>PANEL 2 [AI DESK] // INSTITUTIONAL MEMO</div>", unsafe_allow_html=True)
            if not api_key:
                st.info("ENTER GROQ API KEY ABOVE TO ACTIVATE AI ANALYST.")
            elif st.button("⚡ GENERATE AI TERMINAL BRIEF", use_container_width=True):
                with st.spinner("RUNNING AI DESK..."):
                    client = Groq(api_key=api_key)
                    prompt = f"Act as a Bloomberg Senior Strategist. Give a sharp 4-bullet institutional brief for {ticker}: Price ${curr:,.2f} ({pct:+.2f}%), Quant Strategy Return {stats['st_ret']:+.2f}%, 30D Monte Carlo Target ${stats['target']:,.2f}. Cover: 1. Desk Stance, 2. Key Levels, 3. Bull Catalyst, 4. Risk."
                    res = client.chat.completions.create(messages=[{"role": "user", "content": prompt}], model="llama-3.3-70b-versatile")
                    st.markdown(res.choices[0].message.content)

            st.markdown("<div class='bb-head'>PANEL 4 [WIRE] // LIVE MARKET NEWS</div>", unsafe_allow_html=True)
            for item in (tk.news or [])[:5]:
                c = item.get("content", item)
                st.markdown(f"🟧 **[{c.get('title', 'Update')}]({c.get('canonicalUrl', {}).get('url', '#')})**")
