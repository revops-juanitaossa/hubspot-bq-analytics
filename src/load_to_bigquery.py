import os, pathlib, logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from google.cloud import bigquery
from google.oauth2 import service_account

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

load_dotenv(".env")

PROJECT = os.getenv("GCP_PROJECT_ID")
DATASET = os.getenv("BQ_DATASET", "hubspot_analytics")
KEY_PATH = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
MAX_WORKERS = int(os.getenv("BQ_MAX_WORKERS", "4"))  # Parallel upload threads

if not PROJECT:
    logger.error("GCP_PROJECT_ID not set in .env")
    raise SystemExit("Missing GCP_PROJECT_ID in .env")

if not KEY_PATH:
    logger.error("GOOGLE_APPLICATION_CREDENTIALS not set in .env")
    raise SystemExit("Missing GOOGLE_APPLICATION_CREDENTIALS in .env")

credentials = service_account.Credentials.from_service_account_file(KEY_PATH)
bq = bigquery.Client(project=PROJECT, credentials=credentials)

def ensure_dataset():
    """Ensure BigQuery dataset exists, create if not."""
    ds_id = f"{PROJECT}.{DATASET}"
    ds = bigquery.Dataset(ds_id)
    ds.location = "US"
    try:
        bq.get_dataset(ds_id)
        logger.info(f"Dataset exists: {ds_id}")
    except Exception as e:
        logger.info(f"Dataset not found, creating: {ds_id}")
        try:
            bq.create_dataset(ds, exists_ok=True)
            logger.info(f"Dataset created: {ds_id}")
        except Exception as create_err:
            logger.error(f"Failed to create dataset: {create_err}")
            raise

def load_csv(table_name: str, csv_path: pathlib.Path):
    """
    Load a CSV file to BigQuery table.
    Returns tuple: (table_name, success, message)
    """
    table_id = f"{PROJECT}.{DATASET}.{table_name}"

    try:
        if not csv_path.exists():
            error_msg = f"CSV file not found: {csv_path}"
            logger.error(error_msg)
            return (table_name, False, error_msg)

        # Check if file is empty (only headers)
        file_size = csv_path.stat().st_size
        if file_size < 50:  # Very small file, likely just headers
            logger.warning(f"File {csv_path.name} is very small ({file_size} bytes), may be empty")

        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,
            autodetect=True,  # Auto-detect schema
            write_disposition="WRITE_TRUNCATE",
            field_delimiter=",",
            quote_character='"',
            encoding="UTF-8",
        )

        logger.info(f"Uploading {csv_path.name} → {table_id}")

        with open(csv_path, "rb") as f:
            job = bq.load_table_from_file(f, table_id, job_config=job_config)

        # Wait for job to complete
        job.result()

        # Get table info
        tbl = bq.get_table(table_id)
        success_msg = f"{csv_path.name} → {table_id} ({tbl.num_rows} rows, {len(tbl.schema)} cols)"
        logger.info(f"✓ {success_msg}")

        return (table_name, True, success_msg)

    except Exception as e:
        error_msg = f"Failed to load {csv_path.name}: {str(e)}"
        logger.error(error_msg)
        return (table_name, False, error_msg)

def main():
    """
    Main function: ensure dataset exists, then upload all CSV files in parallel.
    """
    logger.info("Starting BigQuery load process...")
    logger.info(f"Project: {PROJECT}, Dataset: {DATASET}")

    ensure_dataset()

    raw = pathlib.Path("data/raw")
    files = {
        "contacts": raw / "contacts.csv",
        "companies": raw / "companies.csv",
        "deals": raw / "deals.csv",
        "assoc_contact_company": raw / "assoc_contact_company.csv",
        "assoc_deal_company": raw / "assoc_deal_company.csv",
        "assoc_deal_contact": raw / "assoc_deal_contact.csv",
    }

    # Check for missing files
    missing = [k for k, p in files.items() if not p.exists()]
    if missing:
        logger.error(f"Missing CSV files: {', '.join(missing)}")
        logger.error("Please run the extract scripts first:")
        logger.error(" - python src/extract_hubspot_data.py")
        logger.error(" - python src/extract_hubspot_associations.py")
        raise SystemExit(f"Missing CSVs for: {', '.join(missing)}")

    # Parallel upload with ThreadPoolExecutor
    logger.info(f"Uploading {len(files)} files in parallel (max {MAX_WORKERS} workers)...")

    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit all upload tasks
        futures = {
            executor.submit(load_csv, table_name, csv_path): table_name
            for table_name, csv_path in files.items()
        }

        # Collect results as they complete
        for future in as_completed(futures):
            table_name = futures[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                logger.error(f"Unexpected error loading {table_name}: {e}")
                results.append((table_name, False, str(e)))

    # Summary
    successful = [r for r in results if r[1]]
    failed = [r for r in results if not r[1]]

    logger.info("\n" + "="*60)
    logger.info("UPLOAD SUMMARY")
    logger.info("="*60)

    if successful:
        logger.info(f"\n✓ Successfully loaded {len(successful)} tables:")
        for table_name, _, msg in successful:
            logger.info(f"  • {msg}")

    if failed:
        logger.error(f"\n✗ Failed to load {len(failed)} tables:")
        for table_name, _, msg in failed:
            logger.error(f"  • {table_name}: {msg}")
        raise SystemExit(f"Failed to load {len(failed)} tables")

    logger.info("\n" + "="*60)
    logger.info("✅ All tables loaded successfully!")
    logger.info("="*60)
    logger.info("\nCreated tables:")
    for table_name in files.keys():
        logger.info(f" - {PROJECT}.{DATASET}.{table_name}")

if __name__ == "__main__":
    main()
