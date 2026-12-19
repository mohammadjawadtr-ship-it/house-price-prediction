# Konut fiyat tahmini

Streamlit uygulaması, Ames kentinde 2006–2010 yılları arasında satılan konutlardan öğrenilen fiyatları gösterir. Yaşam alanını metrekare olarak, yatak odası sayısını ve satış anındaki bina yaşını girin. Sonuç dönemin ABD doları cinsindendir. Güncel piyasa değerini göstermez.

![İlk aktarım, model eğitimi, tahmin kaydı ve arayüz arasındaki veri akışı](Mimari.svg)

## Veri ve yöntem

Kaynak, Dean De Cock’un Ames konut verisine dayanan [Kaggle konut fiyatları yarışmasıdır](https://www.kaggle.com/competitions/house-prices-advanced-regression-techniques/data). Ham verinin yeniden dağıtım izni doğrulanamadığı için CSV depoya eklenmedi. Veriyi kullanırken kaynağın koşullarını inceleyin.

İlk aktarımda yaşam alanı 0,092903 ile çarpılarak metrekareye çevrilir. Bina yaşı satış yılından yapım yılı çıkarılarak bulunur. Model bodrum dışındaki yatak odalarını kullanır. Eksik kayıtlar elenir. Eğitim verileri PostgreSQL üzerindeki `houses` tablosundan kimlik sırasıyla okunur. Kimlik ve hedef fiyat model girdilerine dahil edilmez.

100 ağaçlı rastgele orman, 42 başlangıç değeriyle ayrılan 1.168 konutta eğitildi. 292 test konutunda R² 0,8367 ve ortalama mutlak hata 25.258,23 ABD dolarıdır. Test tahminleri `predictions.house_id` üzerinden `houses.id` ile eşleşir. Form hesaplamaları kalıcı olarak saklanmaz.

## İlk kurulum

Python 3.13, Git, Docker ve OpenSSL gerekir. Komutlar macOS üzerinde Bash veya Zsh içindir. Docker çalışır durumda olmalıdır. Model dosyasını yalnızca güvendiğiniz kaynaktan yükleyin.

```sh
git clone https://github.com/mohammadjawadtr-ship-it/house-price-prediction.git
cd house-price-prediction
python3.13 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

Kaggle bağlantısından gerekirse hesabınızla giriş yapıp yarışma koşullarını kabul edin. Arşivdeki `train.csv` dosyasını proje dizinine `houses.csv` adıyla koyun. Dosyada başlık dışında 1.460 satır bulunmalıdır.

### PostgreSQL kurulumu

Aşağıdaki adımlar yalnızca yeni kurulum içindir. 5435 bağlantı noktası, `house-postgres` adı ve `konut_veri` birimi boşta olmalıdır. Mevcut kurulumda doğrudan sonraki çalıştırma bölümüne geçin. Komutlar rastgele bir parola üretir. Yerel .env dosyasını paylaşmayın. Ortamda tanımlı DATABASE_URL dosyadaki değerden önce gelir.

```sh
unset DATABASE_URL
(
  set -eu
  set -C
  umask 077
  export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
  test -n "$POSTGRES_PASSWORD"
  printf 'DATABASE_URL=postgresql+psycopg2://konut:%s@127.0.0.1:5435/konut\n' "$POSTGRES_PASSWORD" > .env
  docker run -d --name house-postgres -p 127.0.0.1:5435:5432 \
    -v konut_veri:/var/lib/postgresql/data -e POSTGRES_USER=konut \
    -e POSTGRES_DB=konut -e POSTGRES_PASSWORD postgres:16
)
docker exec house-postgres pg_isready -h 127.0.0.1 -U konut -d konut
```

Son komutu sunucu bağlantı kabul edene kadar tekrarlayın. Kurulum hata verirse devam etmeden önce bağlantı noktasını, Docker durumunu ve yerel yapılandırmayı kontrol edin.

### İlk aktarım ve doğrulama

```sh
python aktar.py
python train_model.py
python save_predictions.py
python denetle.py
streamlit run app.py --server.address 127.0.0.1
```

Eğitim betiği ölçümleri yeniden hesaplar ve mevcut model dosyasını korur. Dosya yoksa yeni modeli kaydeder. Kayıt betiği mevcut tahminler farklıysa durur. Denetim betiği CSV ile tabloyu karşılaştırır, eğitim ve test ayrımını, tahminleri, üç grafiği, iki tabloyu ve formu sınar.

Tarayıcıda http://127.0.0.1:8501 adresini açın. Durdurmak için Ctrl+C kullanın. Arayüz ayarları için .streamlit/config.toml dosyasını koruyun.

## Sonraki çalıştırmalar

Proje dizininde, Docker açıkken çalıştırın.

```sh
source venv/bin/activate
docker start house-postgres
streamlit run app.py --server.address 127.0.0.1
```
