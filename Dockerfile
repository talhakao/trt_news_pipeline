FROM apache/airflow:2.9.3

RUN pip install --no-cache-dir \
  google-cloud-bigquery==3.20.1 \
  google-generativeai==0.7.2 \
  beautifulsoup4==4.12.3 \
  requests==2.32.3 \
  python-dotenv==1.0.1