import json
import sys

import pandas as pd
from google.cloud import bigquery

from train import OUT_DIR, PROJECT_ID, load_data      # import etmek eğitimi başlatmaz
from weather_model import WeatherModel, build_prediction



TABLE = f"{PROJECT_ID}.analytics.weather_predictions"

schema = [
        bigquery.SchemaField("prediction_date", "DATE"),
        bigquery.SchemaField("predicted_temp_max", "FLOAT"),
        bigquery.SchemaField("model_name", "STRING"),
        bigquery.SchemaField("trained_at", "TIMESTAMP"),
        bigquery.SchemaField("predicted_at", "TIMESTAMP"),
    ]


def main():
    paket = WeatherModel.load(OUT_DIR)
    metadata = json.loads((OUT_DIR / "metadata.json").read_text())
    df = load_data()
    last_date = df["weather_date"].max().date()
    today = pd.Timestamp.now(tz="Europe/Istanbul").date()
    if last_date != today:
        sys.exit(f"Son veri {last_date}, bugün {today}. Tahmin yapılmadı.")
    row = build_prediction(paket, df, metadata)


    client = bigquery.Client(project=PROJECT_ID)
    job_config = bigquery.LoadJobConfig(
        schema=schema,
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
    )
    client.load_table_from_dataframe(row, TABLE, job_config=job_config).result()   # bitmesini bekle
    print("yazıldı →", TABLE)



if __name__ == "__main__":
    main()