from typing import Dict, Any, List, Optional
from fastapi import UploadFile
import logging
import os
import io
import numpy as np
from PIL import Image

# Set env vars before importing TF to suppress verbose logs
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")
os.environ.setdefault("TF_USE_LEGACY_KERAS", "1")

try:
    import tf_keras as keras
    TF_AVAILABLE = True
except ImportError:
    try:
        import tensorflow as tf
        keras = tf.keras
        TF_AVAILABLE = True
    except ImportError:
        TF_AVAILABLE = False
        keras = None

logger = logging.getLogger(__name__)

# 38 disease/healthy classes from PlantVillage dataset
LI = [
    'Apple___Apple_scab', 'Apple___Black_rot', 'Apple___Cedar_apple_rust', 'Apple___healthy',
    'Blueberry___healthy', 'Cherry_(including_sour)___Powdery_mildew', 'Cherry_(including_sour)___healthy',
    'Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot', 'Corn_(maize)___Common_rust_',
    'Corn_(maize)___Northern_Leaf_Blight', 'Corn_(maize)___healthy', 'Grape___Black_rot',
    'Grape___Esca_(Black_Measles)', 'Grape___Leaf_blight_(Isariopsis_Leaf_Spot)', 'Grape___healthy',
    'Orange___Haunglongbing_(Citrus_greening)', 'Peach___Bacterial_spot', 'Peach___healthy',
    'Pepper,_bell___Bacterial_spot', 'Pepper,_bell___healthy', 'Potato___Early_blight',
    'Potato___Late_blight', 'Potato___healthy', 'Raspberry___healthy', 'Soybean___healthy',
    'Squash___Powdery_mildew', 'Strawberry___Leaf_scorch', 'Strawberry___healthy',
    'Tomato___Bacterial_spot', 'Tomato___Early_blight', 'Tomato___Late_blight',
    'Tomato___Leaf_Mold', 'Tomato___Septoria_leaf_spot',
    'Tomato___Spider_mites Two-spotted_spider_mite', 'Tomato___Target_Spot',
    'Tomato___Tomato_Yellow_Leaf_Curl_Virus', 'Tomato___Tomato_mosaic_virus', 'Tomato___healthy'
]

# Per-disease treatment and symptom info for richer responses
DISEASE_INFO = {
    "Apple___Apple_scab": {
        "symptoms": "Olive-green to brown velvety spots on leaves and fruit surface.",
        "treatment": [
            "Remove and destroy fallen infected leaves.",
            "Apply fungicide (captan or myclobutanil) at bud break.",
            "Prune trees to improve airflow.",
            "Plant scab-resistant apple varieties."
        ]
    },
    "Apple___Black_rot": {
        "symptoms": "Circular brown lesions on fruit; purple spots on leaves.",
        "treatment": [
            "Prune out all diseased wood and mummified fruits.",
            "Apply copper-based fungicide during dormant season.",
            "Avoid wounding fruit during handling.",
            "Maintain proper sanitation around the orchard."
        ]
    },
    "Apple___Cedar_apple_rust": {
        "symptoms": "Bright orange-yellow spots on upper leaf surfaces.",
        "treatment": [
            "Remove nearby cedar or juniper trees if possible.",
            "Apply fungicide (myclobutanil) from pink bud stage.",
            "Plant rust-resistant apple varieties.",
            "Monitor trees during wet spring periods."
        ]
    },
    "Cherry_(including_sour)___Powdery_mildew": {
        "symptoms": "White powdery coating on leaves and new shoots.",
        "treatment": [
            "Apply sulfur-based or potassium bicarbonate fungicide.",
            "Ensure good air circulation by pruning dense canopy.",
            "Avoid excessive nitrogen fertilization.",
            "Water at the base, not overhead."
        ]
    },
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": {
        "symptoms": "Gray, rectangular lesions parallel to leaf veins.",
        "treatment": [
            "Plant resistant corn hybrids.",
            "Rotate crops to reduce inoculum.",
            "Apply strobilurin fungicide if infection is early.",
            "Plow under crop debris after harvest."
        ]
    },
    "Corn_(maize)___Common_rust_": {
        "symptoms": "Brick-red to brown pustules scattered on both leaf surfaces.",
        "treatment": [
            "Plant resistant corn varieties.",
            "Apply fungicide (triazole or strobilurin) if needed.",
            "Monitor fields regularly during growing season.",
            "Avoid late planting which increases rust exposure."
        ]
    },
    "Corn_(maize)___Northern_Leaf_Blight": {
        "symptoms": "Long, cigar-shaped gray-green to tan lesions on leaves.",
        "treatment": [
            "Use resistant hybrids.",
            "Apply foliar fungicide at early disease onset.",
            "Rotate crops and till residue.",
            "Maintain balanced soil fertility."
        ]
    },
    "Grape___Black_rot": {
        "symptoms": "Black, shriveled 'mummy' berries; dark spots with black borders on leaves.",
        "treatment": [
            "Remove and destroy infected mummified berries.",
            "Apply fungicide (myclobutanil or captan) starting at bud break.",
            "Ensure good canopy airflow with proper pruning.",
            "Keep vineyard clean of debris."
        ]
    },
    "Grape___Esca_(Black_Measles)": {
        "symptoms": "Tiger-stripe pattern on leaves; dark streaking in wood.",
        "treatment": [
            "Prune and discard infected wood promptly.",
            "Protect pruning wounds with fungicide paste.",
            "Avoid water stress on vines.",
            "There is no complete cure; manage through sanitation."
        ]
    },
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)": {
        "symptoms": "Dark brown angular spots on leaves, premature defoliation.",
        "treatment": [
            "Remove and destroy infected leaves.",
            "Apply copper-based fungicide.",
            "Improve air circulation by training vines.",
            "Reduce humidity in vineyard."
        ]
    },
    "Orange___Haunglongbing_(Citrus_greening)": {
        "symptoms": "Yellow mottled leaves (asymmetric), lopsided bitter fruit.",
        "treatment": [
            "There is no cure — remove and destroy infected trees.",
            "Control Asian citrus psyllid vector with insecticide.",
            "Plant certified disease-free nursery trees.",
            "Monitor regularly for psyllid populations."
        ]
    },
    "Peach___Bacterial_spot": {
        "symptoms": "Small, water-soaked dark spots on leaves and fruit.",
        "treatment": [
            "Apply copper-based bactericide at leaf drop.",
            "Plant resistant peach varieties.",
            "Avoid overhead irrigation.",
            "Prune to increase canopy airflow."
        ]
    },
    "Pepper,_bell___Bacterial_spot": {
        "symptoms": "Small, water-soaked spots on leaves and fruit turning brown.",
        "treatment": [
            "Use certified disease-free seed.",
            "Apply copper-based bactericide preventively.",
            "Rotate crops with non-solanaceous plants.",
            "Avoid working with wet plants."
        ]
    },
    "Potato___Early_blight": {
        "symptoms": "Dark brown spots with concentric rings (target-board pattern) on older leaves.",
        "treatment": [
            "Remove affected lower leaves promptly.",
            "Apply chlorothalonil or mancozeb fungicide.",
            "Ensure proper spacing for airflow.",
            "Avoid overhead watering."
        ]
    },
    "Potato___Late_blight": {
        "symptoms": "Water-soaked, dark brown lesions on leaves with white mold underneath.",
        "treatment": [
            "Destroy infected plants immediately to prevent spread.",
            "Apply preventive fungicide (metalaxyl or chlorothalonil).",
            "Plant certified disease-free seed potatoes.",
            "Hill soil around plants to protect tubers."
        ]
    },
    "Squash___Powdery_mildew": {
        "symptoms": "White powdery patches on leaf surfaces.",
        "treatment": [
            "Apply potassium bicarbonate or neem oil spray.",
            "Remove severely infected leaves.",
            "Improve air circulation around plants.",
            "Avoid excess nitrogen fertilization."
        ]
    },
    "Strawberry___Leaf_scorch": {
        "symptoms": "Small purple spots on leaves enlarging with a scorched look.",
        "treatment": [
            "Remove infected leaves immediately.",
            "Apply copper fungicide at start of season.",
            "Avoid overhead watering.",
            "Plant resistant strawberry varieties."
        ]
    },
    "Tomato___Bacterial_spot": {
        "symptoms": "Small, brown, water-soaked spots on leaves, stems, and fruit.",
        "treatment": [
            "Use copper-based bactericide spray.",
            "Rotate crops with non-solanaceous plants.",
            "Use certified disease-free seeds.",
            "Avoid working in the garden when plants are wet."
        ]
    },
    "Tomato___Early_blight": {
        "symptoms": "Dark brown spots with concentric rings on lower/older leaves.",
        "treatment": [
            "Remove infected leaves immediately.",
            "Apply mancozeb or copper fungicide.",
            "Maintain proper plant spacing.",
            "Mulch around plants to reduce soil splash."
        ]
    },
    "Tomato___Late_blight": {
        "symptoms": "Water-soaked, grayish-green lesions on leaves; white mold underneath.",
        "treatment": [
            "Remove and destroy infected plants promptly.",
            "Apply chlorothalonil fungicide preventively.",
            "Avoid overhead watering.",
            "Plant resistant tomato varieties."
        ]
    },
    "Tomato___Leaf_Mold": {
        "symptoms": "Yellow spots on upper leaf surface; olive-green mold below.",
        "treatment": [
            "Improve greenhouse ventilation.",
            "Apply copper or chlorothalonil fungicide.",
            "Reduce humidity to below 85%.",
            "Plant resistant varieties."
        ]
    },
    "Tomato___Septoria_leaf_spot": {
        "symptoms": "Small circular spots with dark borders and light centers on leaves.",
        "treatment": [
            "Remove infected leaves.",
            "Apply mancozeb or copper fungicide.",
            "Avoid overhead watering.",
            "Rotate crops annually."
        ]
    },
    "Tomato___Spider_mites Two-spotted_spider_mite": {
        "symptoms": "Stippled, yellow leaves; fine webbing on undersides.",
        "treatment": [
            "Spray with water to dislodge mites.",
            "Apply neem oil or insecticidal soap.",
            "Introduce predatory mites as biological control.",
            "Avoid dusty conditions which favor mites."
        ]
    },
    "Tomato___Target_Spot": {
        "symptoms": "Circular brown spots with concentric rings on leaves and fruit.",
        "treatment": [
            "Apply chlorothalonil or mancozeb fungicide.",
            "Remove and destroy infected plant material.",
            "Improve airflow with proper plant spacing.",
            "Avoid overhead irrigation."
        ]
    },
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": {
        "symptoms": "Upward curling of leaves, yellowing, and stunted growth.",
        "treatment": [
            "Control whitefly vector with insecticide.",
            "Use reflective mulch to deter whiteflies.",
            "Remove and destroy infected plants.",
            "Plant TYLCV-resistant tomato varieties."
        ]
    },
    "Tomato___Tomato_mosaic_virus": {
        "symptoms": "Mosaic-like light and dark green mottling on leaves.",
        "treatment": [
            "Remove and destroy infected plants.",
            "Sanitize tools and hands frequently.",
            "Plant virus-resistant tomato varieties.",
            "Control aphid vectors with insecticide."
        ]
    },
}

# Default info for unlisted or healthy plants
DEFAULT_HEALTHY_INFO = {
    "symptoms": "No signs of disease. The plant appears vigorous and healthy.",
    "treatment": [
        "Continue regular watering and fertilization.",
        "Monitor periodically for pests or early disease signs.",
        "Maintain good soil health and drainage.",
        "Ensure adequate sunlight and airflow."
    ]
}

DEFAULT_DISEASE_INFO = {
    "symptoms": "Visible signs of infection on leaves, stems, or fruit.",
    "treatment": [
        "Remove infected leaves or plant parts immediately.",
        "Ensure good air circulation around plants.",
        "Apply appropriate fungicide or bactericide.",
        "Avoid overhead watering and practice crop rotation."
    ]
}


class DiseaseDetectionService:
    """
    Service for plant disease detection using a trained CNN model (Model.hdf5).
    Supports 38 plant disease classes from the PlantVillage dataset.
    """

    def __init__(self):
        self.model = None
        self.model_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), '..', 'ml_models', 'Model.hdf5'
        )
        self._load_model()

    def _load_model(self):
        if not TF_AVAILABLE:
            logger.warning("TensorFlow / tf_keras not available. Disease prediction will be unavailable.")
            return
        try:
            if os.path.exists(self.model_path):
                self.model = keras.models.load_model(self.model_path, compile=False)
                logger.info(f"✅ Disease prediction model loaded from {self.model_path}")
                logger.info(f"   Input shape: {self.model.input_shape}, Output shape: {self.model.output_shape}")
            else:
                logger.error(f"❌ Model file not found at {self.model_path}")
        except Exception as e:
            logger.error(f"❌ Failed to load disease model: {e}")

    async def predict_disease(self, image_file: UploadFile) -> Dict[str, Any]:
        """
        Analyze an uploaded plant image and predict disease using the trained Model.hdf5.

        Args:
            image_file: The uploaded image file (JPEG/PNG).

        Returns:
            Dictionary with disease name, confidence, symptoms, and treatment steps.
        """
        if self.model is None:
            raise RuntimeError(
                "Disease prediction model is not loaded. "
                "Ensure Model.hdf5 exists in backend/ml_models/ and TensorFlow is installed."
            )

        try:
            image_bytes = await image_file.read()

            # Open and preprocess the image
            image = Image.open(io.BytesIO(image_bytes))
            if image.mode != 'RGB':
                image = image.convert('RGB')

            # Model expects 224x224 (confirmed from model.input_shape)
            image = image.resize((224, 224))
            img_array = np.array(image, dtype=np.float32) / 255.0  # Normalize to [0,1]
            img_array = np.expand_dims(img_array, axis=0)           # Shape: (1, 224, 224, 3)

            # Run inference
            predictions = self.model.predict(img_array, verbose=0)
            predicted_index = int(np.argmax(predictions[0]))
            confidence = float(predictions[0][predicted_index])

            label = LI[predicted_index]
            disease_name = label.replace("___", " - ").replace("_", " ")
            is_healthy = "healthy" in label.lower()

            # Lookup detailed info
            if is_healthy:
                info = DEFAULT_HEALTHY_INFO
            else:
                info = DISEASE_INFO.get(label, DEFAULT_DISEASE_INFO)

            return {
                "disease": disease_name,
                "label": label,
                "confidence": round(confidence, 4),
                "symptoms": info["symptoms"],
                "treatment": info["treatment"],
                "image_filename": image_file.filename,
                "is_healthy": is_healthy
            }

        except Exception as e:
            logger.error(f"Error during disease prediction: {e}")
            raise e


# Singleton instance
disease_service = DiseaseDetectionService()
