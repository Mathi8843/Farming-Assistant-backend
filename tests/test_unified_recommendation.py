from services.recommendation_service import crop_recommender
import json

def test_recommendation():
    print("Testing with regional boost (Andhra Pradesh, Ananthapur)...")
    # Sample inputs (arbitrary but reasonable)
    test_params = {
        "n": 90, "p": 42, "k": 43, 
        "ph": 6.5, "rainfall": 200, 
        "temperature": 25, "humidity": 80,
        "season": "kharif", "soil_type": "loamy",
        "state": "Andhra Pradesh",
        "district": "Ananthapur"
    }
    
    results = crop_recommender.recommend(**test_params)
    
    print("\nRecommendations:")
    for res in results:
        boost = " [REGIONAL BOOST]" if res.get('regional_boost') else ""
        print(f"- {res['crop']}: Score {res['final_score']:.2f}{boost}")
        
    # Test without location
    print("\nTesting without location...")
    results_no_loc = crop_recommender.recommend(**{k: v for k, v in test_params.items() if k not in ['state', 'district']})
    for res in results_no_loc:
        print(f"- {res['crop']}: Score {res['final_score']:.2f}")

if __name__ == "__main__":
    test_recommendation()
