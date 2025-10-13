import os, pathlib
from dotenv import load_dotenv
from google.cloud import bigquery
from google.oauth2 import service_account

load_dotenv(".env")

PROJECT = os.getenv("GCP_PROJECT_ID")
DATASET = os.getenv("BQ_DATASET", "hubspot_analytics")
KEY_PATH = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

credentials = service_account.Credentials.from_service_account_file(KEY_PATH)
bq = bigquery.Client(project=PROJECT, credentials=credentials)

def ensure_dataset():
    ds_id = f"{PROJECT}.{DATASET}"
    ds = bigquery.Dataset(ds_id)
    ds.location = "US"
    try:
        bq.get_dataset(ds_id)
        print(f"✅ Dataset exists: {ds_id}")
    except Exception:
        bq.create_dataset(ds, exists_ok=True)
        print(f"✅ Dataset created: {ds_id}")

def load_csv(table_name: str, csv_path: pathlib.Path):
    table_id = f"{PROJECT}.{DATASET}.{table_name}"
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.CSV,
        skip_leading_rows=1,
        autodetect=True,               # keep simple & robust
        write_disposition="WRITE_TRUNCATE",
        field_delimiter=",",
        quote_character='"',
        encoding="UTF-8",
    )
    with open(csv_path, "rb") as f:
        job = bq.load_table_from_file(f, table_id, job_config=job_config)
    job.result()
    tbl = bq.get_table(table_id)
    print(f"⬆️  {csv_path.name} → {table_id} ({tbl.num_rows} rows, {len(tbl.schema)} cols)")

def main():
    ensure_dataset()

    raw = pathlib.Path("data/raw")
    files = {
        "contacts": raw / "contacts.csv",
        "companies": raw / "companies.csv",
        "deals": raw / "deals.csv",
        "assoc_contact_company": raw / "assoc_contact_company.csv",
        "assoc_deal_company":    raw / "assoc_deal_company.csv",
        "assoc_deal_contact":    raw / "assoc_deal_contact.csv",
    }

    missing = [k for k, p in files.items() if not p.exists()]
    if missing:
        raise SystemExit(f"Missing CSVs for: {', '.join(missing)}. Run the extract scripts first.")

    for table, path in files.items():
        load_csv(table, path)

    print("\n✅ Load complete. Tables created:")
    for t in files.keys():
        print(f" - {PROJECT}.{DATASET}.{t}")

if __name__ == "__main__":
    main()
