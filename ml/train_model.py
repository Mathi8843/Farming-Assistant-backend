import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import joblib
import os

# Define paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(os.path.dirname(BASE_DIR), "Crop_recommendation (3).csv")
MODEL_DIR = os.path.join(BASE_DIR, "ml_models")

# Ensure model directory exists
os.makedirs(MODEL_DIR, exist_ok=True)

MODEL_PATH = os.path.join(MODEL_DIR, "crop_model.pkl")
ENCODER_PATH = os.path.join(MODEL_DIR, "label_encoder.pkl")

def train():
    print(f"Loading data from {CSV_PATH}...")
    if not os.path.exists(CSV_PATH):
        print("❌ Error: CSV file not found!")
        return

    df = pd.read_csv(CSV_PATH)
    
    # Check for missing values
    if df.isnull().sum().sum() > 0:
        print("Warning: Missing values found. Dropping...")
        df = df.dropna()

    # Features and Target
    X = df[['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']]
    y = df['label']

    print("Encoding labels...")
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)

    # Train Model
    print("Training Random Forest Classifier...")
    # Using random state for reproducibility
    rf = RandomForestClassifier(n_estimators=100, random_state=42)
    rf.fit(X, y_encoded)
    
    accuracy = rf.score(X, y_encoded)
    print(f"Model Accuracy on training set: {accuracy * 100:.2f}%")

    # Save Model and Encoder
    print(f"Saving model to {MODEL_PATH}...")
    joblib.dump(rf, MODEL_PATH)
    joblib.dump(le, ENCODER_PATH)
    
    print("✅ Model training complete!")

if __name__ == "__main__":
    train()
