
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from google.cloud import bigquery
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from weather_model import FEATURES, make_training_rows,WeatherModel




PROJECT_ID = os.environ["PROJECT_ID"]             # .env'den ya da GitHub'dan gelir
OUT_DIR = Path("artifacts")                       # modelin yazılacağı klasör
TEST_DAYS = 365
MIN_ROWS = 1000                                   # bundan az gün varsa geçmiş kaybolmuş demektir


def load_data():
    client = bigquery.Client(project= PROJECT_ID)   # gcloud girişinle bağlanır
    df = client.query("""
    select weather_date, temp_max
    from analytics.daily_weather
    where weather_date <= current_date('Europe/Istanbul')   -- bitmemiş günleri alma
    order by weather_date
""").to_dataframe()
    df["weather_date"] = pd.to_datetime(df["weather_date"])
    return df



def select_model(development):
    models = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(random_state=42),
    }
    tscv = TimeSeriesSplit(n_splits=52, test_size=7)   # haftada bir eğitim, bir yıl
    results = {}
    for name, model in models.items():
        scores = -cross_val_score(
            model, development[FEATURES], development["target"],
            cv=tscv, scoring="neg_mean_absolute_error", n_jobs=-1,
        )
        results[name] = scores.mean()
    print("CV:", {name: round(float(mae), 3) for name, mae in results.items()})
    best_name = min(results, key=results.get)     # en küçük hatalı modelin adı
    return best_name, models[best_name]


def evaluate(paket, development, final_test):
    paket.fit(development)
    return {
    "model_mae": mean_absolute_error(final_test["target"], paket.predict(final_test[FEATURES])),
    "baseline_mae": mean_absolute_error(final_test["target"], final_test["temp_max"])
    }

def main():
    df = load_data()
    if len(df) < MIN_ROWS:
        sys.exit(f"Sadece {len(df)} gün var, geçmiş eksik. Model eğitilmedi.")

    rows = make_training_rows(df)
    development, final_test = rows.iloc[:-TEST_DAYS], rows.iloc[-TEST_DAYS:]

    name, estimator = select_model(development) ## find best model
    paket = WeatherModel(estimator) ## train model
    metrics = evaluate(paket, development, final_test)
    print(name, metrics)
    if metrics["model_mae"] >= metrics["baseline_mae"]:
        sys.exit("Model baseline'ı geçemedi, kaydedilmedi.")

    paket.fit(rows)     # bütün veriyle yeniden eğit
    paket.save(OUT_DIR, {
        "model": name,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "trained_until": str(rows["weather_date"].max().date()),
        "features": FEATURES,
        **metrics,                                # baseline_mae ve model_mae'yi buraya dök
    })
    print("kaydedildi →", OUT_DIR)


if __name__ == "__main__":
    main()