import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta

# App Title
st.set_page_config(page_title="QuickStock Analyzer", layout="wide")
st.title("📈 Stock Market Analysis Tool")

# Sidebar for User Inputs
st.sidebar.header("User Input Parameters")
ticker = st.sidebar.text_input("Stock Ticker", "AAPL").upper()

# Date selection
start_date = st.sidebar.date_input("Start Date", datetime.now() - timedelta(days=365))
end_date = st.sidebar.date_input("End Date", datetime.now())

# Fetch Data Function
@st.cache_data # Caches data so it doesn't reload on every click
def load_data(stock_ticker, start, end):
    data = yf.download(stock_ticker, start=start, end=end)
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.droplevel(1)
    return data

# Load the data
if ticker:
    with st.spinner(f"Fetching data for {ticker}..."):
        df = load_data(ticker, start_date, end_date)
    
    if not df.empty:
        # Main Layout: Split into metrics and chart
        st.subheader(f"{ticker} Historical Data Overview")
        
        # Display latest metrics
        latest_data = df.iloc[-1]
        prev_data = df.iloc[-2] if len(df) > 1 else latest_data
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Close Price", f"${latest_data['Close']:.2f}", f"{(latest_data['Close'] - prev_data['Close']):.2f}")
        col2.metric("High", f"${latest_data['High']:.2f}")
        col3.metric("Volume", f"{int(latest_data['Volume']):,}")
        
        # 1. Simple Moving Averages (SMA)
        df['SMA_20'] = df['Close'].rolling(window=20).mean()
        df['SMA_50'] = df['Close'].rolling(window=50).mean()

        # 2. Relative Strength Index (RSI)
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))

        # --- UPDATE PLOTLY CHART TO INCLUDE SMAs ---
        fig = go.Figure()
        # Candlestick
        fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name='Market Data'))
        # SMA 20
        fig.add_trace(go.Scatter(x=df.index, y=df['SMA_20'], line=dict(color='orange', width=1.5), name='20 Day SMA'))
        # SMA 50
        fig.add_trace(go.Scatter(x=df.index, y=df['SMA_50'], line=dict(color='cyan', width=1.5), name='50 Day SMA'))
        
        fig.update_layout(title=f"{ticker} Technical Analysis", xaxis_rangeslider_visible=False, template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)

        # --- DISPLAY RSI CHART ---
        st.subheader("Relative Strength Index (RSI)")
        rsi_fig = go.Figure()
        rsi_fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], line=dict(color='purple', width=2), name='RSI'))
        # Add Overbought/Oversold thresholds
        rsi_fig.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="Overbought (70)")
        rsi_fig.add_hline(y=30, line_dash="dash", line_color="green", annotation_text="Oversold (30)")
        rsi_fig.update_layout(height=300, template="plotly_dark", yaxis=dict(range=[0, 100]))
        st.plotly_chart(rsi_fig, use_container_width=True)
        
        # --- SIMPLE AUTOMATED INSIGHT PANEL ---
        st.subheader("Smart Insights")
        latest_rsi = df['RSI'].iloc[-1]
        
        if latest_rsi > 70:
            st.warning(f"⚠️ RSI is at {latest_rsi:.2f}. The asset might be **Overbought** (potential pullback ahead).")
        elif latest_rsi < 30:
            st.success(f"✅ RSI is at {latest_rsi:.2f}. The asset might be **Oversold** (potential buying opportunity).")
        else:
            st.info(f"Neutral zone. RSI is currently at {latest_rsi:.2f}.")
        
        st.subheader("Performance Metrics")

        df["Daily_Return"] = df["Close"].pct_change()
        total_return = (df["Close"].iloc[-1] - df["Close"].iloc[0]) / df["Close"].iloc[0] * 100
        annualized_return = ((1 + total_return/100) ** (365/len(df)) - 1) * 100
        sharpe = df["Daily_Return"].mean() / df["Daily_Return"].std() * (252 ** 0.5)
        max_drawdown = ((df["Close"] / df["Close"].cummax()) - 1).min() * 100

        p1, p2, p3, p4 = st.columns(4)
        p1.metric("Total Return", f"{total_return:.2f}%")
        p2.metric("Annualized Return", f"{annualized_return:.2f}%")
        p3.metric("Sharpe Ratio", f"{sharpe:.2f}")
        p4.metric("Max Drawdown", f"{max_drawdown:.2f}%")
        
    else:
        st.error("Invalid Ticker or No Data Found. Please try again.")