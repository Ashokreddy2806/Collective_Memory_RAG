import os
import re
import sys
import collections
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.preprocessing.chat_parser import parse_chat_logs_simple

def main():
    chat_dir = Path("data/saved_chats")
    if not chat_dir.exists():
        print(f"❌ Chat log directory not found at: {chat_dir}")
        return
        
    print(f"📖 Loading chat logs from {chat_dir}...")
    df_chats = parse_chat_logs_simple(chat_dir)
    print(f"✅ Loaded {len(df_chats)} chat chunks.")
    
    # Combine all chat texts into one string
    all_text = " ".join(df_chats["text"].tolist())
    
    # Regex to capture consecutive capitalized words (standard candidate pattern for names in text)
    # This finds word pairs like "Karl Popper", "Moritz Schlick", but also noise like "University Vienna"
    pattern = r"\b([A-ZÄÖÜ][a-zäöüß]+)\s+([A-ZÄÖÜ][a-zäöüß]+)\b"
    matches = re.findall(pattern, all_text)
    
    candidate_names = []
    for m in matches:
        cand = f"{m[0]} {m[1]}"
        candidate_names.append(cand)
        
    counts = collections.Counter(candidate_names)
    
    # Standard non-person nouns to filter out from results
    non_person_words = {
        "University", "Vienna", "Professor", "Doctor", "Main", "Building", "Street",
        "Telephone", "Booth", "Foyer", "Library", "Department", "Philosophy",
        "Circle", "Logical", "Empiricism", "Nazis", "Nazi", "German", "Austria",
        "Austrian", "Aryan", "Thought", "Traitor", "Sturmabteilung", "Neue", "Freie",
        "Presse", "Beobachter", "Café", "Central", "Landtmann", "Rector", "Office",
        "Police", "Station", "Street", "Great", "Dear", "Good", "First", "Second",
        "Third", "Fourth", "Fascist", "Socialist", "National", "Socialism", "Resistance",
        "Movement", "Young", "Old", "Next", "Turn", "Option", "Choice", "Action",
        "Header", "Footer", "Model", "Used", "Final", "Chat", "Transcript", "User",
        "Robopsy", "Mein", "Gott", "Donnerwetter"
    }
    
    filtered_candidates = []
    for name, count in counts.items():
        words = name.split()
        # Filter if any part is a common non-person noun or stopword
        if any(w in non_person_words for w in words):
            continue
        filtered_candidates.append((name, count))
        
    # Sort candidates by frequency
    sorted_candidates = sorted(filtered_candidates, key=lambda x: x[1], reverse=True)
    
    # Save detailed diagnostics list
    output_file = Path("data/output/verify_all_chat_names.txt")
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("🔬 CHAT LOG INDEPENDENT NER RECALL AUDIT\n")
        f.write("=" * 80 + "\n")
        f.write(f"Total Unique Name Candidates Found: {len(sorted_candidates)}\n\n")
        f.write(f"{'Candidate Name-Pair':<35} | Mentions in Chat Logs\n")
        f.write("-" * 50 + "\n")
        for name, count in sorted_candidates:
            f.write(f"{name:<35} | {count}\n")
            
    print(f"\n🎯 Independent recall audit complete! Found {len(sorted_candidates)} unique candidate name-pairs.")
    print(f"📄 The full list has been saved to: {output_file}")
    print("\nTop 20 most frequent candidate pairs in your chat logs:")
    print("-" * 50)
    for name, count in sorted_candidates[:20]:
        print(f" - {name:<30} ({count} mentions)")
    print("-" * 50)

if __name__ == "__main__":
    main()
