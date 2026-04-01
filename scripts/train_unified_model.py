import pandas as pd
import joblib
import os
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def train_unified_model():
    csv_path = 'backend/data/unified_crop_data.csv'
    model_path = 'backend/services/crop_model_unified.pkl'
    
    if not os.path.exists(csv_path):
        logger.error(f"Unified data not found at {csv_path}")
        return

    logger.info(f"Loading unified data from {csv_path}...")
    df = pd.read_csv(csv_path)
    df = df.dropna()
    
    X = df[['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']]
    y = df['label']
    
    logger.info(f"Training on {len(df)} samples with {y.nunique()} unique labels...")
    
    encoder = LabelEncoder()
    y_encoded = encoder.fit_transform(y)
    
    # Using more estimators and better params for efficiency
    model = RandomForestClassifier(n_estimators=200, max_depth=None, random_state=42, n_jobs=-1)
    model.fit(X, y_encoded)
    
    # Save artifacts
    joblib.dump({'model': model, 'encoder': encoder}, model_path)
    # Update the active model path as well
    joblib.dump({'model': model, 'encoder': encoder}, 'backend/services/crop_model_ds1.pkl')
    
    logger.info(f"Unified model saved successfully.")

if __name__ == "__main__":
    train_unified_model()
