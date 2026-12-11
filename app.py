import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from groq import Groq

st.set_page_config(page_title="AI Wall Street Terminal", layout="wide", page_icon="📈")

st.title("📈 AI Wall Street Research Terminal")
st.caption("Real-Time Institutional Market Data & AI Equity Research Memo")

# Sidebar Settings
with st.sidebar:
    st.header("⚙️ Terminal Controls")
    api_key = st.text_input("Enter Free Groq API Key", type="password", placeholder="gsk_...")
    ticker = st.text_input("Stock / Crypto Ticker", value="NVDA").upper()
    period = st.selectbox("Chart Timeframe", ["1mo", "3mo", "6mo", "1y", "2y"], index=2)
    run_btn = st.button("🚀 Generate Wall Street Memo", use_container_width=True)

if run_btn or ticker:
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        info = stock.info

        if hist.empty:
            st.error("Ticker nahi mila! Sahi symbol likhein (jaise NVDA, AAPL, TSLA, BTC-USD, GC=F).")
        else:
            # Top Metrics Row
            col1, col2, col3, col4 = st.columns(4)
            current_price = hist['Close'].iloc[-1]
            prev_price = hist['Close'].iloc[0]
            pct_change = ((current_price - prev_price) / prev_price) * 100

            col1.metric("Current Price", f"${current_price:,.2f}", f"{pct_change:.2f}%")
            col2.metric("Market Cap", f"${info.get('marketCap', 0) / 1e9:,.1f}B")
            pe_val = info.get('trailingPE')
            col3.metric("P/E Ratio", f"{pe_val:.2f}" if isinstance(pe_val, (int, float)) else "N/A")
            col4.metric("52W High", f"${info.get('fiftyTwoWeekHigh', 0):,.2f}")

            # Interactive Candlestick Chart
            fig = go.Figure(data=[go.Candlestick(
                x=hist.index,
                open=hist['Open'],
                high=hist['High'],
                low=hist['Low'],
                close=hist['Close'],
                name=ticker
            )])
            fig.update_layout(
                title=f"{info.get('shortName', ticker)} ({ticker}) Price Action",
                template="plotly_dark",
                xaxis_rangeslider_visible=False,
                height=450
            )
            st.plotly_chart(fig, use_container_width=True)

            # AI Analyst Report Section
            st.subheader("🤖 AI Executive Equity Memo")
            if not api_key:
                st.info("👈 Left sidebar mein apni free Groq API key dalein taake AI Wall Street report generate ho sake.")
            else:
                with st.spinner("AI Wall Street Analyst report tayyar kar raha hai..."):
                    client = Groq(api_key=api_key)
                    prompt = f"""
                    Act as a senior Wall Street equity research analyst. Write a sharp, institutional-grade executive memo for {info.get('shortName', ticker)} ({ticker}).
                    Market Data:
                    - Current Price: ${current_price:.2f}
                    - Period Return ({period}): {pct_change:.2f}%
                    - Sector: {info.get('sector', 'N/A')}
                    - Market Cap: ${info.get('marketCap', 0):,}
                    - Trailing P/E: {info.get('trailingPE', 'N/A')}
                    - Business Summary: {info.get('longBusinessSummary', '')[:600]}

                    Structure the memo with:
                    1. **Executive Verdict & Summary**
                    2. **Key Bullish Catalysts** (3 concise bullets)
                    3. **Key Downside Risks** (3 concise bullets)
                    4. **Technical Momentum & Valuation Take**
                    """
                    chat_completion = client.chat.completions.create(
                        messages=[{"role": "user", "content": prompt}],
                        model="llama-3.3-70b-versatile",
                    )
                    st.markdown(chat_completion.choices[0].message.content)

    except Exception as e:
        st.error(f"Error: {e}")
