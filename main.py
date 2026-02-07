import ccxt
import pandas as pd
import requests
import time
from datetime import datetime, timezone

# ===============================
# TELEGRAM CONFIG
# ===============================
TOKEN = "8364584748:AAFeym3et4zJwmdKRxYtP3ieIKV8FuPWdQ8"
CHAT_ID = "@Tradecocom"

# ===============================
# SETTINGS
# ===============================
PAIRS = ["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT"]
TIMEFRAMES = ["5m", "15m", "30m", "1h"]

EMA_FAST = 20
EMA_SLOW = 50
SWING_LOOKBACK = 15
CHECK_INTERVAL = 60  # seconds

# ===============================
# BYBIT (SAFE CONFIG)
# ===============================
exchange = ccxt.bybit({
    "enableRateLimit": True,
    "options": {
        "defaultType": "spot"
    }
})

last_sent = set()

# ===============================
# TELEGRAM SEND
# ===============================
def send_alert(text):
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        payload = {"chat_id": CHAT_ID, "text": text}
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print("Telegram error:", e)

# ===============================
# FETCH OHLCV
# ===============================
def get_data(symbol, timeframe):
    candles = exchange.fetch_ohlcv(symbol, timeframe, limit=100)
    df = pd.DataFrame(
        candles,
        columns=["time", "open", "high", "low", "close", "volume"]
    )
    return df

# ===============================
# SIGNAL LOGIC (CANDLE CLOSE)
# ===============================
def check_signal(symbol, timeframe):
    df = get_data(symbol, timeframe)

    df["ema20"] = df["close"].ewm(span=EMA_FAST).mean()
    df["ema50"] = df["close"].ewm(span=EMA_SLOW).mean()

    prev = df.iloc[-2]
    last = df.iloc[-1]

    signal = None

    # EMA CROSS
    if prev.ema20 < prev.ema50 and last.ema20 > last.ema50:
        signal = "🟢 BUY | EMA 20 crossed above EMA 50"

    elif prev.ema20 > prev.ema50 and last.ema20 < last.ema50:
        signal = "🔴 SELL | EMA 20 crossed below EMA 50"

    # BREAKOUT
    swing_high = df["high"].iloc[-SWING_LOOKBACK:-1].max()
    swing_low = df["low"].iloc[-SWING_LOOKBACK:-1].min()

    if last.close > swing_high:
        signal = "🚀 BULLISH BREAKOUT | Swing High Broken"

    elif last.close < swing_low:
        signal = "🩸 BEARISH BREAKDOWN | Swing Low Broken"

    if signal:
        key = f"{symbol}_{timeframe}_{signal}_{last.time}"
        if key not in last_sent:
            last_sent.add(key)

            message = (
                f"{signal}\n\n"
                f"📊 Pair: {symbol}\n"
                f"⏱ Timeframe: {timeframe}\n"
                f"💰 Close Price: {last.close}\n"
                f"🕒 UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}"
            )

            send_alert(message)

# ===============================
# MAIN LOOP
# ===============================
print("🚀 Signal Bot Started (Bybit)")

send_alert("✅ Trading Signal Bot Started Successfully")

while True:
    try:
        for pair in PAIRS:
            for tf in TIMEFRAMES:
                check_signal(pair, tf)

        time.sleep(CHECK_INTERVAL)

    except Exception as e:
        print("Error:", e)
        time.sleep(30)
        
