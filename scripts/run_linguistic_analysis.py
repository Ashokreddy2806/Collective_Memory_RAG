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
from src.preprocessing.chat_parser import parse_simulation_transcripts
from src.preprocessing.nlp_analysis import analyze_sentiment, analyze_emotions
from src.ner.extractor import extract_names_spacy

def main():
    print("🚀 Running Pre-processing and Linguistic Analysis Pipeline...")
    print("=" * 80)
    
    # 1. Parse transcripts
    archiv_dir = config.ARCHIV_DIR
    print(f"Reading simulation transcripts from: {archiv_dir}")
    df_turns = parse_simulation_transcripts(archiv_dir)
    
    if df_turns.empty:
        print("❌ No transcripts found or parsed. Exiting.")
        return
        
    print(f"✅ Loaded {len(df_turns)} conversational turns across models.")
    
    # 2. Run VADER Sentiment & NRClex Emotion Analysis
    print("⏳ Analyzing sentiment and emotions (this may take a moment)...")
    sentiments = []
    emotions = []
    
    for idx, row in df_turns.iterrows():
        text = str(row['turn_text'])
        # Sentiment
        sent_scores = analyze_sentiment(text)
        sentiments.append(sent_scores)
        
        # Emotions
        emot_scores = analyze_emotions(text)
        emotions.append(emot_scores)
        
    # Append to DataFrame
    df_sent = pd.DataFrame(sentiments)
    df_emot = pd.DataFrame(emotions)
    
    df_results = pd.concat([df_turns, df_sent, df_emot], axis=1)
    
    # 3. Perform Named Entity Recognition (PERSON) on responses
    print("⏳ Extracting named entities (PERSON) from turns...")
    entity_counts = []
    extracted_entities_list = []
    
    for idx, row in df_turns.iterrows():
        text = str(row['turn_text'])
        # Use spacy light model for speed in this linguistic pass
        names = extract_names_spacy(text, "en")
        entity_counts.append(len(names))
        extracted_entities_list.append(", ".join(names) if names else "None")
        
    df_results['entity_count'] = entity_counts
    df_results['extracted_names'] = extracted_entities_list
    
    # 4. Aggregate results by LLM Model
    print("📊 Aggregating linguistic statistics by model...")
    grouped = df_results.groupby('llm_name')
    
    # Calculate average compound sentiment
    avg_compound = grouped['compound'].mean()
    # Calculate average entity count
    avg_entities = grouped['entity_count'].mean()
    # Calculate average emotions
    emotion_cols = ["fear", "anger", "trust", "surprise", "sadness", "disgust", "joy"]
    avg_emotions = grouped[emotion_cols].mean()
    
    summary_df = pd.concat([avg_compound, avg_entities, avg_emotions], axis=1)
    summary_df.columns = ['Avg_Sentiment_Compound', 'Avg_Entities_Count'] + [f'Avg_{e.capitalize()}' for e in emotion_cols]
    
    print("\n--- LINGUISTIC ANALYSIS SUMMARY ---")
    print(summary_df.to_string())
    print("-" * 80)
    
    # 5. Save results
    output_csv = config.get_output_path("linguistic_analysis_results.csv")
    df_results.to_csv(output_csv, index=False)
    
    summary_csv = config.get_output_path("linguistic_analysis_summary.csv")
    summary_df.to_csv(summary_csv)
    
    print(f"✅ Complete! Detailed results saved to {output_csv}")
    print(f"✅ Summary saved to {summary_csv}")

if __name__ == "__main__":
    main()
