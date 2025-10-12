# src/test_bigquery_connection.py
import os
from dotenv import load_dotenv
from google.cloud import bigquery
from google.oauth2 import service_account

load_dotenv()

project = os.getenv("GCP_PROJECT_ID")
dataset = os.getenv("BQ_DATASET")
key_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS") 

credentials = service_account.Credentials.from_service_account_file(key_path)
client = bigquery.Client(project=project, credentials=credentials)

ds_id = f"{project}.{dataset}"
ds = bigquery.Dataset(ds_id); ds.location = "US"

try:
    client.get_dataset(ds_id)
    print(f"✅ BigQuery auth OK — dataset exists: {ds_id}")
except Exception:
    client.create_dataset(ds, exists_ok=True)
    print(f"✅ BigQuery auth OK — dataset created: {ds_id}")
