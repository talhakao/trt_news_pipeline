\
import os
from datetime import datetime, timezone
from google.cloud import bigquery

REQUIRED_FIELDS = ["title", "summary", "category", "published_at", "source", "url", "ingested_at"]

def _client():
    return bigquery.Client()

def ensure_table():
    client = _client()
    project_id = os.getenv("BQ_PROJECT_ID")
    dataset_id = os.getenv("BQ_DATASET_ID", "trt_dataset")
    table_id = os.getenv("BQ_TABLE_ID", "trt_categorized_news")
    full = f"{project_id}.{dataset_id}.{table_id}"

    # Dataset
    try:
        client.get_dataset(dataset_id)
    except Exception:
        client.create_dataset(dataset_id, exists_ok=True)

    # Table
    schema = [
        bigquery.SchemaField("title", "STRING"),
        bigquery.SchemaField("summary", "STRING"),
        bigquery.SchemaField("category", "STRING"),
        bigquery.SchemaField("published_at", "STRING"),
        bigquery.SchemaField("source", "STRING"),
        bigquery.SchemaField("url", "STRING"),
        bigquery.SchemaField("ingested_at", "TIMESTAMP"),
    ]
    try:
        client.get_table(full)
    except Exception:
        client.create_table(bigquery.Table(full, schema=schema))

    return full

def load_rows(news_list):
    """news_list: classify sonrası; 'source' ve 'ingested_at' alanlarını ekleyip BQ'ya yaz."""
    client = _client()
    full = ensure_table()
    source = os.getenv("SOURCE_NAME", "TRT Haber")

    now = datetime.now(timezone.utc)
    rows = []
    for n in news_list:
        row = {
            "title": n.get("title", ""),
            "summary": n.get("summary", ""),
            "category": n.get("category", "Diğer"),
            "published_at": n.get("published_at", ""),
            "source": source,
            "url": n.get("url", ""),
            "ingested_at": now.isoformat(),
        }
        if row["title"] and row["url"]:
            rows.append(row)

    if not rows:
        return 0

    job = client.load_table_from_json(
        rows,
        full,
        job_config=bigquery.LoadJobConfig(
            write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        ),
    )
    job.result()
    return len(rows)

def deduplicate_by_url():
    """URL bazında en güncel kaydı (ingested_at'a göre) bırakır."""
    client = _client()
    project_id = os.getenv("BQ_PROJECT_ID")
    dataset_id = os.getenv("BQ_DATASET_ID", "trt_dataset")
    table_id = os.getenv("BQ_TABLE_ID", "trt_categorized_news")
    full = f"{project_id}.{dataset_id}.{table_id}"

    sql = f"""
    CREATE OR REPLACE TABLE `{full}` AS
    WITH ranked AS (
      SELECT
        title, summary, category, published_at, source, url, ingested_at,
        ROW_NUMBER() OVER (PARTITION BY url ORDER BY ingested_at DESC) AS rn
      FROM `{full}`
    )
    SELECT title, summary, category, published_at, source, url, ingested_at
    FROM ranked
    WHERE rn = 1
    """
    client.query(sql).result()
