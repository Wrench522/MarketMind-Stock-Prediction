# MarketMind — Stock Market Prediction Web App

A responsive Flask dashboard for exploring historical stock prices and generating a 7-trading-day forecast with a **Random Forest Regression** model.

## Features
- Search for companies by name or ticker (Yahoo Finance search, with a popular-stock fallback).
- Historical adjusted closing prices with selectable 6-month, 1-year, 2-year and 5-year ranges.
- Interactive Plotly price-history and forecast charts.
- Seven-day recursive machine-learning forecast.
- Validation mean absolute error (MAE) and an estimated confidence indicator.
- Export forecast results to CSV.
- Responsive desktop and mobile layout.
- Simulated sample data fallback when Yahoo Finance cannot be reached.

## Technology
Python, Flask, yfinance, Pandas, NumPy, scikit-learn (RandomForestRegressor), Plotly.js, HTML and CSS.

## Run locally (Fedora / Linux / Windows / macOS)

1. Extract the ZIP and open a terminal in the `stock_market_prediction` folder.
2. Create a virtual environment:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

   On Windows use `venv\\Scripts\\activate`.

3. Install dependencies:

   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. Start the app:

   ```bash
   python app.py
   ```

5. Open **http://127.0.0.1:5000** in your browser.

## Model description
The application trains a Random Forest Regressor using lagged closing prices (the previous ten trading sessions), 5- and 10-session moving averages, and recent return volatility. The data is split chronologically: the earlier 80% is used for training and the later 20% is used for validation. The model then predicts one trading day ahead repeatedly to produce a seven-trading-day forecast.

The dashboard reports validation MAE. Its confidence percentage is a simple heuristic derived from validation error relative to the latest price; it is **not** a statistically calibrated probability that the forecast will be correct.

## Data and limitations
- Live historical prices are requested from Yahoo Finance through `yfinance`; an internet connection is required for live data.
- If live data is unavailable, the app uses deterministic simulated data and displays a warning.
- Stock prices are uncertain. Recursive forecasts compound errors and should be treated as educational demonstrations, not reliable trading signals.
- The Plotly chart library and Google Fonts are loaded from CDNs, so an internet connection is needed for those assets.

## Suggested screenshots for submission
Run the app and capture:
1. Homepage and stock search.
2. Historical performance chart.
3. Forecast chart and confidence/MAE cards.
4. Mobile responsive view (browser device toolbar).

## GitHub and hosting
Push this folder to a GitHub repository. For Render, the included `Procfile` and `render.yaml` provide a starting point. Set the start command to `gunicorn app:app` if deploying with Gunicorn; add `gunicorn` to requirements first. Check current hosting provider Python/runtime requirements before deploying.

## Disclaimer
This is an educational student project and does not provide financial advice.
