import pandas as pd, numpy as np, random
from datetime import datetime, timedelta

np.random.seed(42); random.seed(42)

industries = ["SaaS","Fintech","Healthcare","EdTech","LegalTech","InsurTech","Manufacturing","Retail","Energy","Transportation"]
sizes = ["1-10","11-50","51-200","201-500","501-1000","1000+"]
stages = ["New","Discovery","Qualified","Proposal","Negotiation","Closed Won","Closed Lost"]
sources = ["Inbound","Outbound","Referral","Partner","Event","Marketplace"]
titles = ["CTO","CFO","COO","VP Engineering","VP Sales","Director Ops","Head of Data","RevOps Manager","BDR","Marketing Manager"]

def make_companies(n=200):
    domains = [f"company{i}.example.com" for i in range(n)]
    return pd.DataFrame({
        "company_id": [f"C{1000+i}" for i in range(n)],
        "company_name": [f"Acme {i}" for i in range(n)],
        "industry": np.random.choice(industries, n),
        "company_size": np.random.choice(sizes, n, p=[0.15,0.25,0.25,0.15,0.1,0.1]),
        "country": np.random.choice(["US","UK","CA","DE","FR","ES","AU","IN"], n, p=[0.55,0.15,0.1,0.05,0.03,0.02,0.05,0.05]),
        "state": np.random.choice(["CA","NY","TX","IL","PA","MA","WA","NC","CO","FL"], n),
        "domain": domains,
        "created_at": [datetime(2023,1,1) + timedelta(days=int(np.random.gamma(3,120))) for _ in range(n)],
    })

def make_contacts(companies, n=600):
    first = ["Alex","Taylor","Jordan","Casey","Riley","Morgan","Avery","Quinn","Sam","Cameron"]
    last = ["Lee","Patel","Garcia","Nguyen","Smith","Johnson","Brown","Davis","Miller","Wilson"]
    company_ids = companies["company_id"].to_list()
    return pd.DataFrame({
        "contact_id": [f"P{10000+i}" for i in range(n)],
        "first_name": np.random.choice(first, n),
        "last_name": np.random.choice(last, n),
        "email": [f"user{i}@example.com" for i in range(n)],
        "title": np.random.choice(titles, n),
        "lifecycle_stage": np.random.choice(["Subscriber","Lead","MQL","SQL","Opportunity","Customer"], n, p=[0.05,0.25,0.3,0.2,0.15,0.05]),
        "company_id": np.random.choice(company_ids, n),
        "source": np.random.choice(sources, n, p=[0.35,0.35,0.1,0.05,0.1,0.05]),
        "created_at": [datetime(2023,1,1) + timedelta(days=int(np.random.gamma(3,120))) for _ in range(n)],
    })

def make_deals(companies, contacts, n=800):
    # Only select companies that have contacts
    company_to_contacts = contacts.groupby("company_id")["contact_id"].apply(list).to_dict()
    companies_with_contacts = list(company_to_contacts.keys())

    deal_company = np.random.choice(companies_with_contacts, n)
    primary_contacts = [random.choice(company_to_contacts[c]) for c in deal_company]

    prob_map = {"New":0.05,"Discovery":0.15,"Qualified":0.3,"Proposal":0.5,"Negotiation":0.7,"Closed Won":1.0,"Closed Lost":0.0}
    stg = np.random.choice(stages, n, p=[.18,.18,.2,.18,.12,.07,.07])

    base_amount = np.random.lognormal(mean=10.5, sigma=0.6, size=n) / 100  # ~2k–250k
    amount = np.clip(base_amount, 2000, 250000).round(0)
    prob = [prob_map[s] for s in stg]

    created = [datetime(2023,1,1)+timedelta(days=int(np.random.gamma(3,120))) for _ in range(n)]
    expected = []
    for s, cd in zip(stg, created):
        delta_days = np.random.randint(30,120) if s not in ("Closed Won","Closed Lost") else np.random.randint(15,180)
        expected.append(cd + timedelta(days=delta_days))

    products = np.random.choice(["Core Platform","Analytics Add-on","AI Module","Premium Support","Implementation"], n)
    sources_ch = np.random.choice(sources, n, p=[0.3,0.4,0.1,0.08,0.07,0.05])

    return pd.DataFrame({
        "deal_id": [f"D{50000+i}" for i in range(n)],
        "deal_name": [f"{p} Deal {i}" for i,p in enumerate(products)],
        "company_id": deal_company,
        "primary_contact_id": primary_contacts,
        "stage": stg,
        "amount": amount,
        "probability": prob,
        "weighted_amount": (amount*np.array(prob)).round(2),
        "product": products,
        "source": sources_ch,
        "created_at": created,
        "expected_close_date": expected
    })

if __name__ == "__main__":
    companies = make_companies()
    contacts = make_contacts(companies)
    deals = make_deals(companies, contacts)

    outdir = "data/sample"
    import os; os.makedirs(outdir, exist_ok=True)
    companies.to_csv(f"{outdir}/companies_sample.csv", index=False)
    contacts.to_csv(f"{outdir}/contacts_sample.csv", index=False)
    deals.to_csv(f"{outdir}/deals_sample.csv", index=False)
    print("✅ Created data/sample/{companies_sample.csv, contacts_sample.csv, deals_sample.csv}")
