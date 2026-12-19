from sklearn.ensemble import RandomForestRegressor
from ortak import FEATURES, MODEL, engine, houses, joblib, metrics, results, run, split


def train():
    train_set, test = split(houses(engine()))
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(train_set[FEATURES], train_set.price)
    mae, r2 = metrics(results(model, test))
    print(f"Eğitim tamamlandı. Ortalama mutlak hata {mae:.2f} | R² {r2:.4f}")
    if MODEL.exists():
        print("Mevcut model korundu.")
    else:
        with MODEL.open("xb") as file:
            joblib.dump(model, file)


if __name__ == "__main__":
    run(train)
