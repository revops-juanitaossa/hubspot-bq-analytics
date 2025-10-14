import os, time, pathlib, csv
import requests
from dotenv import load_dotenv

load_dotenv(dotenv_path=".env")

TOKEN = os.getenv("HUBSPOT_ACCESS_TOKEN")
BASE = "https://api.hubapi.com"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}

OUTDIR = pathlib.Path("data/raw")
OUTDIR.mkdir(parents=True, exist_ok=True)

PROPS = {
    "contacts": ["firstname","lastname","email","phone","lifecyclestage","company","jobtitle","country"],
    "companies": ["name","domain","industry","phone","city","state"],
    "deals": ["dealname","amount","pipeline","dealstage","closedate","createdate","hs_deal_stage_probability","hs_forecast_probability"]
}

def fetch_all(object_name: str, props: list[str], limit=100):
    """Generic pager for HubSpot CRM v3 objects."""
    url = f"{BASE}/crm/v3/objects/{object_name}"
    params = {"limit": limit}
    if props:
        params["properties"] = ",".join(props)

    results = []
    after = None

    while True:
        if after:
            params["after"] = after
        r = requests.get(url, headers=HEADERS, params=params, timeout=30)
        if r.status_code == 429:  # rate limited
            time.sleep(2)
            continue
        r.raise_for_status()
        data = r.json()
        for row in data.get("results", []):
            flat = {"id": row.get("id"), "archived": row.get("archived", False)}
            flat.update(row.get("properties", {}) or {})
            flat["createdAt"] = row.get("createdAt")
            flat["updatedAt"] = row.get("updatedAt")
            results.append(flat)
        after = (data.get("paging") or {}).get("next", {}).get("after")
        if not after:
            break
        time.sleep(0.2)  # be nice to the API
    return results

def write_csv(rows, path: pathlib.Path):
    if not rows:
        # Write an empty file with headers for consistency
        headers = ["id","archived","createdAt","updatedAt"]
        with path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(headers)
        return
    headers = sorted({k for row in rows for k in row.keys()})
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=headers)
        w.writeheader()
        w.writerows(rows)

def main():
    if not TOKEN:
        raise SystemExit("Missing HUBSPOT_ACCESS_TOKEN in .env")

    for obj in ("contacts","companies","deals"):
        print(f"Fetching {obj}...")
        rows = fetch_all(obj, PROPS.get(obj, []))
        outpath = OUTDIR / f"{obj}.csv"
        write_csv(rows, outpath)
        print(f" → {len(rows)} rows → {outpath}")

if __name__ == "__main__":
    main()
