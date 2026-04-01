from database import engine, Base, init_db
from models import User, FarmerProfile, CropRecommendation, DiseaseDetection
import traceback

def create_tables():
    """Create all tables defined in models.py"""
    print("Creating database tables...")
    
    try:
        # This will create all tables
        Base.metadata.create_all(bind=engine)
        print("✅ All tables created successfully!")
        
        # Print created tables
        print("\nCreated tables:")
        for table in Base.metadata.sorted_tables:
            print(f"  - {table.name}")
            
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        traceback.print_exc()
        raise

if __name__ == "__main__":
    create_tables()
