import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()

url = "https://api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24"
api_key = os.getenv("DATA_GOV_API_KEY", "579b464db66ec23bdd000001cdd3946e44ce4aad7209ff7b23ac571b")

params = {
    "api-key": api_key,
    "format": "json",
    "limit": 5,
    "offset": 0
}

try:
    print(f"Checking {url} with key {api_key[:5]}...")
    response = requests.get(url, params=params, timeout=30)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Records Found: {data.get('count', 0)}")
        if "records" in data and len(data["records"]) > 0:
            first = data["records"][0]
            print("\nSample Record:")
            print(json.dumps(first, indent=2))
            
            # Print specific fields for analysis
            print(f"\nPrice Analysis:")
            print(f"Commodity: {first.get('Commodity')}")
            print(f"Modal_Price: {first.get('Modal_Price')}")
            print(f"Unit in Desc: {data.get('desc', {}).get('field_label_english', {}).get('Modal_Price', 'N/A')}") # Might not exist
        else:
            print("No records found.")
    else:
        print(f"Error Body: {response.text}")
        
except Exception as e:
    print(f"Error: {e}")
