
import requests
import json

BASE_URL = "http://172.1.25.68:8000"

print("=" * 60)
print("TESTING NLP INTENT API")
print("=" * 60)

queries = [
    "What is the price of rice in Delhi?",
    "Is it going to rain tomorrow?",
    "Recommend a crop for sandy soil",
    "My plant has yellow leaves",
    "Update my profile",
    "Hello there",
    "Random gibberish text"
]

for query in queries:
    print(f"\n📝 Query: '{query}'")
    try:
        response = requests.post(f"{BASE_URL}/nlp/intent", json={"text": query})
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Intent: {data['intent']}")
            print(f"📊 Confidence: {data['confidence']}")
            if data['entities']:
                print(f"🧩 Entities: {data['entities']}")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Request failed: {e}")

print("\n" + "=" * 60)
