"""
Enhanced NLP Service — Intent detection + Entity extraction
Improvements over v1:
  - Confidence scoring: all intents scored, highest wins (not first-match)
  - Tamil transliteration keywords for all intents
  - ACTIVITY_LOG intent added
  - Quantity entity extraction ("5 kg of rice")
  - Larger crop and location lists
"""

import re
from typing import Dict, Any, List, Tuple
import logging

logger = logging.getLogger(__name__)


class NLPService:
    # ── Intent Constants ────────────────────────────────────────────────────────
    INTENT_MARKET          = "MARKET_PRICE"
    INTENT_WEATHER         = "WEATHER"
    INTENT_CROP_REC        = "CROP_RECOMMENDATION"
    INTENT_DISEASE         = "DISEASE_DETECTION"
    INTENT_PROFILE         = "PROFILE_UPDATE"
    INTENT_GREETING        = "GREETING"
    INTENT_ACTIVITY_LOG    = "ACTIVITY_LOG"
    INTENT_UNKNOWN         = "UNKNOWN"

    def __init__(self):
        # ── Keyword → weight table (higher = stronger signal) ──────────────────
        # Each entry is (keyword, weight)
        self.intent_keywords: Dict[str, List[Tuple[str, float]]] = {

            self.INTENT_MARKET: [
                # English
                ("price", 2.0), ("cost", 1.5), ("rate", 1.5), ("market", 2.0),
                ("sell", 1.5), ("buy", 1.5), ("mandi", 2.0), ("how much", 2.0),
                ("value", 1.0), ("commodity", 1.5), ("crop price", 2.5),
                ("agri price", 2.0), ("farm price", 2.0), ("today price", 2.5),
                # Tamil transliterations
                ("vilai", 2.0), ("vilaiy", 2.0), ("sandhai", 2.0),
                ("vilaikaL", 2.0), ("kooduthal", 1.5), ("ambu", 1.0),
            ],

            self.INTENT_WEATHER: [
                # English
                ("weather", 2.0), ("rain", 2.0), ("temperature", 2.0),
                ("forecast", 2.0), ("climate", 1.5), ("hot", 1.0), ("cold", 1.0),
                ("sunny", 1.0), ("cloudy", 1.0), ("wind", 1.0), ("humidity", 1.5),
                ("storm", 1.5), ("drought", 1.5), ("monsoon", 2.0),
                # Tamil transliterations
                ("mazhai", 2.0), ("vaanam", 1.5), ("kaadhu", 1.0),
                ("veLichham", 1.0), ("vanilai", 2.0), ("veyil", 1.0),
                ("kuLir", 1.0), ("iruL", 1.0), ("peyal", 2.0),
            ],

            self.INTENT_CROP_REC: [
                # English
                ("recommend", 2.0), ("suggest", 2.0), ("plant", 1.5),
                ("grow", 1.5), ("sow", 2.0), ("soil", 1.5), ("best crop", 3.0),
                ("suitable", 1.5), ("what to plant", 3.0), ("which crop", 2.5),
                ("which vegetable", 2.0), ("crop advice", 2.5),
                # Tamil transliterations
                ("payir", 2.0), ("vivaasam", 1.5), ("eppadi", 1.0),
                ("en payir", 2.5), ("nalla payir", 2.5), ("parindurai", 2.0),
            ],

            self.INTENT_DISEASE: [
                # English
                ("disease", 2.0), ("sick", 1.5), ("infection", 2.0),
                ("leaf", 1.5), ("spot", 1.5), ("yellow", 1.0), ("pest", 2.0),
                ("bug", 1.5), ("doctor", 1.0), ("health", 1.0), ("problem", 1.0),
                ("blight", 2.0), ("fungal", 2.0), ("wilting", 2.0),
                ("dying plant", 2.5), ("plant problem", 2.0),
                # Tamil transliterations
                ("noi", 2.0), ("noiy", 2.0), ("puzhU", 1.5), ("kaLai", 1.5),
                ("marundhu", 1.5), ("thaduppu", 1.5), ("natham", 1.5),
            ],

            self.INTENT_PROFILE: [
                ("profile", 2.0), ("account", 1.5), ("name", 1.0),
                ("address", 1.5), ("update", 1.5), ("change details", 2.5),
                ("edit profile", 2.5), ("my details", 2.0),
                ("suyavivaaram", 2.0), ("thiruthhu", 1.5),
            ],

            self.INTENT_GREETING: [
                ("hello", 2.0), ("hi", 1.5), ("hey", 1.5),
                ("good morning", 2.0), ("good afternoon", 2.0), ("good evening", 2.0),
                ("namaste", 2.0), ("vanakkam", 2.5), ("nandri", 1.5),
                ("thank you", 1.5), ("thanks", 1.0),
            ],

            self.INTENT_ACTIVITY_LOG: [
                ("log", 2.0), ("record", 2.0), ("planted", 2.5), ("watered", 2.5),
                ("harvested", 2.5), ("fertilized", 2.5), ("sprayed", 2.0),
                ("activity", 2.0), ("track", 1.5), ("note", 1.5),
                ("irrigated", 2.0), ("pruned", 2.0), ("today i", 2.0),
                # Tamil
                ("pativu", 2.0), ("seydhen", 2.5), ("vithai", 2.0),
            ],
        }

        # ── Crop list ──────────────────────────────────────────────────────────
        self.crops = [
            # Cereals
            "rice", "paddy", "wheat", "maize", "corn", "barley", "sorghum", "millet",
            # Pulses
            "chickpea", "lentil", "blackgram", "mungbean", "pigeonpeas", "mothbeans",
            # Cash crops
            "cotton", "sugarcane", "jute", "coffee", "tea", "tobacco",
            # Vegetables
            "onion", "tomato", "potato", "brinjal", "okra", "spinach", "cabbage",
            "carrot", "chilli", "capsicum", "garlic", "ginger",
            # Fruits
            "mango", "banana", "papaya", "coconut", "pomegranate", "orange",
            "grapes", "apple", "watermelon", "muskmelon",
            # Oilseeds
            "groundnut", "soybean", "mustard", "sesame", "sunflower",
            # Spices
            "turmeric", "pepper", "cumin", "coriander",
        ]

        # ── Indian states and major cities ────────────────────────────────────
        self.locations = [
            # States
            "tamil nadu", "tamilnadu", "kerala", "karnataka", "andhra pradesh",
            "telangana", "maharashtra", "gujarat", "rajasthan", "punjab",
            "haryana", "uttar pradesh", "bihar", "west bengal", "odisha",
            "madhya pradesh", "chhattisgarh", "jharkhand", "assam",
            # Major cities
            "delhi", "mumbai", "chennai", "kolkata", "bangalore", "hyderabad",
            "pune", "ahmadabad", "surat", "jaipur", "lucknow", "kanpur",
            "nagpur", "coimbatore", "madurai", "trichy", "salem",
        ]

        # ── Unit keywords ──────────────────────────────────────────────────────
        self.units = ["kg", "kilogram", "quintal", "ton", "tonne", "litre",
                      "liter", "acre", "hectare", "bag", "sack"]

    # ── Public API ─────────────────────────────────────────────────────────────
    def process_query(self, text: str) -> Dict[str, Any]:
        if not text:
            return {
                "intent": self.INTENT_UNKNOWN,
                "confidence": 0.0,
                "entities": {},
                "message": "I didn't catch that. Could you please repeat?",
            }

        clean_text = text.lower().strip()

        detected_intent, confidence = self._detect_intent(clean_text)
        entities                    = self._extract_entities(clean_text)

        message       = self._generate_response(detected_intent, entities)
        tamil_message = self._generate_tamil_response(detected_intent, entities)

        return {
            "intent":        detected_intent,
            "confidence":    confidence,
            "entities":      entities,
            "original_text": text,
            "message":       message,
            "tamil_message": tamil_message,
        }

    # ── Intent Detection (weighted scoring) ────────────────────────────────────
    def _detect_intent(self, text: str) -> tuple:
        scores: Dict[str, float] = {intent: 0.0 for intent in self.intent_keywords}

        for intent, kw_list in self.intent_keywords.items():
            for keyword, weight in kw_list:
                pattern = r'\b' + re.escape(keyword) + r'\b'
                if re.search(pattern, text):
                    scores[intent] += weight

        best_intent = max(scores, key=lambda k: scores[k])
        best_score  = scores[best_intent]

        if best_score == 0.0:
            return self.INTENT_UNKNOWN, 0.0

        # Normalize: max possible single-intent score ~20; cap at 1.0
        confidence = min(best_score / 6.0, 1.0)
        return best_intent, round(confidence, 2)

    # ── Entity Extraction ──────────────────────────────────────────────────────
    def _extract_entities(self, text: str) -> Dict[str, Any]:
        entities: Dict[str, Any] = {}

        # Crop
        for crop in self.crops:
            if re.search(r'\b' + re.escape(crop) + r'\b', text):
                entities["crop"] = crop
                break

        # Location
        for location in self.locations:
            if re.search(r'\b' + re.escape(location) + r'\b', text):
                entities["location"] = location.title()
                break

        # Quantity: "5 kg", "10 quintal", "2.5 ton"
        qty_match = re.search(
            r'(\d+(?:\.\d+)?)\s*(' + '|'.join(self.units) + r')',
            text
        )
        if qty_match:
            entities["quantity"] = float(qty_match.group(1))
            entities["unit"]     = qty_match.group(2)

        return entities

    # ── Response Generators ────────────────────────────────────────────────────
    def _generate_response(self, intent: str, entities: Dict[str, Any]) -> str:
        crop     = entities.get("crop",     "").title()
        location = entities.get("location", "").title()
        qty      = entities.get("quantity")
        unit     = entities.get("unit", "")

        if intent == self.INTENT_MARKET:
            parts = []
            if crop:     parts.append(crop)
            if location: parts.append(f"in {location}")
            if qty:      parts.append(f"({qty} {unit})")
            if parts:
                return f"Checking market price for {' '.join(parts)}."
            return "Showing you the latest agricultural market prices."

        if intent == self.INTENT_WEATHER:
            if location:
                return f"Fetching the weather forecast for {location}."
            return "Here is the weather forecast for your area."

        if intent == self.INTENT_CROP_REC:
            return "Let me find the best crop for your conditions."

        if intent == self.INTENT_DISEASE:
            return "Please upload a photo of the affected leaf for diagnosis."

        if intent == self.INTENT_PROFILE:
            return "Taking you to your profile settings."

        if intent == self.INTENT_GREETING:
            return "Vanakkam! How can I assist you with your farming today?"

        if intent == self.INTENT_ACTIVITY_LOG:
            return "Opening the activity log so you can record your farm work."

        return "I'm not sure I understood. You can ask about prices, weather, crop diseases, or activity logging."

    def _generate_tamil_response(self, intent: str, entities: Dict[str, Any]) -> str:
        crop     = entities.get("crop",     "").title()
        location = entities.get("location", "").title()

        if intent == self.INTENT_MARKET:
            if crop and location:
                return f"{crop} க்கான சந்தை விலையை {location} இல் சரிபார்க்கிறேன்."
            if crop:
                return f"{crop} க்கான சமீபத்திய சந்தை விலைகள் இதோ."
            return "சமீபத்திய விவசாய சந்தை விலைகளை உங்களுக்கு காட்டுகிறேன்."

        if intent == self.INTENT_WEATHER:
            if location:
                return f"{location} க்கான வானிலை முன்னறிவிப்பை பெறுகிறேன்."
            return "உங்கள் பகுதிக்கான வானிலை முன்னறிவிப்பு இதோ."

        if intent == self.INTENT_CROP_REC:
            return "உங்கள் மண் நிலைக்கு சிறந்த பயிரைக் கண்டுபிடிப்போம்."

        if intent == self.INTENT_DISEASE:
            return "நோய் கண்டறிதலுக்கு பாதிக்கப்பட்ட தாவர இலையின் புகைப்படத்தை பதிவேற்றவும்."

        if intent == self.INTENT_PROFILE:
            return "உங்கள் சுயவிவர அமைப்புகளுக்கு உங்களை அழைத்துச் செல்கிறேன்."

        if intent == self.INTENT_GREETING:
            return "வணக்கம்! உங்கள் விவசாயத்தில் நான் எவ்வாறு உதவ முடியும்?"

        if intent == self.INTENT_ACTIVITY_LOG:
            return "உங்கள் பண்ணை வேலைகளை பதிவு செய்ய செயல்பாட்டு பதிவை திறக்கிறேன்."

        return "மன்னிக்கவும், நான் புரிந்து கொள்ளவில்லை. விலைகள், வானிலை அல்லது பயிர் நோய்கள் பற்றி கேட்கலாமே?"


# Singleton
nlp_service = NLPService()
