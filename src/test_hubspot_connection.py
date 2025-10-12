import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get your HubSpot token
TOKEN = os.getenv("HUBSPOT_ACCESS_TOKEN")
HEADERS = {"Authorization": f"Bearer {TOKEN}"}

# Test endpoint - fetch a few contacts
url = "https://api.hubapi.com/crm/v3/objects/contacts?limit=5"

response = requests.get(url, headers=HEADERS)

if response.status_code == 200:
    data = response.json()
    print("Connection successful! Retrieved sample contacts:")
    for contact in data.get("results", []):
        props = contact.get("properties", {})
        print("-", props.get("firstname"), props.get("lastname"))
else:
    print("Connection failed:", response.status_code, response.text)
