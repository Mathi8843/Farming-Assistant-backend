import sys
import os
import time
# Ensure we can import from current directory
sys.path.append(os.getcwd())

from services.qa_service import qa_service

def test():
    print("Testing QA Service...")
    max_wait = 20
    waited = 0
    while not qa_service.is_ready and waited < max_wait:
        print(f"Waiting for load... ({waited}s)")
        time.sleep(1)
        waited += 1
        
    if not qa_service.is_ready:
        print("Error: QA Service failed to load or timed out.")
        return

    print(f"Service Ready. Loaded {len(qa_service.df)} questions.")
    
    test_queries = [
        "How to control aphids?",
        "best fertilizer for paddy",
        "tomato leaf curl virus",
        "random nonsense query 123"
    ]
    
    for q in test_queries:
        print(f"\nQuery: {q}")
        start = time.time()
        ans = qa_service.get_answer(q)
        duration = (time.time() - start) * 1000
        print(f"Answer: {ans[:100]}..." if ans else "Answer: None")
        print(f"Time: {duration:.2f}ms")

if __name__ == "__main__":
    test()
