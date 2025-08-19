\
import os
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator

from trt_scraper import extract_news
from gemini_classifier import classify_batch
from bq_loader import load_rows, deduplicate_by_url, ensure_table

# Uyarı logları
for k in ["BQ_PROJECT_ID", "GEMINI_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS"]:
    if not os.getenv(k):
        print(f"⚠️ ENV eksik: {k}")

default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
}

with DAG(
    dag_id="trt_news_pipeline",
    start_date=datetime(2025, 8, 1),
    schedule="0 6 * * *",  # her gün 06:00
    catchup=False,
    default_args=default_args,
    tags=["trt", "news", "gemini", "bigquery"],
) as dag:

    def _extract_news(**context):
        ensure_table()
        items = extract_news()
        return items

    def _classify(**context):
        ti = context["ti"]
        items = ti.xcom_pull(task_ids="extract_news")
        if not items:
            return []
        enriched = classify_batch(items)
        return enriched

    def _load(**context):
        ti = context["ti"]
        items = ti.xcom_pull(task_ids="classify_with_gemini")
        if not items:
            print("Yüklenecek veri yok.")
            return "0"
        n = load_rows(items)
        deduplicate_by_url()
        return str(n)

    extract_task = PythonOperator(
        task_id="extract_news",
        python_callable=_extract_news,
    )

    classify_task = PythonOperator(
        task_id="classify_with_gemini",
        python_callable=_classify,
    )

    load_task = PythonOperator(
        task_id="load_to_bq",
        python_callable=_load,
    )

    extract_task >> classify_task >> load_task
