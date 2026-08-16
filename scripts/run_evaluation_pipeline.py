import sys
# Configure UTF-8 encoding for stdout/stderr to prevent Windows console crashes
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

import argparse
import os
import json
from pathlib import Path
import pandas as pd

# Add project root to sys.path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src import config
from src.retrieval.web_scraper import scrape_url, search_tavily
from src.retrieval.document_parser import parse_pdf_file
from src.preprocessing.chat_parser import parse_chat_logs_simple
from src.ner.extractor import extract_names_unified
from src.preprocessing.text_cleaner import chunk_text_general
from src.retrieval.vector_db import VectorStore
from src.extraction.ollama_client import run_rag_extraction
from src.evaluation.judge import evaluate_with_groq
from src.evaluation.audit import run_forensic_audit

def main():
    parser = argparse.ArgumentParser(description="Run End-to-End Figure Extraction & Evaluation Pipeline")
    parser.add_argument("--limit", type=int, default=None, help="Number of entities to process in Ollama/Groq batch (defaults to all)")
    args = parser.parse_args()

    print("🚀 Running End-to-End Figure Extraction & Evaluation Pipeline...")
    print("=" * 80)

    # 1. Web Scraping & Search (Knowledge Gathering)
    print("🌐 Gathering web sources...")
    cache_file = Path("data/output/cached_web_sources.json")
    web_texts = []
    
    if cache_file.exists():
        print(f"📦 Loading cached web sources from {cache_file}...")
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                web_texts = json.load(f)
        except Exception as cache_err:
            print(f"⚠️ Failed to load cache: {cache_err}. Recalculating...")
            
    if not web_texts:
        web_sources = [
            "https://en.wikipedia.org/wiki/Vienna_Circle",
            "https://en.wikipedia.org/wiki/Moritz_Schlick"
        ]
        for url in web_sources:
            print(f"Scraping: {url}...")
            txt = scrape_url(url)
            if txt:
                web_texts.append({
                    "doc_id": url.split("/")[-1],
                    "url": url,
                    "text": txt,
                    "source_type": "web_scraping"
                })
                
        print("🔍 Performing Tavily deep search...")
        search_results = search_tavily("Vienna Circle Moritz Schlick historical figures", max_results=10)
        for i, res in enumerate(search_results):
            web_texts.append({
                "doc_id": f"Tavily_Search_{i+1}",
                "url": res.get("url", "unknown"),
                "text": res.get("content", ""),
                "source_type": "web_search"
            })
            
        # Save cache file
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(web_texts, f, ensure_ascii=False, indent=2)
            print(f"💾 Saved web sources to cache: {cache_file}")
        except Exception as cache_save_err:
            print(f"⚠️ Failed to save cache: {cache_save_err}")
            
    df_web_sources = pd.DataFrame(web_texts)
    print(f"✅ Gathered {len(df_web_sources)} web sources.")

    # 2. Parse German PDF Document
    pdf_path = Path(config.PDF_PATH)
    print(f"📄 Parsing local German PDF: {pdf_path}...")
    pdf_raw_content = parse_pdf_file(pdf_path)
    if pdf_raw_content:
        print(f"✅ Extracted {len(pdf_raw_content)} characters from PDF.")
    else:
        print("⚠️ German PDF content could not be loaded. NER and ranking will rely on web/chats.")

    # 3. Load & Chunk Local Chats
    chats_dir = Path(config.CHATS_DIR)
    print(f"💬 Parsing local chat logs from: {chats_dir}...")
    df_chats = parse_chat_logs_simple(chats_dir)
    print(f"✅ Loaded {len(df_chats)} chat chunks.")

    # 4. Named Entity Recognition (NER)
    print("🧬 Running unified NER extraction...")
    # PDF text in English (we use a mock descriptor or empty for English if unavailable,
    # as the German PDF text is passed as both to maximize extraction scope, or we rely on the multilingual models)
    chat_texts_list = df_chats["text"].tolist() if not df_chats.empty else []
    extracted_names = extract_names_unified(
        pdf_text_english="", 
        pdf_text_german=pdf_raw_content, 
        chat_texts=chat_texts_list
    )
    print(f"✅ Extracted {len(extracted_names)} unique names.")
    print(f"Extracted names list: {extracted_names}")

    if not extracted_names:
        print("❌ No historical figures extracted. Cannot proceed with extraction pipeline.")
        return

    # 5. Rank Historical Figures from German PDF Content
    print("🏆 Ranking historical figures based on relevance to German PDF...")
    # Word-based chunking of German PDF for ranking
    words = pdf_raw_content.split()
    pdf_ranking_chunks = []
    start = 0
    chunk_words = 400
    overlap_words = 80
    while start < len(words):
        end = start + chunk_words
        pdf_ranking_chunks.append(" ".join(words[start:end]))
        start += chunk_words - overlap_words
    pdf_ranking_chunks = [c for c in pdf_ranking_chunks if len(c.strip()) > 20]
    
    # Build a temp FAISS index for PDF text
    ranking_store = VectorStore()
    df_temp_ranking = pd.DataFrame([{
        "doc_id": "PDF_German",
        "text": ch
    } for ch in pdf_ranking_chunks])
    ranking_store.add_documents(df_temp_ranking)
    
    ranking_rows = []
    chat_text_all = " ".join(chat_texts_list) if chat_texts_list else ""
    for name in extracted_names:
        # Search Top 5 PDF chunks
        matches = ranking_store.search(name, k=5)
        # Average score
        sim_score = sum([m["similarity_score"] for m in matches]) / len(matches) if matches else 0.0
        
        # Calculate mention frequencies in both sources to capture valid entities
        pdf_mentions = len(re.findall(re.escape(name), pdf_raw_content, flags=re.IGNORECASE)) if pdf_raw_content else 0
        chat_mentions = len(re.findall(re.escape(name), chat_text_all, flags=re.IGNORECASE)) if chat_text_all else 0
        total_mentions = pdf_mentions + chat_mentions
        
        ranking_rows.append({
            "Historical_Figure_Name": name,
            "faiss_relevance_score": round(sim_score, 4),
            "mention_count": total_mentions,
            "pdf_mentions": pdf_mentions,
            "chat_mentions": chat_mentions
        })
        
    df_ranking = pd.DataFrame(ranking_rows)
    if not df_ranking.empty:
        # Prioritize physical mention presence in texts first, then rank by semantic FAISS similarity
        df_ranking = df_ranking.sort_values(
            by=["mention_count", "faiss_relevance_score"], 
            ascending=[False, False]
        ).reset_index(drop=True)
        
    ranking_csv = config.get_output_path("name_ranking_german.csv")
    df_ranking.to_csv(ranking_csv, index=False)
    print(f"✅ Figures ranked and saved to {ranking_csv}")
    print(df_ranking.head(15))

    # 6. Build Consolidated Vector DB (Name Chunks + Info Chunks)
    print("🧠 Building consolidated vector database for RAG...")
    
    # Chunk A: Store the names (Name Chunks)
    name_chunks = []
    for name in extracted_names:
        name_chunks.append({
            "doc_id": f"name_{name.replace(' ', '_')}",
            "url": "entity_name_store",
            "text": f"Historical Figure Name: {name}",
            "source_type": "entity_name"
        })
    df_name_chunks = pd.DataFrame(name_chunks)
    print(f"✅ Created {len(df_name_chunks)} name chunks.")
    
    # Chunk B: Store the info about these names (Info Chunks from Web & PDF)
    web_chunks = []
    for idx, row in df_web_sources.iterrows():
        chunks = chunk_text_general(row["text"], chunk_size=config.CHUNK_SIZE, overlap=config.OVERLAP)
        for i, ch in enumerate(chunks):
            web_chunks.append({
                "doc_id": row["doc_id"],
                "url": row["url"],
                "text": ch,
                "source_type": row["source_type"]
            })
    df_web_chunks = pd.DataFrame(web_chunks)
    
    pdf_chunks = []
    if pdf_raw_content:
        cleaned_pdf = " ".join(pdf_raw_content.split())
        chunks = chunk_text_general(cleaned_pdf, chunk_size=900, overlap=150)
        for i, ch in enumerate(chunks):
            pdf_chunks.append({
                "doc_id": "PDF_Cless_Bernert_1982",
                "url": "local_pdf::Cless_Bernert1982.pdf",
                "text": ch,
                "source_type": "pdf_document"
            })
    df_pdf_chunks = pd.DataFrame(pdf_chunks)
    print(f"✅ Created {len(df_web_chunks) + len(df_pdf_chunks)} info chunks.")
    
    # Merge Name Chunks and Info Chunks
    df_combined_chunks = pd.concat([df_name_chunks, df_web_chunks, df_pdf_chunks], ignore_index=True)
    
    rag_store = VectorStore()
    rag_store.add_documents(df_combined_chunks)
    
    output_rag_dir = config.OUTPUT_DIR / "consolidated_rag_store"
    rag_store.save(output_rag_dir, name="consolidated_index")
    print(f"✅ Consolidated RAG index saved to {output_rag_dir}")

    # 7. Run Resilient Batch Extraction & Evaluation (with checkpointing and rate limit safeguards)
    import time
    checkpoint_file = config.OUTPUT_DIR / "extraction_checkpoint.jsonl"
    checkpoint_data = {}
    
    if checkpoint_file.exists():
        print(f"📦 Found checkpoint file: {checkpoint_file}. Loading finished entities...")
        try:
            with open(checkpoint_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        item = json.loads(line)
                        checkpoint_data[item["Name"]] = item
            print(f"✅ Loaded {len(checkpoint_data)} completed entities from checkpoint.")
        except Exception as e:
            print(f"⚠️ Failed to read checkpoint: {e}. Starting fresh.")
            
    target_names = df_ranking["Historical_Figure_Name"].tolist()
    
    # Check if a limit was requested via argument
    test_names = target_names[:args.limit] if args.limit is not None else target_names
    print(f"\n🚀 Running End-to-End Extraction & Evaluation for {len(test_names)} entities...")
    print("-" * 50)
    
    final_results = []
    
    for name in test_names:
        # Check if already processed in checkpoint
        if name in checkpoint_data:
            print(f"⏭️ Skipping {name} (already processed)...")
            final_results.append(checkpoint_data[name])
            continue
            
        print(f"\n📋 Processing entity: {name}...")
        
        # A. Run RAG Extraction (Ollama or Groq fallback)
        try:
            parsed_data, context = run_rag_extraction(name, rag_store, chat_df=df_chats)
        except Exception as ext_err:
            print(f"❌ Extraction error for {name}: {ext_err}")
            parsed_data = {"Error": str(ext_err)}
            context = "Error during retrieval."
            
        # B. Run Groq Evaluation
        val_status = "ERROR"
        reasoning = "N/A"
        
        # If bypassed (not mentioned)
        if parsed_data.get("Present_1936") == "Not mentioned.":
            val_status = "BYPASS"
            reasoning = "No context found in databases."
        else:
            # Groq judge call with retry backoff to handle rate limits (RPM)
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    eval_data = evaluate_with_groq(context, json.dumps(parsed_data))
                    val_status = eval_data.get("Validation Status", "FAIL")
                    reasoning = eval_data.get("Judge Reasoning", "N/A")
                    break
                except Exception as eval_err:
                    print(f"⚠️ Groq Judge error (Attempt {attempt+1}/{max_retries}): {eval_err}")
                    if attempt < max_retries - 1:
                        print("⏳ Rate limit or API error. Sleeping 5 seconds before retry...")
                        time.sleep(5)
                    else:
                        reasoning = f"Evaluation failed: {eval_err}"
        
        # Combine result
        result_item = {
            "Name": name,
            "Chat_Mention_Context": parsed_data.get("Chat_Mention_Context", parsed_data.get("Error", "N/A")),
            "Historical_Reference_Context": parsed_data.get("Historical_Reference_Context", "N/A"),
            "Present_1936": parsed_data.get("Present_1936", parsed_data.get("Error", "N/A")),
            "Relation_To_Murder": parsed_data.get("Relation_To_Murder", "N/A"),
            "Raw_Ollama_JSON": json.dumps(parsed_data),
            "Source_Context": context,
            "Validation_Status": val_status,
            "Judge_Reasoning": reasoning
        }
        
        # Write to checkpoint file immediately
        try:
            with open(checkpoint_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(result_item, ensure_ascii=False) + "\n")
        except Exception as checkpoint_write_err:
            print(f"⚠️ Failed to write to checkpoint file: {checkpoint_write_err}")
            
        final_results.append(result_item)
        
        # C. Rate-Limit safeguard sleep
        print(f"⏳ Verification complete for {name} ({val_status}). Sleeping 2.5s for rate limits...")
        time.sleep(2.5)
        
    # Compile final outputs
    df_extractions = pd.DataFrame(final_results)
    
    # Save the final evaluated graded results
    df_final_clean = df_extractions.drop(columns=["Raw_Ollama_JSON", "Source_Context"])
    graded_csv = config.get_output_path("final_evaluated_results_batch.csv")
    df_final_clean.to_csv(graded_csv, index=False)
    
    # Also save the extraction data
    extractions_csv = config.get_output_path("ollama_extractions_batch.csv")
    df_extractions[["Name", "Present_1936", "Relation_To_Murder", "Chat_Mention_Context", "Historical_Reference_Context"]].to_csv(extractions_csv, index=False)
    
    print(f"\n✅ All extractions and evaluations complete! Saved to {graded_csv}")
    print("\n--- GRADING REPORT ---")
    print(df_final_clean[["Name", "Validation_Status", "Judge_Reasoning"]])
    print("-" * 80)
    
    # 9. Forensic Audit
    print("\n🔬 Compiling Forensic Audit...")
    run_forensic_audit(df_extractions, output_file=config.get_output_path("forensic_audit_report.txt"))
    print("=" * 80)
    
    # 10. Generate Interactive HTML Dashboard
    print("\n📊 Generating Interactive HTML Dashboard...")
    try:
        from src.evaluation.dashboard_generator import generate_html_dashboard
        dashboard_html = config.get_output_path("forensic_audit_dashboard.html")
        generate_html_dashboard(df_extractions, dashboard_html)
    except Exception as dashboard_err:
        print(f"⚠️ Failed to generate HTML dashboard: {dashboard_err}")
    print("=" * 80)
    
    # Cleanup checkpoint file since we completed successfully
    if checkpoint_file.exists():
        try:
            checkpoint_file.unlink()
            print("🧹 Checkpoint file cleaned up.")
        except Exception as e:
            print(f"⚠️ Failed to remove checkpoint file: {e}")
    print("=" * 80)

import re
if __name__ == "__main__":
    main()
