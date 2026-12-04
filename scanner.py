import os
import requests
import yfinance as yf

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

# Nifty 50 (ഘടന കാലാകാലം മാറും, ഇടയ്ക്ക് പരിശോധിക്കുക)
symbols = [
    "ADANIENT", "ADANIPORTS", "APOLLOHOSP", "ASIANPAINT", "AXISBANK",
    "BAJAJ-AUTO", "BAJFINANCE", "BAJAJFINSV", "BEL", "BHARTIARTL",
    "CIPLA", "COALINDIA", "DRREDDY", "EICHERMOT", "ETERNAL",
    "GRASIM", "HCLTECH", "HDFCBANK", "HDFCLIFE", "HEROMOTOCO",
    "HINDALCO", "HINDUNILVR", "ICICIBANK", "INDUSINDBK", "INFY",
    "ITC", "JIOFIN", "JSWSTEEL", "KOTAKBANK", "LT",
    "M&M", "MARUTI", "NESTLEIND", "NTPC", "ONGC",
    "POWERGRID", "RELIANCE", "SBILIFE", "SBIN", "SHRIRAMFIN",
    "SUNPHARMA", "TATACONSUM", "TATAMOTORS", "TATASTEEL", "TCS",
    "TECHM", "TITAN", "TRENT", "ULTRACEMCO", "WIPRO",
]
symbols = [s + ".NS" for s in symbols]

VOLUME_MULTIPLE = 1.5   # volume ശരാശരിയുടെ എത്ര ഇരട്ടി
RSI_LOW = 30
RSI_HIGH = 70


def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    r = requests.post(
        url,
        data={"chat_id": CHAT_ID, "text": msg, "disable_web_page_preview": True},
    )
    print(r.status_code, r.text)


def send_long(msg, limit=4000):
    # 4096 അക്ഷര പരിധി കടന്നാൽ വരി മുറിക്കാതെ പല message ആയി അയക്കുന്നു
    chunk = ""
    for line in msg.split("\n"):
        if len(chunk) + len(line) + 1 > limit:
            send(chunk)
            chunk = ""
        chunk += line + "\n"
    if chunk.strip():
        send(chunk)


def link(sym):
    name = sym.replace(".NS", "").replace("&", "_").replace("-", "_")
    return f"https://www.tradingview.com/chart/?symbol=NSE:{name}"


def rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


breakouts, oversold, overbought, crossovers = [], [], [], []

for s in symbols:
    try:
        df = yf.download(s, period="1y", progress=False, auto_adjust=True)
        if df.empty or len(df) < 210:
            continue
        df.columns = df.columns.get_level_values(0)

        name = s.replace(".NS", "")
        close = df["Close"]
        price = close.iloc[-1]

        # 1) Breakout + volume
        vol_avg = df["Volume"].rolling(20).mean().iloc[-1]
        high20 = df["High"].rolling(20).max().iloc[-2]
        vol = df["Volume"].iloc[-1]
        if price > high20 and vol > VOLUME_MULTIPLE * vol_avg:
            breakouts.append(f"{name} | {price:.2f} | vol {vol / vol_avg:.1f}x\n{link(s)}")

        # 2) RSI
        r = rsi(close).iloc[-1]
        if r < RSI_LOW:
            oversold.append(f"{name} | {price:.2f} | RSI {r:.0f}\n{link(s)}")
        elif r > RSI_HIGH:
            overbought.append(f"{name} | {price:.2f} | RSI {r:.0f}\n{link(s)}")

        # 3) 50/200 moving average crossover
        ma50 = close.rolling(50).mean()
        ma200 = close.rolling(200).mean()
        if ma50.iloc[-2] <= ma200.iloc[-2] and ma50.iloc[-1] > ma200.iloc[-1]:
            crossovers.append(f"{name} | {price:.2f} | Golden cross (50 > 200)\n{link(s)}")
        elif ma50.iloc[-2] >= ma200.iloc[-2] and ma50.iloc[-1] < ma200.iloc[-1]:
            crossovers.append(f"{name} | {price:.2f} | Death cross (50 < 200)\n{link(s)}")

    except Exception as e:
        print(f"{s}: error {e}")

parts = []
if breakouts:
    parts.append("🚀 Breakout:\n" + "\n".join(breakouts))
if oversold:
    parts.append("🟢 RSI oversold (<30):\n" + "\n".join(oversold))
if overbought:
    parts.append("🔴 RSI overbought (>70):\n" + "\n".join(overbought))
if crossovers:
    parts.append("📈 MA crossover:\n" + "\n".join(crossovers))

if parts:
    send_long("\n\n".join(parts))
else:
    send("ഇന്ന് signals ഒന്നുമില്ല")
