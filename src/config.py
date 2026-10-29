import os
import yaml
from pathlib import Path
from dotenv import load_dotenv

# Resolve project root path
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load environment variables from .env in project root and config directory
dotenv_path = PROJECT_ROOT / ".env"
config_dotenv = PROJECT_ROOT / "config" / ".env"

if dotenv_path.exists():
    load_dotenv(dotenv_path=dotenv_path, override=True)
if config_dotenv.exists():
    load_dotenv(dotenv_path=config_dotenv, override=True)

# Load YAML config
config_path = PROJECT_ROOT / "config" / "config.yaml"
if not config_path.exists():
    # Fallback to local default if running from scripts/tests
    config_path = Path("config/config.yaml")

if config_path.exists():
    with open(config_path, "r", encoding="utf-8") as f:
        CONFIG = yaml.safe_load(f)
else:
    CONFIG = {}

# Paths settings
DATA_DIR = PROJECT_ROOT / CONFIG.get("paths", {}).get("data_dir", "data")
ARCHIV_DIR = PROJECT_ROOT / CONFIG.get("paths", {}).get("archiv_dir", "data/archiv")
CORPUS_DIR = PROJECT_ROOT / CONFIG.get("paths", {}).get("corpus_dir", "data/historical_corpus")
CHATS_DIR = PROJECT_ROOT / CONFIG.get("paths", {}).get("chats_dir", "data/saved_chats")
RAW_DIR = PROJECT_ROOT / CONFIG.get("paths", {}).get("raw_dir", "data/raw")
OUTPUT_DIR = PROJECT_ROOT / CONFIG.get("paths", {}).get("output_dir", "data/output")
PDF_PATH = PROJECT_ROOT / CONFIG.get("paths", {}).get("pdf_path", "data/raw/Cless_Bernert1982.pdf")

# Models settings
SPACY_EN = CONFIG.get("models", {}).get("spacy_en", "en_core_web_trf")
SPACY_DE = CONFIG.get("models", {}).get("spacy_de", "de_dep_news_trf")
SPACY_EN_LIGHT = CONFIG.get("models", {}).get("spacy_en_light", "en_core_web_sm")
MULTILINGUAL_NER = CONFIG.get("models", {}).get("multilingual_ner", "Babelscape/wikineural-multilingual-ner")
EMBEDDINGS_MODEL = CONFIG.get("models", {}).get("embeddings", "sentence-transformers/all-MiniLM-L6-v2")
LOCAL_LLM = CONFIG.get("models", {}).get("local_llm", "openai/gpt-oss-20b")
EVALUATOR_LLM = CONFIG.get("models", {}).get("evaluator_llm", "openai/gpt-oss-120b")

# RAG settings
CHUNK_SIZE = CONFIG.get("rag", {}).get("chunk_size", 800)
OVERLAP = CONFIG.get("rag", {}).get("overlap", 200)
TOP_K = CONFIG.get("rag", {}).get("top_k", 15)

# Ollama settings
OLLAMA_ENDPOINT = CONFIG.get("ollama", {}).get("endpoint", "http://localhost:11434")
OLLAMA_TEMPERATURE = CONFIG.get("ollama", {}).get("temperature", 0.1)

# API Keys
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY")
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY")

def get_output_path(filename: str) -> Path:
    """Helper to get full path in the output directory."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return OUTPUT_DIR / filename
