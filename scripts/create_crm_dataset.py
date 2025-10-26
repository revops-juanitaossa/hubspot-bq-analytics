import pandas as pd, numpy as np, random, re
from datetime import datetime, timedelta

# Optional: Set seed for reproducible data (comment out for different data each run)
np.random.seed(42); random.seed(42)

industries = ["SaaS","Fintech","Healthcare","EdTech","LegalTech","InsurTech","Manufacturing","Retail","Energy","Transportation"]
sizes = ["1-10","11-50","51-200","201-500","501-1000","1000+"]
stages = ["New","Discovery","Qualified","Proposal","Negotiation","Closed Won","Closed Lost"]
sources = ["Inbound","Outbound","Referral","Partner","Event","Marketplace"]
titles = ["CTO","CFO","COO","VP Engineering","VP Sales","Director Ops","Head of Data","RevOps Manager","BDR","Marketing Manager"]

# Company name components for realistic generation
prefixes = ["Apex","Vertex","Nexus","Quantum","Fusion","Prime","Elevate","Catalyst","Pulse","Zenith","Nova","Sphere","Orbit","Summit","Velocity"]
middles = ["Tech","Soft","Data","Cloud","Smart","Digi","Cyber","Net","Logic","Info","Core","Link","Wave","Flow","Pro"]
suffixes = ["Solutions","Systems","Labs","Dynamics","Innovations","Technologies","Partners","Group","Ventures","Analytics","Works","Hub","Connect","AI","Platform"]

# Additional standalone company names
standalone_names = [
    "DataStream","CloudForge","TechPulse","SmartOps","CyberNexus","InfoWave","LogicFlow",
    "NetSphere","CoreDynamics","LinkLabs","WaveWorks","FlowTech","ProVentures","HubLogic",
    "ConnectAI","PlatformPro","AnalyticsPrime","VentureNet","GroupTech","PartnersHub"
]

def generate_company_name():
    """Generate a realistic-looking company name."""
    if random.random() < 0.3:  # 30% chance of standalone name
        return random.choice(standalone_names)
    else:  # 70% chance of compound name
        if random.random() < 0.5:
            # prefix + suffix
            return f"{random.choice(prefixes)} {random.choice(suffixes)}"
        else:
            # prefix + middle + suffix (sometimes without spaces)
            prefix = random.choice(prefixes)
            middle = random.choice(middles)
            suffix = random.choice(suffixes)
            if random.random() < 0.4:
                return f"{prefix}{middle}"  # e.g., ApexTech
            else:
                return f"{prefix} {suffix}"  # e.g., Apex Solutions

def name_to_domain(company_name):
    """Convert company name to a realistic domain."""
    # Remove special characters, convert to lowercase, replace spaces with nothing or hyphen
    clean = re.sub(r'[^\w\s-]', '', company_name.lower())

    if random.random() < 0.7:
        # Remove spaces (e.g., "Apex Solutions" -> "apexsolutions.com")
        domain = clean.replace(' ', '')
    else:
        # Use hyphens (e.g., "Apex Solutions" -> "apex-solutions.com")
        domain = clean.replace(' ', '-')

    # Add TLD
    tld = random.choice(['.com', '.io', '.ai', '.co', '.tech', '.app'])
    return f"{domain}{tld}"

def make_companies(n=200):
    # Generate unique company names
    company_names = []
    used_names = set()
    while len(company_names) < n:
        name = generate_company_name()
        if name not in used_names:
            company_names.append(name)
            used_names.add(name)

    # Generate matching domains
    domains = [name_to_domain(name) for name in company_names]

    return pd.DataFrame({
        "company_id": [f"C{1000+i}" for i in range(n)],
        "company_name": company_names,
        "industry": np.random.choice(industries, n),
        "company_size": np.random.choice(sizes, n, p=[0.15,0.25,0.25,0.15,0.1,0.1]),
        "country": np.random.choice(["US","UK","CA","DE","FR","ES","AU","IN"], n, p=[0.55,0.15,0.1,0.05,0.03,0.02,0.05,0.05]),
        "state": np.random.choice(["CA","NY","TX","IL","PA","MA","WA","NC","CO","FL"], n),
        "domain": domains,
        "created_at": [datetime(2023,1,1) + timedelta(days=int(np.random.gamma(3,120))) for _ in range(n)],
    })

def make_contacts(companies, n=600):
    first = ["Alex","Taylor","Jordan","Casey","Riley","Morgan","Avery","Quinn","Sam","Cameron",
             "Blake","Drew","Reese","Sage","Parker","Dakota","Rowan","Phoenix","River","Skyler"]
    last = ["Lee","Patel","Garcia","Nguyen","Smith","Johnson","Brown","Davis","Miller","Wilson",
            "Martinez","Anderson","Taylor","Thomas","Moore","Jackson","Martin","Thompson","White","Harris"]

    company_ids = companies["company_id"].to_list()
    selected_companies = np.random.choice(company_ids, n)

    # Create a mapping for company domains
    company_domain_map = companies.set_index("company_id")["domain"].to_dict()

    # Generate contacts with realistic emails matching their company domain
    first_names = np.random.choice(first, n)
    last_names = np.random.choice(last, n)

    emails = []
    for f, l, comp_id in zip(first_names, last_names, selected_companies):
        domain = company_domain_map.get(comp_id, "example.com")
        # Create email variations
        email_format = random.choice([
            f"{f.lower()}.{l.lower()}@{domain}",
            f"{f.lower()}{l.lower()[0]}@{domain}",
            f"{f.lower()[0]}{l.lower()}@{domain}",
        ])
        emails.append(email_format)

    return pd.DataFrame({
        "contact_id": [f"P{10000+i}" for i in range(n)],
        "first_name": first_names,
        "last_name": last_names,
        "email": emails,
        "title": np.random.choice(titles, n),
        "lifecycle_stage": np.random.choice(["Subscriber","Lead","MQL","SQL","Opportunity","Customer"], n, p=[0.05,0.25,0.3,0.2,0.15,0.05]),
        "company_id": selected_companies,
        "source": np.random.choice(sources, n, p=[0.35,0.35,0.1,0.05,0.1,0.05]),
        "created_at": [datetime(2023,1,1) + timedelta(days=int(np.random.gamma(3,120))) for _ in range(n)],
    })

def make_deals(companies, contacts, n=800):
    # Only select companies that have contacts
    company_to_contacts = contacts.groupby("company_id")["contact_id"].apply(list).to_dict()
    companies_with_contacts = list(company_to_contacts.keys())

    deal_company = np.random.choice(companies_with_contacts, n)
    primary_contacts = [random.choice(company_to_contacts[c]) for c in deal_company]

    # Get company sizes for selected companies
    company_size_map = companies.set_index("company_id")["company_size"].to_dict()
    deal_company_sizes = [company_size_map.get(c, "11-50") for c in deal_company]

    prob_map = {"New":0.05,"Discovery":0.15,"Qualified":0.3,"Proposal":0.5,"Negotiation":0.7,"Closed Won":1.0,"Closed Lost":0.0}
    stg = np.random.choice(stages, n, p=[.18,.18,.2,.18,.12,.07,.07])

    # Generate more varied deal amounts based on company size and add randomness
    size_multipliers = {
        "1-10": (5000, 25000),      # Small companies: $5K-$25K
        "11-50": (15000, 75000),    # Small-medium: $15K-$75K
        "51-200": (40000, 150000),  # Medium: $40K-$150K
        "201-500": (75000, 300000), # Medium-large: $75K-$300K
        "501-1000": (150000, 500000), # Large: $150K-$500K
        "1000+": (250000, 1000000)  # Enterprise: $250K-$1M
    }

    amounts = []
    for size in deal_company_sizes:
        min_amt, max_amt = size_multipliers.get(size, (10000, 50000))
        # Use different distribution for each deal
        if random.random() < 0.7:
            # Most deals: uniform distribution within range
            amt = random.uniform(min_amt, max_amt)
        else:
            # Some deals: skew towards higher end (bigger deals)
            amt = random.triangular(min_amt, max_amt, max_amt * 0.8)
        amounts.append(round(amt, 2))

    amount = np.array(amounts)
    prob = [prob_map[s] for s in stg]

    created = [datetime(2023,1,1)+timedelta(days=int(np.random.gamma(3,120))) for _ in range(n)]
    expected = []
    for s, cd in zip(stg, created):
        delta_days = np.random.randint(30,120) if s not in ("Closed Won","Closed Lost") else np.random.randint(15,180)
        expected.append(cd + timedelta(days=delta_days))

    products = np.random.choice(["Core Platform","Analytics Add-on","AI Module","Premium Support","Implementation"], n)
    sources_ch = np.random.choice(sources, n, p=[0.3,0.4,0.1,0.08,0.07,0.05])

    # Get company names for better deal names
    company_name_map = companies.set_index("company_id")["company_name"].to_dict()
    deal_names = []
    for i, (comp_id, prod) in enumerate(zip(deal_company, products)):
        company_name = company_name_map.get(comp_id, "Unknown")
        # Create more realistic deal names
        deal_names.append(f"{company_name} - {prod}")

    return pd.DataFrame({
        "deal_id": [f"D{50000+i}" for i in range(n)],
        "deal_name": deal_names,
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
