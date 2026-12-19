from pathlib import Path
import os
import joblib
import pandas as pd
from sqlalchemy import create_engine
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "house_model.pkl"
FEATURES = ["area", "bedrooms", "house_age"]


def engine():
    url = os.getenv("DATABASE_URL") or (ROOT / ".env").read_text().strip().removeprefix("DATABASE_URL=")
    return create_engine(url, connect_args={"connect_timeout": 4})


def houses(conn):
    df = pd.read_sql("SELECT id, area, bedrooms, house_age, price FROM houses ORDER BY id", conn).dropna()
    if df.id.duplicated().any() or len(df) < 10 or (df[FEATURES] < 0).any().any() or (df.area == 0).any() or (df.price <= 0).any():
        raise ValueError("Konut verileri geçersiz.")
    return df


def split(df):
    return train_test_split(df, test_size=0.2, random_state=42)


def results(model, test):
    out = test[["id", "price"]].rename(columns={"id": "house_id", "price": "actual_price"})
    out["predicted_price"] = model.predict(test[FEATURES])
    out["absolute_error"] = (out.actual_price - out.predicted_price).abs()
    return out


def metrics(out):
    return (mean_absolute_error(out.actual_price, out.predicted_price),
            r2_score(out.actual_price, out.predicted_price))


def run(fn):
    try:
        fn()
    except Exception:
        raise SystemExit("İşlem tamamlanamadı. Bağlantıyı, dosyaları ve tablo yapısını denetleyin.") from None
