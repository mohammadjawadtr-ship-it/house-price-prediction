import streamlit as st
import pandas as pd
import joblib
from ortak import MODEL, FEATURES, engine, houses, metrics, results, split

st.set_page_config(page_title="Konut fiyat tahmini", page_icon="🏠", layout="wide")
st.html("""
<style>
.stMainBlockContainer {padding-top: 3rem}
[data-testid="stElementToolbar"], [data-testid="stInputInstructions"] {display:none}
.konutlar {overflow:auto;max-height:360px;border:1px solid #c8dcd9;border-radius:10px}
.konutlar table {width:100%;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.konutlar th {position:sticky;top:0;background:#e5f3f0}
.konutlar td,.konutlar th {padding:8px 14px;border:none}
.konutlar tr:nth-child(even) {background:#f4f9f9}
</style>
<script>
document.documentElement.lang = "tr";
for (const link of document.querySelectorAll("a,button")) {
    if (link.textContent.trim() === "Skip to main content") link.textContent = "Ana içeriğe geç";
}
</script>
""", unsafe_allow_javascript=True)
st.title("Konut fiyat tahmini")
st.caption("Ames • 2006–2010 satışları • Fiyatlar dönemin ABD doları cinsindendir.")


def number(value, digits=2):
    return f"{value:,.{digits}f}".translate(str.maketrans(",.", ".,"))


def table(frame):
    formatted = frame.copy()
    for name in frame.select_dtypes(include="floating"):
        formatted[name] = frame[name].map(number)
    html = formatted.to_html(index=False, border=0, escape=True)
    st.html(f'<div class="konutlar" tabindex="0">{html}</div>')


@st.cache_resource(show_spinner=False)
def load_model(path, modified):
    return joblib.load(path)


try:
    model = load_model(MODEL, MODEL.stat().st_mtime_ns)
except Exception:
    st.error("Model yüklenemedi. Model dosyasını ve kütüphane sürümlerini kontrol edin.")
    st.stop()

form, overview, performance, records = st.tabs(["Fiyat hesapla", "Konutlar", "Model başarısı", "Kayıtlı tahminler"])
with form:
    st.subheader("Konut özellikleri")
    st.write("Bodrum katını alan ve oda sayısına dahil etmeyin.")
    with st.form("konut"):
        a, b, c = st.columns(3)
        area = a.number_input("Yaşam alanı (m²)", value=140.0, step=1.0)
        bedrooms = b.number_input("Yatak odası sayısı", value=3, step=1)
        house_age = c.number_input("Satış anındaki bina yaşı (yıl)", value=10, step=1)
        submit = st.form_submit_button("Fiyatı tahmin et", type="primary")
    if submit:
        if not (31.029602 <= area <= 524.158726 and 0 <= bedrooms <= 8 and 0 <= house_age <= 136):
            st.warning("Veri aralığında kalın. Alan 31,03–524,15 m², oda sayısı 0–8, yaş 0–136 yıl olmalıdır.")
        else:
            try:
                data = pd.DataFrame([[area, bedrooms, house_age]], columns=FEATURES)
                prediction = model.predict(data)[0]
                st.success(f"Tahmini satış fiyatı {number(prediction)} ABD doları")
            except Exception:
                st.error("Tahmin hesaplanamadı. Modelin giriş alanlarını kontrol edin.")
    st.caption("Bu hesaplama güncel piyasa değerini göstermez. Veritabanında yalnızca test tahminleri saklanır.")

try:
    db = engine()
    df = houses(db)
    train, test = split(df)
    out = results(model, test)
except Exception:
    st.warning("Konutlar okunamadı. PostgreSQL bağlantısını ve konut tablosunu kontrol edin.")
    st.stop()

with overview:
    a, b, c = st.columns(3)
    a.metric("Konut sayısı", len(df))
    b.metric("Ortalama alan (m²)", number(df.area.mean()))
    c.metric("Ortanca fiyat (ABD doları)", number(df.price.median(), 0))
    display = df.rename(columns=dict(id="Konut no", area="Alan (m²)", bedrooms="Yatak odası",
                                     house_age="Yaş (yıl)", price="Satış fiyatı"))
    st.scatter_chart(display, x="Alan (m²)", y="Satış fiyatı")
    table(display)

with performance:
    st.write(f"Rastgele orman • 100 ağaç • {len(train)} eğitim ve {len(test)} test konutu")
    mae, r2 = metrics(out)
    a, b = st.columns(2)
    a.metric("Ortalama mutlak hata (ABD doları)", number(mae))
    b.metric("Belirleme katsayısı (R²)", number(r2, 4))
    st.write("İlk grafikte gerçek ve tahmini fiyatın eşit olduğu köşegene yakın noktalar daha küçük hataları gösterir.")
    a, b = st.columns(2)
    a.scatter_chart(out.rename(columns=dict(actual_price="Gerçek fiyat", predicted_price="Tahmini fiyat")),
                    x="Gerçek fiyat", y="Tahmini fiyat")
    b.scatter_chart(out.rename(columns=dict(actual_price="Gerçek fiyat", absolute_error="Mutlak hata")),
                    x="Gerçek fiyat", y="Mutlak hata", color="#C45424")

with records:
    try:
        saved = pd.read_sql("SELECT house_id, actual_price, predicted_price, absolute_error FROM predictions ORDER BY house_id", db)
        st.subheader(f"PostgreSQL • {len(saved)} test tahmini")
        if st.checkbox("En büyük hataları önce göster"):
            saved = saved.sort_values("absolute_error", ascending=False)
        table(saved.rename(columns=dict(house_id="Konut no", actual_price="Gerçek fiyat",
                     predicted_price="Tahmini fiyat", absolute_error="Mutlak hata")))
    except Exception:
        st.warning("Tahmin kayıtları okunamadı. Kayıt betiğini ve bağlantıyı kontrol edin.")
