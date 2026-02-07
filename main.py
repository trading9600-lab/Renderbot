import ccxt
import pandas as pd
import requests
import time
import threading
from flask import Flask
from datetime import datetime, timezone

# ===============================
# TELEGRAM DETAILS
# ===============================
TOKEN = "8364584748:AAFeym3et4zJwmdKRxYtP3ieIKV8FuPWdQ8"
CHAT_ID = "@Tradecocom"

# ===============================
# SETTINGS
# ===============================
PAIRS = ["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT"]
TIMEFRAMES = ["5m", "15m", "30m", "1h", "4h"]

EMA_FAST = 20
EMA_SLOW = 50
SWING_LOOKBACK = 15

# ===============================
# BINANCE EXCHANGE (SAFE)
# ===============================
exchange = ccxt.binance({
    "enableRateLimit": True,
    "options": {"defaultType": "spot"}
})

last_alert = {}

# ===============================
# TELEGRAM ALERT
# ===============================
def send_alert(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = {"chat_id": CHAT_ID, "text": text}
    try:
        requests.post(url, data=data, timeout=10)
    except:
        print("Telegram error")

# ===============================
# DATA FETCH
# ===============================
def get_data(symbol, timeframe):
    candles = exchange.fetch_ohlcv(symbol, timeframe, limit=100)
    df = pd.DataFrame(
        candles,
        columns=["time", "open", "high", "low", "close", "volume"]
    )
    return df

# ===============================
# SIGNAL LOGIC
# ===============================
def check_signal(symbol, timeframe):
    try:
        df = get_data(symbol, timeframe)

        df["ema20"] = df["close"].ewm(span=EMA_FAST).mean()
        df["ema50"] = df["close"].ewm(span=EMA_SLOW).mean()

        prev_fast = df["ema20"].iloc[-2]
        prev_slow = df["ema50"].iloc[-2]
        curr_fast = df["ema20"].iloc[-1]
        curr_slow = df["ema50"].iloc[-1]
        price = df["close"].iloc[-1]

        swing_high = df["high"].iloc[-SWING_LOOKBACK:].max()
        swing_low = df["low"].iloc[-SWING_LOOKBACK:].min()

        signals = []

        if prev_fast < prev_slow and curr_fast > curr_slow:
            signals.append("🟢 BUY | EMA 20 Cross Above EMA 50")

        if prev_fast > prev_slow and curr_fast < curr_slow:
            signals.append("🔴 SELL | EMA 20 Cross Below EMA 50")

        if price > swing_high:
            signals.append("🚀 BULLISH BREAKOUT")

        if price < swing_low:
            signals.append("🩸 BEARISH BREAKDOWN")

        for signal in signals:
            key = f"{symbol}_{timeframe}_{signal}"
            candle_time = df["time"].iloc[-1]

            if last_alert.get(key) != candle_time:
                last_alert[key] = candle_time
                send_alert(
                    f"{signal}\n\n"
                    f"📊 Pair: {symbol}\n"
                    f"⏱ TF: {timeframe}\n"
                    f"💰 Price: {price}\n"
                    f"🕒 UTC: {datetime.now(timezone.utc)}"
                )

    except Exception as e:
        print(f"⚠️ Error {symbol} {timeframe}: {e}")

# ===============================
# MAIN LOOP
# ===============================
def run_bot():
    print("🚀 Trading Bot Started")
    while True:
        for pair in PAIRS:
            for tf in TIMEFRAMES:
                check_signal(pair, tf)
                time.sleep(2)
        time.sleep(300)  # 5 minutes

# ===============================
# RENDER HEARTBEAT (NO SLEEP)
# ===============================
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot running OK"

def run_web():
    app.run(host="0.0.0.0", port=10000)

threading.Thread(target=run_web).start()
run_bot()
      
