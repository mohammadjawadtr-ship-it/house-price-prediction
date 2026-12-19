from streamlit.testing.v1 import AppTest
from ortak import *
from aktar import source

df = houses(engine())
pd.testing.assert_frame_equal(df, source(), check_dtype=False)
train, test = split(df)
assert not set(train.id) & set(test.id)
out = results(joblib.load(MODEL), test)
saved = pd.read_sql("SELECT * FROM predictions ORDER BY house_id", engine())
pd.testing.assert_frame_equal(saved, out.sort_values("house_id").reset_index(drop=True), check_dtype=False, rtol=1e-10)
app = AppTest.from_file("app.py", default_timeout=30).run()
assert not app.exception and not app.warning and not app.error
tables = [item.proto.body for item in app.get("html") if "<table" in item.proto.body]
assert [t.count("<tr") - 1 for t in tables] == [1460, 292]
app.checkbox[0].check().run()
assert "124.714,00" in app.get("html")[-1].proto.body.split("</tbody>")[0].split("<tbody>")[1].split("</tr>")[0]
assert len(app.get("vega_lite_chart")) == 3
app.button[0].click().run()
assert app.success and not app.exception
for i, value in enumerate([0.0, -1, 137]):
    app.number_input[i].set_value(value)
    app.button[0].click().run()
    assert app.warning and not app.success
    app.number_input[i].set_value([140.0,3,10][i])
print("Veri, tahminler, grafikler, tablolar ve form doğrulandı.")
