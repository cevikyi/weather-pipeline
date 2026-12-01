import pandas as pd
from sklearn.linear_model import LinearRegression

from weather_model import FEATURES, WeatherModel, make_features, make_training_rows,  build_prediction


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
    paket = WeatherModel(LinearRegression())
    paket.fit(rows)
    paket.save(tmp_path, {"model": "Linear Regression"})

    yuklenen = WeatherModel.load(tmp_path)
    assert yuklenen.features == FEATURES
    assert (yuklenen.predict(rows) == paket.predict(rows)).all()


def test_target_ertesi_gun():
    rows = make_training_rows(ornek_veri())
    assert (rows["target"] == rows["temp_max"] + 1).all()


def test_tahmin_ertesi_gun_icin():
    paket = WeatherModel(LinearRegression())
    paket.fit(make_training_rows(ornek_veri()))
    row = build_prediction(paket,ornek_veri(), {"model": "x", "trained_at": "2026-01-01T00:00:00+00:00"})
    assert row["prediction_date"].iloc[0] == pd.Timestamp("2026-03-02").date()