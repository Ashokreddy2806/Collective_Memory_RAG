import sys
# Configure UTF-8 encoding for stdout/stderr to prevent Windows console crashes
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

import os
from pathlib import Path
import pandas as pd

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src import config
from src.retrieval.document_parser import load_historical_corpus
from src.preprocessing.text_cleaner import chunk_text_general
from src.retrieval.vector_db import VectorStore
from src.evaluation.groq_client import get_groq_client

def get_groq_response(prompt: str, model: str = "llama-3.3-70b-versatile") -> str:
    """Gets a standard completion response from Groq."""
    try:
        client = get_groq_client()
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Error querying Groq: {e}"

def main():
    print("🚀 Running Historical RAG Vector DB Builder & Query Pipeline...")
    print("=" * 80)
    
    # 1. Parse historical HTML articles
    corpus_dir = config.CORPUS_DIR
    print(f"Reading HTML corpus files from: {corpus_dir}")
    extracted_docs = load_historical_corpus(corpus_dir)
    
    if not extracted_docs:
        print("❌ No HTML documents found in corpus directory. Exiting.")
        return
        
    print(f"✅ Loaded {len(extracted_docs)} HTML documents.")
    
    # 2. Chunk documents
    print("⏳ Chunking documents...")
    chunk_list = []
    for doc_name, text in extracted_docs.items():
        chunks = chunk_text_general(text, chunk_size=config.CHUNK_SIZE, overlap=config.OVERLAP)
        for i, ch in enumerate(chunks):
            chunk_list.append({
                "doc_id": doc_name,
                "url": f"local_corpus/{doc_name}",
                "chunk_id": f"{doc_name}_chunk_{i}",
                "text": ch,
                "source_type": "historical_corpus"
            })
            
    df_chunks = pd.DataFrame(chunk_list)
    print(f"✅ Created {len(df_chunks)} text chunks ready for vector DB.")
    
    # 3. Build & Save FAISS Index
    vector_store = VectorStore()
    vector_store.add_documents(df_chunks)
    
    output_db_dir = config.OUTPUT_DIR / "historical_rag_store"
    vector_store.save(output_db_dir, name="historical_index")
    print(f"✅ FAISS database built and saved to {output_db_dir}")
    
    # 4. Perform a Test RAG Query
    test_query = "Moritz Schlick murder and the Vienna Circle"
    print(f"\n🔍 Running Test RAG Query: '{test_query}'")
    matches = vector_store.search(test_query, k=5)
    
    print(f"Found {len(matches)} matching chunks. Top matching chunk (Score: {matches[0]['similarity_score']:.4f}):")
    print("-" * 50)
    print(matches[0]['text'][:300] + "...")
    print("-" * 50)
    
    # 5. Assemble Context and Ask Groq
    context_str = "\n\n".join([f"[{m['doc_id']}]: {m['text']}" for m in matches])
    analyst_prompt = f"""
    You are a historical analyst. Based ONLY on the provided context, answer the query: "{test_query}"
    If the context does not contain enough info, write 'Insufficient context'.
    
    [CONTEXT]
    {context_str}
    """
    
    print("\n🤖 Querying Groq for RAG Analysis...")
    answer = get_groq_response(analyst_prompt, model=config.EVALUATOR_LLM)
    print("\n--- GROQ RAG RESPONSE ---")
    print(answer)
    print("=" * 80)

if __name__ == "__main__":
    main()
