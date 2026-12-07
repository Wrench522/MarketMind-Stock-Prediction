from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import numpy as np
import yfinance as yf
import requests
from datetime import datetime, timedelta
from io import BytesIO, StringIO
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
import warnings
warnings.filterwarnings("ignore")

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-key"

POPULAR = {
    "AAPL": "Apple Inc.", "MSFT": "Microsoft Corporation", "GOOGL": "Alphabet Inc.",
    "AMZN": "Amazon.com, Inc.", "NVDA": "NVIDIA Corporation", "TSLA": "Tesla, Inc.",
    "META": "Meta Platforms, Inc.", "NFLX": "Netflix, Inc.", "JPM": "JPMorgan Chase",
    "KO": "The Coca-Cola Company", "WMT": "Walmart Inc.", "DIS": "The Walt Disney Company"
}

def demo_history(ticker, period="2y"):
    """Deterministic demo data used when Yahoo Finance is unavailable."""
    seed = sum(ord(c) for c in ticker.upper())
    rng = np.random.default_rng(seed)
    days = 520 if period in ("2y", "5y", "max") else 260
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)
    start = 45 + (seed % 180)
    drift = 0.00035 + (seed % 7) * 0.00004
    returns = rng.normal(drift, 0.018, days)
    close = start * np.exp(np.cumsum(returns))
    close = np.maximum(close, 2)
    frame = pd.DataFrame({
        "Open": close * (1 + rng.normal(0, .004, days)),
        "High": close * (1 + np.abs(rng.normal(.006, .004, days))),
        "Low": close * (1 - np.abs(rng.normal(.006, .004, days))),
        "Close": close,
        "Volume": rng.integers(800000, 9000000, days)
    }, index=dates)
    frame.index.name = "Date"
    return frame

def get_history(ticker, period="2y"):
    ticker = ticker.strip().upper()
    try:
        data = yf.download(ticker, period=period, interval="1d", auto_adjust=True, progress=False, threads=False)
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)
        if data is not None and not data.empty and "Close" in data:
            return data.dropna(), False
    except Exception:
        pass
    return demo_history(ticker, period), True

def train_and_predict(data, days=7):
    close = data["Close"].astype(float).dropna()
    if len(close) < 80:
        raise ValueError("Not enough historical data to train the model.")
    frame = pd.DataFrame({"target": close})
    for lag in range(1, 11):
        frame[f"lag_{lag}"] = close.shift(lag)
    frame["ma_5"] = close.rolling(5).mean().shift(1)
    frame["ma_10"] = close.rolling(10).mean().shift(1)
    frame["volatility"] = close.pct_change().rolling(10).std().shift(1)
    frame = frame.dropna()
    X, y = frame.drop(columns="target"), frame["target"]
    split = max(int(len(frame) * .8), 30)
    X_train, X_test = X.iloc[:split], X.iloc[split:]
    y_train, y_test = y.iloc[:split], y.iloc[split:]
    model = RandomForestRegressor(n_estimators=180, max_depth=8, min_samples_leaf=3,
                                  random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    mae = mean_absolute_error(y_test, model.predict(X_test)) if len(X_test) else 0
    history = list(close.values)
    future_dates, future_values = [], []
    last_date = close.index[-1]
    for _ in range(int(days)):
        vals = np.array(history[-10:][::-1], dtype=float)
        features = {f"lag_{i+1}": vals[i] for i in range(10)}
        features["ma_5"] = np.mean(history[-5:])
        features["ma_10"] = np.mean(history[-10:])
        features["volatility"] = float(np.std(np.diff(np.log(history[-11:])))) if len(history) > 10 else 0
        pred = float(model.predict(pd.DataFrame([features]))[0])
        # Keep the recursive forecast stable and positive.
        pred = max(pred, 0.01)
        history.append(pred)
        future_values.append(pred)
        next_date = last_date + pd.offsets.BDay(len(future_values))
        future_dates.append(next_date.strftime("%Y-%m-%d"))
    current = float(close.iloc[-1])
    residual = float(mae) if np.isfinite(mae) else current * .03
    confidence = max(50, min(95, 95 - (residual / max(current, .01)) * 500))
    return future_dates, future_values, mae, confidence

@app.route("/")
def home():
    return render_template("index.html", popular=POPULAR)

@app.get("/api/search")
def search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify([])
    try:
        r = requests.get("https://query1.finance.yahoo.com/v1/finance/search",
                         params={"q": q, "quotesCount": 8, "newsCount": 0}, timeout=4,
                         headers={"User-Agent": "Mozilla/5.0"})
        quotes = r.json().get("quotes", [])
        results = [{"symbol": x.get("symbol"), "name": x.get("shortname") or x.get("longname") or x.get("symbol"),
                    "exchange": x.get("exchDisp", "")}
                   for x in quotes if x.get("quoteType") == "EQUITY" and x.get("symbol")]
        if results:
            return jsonify(results[:8])
    except Exception:
        pass
    q_upper = q.upper()
    matches = [{"symbol": s, "name": n, "exchange": "Popular"}
               for s, n in POPULAR.items() if q_upper in s or q.lower() in n.lower()]
    if not matches and q_upper.replace(".", "").isalnum():
        matches = [{"symbol": q_upper, "name": q_upper, "exchange": "Ticker"}]
    return jsonify(matches[:8])

@app.get("/api/analyze")
def analyze():
    ticker = request.args.get("ticker", "AAPL").upper().strip()
    period = request.args.get("period", "2y")
    allowed = {"6mo", "1y", "2y", "5y"}
    if period not in allowed:
        period = "2y"
    try:
        data, demo = get_history(ticker, period)
        if data.empty:
            return jsonify({"error": "No historical data found for this ticker."}), 404
        data = data.dropna(subset=["Close"])
        dates = [d.strftime("%Y-%m-%d") for d in data.index]
        closes = [round(float(v), 2) for v in data["Close"].values]
        future_dates, future_values, mae, confidence = train_and_predict(data, 7)
        return jsonify({
            "ticker": ticker, "company": POPULAR.get(ticker, ticker),
            "dates": dates, "prices": closes, "future_dates": future_dates,
            "predictions": [round(x, 2) for x in future_values],
            "current_price": round(closes[-1], 2),
            "predicted_price": round(future_values[-1], 2),
            "change_pct": round((future_values[-1] / closes[-1] - 1) * 100, 2),
            "mae": round(float(mae), 2), "confidence": round(confidence),
            "demo": demo, "last_updated": datetime.now().strftime("%d %b %Y, %H:%M")
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.get("/api/report")
def report():
    ticker = request.args.get("ticker", "AAPL").upper()
    period = request.args.get("period", "2y")
    data, demo = get_history(ticker, period if period in {"6mo","1y","2y","5y"} else "2y")
    future_dates, future_values, mae, confidence = train_and_predict(data, 7)
    out = pd.DataFrame({"Date": future_dates, "Predicted close": np.round(future_values, 2)})
    out.insert(0, "Ticker", ticker)
    out["Model"] = "Random Forest Regression"
    out["Estimated confidence (%)"] = round(confidence)
    buf = BytesIO(out.to_csv(index=False).encode("utf-8"))
    return send_file(buf, mimetype="text/csv", as_attachment=True, download_name=f"{ticker}_forecast.csv")

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
