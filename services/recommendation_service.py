import pandas as pd
import numpy as np
import logging
import os
import joblib
import json
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# Expert knowledge: season & soil suitability per crop
# ─────────────────────────────────────────────────────────────
CROP_RULES = {
    # DS1 crops (22 Indian crops)
    "rice":        {"seasons": ["kharif", "summer", "monsoon"], "soils": ["clayey", "loamy", "alluvial"]},
    "maize":       {"seasons": ["kharif", "rabi", "summer", "winter"], "soils": ["loamy", "sandy", "alluvial"]},
    "chickpea":    {"seasons": ["rabi", "winter"], "soils": ["loamy", "sandy", "clayey"]},
    "kidneybeans": {"seasons": ["kharif", "summer"], "soils": ["loamy", "sandy", "clayey"]},
    "pigeonpeas":  {"seasons": ["kharif", "summer"], "soils": ["loamy", "sandy", "alluvial"]},
    "mothbeans":   {"seasons": ["kharif", "summer"], "soils": ["sandy", "loamy"]},
    "mungbean":    {"seasons": ["kharif", "summer", "zaid"], "soils": ["loamy", "sandy"]},
    "blackgram":   {"seasons": ["kharif", "summer", "zaid"], "soils": ["loamy", "clayey"]},
    "lentil":      {"seasons": ["rabi", "winter"], "soils": ["loamy", "clayey"]},
    "pomegranate": {"seasons": ["all"], "soils": ["loamy", "sandy", "alluvial"]},
    "banana":      {"seasons": ["all"], "soils": ["loamy", "clayey", "alluvial"]},
    "mango":       {"seasons": ["all"], "soils": ["laterite", "alluvial", "loamy"]},
    "grapes":      {"seasons": ["rabi", "winter"], "soils": ["loamy", "sandy", "clayey"]},
    "watermelon":  {"seasons": ["zaid", "summer"], "soils": ["sandy", "loamy"]},
    "muskmelon":   {"seasons": ["zaid", "summer"], "soils": ["sandy", "loamy"]},
    "apple":       {"seasons": ["winter"], "soils": ["loamy", "clayey"]},
    "orange":      {"seasons": ["winter"], "soils": ["loamy", "sandy"]},
    "papaya":      {"seasons": ["all"], "soils": ["loamy", "sandy"]},
    "coconut":     {"seasons": ["all"], "soils": ["sandy", "loamy", "alluvial", "laterite"]},
    "cotton":      {"seasons": ["kharif", "summer"], "soils": ["black", "alluvial"]},
    "jute":        {"seasons": ["kharif", "summer"], "soils": ["alluvial", "loamy"]},
    "coffee":      {"seasons": ["all"], "soils": ["loamy", "laterite"]},
    # DS2 additions (globally known crops, lower weight via expert rules only)
    "wheat":       {"seasons": ["rabi", "winter"], "soils": ["loamy", "clayey", "alluvial"]},
    "barley":      {"seasons": ["rabi", "winter"], "soils": ["loamy", "sandy", "alluvial"]},
    "sorghum":     {"seasons": ["kharif", "summer"], "soils": ["loamy", "sandy", "black"]},
    "bean":        {"seasons": ["kharif", "rabi", "summer"], "soils": ["loamy", "sandy", "clayey"]},
    "pea":         {"seasons": ["rabi", "winter"], "soils": ["loamy", "sandy", "alluvial"]},
    "potato":      {"seasons": ["rabi", "winter"], "soils": ["loamy", "sandy", "alluvial"]},
    "teff":        {"seasons": ["kharif", "monsoon"], "soils": ["loamy", "clayey", "sandy"]},
    "dagussa":     {"seasons": ["kharif", "monsoon"], "soils": ["loamy", "sandy"]},
    "niger seed":  {"seasons": ["kharif"],           "soils": ["loamy", "laterite", "black"]},
    "red pepper":  {"seasons": ["kharif", "rabi", "summer"], "soils": ["loamy", "sandy", "alluvial"]},
}


class CropRecommender:
    """
    Crop recommendation using:
     - DS1 RandomForest (99.5% CV accuracy on Indian crops)
     - Expert season/soil rules (score adjustment)
     - Regional yield boost (Crops_data.csv production statistics)
    """

    def __init__(self):
        self.model_ds1:   Optional[RandomForestClassifier] = None
        self.encoder_ds1: Optional[LabelEncoder]           = None
        self.regional_yields: Dict = {}

        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self._base_dir = base_dir
        self.model_path   = os.path.join(os.path.dirname(__file__), "crop_model_ds1.pkl")
        self.csv_ds1_path = os.path.join(base_dir, "Crop_recommendation (3).csv")
        self.regional_path = os.path.join(base_dir, "backend", "data", "regional_crop_yields.json")

        self._load_or_train()
        self._load_regional_data()

    # ──────────────────────────────────────────
    # Initialization helpers
    # ──────────────────────────────────────────
    def _load_regional_data(self):
        try:
            if os.path.exists(self.regional_path):
                with open(self.regional_path, 'r') as f:
                    self.regional_yields = json.load(f)
                logger.info("Regional data loaded: %d states.", len(self.regional_yields))
        except Exception as e:
            logger.error("Regional load error: %s", e)

    def _load_or_train(self):
        try:
            if os.path.exists(self.model_path):
                data = joblib.load(self.model_path)
                self.model_ds1   = data['model']
                self.encoder_ds1 = data['encoder']
                logger.info("Loaded DS1 model (%d crops).", len(self.encoder_ds1.classes_))
                return
        except Exception as e:
            logger.warning("Could not load saved model (%s). Retraining.", e)
        self._train()

    def _train(self):
        """Train RandomForest on Crop_recommendation (3).csv."""
        try:
            if not os.path.exists(self.csv_ds1_path):
                logger.error("Training CSV not found: %s", self.csv_ds1_path)
                return
            df = pd.read_csv(self.csv_ds1_path).dropna()
            X  = df[['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']]
            y  = df['label']
            enc = LabelEncoder()
            y_enc = enc.fit_transform(y)

            model = RandomForestClassifier(
                n_estimators=300,
                max_depth=None,
                min_samples_split=2,
                min_samples_leaf=1,
                random_state=42,
                n_jobs=-1
            )
            model.fit(X, y_enc)
            self.model_ds1   = model
            self.encoder_ds1 = enc
            joblib.dump({'model': model, 'encoder': enc}, self.model_path)
            logger.info("DS1 model trained: %d samples, %d crops.", len(df), len(enc.classes_))
        except Exception as e:
            logger.error("Training error: %s", e)

    # ──────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────
    def recommend(self, n, p, k, ph, rainfall, temperature, humidity,
                  season, soil_type, state=None, district=None) -> list:
        """
        Returns top-3 crop recommendations.
        Scoring: ML_prob(0-100) + season_bonus + soil_bonus + regional_bonus
        """
        if self.model_ds1 is None:
            return [{"error": "Model not ready"}]

        season    = (season    or "kharif").lower().strip()
        soil_type = (soil_type or "loamy").lower().strip()

        # ── 1. ML Prediction ──────────────────
        try:
            X = pd.DataFrame(
                [[n, p, k, temperature, humidity, ph, rainfall]],
                columns=['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
            )
            probs = self.model_ds1.predict_proba(X)[0]
            # Take top 10 candidates for rule scoring
            top_indices = probs.argsort()[-10:][::-1]
            candidates = [
                {
                    "crop":      self.encoder_ds1.inverse_transform([i])[0].lower(),
                    "ml_score":  round(float(probs[i]) * 100, 2),
                }
                for i in top_indices
            ]
        except Exception as e:
            logger.error("Predict error: %s", e)
            return [{"error": str(e)}]

        # ── 2. Regional lookup ────────────────
        top_regional: List[str] = []
        if state and district:
            state_data   = self.regional_yields.get(state.upper(), {})
            top_regional = state_data.get(district.upper(), [])

        # ── 3. Score candidates ───────────────
        results = []
        for cand in candidates:
            crop     = cand["crop"]
            ml_score = cand["ml_score"]   # 0–100 range

            rules = CROP_RULES.get(crop, {})
            suitable_seasons = rules.get("seasons", [])
            suitable_soils   = rules.get("soils",   [])

            season_match = (
                not suitable_seasons
                or "all" in suitable_seasons
                or season in suitable_seasons
            )
            soil_match = (
                not suitable_soils
                or "all" in suitable_soils
                or soil_type in suitable_soils
                or any(s in soil_type for s in suitable_soils)
            )
            regional_match = any(crop in rc.lower() for rc in top_regional)

            # ── Soft multiplicative scoring ──
            # ML score is the anchor (0–100).
            # Rules provide MULTIPLIERS rather than additive bonuses,
            # so high-confidence ML predictions are never buried.
            multiplier = 1.0
            if season_match:
                multiplier *= 1.15   # +15% for correct season
            else:
                multiplier *= 0.75   # -25% for wrong season (soft, not eliminating)

            if soil_match:
                multiplier *= 1.10   # +10% for correct soil
            else:
                multiplier *= 0.90   # -10% for wrong soil

            if regional_match:
                multiplier *= 1.30   # +30% for regional yield evidence

            final_score = min(100.0, ml_score * multiplier)

            results.append({
                "crop":           crop,
                "ml_score":       ml_score,
                "final_score":    round(final_score, 2),
                "season_match":   season_match,
                "soil_match":     soil_match,
                "regional_boost": regional_match,
            })

        results.sort(key=lambda x: x["final_score"], reverse=True)
        return results[:3]


# Singleton
crop_recommender = CropRecommender()
