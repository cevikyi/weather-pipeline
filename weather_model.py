import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

FEATURES = [
    "temp_max", "lag1", "lag2", "lag7", "lag28",
    "temp_rolling_3", "temp_rolling_7", "temp_rolling_28",
    "month", "day_of_year", "sin", "cos",
]


def make_features(df):
    df = df.sort_values("weather_date").reset_index(drop=True)   # shift'lerden önce sırala
    df["lag1"] = df["temp_max"].shift(1)
    df["lag2"] = df["temp_max"].shift(2)
    df["lag7"] = df["temp_max"].shift(7)
    df["lag28"] = df["temp_max"].shift(28)
    df["temp_rolling_3"] = df["temp_max"].rolling(3).mean()
    df["temp_rolling_7"] = df["temp_max"].rolling(7).mean()
    df["temp_rolling_28"] = df["temp_max"].rolling(28).mean()
    df["month"] = df["weather_date"].dt.month
    df["day_of_year"] = df["weather_date"].dt.dayofyear
    gun = (df["weather_date"] + pd.Timedelta(days=1)).dt.dayofyear   # tahmin edilen günün mevsimi
    df["sin"] = np.sin(2 * np.pi * gun / 365.25)
    df["cos"] = np.cos(2 * np.pi * gun / 365.25)
    return df


def make_training_rows(df):
    df = make_features(df)
    df["target"] = df["temp_max"].shift(-1)       # ertesi gün
    return df.dropna(subset=FEATURES + ["target"])


class WeatherModel():
    def __init__(self, estimator, features = FEATURES):
        self.estimator = estimator
        self.features = features

    def fit(self,rows):
        self.estimator.fit(rows[self.features],rows["target"])

    def predict(self,rows):
        return self.estimator.predict(rows[self.features])

    def save(self, folder, metadata):
        folder = Path(folder)
        folder.mkdir(exist_ok=True)                  # klasör yoksa aç
        joblib.dump(self.estimator, folder / "model.joblib")
        info = {**metadata, "features": self.features}  # feature listesi hep modelle gider
        (folder / "metadata.json").write_text(json.dumps(info, indent=2))

    @classmethod
    def load(cls, folder):
        folder = Path(folder)
        estimator = joblib.load(folder / "model.joblib")
        info = json.loads((folder / "metadata.json").read_text())
        return cls(estimator, info["features"])         # cls = WeatherModel





def build_prediction(paket, df, metadata):
    last = make_features(df).tail(1)                                      # özellikleri üret, son satırı al
    last_date = last["weather_date"].iloc[0]        # o satırın tarihi
    return pd.DataFrame({
        "prediction_date": (last_date + pd.Timedelta(days=1)).date(),            # tahmin edilen gün
        "predicted_temp_max": float(paket.predict(last)),                  # modelin tahmini
        "model_name": metadata["model"],
        "trained_at": [pd.Timestamp(metadata["trained_at"])],
        "predicted_at": [pd.Timestamp.now(tz="UTC")],
    })

