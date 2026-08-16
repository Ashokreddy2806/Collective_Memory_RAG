import os
import re
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any

def parse_simulation_file(file_path: Path, llm_name: str) -> List[Dict[str, Any]]:
    """
    Parses a single roleplay simulation transcript file.
    Splits the conversation into turns based on speaker delimiters.
    """
    turn_delimiter = r"(ROBOPSY:|USER:)"
    conversation_data = []
    
    file_name = file_path.name
    # Extract conversation ID (timestamp) from filename e.g. starttext_2025-05-15_19-25-04.txt
    match = re.search(r'starttext_(\d{4}-\d{2}-\d{2}(?:_|T)\d{2}-\d{2}-\d{2}).txt', file_name)
    conversation_id = match.group(1) if match else file_name
    
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
        parts = re.split(turn_delimiter, content)
        
        # The text before the first delimiter is ROBOPSY's first turn
        current_turn_text = parts[0].strip()
        if current_turn_text:
            conversation_data.append({
                'llm_name': llm_name,
                'conversation_id': conversation_id,
                'turn_number': 1,
                'speaker': 'ROBOPSY',
                'turn_text': current_turn_text
            })
            
        current_speaker = None
        turn_number = 2 if current_turn_text else 1
        
        for i in range(1, len(parts)):
            part = parts[i].strip()
            if not part:
                continue
                
            if part in ["ROBOPSY:", "USER:"]:
                current_speaker = part[:-1]
            else:
                if current_speaker is not None:
                    conversation_data.append({
                        'llm_name': llm_name,
                        'conversation_id': conversation_id,
                        'turn_number': turn_number,
                        'speaker': current_speaker,
                        'turn_text': part
                    })
                    turn_number += 1
                    current_speaker = None
                    
    except Exception as e:
        print(f"Error reading or processing file {file_path}: {e}")
        
    return conversation_data

def parse_simulation_transcripts(archiv_dir: Path) -> pd.DataFrame:
    """
    Traverses the archiv directory containing model directories (e.g. gpt-4o, mistral-large)
    and parses all .txt transcript files into a unified DataFrame.
    """
    all_turns = []
    archiv_path = Path(archiv_dir)
    
    if not archiv_path.exists():
        print(f"⚠️ Archiv directory not found: {archiv_path}")
        return pd.DataFrame()
        
    # Check for direct directories or subdirs
    for item in archiv_path.iterdir():
        if item.is_dir() and item.name not in ["__MACOSX", "sample_data"]:
            llm_name = item.name
            print(f"Parsing transcripts for model: {llm_name}")
            for file in item.glob("*.txt"):
                if file.name.startswith("."):
                    continue
                turns = parse_simulation_file(file, llm_name)
                all_turns.extend(turns)
                
    return pd.DataFrame(all_turns)

def parse_chat_logs_simple(chats_dir: Path, chunk_size: int = 800, overlap: int = 200) -> pd.DataFrame:
    """
    Reads chat files from saved_chats and chunks them into overlapping text blocks
    suitable for RAG indexing.
    """
    chat_data = []
    chats_path = Path(chats_dir)
    
    if not chats_path.exists():
        print(f"⚠️ Chats directory not found: {chats_path}")
        return pd.DataFrame()
        
    # Handle both nested saved_chats/saved_chats and single saved_chats directories
    search_dirs = [chats_path]
    nested = chats_path / "saved_chats"
    if nested.exists() and nested.is_dir():
        search_dirs.append(nested)
        
    processed_files = set()
    step = chunk_size - overlap
    
    for s_dir in search_dirs:
        for file in s_dir.glob("*.txt"):
            if file.name in processed_files or file.name.startswith("."):
                continue
            processed_files.add(file.name)
            
            try:
                with open(file, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read().strip()
                    
                if text:
                    # Overlapping chunking
                    for i in range(0, len(text), step):
                        chunk = text[i:i + chunk_size]
                        chat_data.append({
                            "filename": file.name,
                            "text": chunk
                        })
            except Exception as e:
                print(f"Error parsing local chat file {file.name}: {e}")
                
    return pd.DataFrame(chat_data)
