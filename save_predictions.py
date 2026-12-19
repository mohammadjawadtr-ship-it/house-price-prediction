from ortak import MODEL, engine, houses, joblib, results, run, split
import pandas as pd
from sqlalchemy import inspect


def save():
    with engine().begin() as conn:
        _, test = split(houses(conn))
        out = results(joblib.load(MODEL), test)
        if inspect(conn).has_table("predictions"):
            conn.exec_driver_sql("LOCK TABLE predictions IN SHARE ROW EXCLUSIVE MODE")
            old = pd.read_sql("SELECT * FROM predictions", conn)
            if len(old):
                try:
                    pd.testing.assert_frame_equal(old.sort_values("house_id").reset_index(drop=True),
                        out.sort_values("house_id").reset_index(drop=True), check_dtype=False, rtol=1e-10)
                except AssertionError:
                    raise SystemExit("Kayıtlar farklı. Mevcut sonuçlar korundu.") from None
                print(f"{len(old)} tahmin doğrulandı. Yeni kayıt gerekmedi.")
                return
        out.to_sql("predictions", conn, if_exists="append", index=False)
    print(f"{len(out)} tahmin kaydedildi.")


if __name__ == "__main__":
    run(save)
