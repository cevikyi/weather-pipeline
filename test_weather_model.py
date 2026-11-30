import pandas as pd
from sklearn.linear_model import LinearRegression

from weather_model import FEATURES, WeatherModel, make_features, make_training_rows


def ornek_veri():                                        # 60 günlük sahte veri: 0, 1, 2, ... 59 derece
    return pd.DataFrame({
        "weather_date": pd.date_range("2026-01-01", periods=60),
        "temp_max": [float(i) for i in range(60)],
    })

def test_karisik_sirali_veride_lag_dogru():
    karisik = ornek_veri().sample(frac=1, random_state=0)
    son_gun = make_features(karisik).iloc[-1]
    assert son_gun["temp_max"] == 59
    assert son_gun["lag1"] == 58
    assert son_gun["lag7"] == 52


def test_kaydet_yukle_ayni_tahmin(tmp_path):
    rows = make_training_rows(ornek_veri())
    model = WeatherModel(LinearRegression())
    model.fit(rows)
    model.save(tmp_path, {"model": "Linear Regression"})

    yuklenen = WeatherModel.load(tmp_path)
    assert yuklenen.features == FEATURES
    assert (yuklenen.predict(rows) == model.predict(rows)).all()


