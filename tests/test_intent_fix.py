import requests

BASE = 'http://localhost:8000'

queries = [
    ('what is the price of tomato', 'Market'),
    ('will it rain in Chennai tomorrow', 'Weather'),
    ('how to control aphids on my crop', 'Farming Advice'),
    ('who won the cricket match', 'Non-farming'),
]

for text, label in queries:
    try:
        r = requests.post(f'{BASE}/nlp/intent', json={'text': text}, timeout=5)
        d = r.json()
        print(f'[{label}]')
        print(f'  Intent  : {d.get("intent")}')
        print(f'  Entities: {d.get("entities")}')
        print()
    except Exception as e:
        print(f'[{label}] ERROR: {e}')
