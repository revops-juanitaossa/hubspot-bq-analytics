# RevOps / DataOps Analytics Pipeline Template

### 🚀 Goal
Automate CRM or sales data extraction, centralize it in a data warehouse, and analyze key RevOps metrics such as:
- **Year-over-Year (YOY) weighted revenue**
- **Lifecycle stage conversions**
- **Sales velocity and funnel performance**
- **Attribution or pipeline health**

---

### 🏗️ Architecture Overview
WIP

---

### 📂 Repository Structure
/src/ # ETL scripts and data pipeline logic
/notebooks/ # Data exploration, analysis, and visualization
/docs/ # Diagrams, documentation, and architecture notes
/data/sample/ # Synthetic or anonymized data for demonstration
/tests/ # Unit tests for transformations or models

---

### 📊 Example Metrics
| Metric | Description |
|--------|--------------|
| YOY Weighted Revenue | Revenue trend adjusted for deal probability |
| Lifecycle Conversion | % of leads progressing between stages |
| Sales Velocity | Average time from lead creation to close |
| Attribution | Channel or campaign contribution to revenue |

---

### 🧪 Synthetic CRM Dataset

This repository includes a fully synthetic CRM dataset for demo and testing purposes (no PII, no production data).

**Generate locally**
```bash
python -m venv .venv && source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
python scripts/create_crm_dataset.py
```

**What gets created**
- `data/sample/companies_sample.csv` (~200 companies)
- `data/sample/contacts_sample.csv` (~600 contacts)
- `data/sample/deals_sample.csv` (~800 deals with weighted revenue)

**Dataset features**
- Realistic distributions (industries, company sizes, deal stages, sources)
- Pre-calculated weighted amounts (amount × probability)
- Temporal data spanning 2023-2025
- Foreign key relationships (contact → company, deal → company/contact)

**How to use**

1. **Import to HubSpot Developer Account** (optional)
   - Go to Contacts → Import in HubSpot UI
   - Select "Multiple files with associations"
   - Map CSV columns to HubSpot properties
   - Use `company_id` and `contact_id` for association linking

2. **Load to BigQuery Sandbox** (free tier)
   ```bash
   # After generating CSVs, load to BigQuery using the loader script
   # (Requires GCP project and service account - see docs/setup.md)
   python src/load_to_bigquery.py
   ```

3. **Run example SQL queries**
   ```bash
   # Replace {{PROJECT}} and {{DATASET}} with your values
   # Example: revops-lab.hubspot_analytics
   bq query < sql/metrics_yoy_weighted_revenue.sql
   ```

**Schema reference**
See `sql/schema.sql` for the BigQuery table schema definitions.

---

### ⚙️ Tools & Stack
- **Python** (pandas, requests, SQLAlchemy)
- **APIs:** HubSpot, 
- **Data Warehouse:** BigQuery
- **Notebooks:** Jupyter
- **Visualization:** Looker Studio
- **CI/CD:** GitHub Actions

---

### 🧩 Roadmap
- [ ] Connect to CRM or API source  
- [ ] Extract sales data 
- [ ] Load to warehouse  
- [ ] Build metric models (YOY, velocity, conversion)  
- [ ] Visualize metrics  
- [ ] Document and publish results  

---

### 👤 Author
**Juanita Ossa**  
*Sales & Marketing Coordinator | RevOps & DataOps Enthusiast*  
🔗 [LinkedIn](https://www.linkedin.com/in/juanitaossa/) | [Portfolio](#)

---

### 🪪 License
MIT License © 2025 Juanita Ossa
