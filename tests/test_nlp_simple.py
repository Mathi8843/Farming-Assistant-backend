import requests, json
print(requests.post("http://172.1.25.68:8000/nlp/intent", json={"text": "price of rice"}).json())
