import os
import requests
import yfinance as yf

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

symbols = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ITC.NS"]

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    r = requests.post(url, data={"chat_id": CHAT_ID, "text": msg})
    print(r.status_code, r.text)

hits = []
for s in symbols:
    df = yf.download(s, period="6mo", progress=False, auto_adjust=True)
    if df.empty:
        continue
    df.columns = df.columns.get_level_values(0)
    vol_avg = df["Volume"].rolling(20).mean().iloc[-1]
    high20 = df["High"].rolling(20).max().iloc[-2]
    close = df["Close"].iloc[-1]
    vol = df["Volume"].iloc[-1]
    if close > high20 and vol > 2 * vol_avg:
        hits.append(f"Breakout: {s} | Price: {close:.2f}")

if hits:
    send("\n".join(hits))
else:
    send("ഇന്ന് breakout ഇല്ല")
