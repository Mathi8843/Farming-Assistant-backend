import requests
import json

API_URL = "http://localhost:8000"

def test_crop_recommendation():
    print(f"Testing Crop Recommendation API at {API_URL}...")
    
    payload = {
        "N": 90,
        "P": 42,
        "K": 43,
        "temperature": 20.879744,
        "humidity": 82.002744,
        "ph": 6.502985,
        "rainfall": 202.935536
    }
    
    try:
        response = requests.post(f"{API_URL}/crop/recommend", json=payload)
        
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print("✅ Success!")
            print(f"Recommended Crop: {data['recommended_crop']}")
            print(f"Confidence: {data['confidence']}")
            print(f"Explanation: {data['explanation']}")
        else:
            print(f"❌ Failed: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_crop_recommendation()
