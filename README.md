# Collective Memory RAG & Evaluation Pipeline

A professional, modular Python framework to analyze collective memory, linguistic behavior, and structured historical profiles from roleplay simulation chat transcripts and reference corpus documents.

This project is restructured from research Jupyter Notebooks into clean, PEP-8 compliant modules under `src/` and runner CLI scripts under `scripts/`. It is optimized for Linux workstations with NVIDIA GPUs.

---


## Installation & Setup

### 1. Clone & Core Python Requirements
Create a virtual environment (Python 3.10+ recommended) and install dependencies:
```bash
python -m venv env
source env/bin/activate  # On Linux/macOS
# or env\Scripts\activate on Windows

pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `config/.env.example` to the root directory as `.env` and enter your API keys:
```bash
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
```

---

## Workstation & GPU Configuration (Linux / CUDA)

This pipeline is optimized to run model tasks (embeddings, NER extraction, and local LLM execution) on NVIDIA GPUs.

### 1. GPU-Accelerated PyTorch & FAISS
To run sentence embeddings and transformer models on CUDA, install PyTorch with GPU support:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```
If you prefer GPU-accelerated similarity searches for large databases, uninstall `faiss-cpu` and install `faiss-gpu`:
```bash
pip uninstall faiss-cpu -y
pip install faiss-gpu
```

### 2. GPU-Accelerated spaCy
Install the CUDA-specific package for spaCy (matching your CUDA version, e.g., CUDA 12.x):
```bash
pip install spacy[cuda12x]
```
The codebase calls `spacy.prefer_gpu()` automatically. Ensure spaCy transformer-based pipelines are downloaded:
```bash
python -m spacy download en_core_web_trf
python -m spacy download de_dep_news_trf
python -m spacy download en_core_web_sm
```

### 3. Local Ollama Server
1. Download and install Ollama for Linux:
   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ```
2. Pull the model (defaults to `llama3` in config):
   ```bash
   ollama pull llama3
   ```
3. Ollama automatically runs as a background service on port `11434` and leverages CUDA if the NVIDIA Container Toolkit is installed.

---

## Running the Pipelines

You can run the three primary research pipelines via command-line scripts:

### Pipeline 1: Linguistic and Emotional Analysis
Parses roleplay transcripts, computes VADER sentiment, runs NRClex emotion analysis, and groups statistics by LLM model.
```bash
python scripts/run_linguistic_analysis.py
```
- **Inputs**: `data/archiv/` (transcripts from Archiv.zip)
- **Outputs**: `data/output/linguistic_analysis_results.csv`, `data/output/linguistic_analysis_summary.csv`

### Pipeline 2: Reference Historical RAG System
Parses HTML documents from the historical corpus, chunks the content, builds a FAISS database, and performs test queries with Groq RAG analysis.
```bash
python scripts/run_historical_rag.py
```
- **Inputs**: `data/historical_corpus/`
- **Outputs**: FAISS files saved in `data/output/historical_rag_store/`

### Pipeline 3: End-to-End Extraction, Evaluation, and Auditing
Runs Wikipedia scraping, Tavily search, German PDF parsing, unified NER (spaCy + Wikineural), figure ranking, RAG vector indexing, Ollama structured JSON profile generation, Groq judge-based evaluation, and prints a forensic audit report.
```bash
python scripts/run_evaluation_pipeline.py --limit 5
```
- **Arguments**: `--limit N` (processes only the top N ranked figures to conserve API usage; defaults to 5).
- **Outputs**:
  - `data/output/name_ranking_german.csv`
  - `data/output/ollama_extractions_batch.csv`
  - `data/output/final_evaluated_results_batch.csv`
  - `data/output/forensic_audit_report.txt`
