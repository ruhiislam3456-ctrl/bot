import time
from datetime import datetime, timedelta
import pandas as pd
import requests
from binance.client import Client

# ========== CONFIG ==========
BINANCE_API_KEY = "ZUKLAT5zh16MkfRUA67DZTZB6fyBMhVx7jMRKnFWBeOhbKuHe2AGJFYN0LjXuXVz"
BINANCE_API_SECRET = "0BeIWjtbpgKETQbW24FrBZjgKE5pPnl7WclYlyf5j4rcQJsIKKYKAQkkBN25veWE"

BOT_TOKEN = "7828978717:AAFYSO2XDDI3aAGW1ly7zdL81H-vaCoPr8g"
CHAT_ID = "8304166462"

PAIR = "EURUSDT"
INTERVAL = Client.KLINE_INTERVAL_1MINUTE

MAX_TRADES = 6
trade_count = 0

SESSION_END = datetime.now() + timedelta(hours=1)

client = Client(BINANCE_API_KEY, BINANCE_API_SECRET)

# ========== TELEGRAM ==========
def send(msg):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    r = requests.post(url, data={"chat_id": CHAT_ID, "text": msg})
    if r.status_code != 200:
        print("Telegram error:", r.text)

# ========== DATA ==========
def get_candles():
    klines = client.get_klines(symbol=PAIR, interval=INTERVAL, limit=120)
    df = pd.DataFrame(klines, columns=[
        'time','open','high','low','close','volume',
        'ct','qav','n','tb','tq','ignore'
    ])
    df[['open','high','low','close']] = df[['open','high','low','close']].astype(float)
    return df

# ========== INDICATORS ==========
def ema(series, p):
    return series.ewm(span=p).mean()

def rsi(series, p=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    rs = gain.rolling(p).mean() / loss.rolling(p).mean()
    return 100 - (100 / (1 + rs))

# ========== DOUBLE CANDLE LOGIC ==========
def decision(df):
    df['ema9'] = ema(df['close'], 9)
    df['ema21'] = ema(df['close'], 21)
    df['rsi'] = rsi(df['close'])

    c1 = df.iloc[-2]  # previous
    c2 = df.iloc[-1]  # last closed

    # candle strength
    def strong(c):
        body = abs(c['close'] - c['open'])
        full = c['high'] - c['low']
        return full > 0 and body / full > 0.4

    if not (strong(c1) and strong(c2)):
        return "NONE", 0

    # CALL
    if (
        c1['close'] > c1['open'] and
        c2['close'] > c2['open'] and
        c2['ema9'] > c2['ema21'] and
        c2['rsi'] > 50
    ):
        return "CALL", 80

    # PUT
    if (
        c1['close'] < c1['open'] and
        c2['close'] < c2['open'] and
        c2['ema9'] < c2['ema21'] and
        c2['rsi'] < 50
    ):
        return "PUT", 80

    return "NONE", 0

# ========== START ==========
send("🚀 AGGRESSIVE DOUBLE CANDLE BOT STARTED\n⏱ Signal: 55–59 sec\n🎯 Entry: Next candle")
print("BOT RUNNING...")

while True:
    now = datetime.now()

    if now > SESSION_END or trade_count >= MAX_TRADES:
        send("⏹ SESSION END")
        break

    # strict candle close timing
    if not (55 <= now.second <= 59):
        time.sleep(1)
        continue

    df = get_candles().iloc[:-1]  # remove running candle
    signal, conf = decision(df)

    print(f"[{now.strftime('%H:%M:%S')}] Signal: {signal}")

    if signal in ["CALL", "PUT"]:
        send(
            f"{'🟢' if signal=='CALL' else '🔴'} {signal} SIGNAL\n\n"
            f"PAIR: EURUSDT (REAL)\n"
            f"TIMEFRAME: 1 MIN\n"
            f"CONFIDENCE: {conf}%\n\n"
            f"👉 ENTRY: NEXT CANDLE (00–03 sec)\n"
            f"📊 TRADE: {trade_count+1}/{MAX_TRADES}"
        )
        trade_count += 1
        time.sleep(65)

    time.sleep(1)
