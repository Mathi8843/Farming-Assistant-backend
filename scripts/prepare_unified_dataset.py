import pandas as pd
import numpy as np
import os
import json

def prepare_data():
    print("Loading and consolidating datasets...")
    
    # 1. Load Dataset 1 (Indian Crops - 22 labels)
    df1 = pd.read_csv('Crop_recommendation (3).csv')
    df1 = df1[['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall', 'label']]
    df1['label'] = df1['label'].str.lower()
    
    # 2. Load Dataset 2 (Soil/Weather - Additional Labels)
    df2 = pd.read_csv('Crop Recommendation using Soil Properties and Weather Prediction (1).csv')
    
    # Map DS2 features to DS1-like ranges
    # Humidity: DS1 is 14-100. DS2 QV2M is 7-9. 
    # Let's map QV2M to a 0-100 range based on min/max of DS2
    h_min, h_max = df2['QV2M-W'].min(), df2['QV2M-W'].max()
    df2['mapped_humidity'] = (df2['QV2M-W'] - h_min) / (h_max - h_min) * 86 + 14 # Scale to [14, 100]
    
    # K: DS1 is 5-200. DS2 is 41-2119. 
    k_min, k_max = df2['K'].min(), df2['K'].max()
    df2['mapped_K'] = (df2['K'] - k_min) / (k_max - k_min) * 195 + 5 # Scale to [5, 200]

    # Rainfall: DS2 PRECTOTCORR is daily. Scale to monthly approx.
    # DS1 rain is ~20 to 300.
    r_min, r_max = df2['PRECTOTCORR-W'].min(), df2['PRECTOTCORR-W'].max()
    df2['mapped_rainfall'] = (df2['PRECTOTCORR-W'] - r_min) / (r_max - r_min) * 280 + 20

    df2_mapped = pd.DataFrame()
    df2_mapped['N'] = df2['N']
    df2_mapped['P'] = df2['P']
    df2_mapped['K'] = df2['mapped_K']
    df2_mapped['temperature'] = (df2['T2M_MAX-W'] + df2['T2M_MIN-W']) / 2
    df2_mapped['humidity'] = df2['mapped_humidity']
    df2_mapped['ph'] = df2['Ph']
    df2_mapped['rainfall'] = df2['mapped_rainfall']
    df2_mapped['label'] = df2['label'].str.lower()
    
    # Combine
    unified_df = pd.concat([df1, df2_mapped], ignore_index=True)
    unified_df = unified_df.dropna()
    
    training_file = 'backend/data/unified_crop_data.csv'
    os.makedirs('backend/data', exist_ok=True)
    unified_df.to_csv(training_file, index=False)
    print(f"Unified training data ({len(unified_df)} samples) saved to {training_file}")

    # 3. Regional yields (Dataset 3)
    print("Processing regional yield data...")
    crops_data = pd.read_csv('Crops_data.csv', low_memory=False)
    crops_data.columns = [c.strip().strip("'").strip('"') for c in crops_data.columns]
    
    prod_cols = [c for c in crops_data.columns if 'PRODUCTION' in c]
    for col in prod_cols:
        crops_data[col] = pd.to_numeric(crops_data[col], errors='coerce')
        area_col = col.replace('PRODUCTION', 'AREA')
        if area_col in crops_data.columns:
            crops_data[area_col] = pd.to_numeric(crops_data[area_col], errors='coerce')

    grouped = crops_data.groupby(['State Name', 'Dist Name']).sum(numeric_only=True)
    final_regional_data = {}
    
    for (state, dist), row in grouped.iterrows():
        state_key = str(state).upper()
        dist_key = str(dist).upper()
        
        crop_yields = []
        for prod_col in prod_cols:
            crop_prefix = prod_col.split(' PRODUCTION')[0].strip()
            crop_name = crop_prefix.lower()
            area_col = next((c for c in crops_data.columns if c.startswith(crop_prefix) and ' AREA' in c), None)
            
            if area_col and area_col in row and row[area_col] > 0:
                yld = row[prod_col] / row[area_col]
                if not np.isnan(yld):
                    crop_yields.append({'crop': crop_name, 'yield': yld})
        
        top_crops = sorted(crop_yields, key=lambda x: x['yield'], reverse=True)[:10]
        if state_key not in final_regional_data:
            final_regional_data[state_key] = {}
        if top_crops:
            final_regional_data[state_key][dist_key] = [c['crop'] for c in top_crops]

    mapping_file = 'backend/data/regional_crop_yields.json'
    with open(mapping_file, 'w') as f:
        json.dump(final_regional_data, f)
    print(f"Regional yield data saved to {mapping_file}")

if __name__ == "__main__":
    prepare_data()
