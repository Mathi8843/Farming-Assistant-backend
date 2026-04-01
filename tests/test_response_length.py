import asyncio
import os
import sys
from dotenv import load_dotenv

sys.path.append(os.getcwd())
load_dotenv()

from services.voice_service_groq import generate_farmer_response

async def test():
    # Test 1: Farming advice (Tamil)
    ans = await generate_farmer_response(
        query="தக்காளி செடியில் பூச்சி வருகிறது, என்ன செய்வது?",
        facts={"custom_knowledge_base": "Aphids can be controlled using neem oil spray. Mix 5ml neem oil with 1 litre water and spray on affected plants every 7 days."},
        intent="UNKNOWN",
        language="ta"
    )
    char_count = len(ans)
    word_count = len(ans.split())
    print(f"TEST 1 - Pest control (Tamil)")
    print(f"  Characters: {char_count}")
    print(f"  Words: {word_count}")
    print(f"  Preview (first 200 chars): {ans[:200]}")
    print()

    # Test 2: Market price (Tamil)
    ans2 = await generate_farmer_response(
        query="தக்காளி விலை என்ன?",
        facts={"price_info": {"crop": "Tomato", "price": 2500, "unit": "per quintal", "market": "Chennai"}},
        intent="MARKET_PRICE",
        language="ta"
    )
    print(f"TEST 2 - Market price (Tamil)")
    print(f"  Characters: {len(ans2)}")
    print(f"  Words: {len(ans2.split())}")
    print(f"  Preview (first 200 chars): {ans2[:200]}")
    print()

    # Test 3: Non-farming (should refuse)
    ans3 = await generate_farmer_response(
        query="யார் கிரிக்கெட் வென்றார்?",
        facts={},
        intent="UNKNOWN",
        language="ta"
    )
    print(f"TEST 3 - Non-farming refusal (Tamil)")
    print(f"  Characters: {len(ans3)}")
    print(f"  Preview: {ans3[:200]}")

if __name__ == "__main__":
    asyncio.run(test())
