import os, time, pathlib, csv, itertools
import requests
from dotenv import load_dotenv

load_dotenv(".env")

TOKEN = os.getenv("HUBSPOT_ACCESS_TOKEN")
BASE = "https://api.hubapi.com"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
OUTDIR = pathlib.Path("data/raw"); OUTDIR.mkdir(parents=True, exist_ok=True)

def fetch_ids(object_name: str, limit=100):
    """Return all object IDs for a given CRM object."""
    url = f"{BASE}/crm/v3/objects/{object_name}"
    params = {"limit": limit}
    ids, after = [], None
    while True:
        if after: params["after"] = after
        r = requests.get(url, headers=HEADERS, params=params, timeout=30)
        if r.status_code == 429:
            time.sleep(2); continue
        r.raise_for_status()
        data = r.json()
        ids += [row.get("id") for row in data.get("results", []) if row.get("id")]
        after = (data.get("paging") or {}).get("next", {}).get("after")
        if not after: break
        time.sleep(0.2)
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

def fetch_associations(from_obj: str, to_obj: str, from_ids):
    """
    Use v4 batch associations API.
    Returns list of dicts: from_id, to_id, label
    """
    url = f"{BASE}/crm/v4/associations/{from_obj}/{to_obj}/batch/read"
    rows = []
    for batch in chunks(from_ids, 100):
        payload = {"inputs": [{"id": fid} for fid in batch]}
        r = requests.post(
            url,
            headers={**HEADERS, "Content-Type": "application/json"},
            json=payload,
            timeout=30,
        )
        if r.status_code == 429:
            time.sleep(2); continue
        r.raise_for_status()
        body = r.json()
        for res in body.get("results", []):
            f_id = (res.get("from") or {}).get("id")
            for t in (res.get("to") or []):
                rows.append({
                    "from_object": from_obj,
                    "to_object": to_obj,
                    "from_id": f_id,
                    "to_id": t.get("toObjectId"),
                    "label": _safe_labels(t.get("associationTypes")),
                })
        time.sleep(0.2)
    return rows

def write_csv(rows, path: pathlib.Path):
    headers = ["from_object","to_object","from_id","to_id","label"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=headers)
        w.writeheader()
        if rows:
            w.writerows(rows)

def main():
    if not TOKEN:
        raise SystemExit("Missing HUBSPOT_ACCESS_TOKEN in .env")

    print("Collecting IDs…")
    contact_ids = fetch_ids("contacts")
    company_ids = fetch_ids("companies")
    deal_ids    = fetch_ids("deals")
    print(f"contacts: {len(contact_ids)}, companies: {len(company_ids)}, deals: {len(deal_ids)}")

    print("Fetching associations…")
    c2co = fetch_associations("contact","company", contact_ids)
    d2co = fetch_associations("deal","company", deal_ids)
    d2c  = fetch_associations("deal","contact", deal_ids)

    write_csv(c2co, OUTDIR / "assoc_contact_company.csv")
    write_csv(d2co, OUTDIR / "assoc_deal_company.csv")
    write_csv(d2c,  OUTDIR / "assoc_deal_contact.csv")

    print("Done:")
    print(" → data/raw/assoc_contact_company.csv")
    print(" → data/raw/assoc_deal_company.csv")
    print(" → data/raw/assoc_deal_contact.csv")

if __name__ == "__main__":
    main()
