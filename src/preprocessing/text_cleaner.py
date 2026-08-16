import re
import string
from typing import List

def clean_text(text: str) -> str:
    """
    Cleans raw text by removing extra whitespaces, newlines, 
    and system prefixes like USER: and ROBOPSY:.
    """
    if not text:
        return ""
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'(?:ROBOPSY:|USER:)', '', text).strip()
    return text

def tokenize_text(text: str) -> List[str]:
    """
    Splits text into word tokens.
    """
    if not text:
        return []
    return text.split()

def remove_punctuation(text: str) -> str:
    """
    Removes punctuation from text.
    """
    if not text:
        return ""
    return text.translate(str.maketrans("", "", string.punctuation))

def chunk_text_general(text: str, chunk_size: int = 800, overlap: int = 200) -> List[str]:
    """
    Chunks a text block into chunks of size `chunk_size` characters 
    with `overlap` characters overlap.
    """
    if not text:
        return []
    
    chunks = []
    step = chunk_size - overlap
    if step <= 0:
        step = chunk_size
        
    for i in range(0, len(text), step):
        chunk = text[i:i + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
            
    return chunks
