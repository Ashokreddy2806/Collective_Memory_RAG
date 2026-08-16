import os
from groq import Groq
from src import config

# Singleton Groq client
_groq_client = None

def get_groq_client() -> Groq:
    global _groq_client
    if _groq_client is None:
        api_key = config.GROQ_API_KEY or os.environ.get("GROQ_API_KEY")
        if not api_key:
            print("⚠️ GROQ_API_KEY is not configured. Groq calls will fail.")
            raise ValueError("GROQ_API_KEY environment variable is missing.")
        _groq_client = Groq(api_key=api_key)
    return _groq_client
