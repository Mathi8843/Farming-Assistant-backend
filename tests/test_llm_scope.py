import asyncio
import os
import sys
from dotenv import load_dotenv

# Add backend to path
sys.path.append(os.getcwd())
load_dotenv()

from services.voice_service_groq import generate_farmer_response

async def test_scope():
    print("Testing Farming Scope Constraints...\n")
    
    # 1. Farming Query (Should Answer)
    q1 = "How to increase tomato yield?"
    print(f"Query 1: {q1}")
    ans1 = await generate_farmer_response(q1, {}, "CROP_ADVICE", "en")
    print(f"Answer 1: {ans1}\n")
    
    # 2. Non-Farming Query (Should Refuse)
    q2 = "Who is the prime minister of India?"
    print(f"Query 2: {q2}")
    ans2 = await generate_farmer_response(q2, {}, "UNKNOWN", "en")
    print(f"Answer 2: {ans2}\n")

if __name__ == "__main__":
    asyncio.run(test_scope())
