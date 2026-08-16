import nltk
from typing import Dict, Any

# Ensure necessary NLTK data is downloaded
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

try:
    nltk.data.find('sentiment/vader_lexicon')
except LookupError:
    nltk.download('vader_lexicon', quiet=True)

# Try imports
try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
except ImportError:
    # Fallback to NLTK's VADER if vaderSentiment is not present
    from nltk.sentiment.vader import SentimentIntensityAnalyzer

try:
    from nrclex import NRCLex
except ImportError:
    NRCLex = None

# Initialize sentiment analyzer once
_sentiment_analyzer = SentimentIntensityAnalyzer()

def analyze_sentiment(text: str) -> Dict[str, float]:
    """
    Computes VADER sentiment scores (neg, neu, pos, compound) for a text.
    """
    if not text or not text.strip():
        return {"neg": 0.0, "neu": 0.0, "pos": 0.0, "compound": 0.0}
    return _sentiment_analyzer.polarity_scores(text)

def analyze_emotions(text: str) -> Dict[str, float]:
    """
    Computes NRClex emotion frequencies for a text.
    """
    default_emotions = {
        "fear": 0.0, "anger": 0.0, "anticip": 0.0, "trust": 0.0,
        "surprise": 0.0, "sadness": 0.0, "disgust": 0.0, "joy": 0.0,
        "anticipation": 0.0, "positive": 0.0, "negative": 0.0
    }
    
    if not text or not text.strip() or NRCLex is None:
        return default_emotions
        
    try:
        emotion_analyzer = NRCLex()
        emotion_analyzer.load_raw_text(text)  # Explicitly load text for NRCLex 4.x
        frequencies = emotion_analyzer.affect_frequencies
        
        # Merge with defaults
        res = default_emotions.copy()
        for k, v in frequencies.items():
            if k in res:
                res[k] = v
        return res
    except Exception as e:
        print(f"Error running NRCLex: {e}")
        return default_emotions

def analyze_linguistics(text: str) -> Dict[str, Any]:
    """
    Combines sentiment and emotion analysis into a single dict.
    """
    return {
        "sentiment": analyze_sentiment(text),
        "emotions": analyze_emotions(text)
    }
