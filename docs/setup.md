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
