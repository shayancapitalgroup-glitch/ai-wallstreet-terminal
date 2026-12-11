import yfinance as yf
import numpy as np
import pandas as pd
import plotly.graph_objects as go

def get_quant_data(ticker, period="1y"):
    df = yf.download(ticker, period=period, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    if df.empty:
        return None, None, None, {}

    df['EMA20'] = df['Close'].ewm(span=20, adjust=False).mean()
    df['SMA50'] = df['Close'].rolling(50).mean()
    df['Signal'] = np.where(df['EMA20'] > df['SMA50'], 1, 0)
    df['Market_Ret'] = df['Close'].pct_change()
    df['Strategy_Ret'] = df['Signal'].shift(1) * df['Market_Ret']

    cum_market = (1 + df['Market_Ret'].fillna(0)).cumprod()
    cum_strat = (1 + df['Strategy_Ret'].fillna(0)).cumprod()
    std_val = df['Strategy_Ret'].std()
    sharpe = (df['Strategy_Ret'].mean() / std_val) * np.sqrt(252) if std_val != 0 else 0

    last_price = float(df['Close'].iloc[-1])
    mu = float(df['Market_Ret'].mean())
    sigma = float(df['Market_Ret'].std())
    np.random.seed(42)
    sims = np.zeros((30, 300))
    for i in range(300):
        sims[:, i] = last_price * np.cumprod(1 + np.random.normal(mu, sigma, 30))

    fig_bt = go.Figure()
    fig_bt.add_trace(go.Scatter(x=df.index, y=(cum_market - 1) * 100, name="Buy & Hold %", line=dict(color="#888", width=2)))
    fig_bt.add_trace(go.Scatter(x=df.index, y=(cum_strat - 1) * 100, name="Quant AI %", line=dict(color="#00FF66", width=2.5)))
    fig_bt.update_layout(title="STRATEGY EQUITY CURVE (%)", template="plotly_dark", paper_bgcolor="#000", plot_bgcolor="#050505", height=380)

    fig_mc = go.Figure()
    for i in range(35):
        fig_mc.add_trace(go.Scatter(y=sims[:, i], mode='lines', line=dict(width=1, color='rgba(255,153,0,0.2)'), showlegend=False))
    fig_mc.add_trace(go.Scatter(y=np.median(sims, axis=1), mode='lines', line=dict(width=3, color='#00FF66'), name='Median AI Forecast'))
    fig_mc.update_layout(title="30-DAY MONTE CARLO CONE", template="plotly_dark", paper_bgcolor="#000", plot_bgcolor="#050505", height=380)

    stats = {
        "bh_ret": (cum_market.iloc[-1] - 1) * 100,
        "st_ret": (cum_strat.iloc[-1] - 1) * 100,
        "sharpe": sharpe,
        "target": float(np.median(sims[-1, :]))
    }
    return df, fig_bt, fig_mc, stats
