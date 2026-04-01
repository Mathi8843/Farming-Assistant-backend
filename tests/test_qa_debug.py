
from services.qa_service import qa_service
import logging
import time

logging.basicConfig(level=logging.INFO)

def test():
    print("Testing QA service...")
    # Give it time to initialize if needed (though it's synchronous in __init__)
    start = time.time()
    answer = qa_service.get_answer("how to control aphids")
    end = time.time()
    
    print(f"Time taken: {end - start:.4f}s")
    if answer:
        print(f"Answer: {answer[:100]}...")
    else:
        print("No answer found.")

if __name__ == "__main__":
    test()
