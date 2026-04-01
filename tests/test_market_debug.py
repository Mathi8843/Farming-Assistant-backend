
from services.market_service import market_service
import logging

logging.basicConfig(level=logging.INFO)

def test():
    print("Testing market service...")
    try:
        prices = market_service.get_market_prices(commodity="tomato")
        print(f"Found {len(prices)} items")
        if prices:
            print(f"First item: {prices[0]}")
    except Exception as e:
        print(f"Market service failed: {e}")

if __name__ == "__main__":
    test()
