# TRT Haber → Gemini Kategorize → BigQuery (Airflow DAG)

Bu proje TRT Haber'in **Gündem** ve **Çok Okunanlar** bölümlerinden haber çekip,
Gemini ile 10 kategoriye sınıflandırır ve BigQuery'ye kaydeder. Airflow DAG'i günlük çalışır.

## Hızlı Başlangıç

1) `trt_news_pipeline.zip` içeriğini çıkarın.
2) `cp .env.example .env` yapıp **.env** içindeki değerleri doldurun.
3) `secrets/` klasörüne Google Service Account dosyanızı `bigquery_key.json` adıyla koyun.
4) Docker ve docker compose kurulu olsun.
5) Aşağıdaki komutlarla Airflow'u çalıştırın:

```bash
docker compose up -d postgres
docker compose run --rm airflow-webserver airflow db init
docker compose run --rm airflow-webserver airflow users create \
  --username admin --password admin --firstname admin --lastname user --role Admin --email admin@example.com
docker compose up -d
```

6) Airflow UI: http://localhost:8080 (admin/admin)
7) `trt_news_pipeline` DAG'ini "Trigger DAG" ile test edin.

> **Not:** Kodlar env değişkenleri ile çalışır. Gerçek anahtarları **.env** ve `secrets/bigquery_key.json` dışında bir yerde tutmayın.

## Kategoriler
- Siyaset, Ekonomi, Spor, Teknoloji, Kültür, Sağlık, Dünya, Savunma, Eğitim, Diğer

## Klasör Yapısı
```
trt_news_pipeline/
├─ dags/
│  └─ trt_news_dag.py
├─ plugins/
│  ├─ trt_scraper.py
│  ├─ gemini_classifier.py
│  └─ bq_loader.py
├─ secrets/
│  └─ bigquery_key.json   # (SİZ ekleyeceksiniz; git'e koymayın)
├─ requirements.txt
├─ docker-compose.yml
├─ .env.example
└─ README.md
```

## Sorun Giderme
- `IsADirectoryError: 'bigquery_key.json' is a directory`: Dosya yerine klasör path’i verilmiş. `secrets/bigquery_key.json` dosyasını mount edin ve env’de tam dosya yolunu kullanın.
- BigQuery erişim hatası: Service account yetkilerini kontrol edin (`BigQuery Data Editor`/`BigQuery Admin`).
- Gemini: `GEMINI_API_KEY` env değişkeni dolu olmalı.
