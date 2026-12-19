import pandas as pd
from ortak import ROOT, engine, run


def source():
    c = pd.read_csv(ROOT / "houses.csv")
    return pd.DataFrame(dict(id=c.Id, area=c.GrLivArea * 0.092903,
                             bedrooms=c.BedroomAbvGr, house_age=c.YrSold-c.YearBuilt,
                             price=c.SalePrice.astype(float))).dropna()


def load():
    with engine().begin() as conn:
        conn.exec_driver_sql("""CREATE TABLE IF NOT EXISTS houses (
            id integer PRIMARY KEY, area double precision, bedrooms integer,
            house_age integer, price double precision)""")
        if conn.exec_driver_sql("SELECT EXISTS(SELECT FROM houses)").scalar():
            print("Mevcut konutlar korundu.")
            return
        data = source()
        data.to_sql("houses", conn, if_exists="append", index=False)
    print(f"{len(data)} konut aktarıldı.")


if __name__ == "__main__":
    run(load)
