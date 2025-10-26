import os, time, pathlib, csv, itertools, logging
import requests
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

load_dotenv(".env")

TOKEN = os.getenv("HUBSPOT_ACCESS_TOKEN")
BASE = "https://api.hubapi.com"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}

# Configurable parameters
BATCH_SIZE = int(os.getenv("HUBSPOT_BATCH_SIZE", "100"))
REQUEST_TIMEOUT = int(os.getenv("HUBSPOT_TIMEOUT", "30"))
API_SLEEP_INTERVAL = float(os.getenv("HUBSPOT_SLEEP_INTERVAL", "0.2"))

OUTDIR = pathlib.Path("data/raw")
OUTDIR.mkdir(parents=True, exist_ok=True)

# Create reusable session for connection pooling
session = requests.Session()
session.headers.update(HEADERS)

def fetch_ids(object_name: str, limit=None):
    """
    Return all object IDs for a given CRM object.
    Uses session for connection pooling and improved retry logic.
    """
    if limit is None:
        limit = BATCH_SIZE

    url = f"{BASE}/crm/v3/objects/{object_name}"
    params = {"limit": limit}
    ids, after = [], None
    retry_count = 0
    max_retries = 5

    while True:
        if after:
            params["after"] = after

        try:
            r = session.get(url, params=params, timeout=REQUEST_TIMEOUT)

            if r.status_code == 429:  # rate limited
                retry_after = r.headers.get('Retry-After')
                if retry_after:
                    wait_time = int(retry_after)
                    logger.warning(f"Rate limited fetching {object_name} IDs. Waiting {wait_time}s")
                else:
                    wait_time = min(2 ** retry_count, 32)
                    logger.warning(f"Rate limited fetching {object_name} IDs. Waiting {wait_time}s")
                    retry_count += 1
                time.sleep(wait_time)
                continue

            # Handle transient errors
            if r.status_code in (500, 502, 503, 504):
                if retry_count < max_retries:
                    wait_time = min(2 ** retry_count, 16)
                    logger.warning(f"Transient error {r.status_code}. Retry {retry_count+1}/{max_retries} after {wait_time}s")
                    retry_count += 1
                    time.sleep(wait_time)
                    continue
                else:
                    r.raise_for_status()

            r.raise_for_status()
            retry_count = 0  # Reset on success

            data = r.json()
            ids += [row.get("id") for row in data.get("results", []) if row.get("id")]

            after = (data.get("paging") or {}).get("next", {}).get("after")
            if not after:
                break

            time.sleep(API_SLEEP_INTERVAL)

        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed while fetching {object_name} IDs: {e}")
            if retry_count < max_retries:
                wait_time = min(2 ** retry_count, 16)
                logger.info(f"Retrying after {wait_time}s...")
                retry_count += 1
                time.sleep(wait_time)
                continue
            else:
                raise

    logger.info(f"Fetched {len(ids)} {object_name} IDs")
    return ids

def chunks(iterable, size):
    it = iter(iterable)
    while True:
        batch = list(itertools.islice(it, size))
        if not batch: break
        yield batch

def _safe_labels(types):
    """Join association type labels safely (handles None/missing)."""
    if not types:
        return ""
    vals = []
    for a in types:
        if not a: 
            continue
        lab = a.get("label")
        if lab:
            vals.append(str(lab))
    return ",".join(vals)

def fetch_associations_streaming(from_obj: str, to_obj: str, from_ids, csv_writer):
    """
    Use v4 batch associations API with streaming writes to reduce memory usage.
    Writes results directly to CSV writer instead of accumulating in memory.
    Returns count of association rows written.
    """
    url = f"{BASE}/crm/v4/associations/{from_obj}/{to_obj}/batch/read"
    row_count = 0
    retry_count = 0
    max_retries = 5

    for batch_idx, batch in enumerate(chunks(from_ids, BATCH_SIZE)):
        payload = {"inputs": [{"id": fid} for fid in batch]}

        # Retry logic for each batch
        batch_retry = 0
        while batch_retry <= max_retries:
            try:
                r = session.post(
                    url,
                    headers={"Content-Type": "application/json"},
                    json=payload,
                    timeout=REQUEST_TIMEOUT,
                )

                if r.status_code == 429:  # rate limited
                    retry_after = r.headers.get('Retry-After')
                    if retry_after:
                        wait_time = int(retry_after)
                        logger.warning(f"Rate limited on batch {batch_idx}. Waiting {wait_time}s")
                    else:
                        wait_time = min(2 ** batch_retry, 32)
                        logger.warning(f"Rate limited on batch {batch_idx}. Waiting {wait_time}s")
                    batch_retry += 1
                    time.sleep(wait_time)
                    continue

                # Handle transient errors
                if r.status_code in (500, 502, 503, 504):
                    if batch_retry < max_retries:
                        wait_time = min(2 ** batch_retry, 16)
                        logger.warning(f"Transient error {r.status_code} on batch {batch_idx}. Retry {batch_retry+1}/{max_retries} after {wait_time}s")
                        batch_retry += 1
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.error(f"Max retries exceeded for batch {batch_idx}")
                        r.raise_for_status()

                r.raise_for_status()

                # Success - process results and stream to CSV
                body = r.json()
                for res in body.get("results", []):
                    f_id = (res.get("from") or {}).get("id")
                    for t in (res.get("to") or []):
                        csv_writer.writerow({
                            "from_object": from_obj,
                            "to_object": to_obj,
                            "from_id": f_id,
                            "to_id": t.get("toObjectId"),
                            "label": _safe_labels(t.get("associationTypes")),
                        })
                        row_count += 1

                time.sleep(API_SLEEP_INTERVAL)
                break  # Success, exit retry loop

            except requests.exceptions.RequestException as e:
                logger.error(f"Request failed for batch {batch_idx}: {e}")
                if batch_retry < max_retries:
                    wait_time = min(2 ** batch_retry, 16)
                    logger.info(f"Retrying batch after {wait_time}s...")
                    batch_retry += 1
                    time.sleep(wait_time)
                    continue
                else:
                    logger.error(f"Failed to process batch {batch_idx} after {max_retries} retries")
                    raise

    logger.info(f"Fetched {row_count} associations: {from_obj} → {to_obj}")
    return row_count

def main():
    if not TOKEN:
        logger.error("Missing HUBSPOT_ACCESS_TOKEN in .env")
        raise SystemExit("Missing HUBSPOT_ACCESS_TOKEN in .env")

    logger.info("Starting HubSpot associations extraction...")
    logger.info(f"Configuration: batch_size={BATCH_SIZE}, timeout={REQUEST_TIMEOUT}s, sleep={API_SLEEP_INTERVAL}s")

    # Collect IDs
    logger.info("Collecting object IDs...")
    contact_ids = fetch_ids("contacts")
    company_ids = fetch_ids("companies")
    deal_ids = fetch_ids("deals")
    logger.info(f"Total IDs - contacts: {len(contact_ids)}, companies: {len(company_ids)}, deals: {len(deal_ids)}")

    # Define association mappings
    associations = [
        ("contact", "company", contact_ids, "assoc_contact_company.csv"),
        ("deal", "company", deal_ids, "assoc_deal_company.csv"),
        ("deal", "contact", deal_ids, "assoc_deal_contact.csv"),
    ]

    # Fetch and stream associations to CSV
    logger.info("Fetching associations with streaming writes...")
    headers = ["from_object", "to_object", "from_id", "to_id", "label"]

    for from_obj, to_obj, ids, filename in associations:
        outpath = OUTDIR / filename
        logger.info(f"Processing: {from_obj} → {to_obj}")

        if not ids:
            logger.warning(f"No {from_obj} IDs found, creating empty file: {filename}")
            # Create empty CSV with headers
            with outpath.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=headers)
                w.writeheader()
            continue

        # Stream to CSV
        with outpath.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            try:
                count = fetch_associations_streaming(from_obj, to_obj, ids, writer)
                logger.info(f"✓ {count} rows → {outpath}")
            except Exception as e:
                logger.error(f"Failed to fetch associations {from_obj} → {to_obj}: {e}")
                raise

    logger.info("Associations extraction complete!")
    logger.info("Output files:")
    for _, _, _, filename in associations:
        logger.info(f" → data/raw/{filename}")

if __name__ == "__main__":
    main()
