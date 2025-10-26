import os, time, pathlib, csv, logging
import requests
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

load_dotenv(dotenv_path=".env")

TOKEN = os.getenv("HUBSPOT_ACCESS_TOKEN")
BASE = "https://api.hubapi.com"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}

# Configurable parameters
BATCH_SIZE = int(os.getenv("HUBSPOT_BATCH_SIZE", "100"))
REQUEST_TIMEOUT = int(os.getenv("HUBSPOT_TIMEOUT", "30"))
API_SLEEP_INTERVAL = float(os.getenv("HUBSPOT_SLEEP_INTERVAL", "0.2"))
STREAM_WRITE_BATCH = int(os.getenv("STREAM_WRITE_BATCH", "1000"))

OUTDIR = pathlib.Path("data/raw")
OUTDIR.mkdir(parents=True, exist_ok=True)

PROPS = {
    "contacts": ["firstname","lastname","email","phone","lifecyclestage","company","jobtitle","country"],
    "companies": ["name","domain","industry","phone","city","state"],
    "deals": ["dealname","amount","pipeline","dealstage","closedate","createdate","hs_deal_stage_probability","hs_forecast_probability"]
}

# Create reusable session for connection pooling
session = requests.Session()
session.headers.update(HEADERS)

def fetch_all_streaming(object_name: str, props: list[str], csv_writer, limit=None):
    """
    Generic pager for HubSpot CRM v3 objects with streaming writes.
    Writes results to CSV incrementally to reduce memory usage.
    Returns total count of records processed.
    """
    if limit is None:
        limit = BATCH_SIZE

    url = f"{BASE}/crm/v3/objects/{object_name}"
    params = {"limit": limit}
    if props:
        params["properties"] = ",".join(props)

    total_count = 0
    after = None
    retry_count = 0
    max_retries = 5

    while True:
        if after:
            params["after"] = after

        try:
            r = session.get(url, params=params, timeout=REQUEST_TIMEOUT)

            if r.status_code == 429:  # rate limited
                # Use Retry-After header if available, otherwise exponential backoff
                retry_after = r.headers.get('Retry-After')
                if retry_after:
                    wait_time = int(retry_after)
                    logger.warning(f"Rate limited. Waiting {wait_time}s (from Retry-After header)")
                else:
                    wait_time = min(2 ** retry_count, 32)  # Cap at 32 seconds
                    logger.warning(f"Rate limited. Waiting {wait_time}s (exponential backoff)")
                    retry_count += 1

                time.sleep(wait_time)
                continue

            # Handle transient errors with retry
            if r.status_code in (500, 502, 503, 504):
                if retry_count < max_retries:
                    wait_time = min(2 ** retry_count, 16)
                    logger.warning(f"Transient error {r.status_code}. Retry {retry_count+1}/{max_retries} after {wait_time}s")
                    retry_count += 1
                    time.sleep(wait_time)
                    continue
                else:
                    logger.error(f"Max retries exceeded for transient errors")
                    r.raise_for_status()

            r.raise_for_status()
            retry_count = 0  # Reset on success

            data = r.json()
            results = data.get("results", [])

            if not results:
                logger.debug(f"No results in page for {object_name}")

            # Stream write to CSV
            for row in results:
                flat = {"id": row.get("id"), "archived": row.get("archived", False)}
                flat.update(row.get("properties", {}) or {})
                flat["createdAt"] = row.get("createdAt")
                flat["updatedAt"] = row.get("updatedAt")
                csv_writer.writerow(flat)
                total_count += 1

            after = (data.get("paging") or {}).get("next", {}).get("after")
            if not after:
                break

            time.sleep(API_SLEEP_INTERVAL)  # be nice to the API

        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {e}")
            if retry_count < max_retries:
                wait_time = min(2 ** retry_count, 16)
                logger.info(f"Retrying after {wait_time}s...")
                retry_count += 1
                time.sleep(wait_time)
                continue
            else:
                raise

    return total_count

class DynamicDictWriter:
    """
    CSV writer that dynamically expands fieldnames as new columns are encountered.
    Used for streaming writes where we don't know all columns upfront.
    """
    def __init__(self, file_handle, initial_fieldnames=None):
        self.file_handle = file_handle
        self.fieldnames = set(initial_fieldnames or ["id", "archived", "createdAt", "updatedAt"])
        self.rows_written = 0
        self.temp_rows = []  # Buffer for rows before header is written

    def writerow(self, row_dict):
        new_keys = set(row_dict.keys()) - self.fieldnames
        if new_keys and self.rows_written == 0:
            # Haven't written header yet, add new fields
            self.fieldnames.update(new_keys)

        self.temp_rows.append(row_dict)

        # Write header and buffered rows on first batch
        if self.rows_written == 0 and len(self.temp_rows) >= 10:  # Small buffer to discover fields
            self._write_header_and_buffer()

    def _write_header_and_buffer(self):
        sorted_fields = sorted(self.fieldnames)
        self.writer = csv.DictWriter(self.file_handle, fieldnames=sorted_fields)
        self.writer.writeheader()
        for row in self.temp_rows:
            self.writer.writerow(row)
            self.rows_written += 1
        self.temp_rows = []

    def flush(self):
        """Write any remaining buffered rows."""
        if self.rows_written == 0:
            self._write_header_and_buffer()

def main():
    if not TOKEN:
        logger.error("Missing HUBSPOT_ACCESS_TOKEN in .env")
        raise SystemExit("Missing HUBSPOT_ACCESS_TOKEN in .env")

    logger.info("Starting HubSpot data extraction...")
    logger.info(f"Configuration: batch_size={BATCH_SIZE}, timeout={REQUEST_TIMEOUT}s, sleep={API_SLEEP_INTERVAL}s")

    for obj in ("contacts","companies","deals"):
        logger.info(f"Fetching {obj}...")
        outpath = OUTDIR / f"{obj}.csv"

        # Stream to CSV using dynamic writer
        with outpath.open("w", newline="", encoding="utf-8") as f:
            writer = DynamicDictWriter(f)
            try:
                count = fetch_all_streaming(obj, PROPS.get(obj, []), writer)
                writer.flush()  # Ensure all buffered rows are written
                logger.info(f"✓ {count} rows → {outpath}")
            except Exception as e:
                logger.error(f"Failed to fetch {obj}: {e}")
                raise

    logger.info("Extraction complete!")

if __name__ == "__main__":
    main()
