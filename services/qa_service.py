import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re
import os
import logging
import numpy as np

logger = logging.getLogger(__name__)

class FarmerQAService:
    """
    Q&A Service using TF-IDF retrieval on a custom dataset.
    Loads 'questionsv4.csv' and finds the most similar question to the user's query.
    """
    
    def __init__(self):
        # Path specific to the user's environment
        # backend/services/ -> backend/ -> Project/ -> questionsv4.csv
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.csv_path = os.path.join(base_dir, "questionsv4.csv")
        
        self.vectorizer = None
        self.tfidf_matrix = None
        self.df = None
        self.is_ready = False
        
        self._load_data()

    def _load_data(self):
        """Load dataset and build TF-IDF index"""
        try:
            if os.path.exists(self.csv_path):
                logger.info(f"Loading QA dataset from {self.csv_path}...")
                self.df = pd.read_csv(self.csv_path)
                
                # Ensure columns exist
                if 'questions' not in self.df.columns or 'answers' not in self.df.columns:
                    logger.error("Dataset missing 'questions' or 'answers' columns")
                    return

                # Simple cleaning (lighter than NLTK for startup speed)
                # We can add NLTK if accuracy needs improvement
                logger.info("Preprocessing questions...")
                self.df['clean_question'] = self.df['questions'].astype(str).apply(self._clean_text)
                
                logger.info("Building TF-IDF index (this may take a few seconds)...")
                self.vectorizer = TfidfVectorizer(stop_words='english', max_features=10000)
                self.tfidf_matrix = self.vectorizer.fit_transform(self.df['clean_question'])
                
                self.is_ready = True
                logger.info(f"QA Service ready. Indexed {len(self.df)} questions.")
            else:
                logger.error(f"QA dataset not found at {self.csv_path}")
        except Exception as e:
            logger.error(f"Failed to initialize QA Service: {e}")

    def _clean_text(self, text):
        """Basic text cleaning"""
        text = str(text).lower()
        # Remove special characters
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def get_answer(self, query: str, threshold: float = 0.15) -> str:
        """
        Find the best matching answer for the query.
        Returns None if confidence is below threshold.
        """
        if not self.is_ready:
            logger.warning("QA Service is not ready.")
            return None
        
        try:
            clean_query = self._clean_text(query)
            query_vec = self.vectorizer.transform([clean_query])
            
            # Compute similarity
            similarities = cosine_similarity(query_vec, self.tfidf_matrix)
            
            # Find best match
            best_idx = similarities.argmax()
            score = similarities[0, best_idx]
            
            logger.info(f"QA Search: '{query}' -> Match Score: {score:.4f}")
            
            if score > threshold:
                answer = self.df.iloc[best_idx]['answers']
                original_q = self.df.iloc[best_idx]['questions']
                # Return answer (and maybe log the matched question for debugging)
                logger.info(f"Matched Question: {original_q}")
                return answer
            
            return None
            
        except Exception as e:
            logger.error(f"Error in get_answer: {e}")
            return None

# Singleton instance
qa_service = FarmerQAService()
