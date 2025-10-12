# RevOps / DataOps Analytics Pipeline Template

### 🚀 Goal
Use this template to automate CRM or sales data extraction, centralize it in a data warehouse (e.g., **BigQuery**, **Snowflake**, or **Postgres**), and analyze key RevOps metrics such as:
- **Year-over-Year (YOY) weighted revenue**
- **Lifecycle stage conversions**
- **Sales velocity and funnel performance**
- **Attribution or pipeline health**

---

### 🔐 Environment Setup & Authentication
This project uses environment variables to keep sensitive credentials out of source control.
All connection keys (HubSpot API, GCP service accounts, etc.) are stored locally in a private .env file.

## 🧱 .env structure
# HubSpot
HUBSPOT_API_KEY=your_hubspot_private_app_token

# Google Cloud / BigQuery
GCP_PROJECT_ID=revops-lab
BQ_DATASET=hubspot_analytics
GOOGLE_APPLICATION_CREDENTIALS=./secrets/revops-lab-<your-key>.json
⚠️ Important: The .env file is never committed to GitHub.
Instead, a public .env.example is provided as a template for others to replicate your setup safely.

💡 Why this setup?

Keeps API credentials private and out of version control.

Allows collaborators to create their own secure .env without changing code.

Works seamlessly with GitHub Codespaces or local environments.

## ⚙️ How the project loads credentials
from dotenv import load_dotenv
load_dotenv(dotenv_path='.env')

This explicitly loads the .env file from the project root.
Without dotenv_path, Python only searches the working directory — which caused earlier connection errors when running scripts from /src.

## 🧰 Virtual environment

The project uses a lightweight virtual environment (.venv) to isolate dependencies:
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

## 🔒 Secret storage

All service account keys live inside a private folder ignored by Git:
/secrets/
 └── revops-lab-<key>.json

.gitignore includes:
# Secrets
secrets/
.env

---

### 🏗️ Architecture Overview
*(Add or edit your own diagram in `/docs`)*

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

### ⚙️ Tools & Stack (example)
- **Python** (pandas, requests, SQLAlchemy)
- **APIs:** HubSpot, Salesforce, Apollo, Pipedrive, etc.
- **Data Warehouse:** BigQuery, Snowflake, PostgreSQL
- **Notebooks:** Jupyter / Colab
- **Visualization:** Looker Studio, Tableau, Power BI
- **CI/CD:** GitHub Actions

---

### 🧩 Roadmap (customize per project)
- [ ] Connect to CRM or API source  
- [ ] Extract and transform sales data  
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
