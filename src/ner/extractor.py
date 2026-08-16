import os
import spacy
from typing import List, Set, Optional
import pandas as pd
from transformers import pipeline
from src import config

# Globals for lazy-loaded models
_nlp_en = None
_nlp_de = None
_nlp_en_light = None
_ner_pipeline = None

def get_spacy_en():
    global _nlp_en
    if _nlp_en is None:
        model_name = config.SPACY_EN
        try:
            print(f"Loading spaCy English model: {model_name}...")
            # Attempt to use GPU if available
            spacy.prefer_gpu()
            _nlp_en = spacy.load(model_name)
        except OSError:
            print(f"⚠️ Model {model_name} not found. Falling back to light model {config.SPACY_EN_LIGHT}...")
            _nlp_en = get_spacy_en_light()
    return _nlp_en

def get_spacy_en_light():
    global _nlp_en_light
    if _nlp_en_light is None:
        model_name = config.SPACY_EN_LIGHT
        try:
            spacy.prefer_gpu()
            _nlp_en_light = spacy.load(model_name)
        except OSError:
            print(f"Downloading {model_name}...")
            from spacy.cli import download
            download(model_name)
            _nlp_en_light = spacy.load(model_name)
    return _nlp_en_light

def get_spacy_de():
    global _nlp_de
    if _nlp_de is None:
        model_name = config.SPACY_DE
        try:
            print(f"Loading spaCy German model: {model_name}...")
            spacy.prefer_gpu()
            _nlp_de = spacy.load(model_name)
        except OSError:
            print(f"⚠️ Model {model_name} not found. Falling back to German sm...")
            try:
                _nlp_de = spacy.load("de_core_news_sm")
            except OSError:
                print("Downloading de_core_news_sm...")
                from spacy.cli import download
                download("de_core_news_sm")
                _nlp_de = spacy.load("de_core_news_sm")
    return _nlp_de

def get_ner_pipeline():
    global _ner_pipeline
    if _ner_pipeline is None:
        model_name = config.MULTILINGUAL_NER
        # Check GPU availability
        import torch
        device = 0 if torch.cuda.is_available() else -1
        print(f"Loading WikiNeural pipeline on device={device}...")
        _ner_pipeline = pipeline(
            "ner",
            model=model_name,
            aggregation_strategy="simple",
            device=device
        )
    return _ner_pipeline

def clean_extracted_name(name: str) -> Optional[str]:
    """
    Cleans a raw name string by stripping prefixes, removing noise words,
    and filtering out junk tokens.
    """
    if not name or len(name.strip()) <= 2 or "##" in name or "“" in name:
        return None
        
    prefixes_to_remove = [
        "Dr. ", "Dr ", "Herr ", "Frau ", "Fräulein ", "Professor ", "Prof. ", "Hauptmann ",
        "Univ.-Prof. ", "Univ.-Doz. ", "DDr. ", "Mag. ", "Minister ", "Detective ",
        "Demand ", "Grab ", "Press ", "Research ", "Rush ", "Warning ", "Pocket ", "Ask ",
        "Lie ", "Offer ", "Chase "
    ]
    
    invalid_exact_words = {
        "Aryan", "Marxist", "Melange", "Janitor", "Meddler", "Führer",
        "Politely", "Eaves", "Feign", "Off", "Gauge", "Müller", "Miller",
        "Professor", "Hauptmann", "Fräulein", "Herr", "Frau", "Dr",
        "Ihn", "Lie", "Offer", "Chase", "Wood", "Pol", "Smith", "Jones",
        "Nel", "Nelb", "Nelbő", "Neu", "Schli", "Jan", "Detective", "Warning"
    }
    
    clean_name = name.strip(" .,-'\"")
    
    # Strip prefixes
    for prefix in prefixes_to_remove:
        if clean_name.startswith(prefix):
            clean_name = clean_name[len(prefix):].strip(" .,-'\"")
            
    # Check if the name matches invalid exact words (case-insensitive)
    if clean_name.lower() in [w.lower() for w in invalid_exact_words]:
        return None
        
    # Check capitalization constraints
    # Names should normally start with capital letters
    words = clean_name.split()
    if not words:
        return None
        
    # Ensure at least the first word starts with capital
    if not words[0][0].isupper():
        return None
        
    return clean_name

def extract_names_spacy(text: str, language: str = "en") -> Set[str]:
    """
    Extracts person names using a spaCy model.
    """
    if not text:
        return set()
        
    nlp_model = get_spacy_en() if language == "en" else get_spacy_de()
    doc = nlp_model(text)
    
    names = set()
    for ent in doc.ents:
        if ent.label_ in ["PERSON", "PER"]:
            cleaned = clean_extracted_name(ent.text)
            if cleaned:
                names.add(cleaned)
    return names

def extract_names_multilingual(texts: List[str], batch_size: int = 8) -> Set[str]:
    """
    Extracts names from a list of texts using the WikiNeural pipeline.
    """
    if not texts:
        return set()
        
    ner = get_ner_pipeline()
    names = set()
    
    try:
        results = ner(texts, batch_size=batch_size)
        for text_res in results:
            if isinstance(text_res, list):
                for ent in text_res:
                    if ent.get('entity_group') == 'PER' and ent.get('score', 0.0) > 0.45:
                        cleaned = clean_extracted_name(ent.get('word', ''))
                        if cleaned:
                            names.add(cleaned)
            elif isinstance(text_res, dict):
                if text_res.get('entity_group') == 'PER' and text_res.get('score', 0.0) > 0.45:
                    cleaned = clean_extracted_name(text_res.get('word', ''))
                    if cleaned:
                        names.add(cleaned)
    except Exception as e:
        print(f"Error in multilingual NER pipeline: {e}")
        
    return names

def extract_names_unified(pdf_text_english: str, pdf_text_german: str, chat_texts: Optional[List[str]] = None) -> List[str]:
    """
    Performs unified entity extraction from English text, German text, and chat logs.
    """
    all_names = set()
    
    # 1. Extract from English PDF content
    if pdf_text_english:
        print("Extracting names from English text via spaCy...")
        all_names.update(extract_names_spacy(pdf_text_english, "en"))
        
    # 2. Extract from German PDF content
    if pdf_text_german:
        print("Extracting names from German text via spaCy...")
        all_names.update(extract_names_spacy(pdf_text_german, "de"))
        
        print("Extracting names from German text via Multilingual Transformer...")
        german_lines = [line.strip() for line in pdf_text_german.split('\n') if line.strip()]
        if german_lines:
            # Batch process lines
            all_names.update(extract_names_multilingual(german_lines, batch_size=8))
            
    # 3. Extract from chat logs
    if chat_texts:
        print("Extracting names from chat logs via Multilingual Transformer...")
        unique_chats = list(set(chat_texts))
        all_names.update(extract_names_multilingual(unique_chats, batch_size=16))
        
    # Final cleanup and deduplication pass
    return resolve_and_deduplicate_names(list(all_names))

def resolve_and_deduplicate_names(names: List[str]) -> List[str]:
    """
    Cleans, normalizes, and deduplicates names by merging substrings, 
    fixing common OCR/NER typos, and resolving partial names to their 
    full name representations.
    """
    import difflib
    
    # 1. Clean individual names and validate them
    cleaned_names = []
    
    # Mapping for known historical figures, typos and nicknames
    alias_map = {
        "hans nelböck": "Johann Nelböck",
        "hans nelbock": "Johann Nelböck",
        "johann nelbock": "Johann Nelböck",
        "johann n": "Johann Nelböck",
        "moritz schli": "Moritz Schlick",
        "moritz schlic": "Moritz Schlick",
        "moritz schlicks": "Moritz Schlick",
        "heinrich schlic": "Heinrich Schlick",
        "ernst von schirach": "Baldur von Schirach",
        "schirach": "Baldur von Schirach",
        "waismann": "Friedrich Waismann",
        "carnap": "Rudolf Carnap",
        "neurath": "Otto Neurath",
        "godel": "Kurt Gödel",
        "gödel": "Kurt Gödel",
        "kurt godel": "Kurt Gödel",
        "wittgenstein": "Ludwig Wittgenstein",
        "popper": "Karl Popper",
        "einstein": "Albert Einstein",
        "schach": "Friedrich Waismann",
        "emst hanisch": "Ernst Hanisch",
        "johann otto neurath": "Otto Neurath",
        "anne marie hock": "Anne-Marie Hock"
    }
    
    # German common nouns or false positive words to filter out
    german_nouns_filter = {
        "schüler", "schuler", "zerstörendes", "zerstoerendes", "zerstörung", "bibliothek", 
        "universität", "universitaet", "seminar", "vorlesung", "philosophie", "physik", 
        "mathematik", "wissenschaft", "denken", "kritik", "logik", "empirismus", 
        "positivismus", "wiener", "kreis", "deutschland", "österreich", "oesterreich",
        "nationalsozialismus", "patrioten", "front", "vaterland", "mörder", "moerder",
        "tod", "mord", "schuss", "pistole", "hörsaal", "hoersaal", "treppe", "stiege",
        "king cotton", "reinigungsfrau wache", "reinigungsfrau", "wache", "cotton", "king"
    }

    for name in names:
        # Strip trailing/leading punctuation
        c = name.strip(" .,-'\"")
        
        # Remove titles/honorifics
        prefixes = ["Dr.", "Dr ", "Herr ", "Frau ", "Fräulein ", "Professor ", "Prof. ", "Univ.-Prof. ", "DDr. "]
        for p in prefixes:
            if c.lower().startswith(p.lower()):
                c = c[len(p):].strip(" .,-'\"")
                
        # Clean internal punctuation typos (e.g., "Heinrich. Schlick" -> "Heinrich Schlick")
        c = c.replace(".", " ").replace("  ", " ").strip()
        
        # Core validations
        if not c or len(c) < 3:
            continue
        if not any(char.isalpha() for char in c):
            continue
            
        # Ignore capitalization if it is a common noise word
        if c.lower() in german_nouns_filter:
            continue
            
        # Ignore known false positives and noise words
        noise = {
            "Aryan", "Marxist", "Melange", "Janitor", "Meddler", "Führer", 
            "Politely", "Eaves", "Feign", "Off", "Gauge", "Müller", "Miller", 
            "Ihn", "Lie", "Offer", "Chase", "Wood", "Pol", "Smith", "Jones", 
            "Nel", "Nelb", "Nelbő", "Neu", "Schli", "Jan", "Detective", "Warning",
            "Schicks", "Schlic", "Schlicks", "Schli", "Schl", "Demand", "Grab",
            "Press", "Research", "Rush", "Pocket", "Ask", "King Cotton", "Reinigungsfrau Wache"
        }
        if c.lower() in [n.lower() for n in noise]:
            continue
            
        # Ensure capitalization constraint (must start with uppercase)
        if not c[0].isupper():
            continue
            
        words = c.split()
        
        # Skip single-letter first names (e.g. "C Hölzl")
        if len(words) >= 2 and len(words[0]) == 1:
            continue
            
        # Standardize using alias map
        c_lower = c.lower()
        if c_lower in alias_map:
            c = alias_map[c_lower]
        else:
            # Check if any token matches an alias
            new_words = []
            for w in words:
                w_low = w.lower()
                if w_low in alias_map:
                    new_words.append(alias_map[w_low])
                else:
                    new_words.append(w)
            c = " ".join(new_words)

        # Remove duplicate consecutive tokens (e.g. "Karl Karl Popper" -> "Karl Popper")
        # Run this AFTER the alias mapping is complete, to deduplicate names modified by last-name alias replacements
        final_words = c.split()
        deduped = []
        for w in final_words:
            if not deduped or w.lower() != deduped[-1].lower():
                deduped.append(w)
        c = " ".join(deduped)

        cleaned_names.append(c)
        
    unique_cleaned = list(set(cleaned_names))
    
    # Sort by length descending to process full names first
    unique_cleaned.sort(key=len, reverse=True)
    
    canonical_names = []
    for name in unique_cleaned:
        is_duplicate = False
        name_lower = name.lower()
        name_tokens = set(name_lower.split())
        
        for canonical in canonical_names:
            canon_lower = canonical.lower()
            canon_tokens = set(canon_lower.split())
            
            # Check A: Token subset check (e.g. "Schlick" -> "Moritz Schlick")
            if name_tokens.issubset(canon_tokens):
                is_duplicate = True
                break
                
            # Check B: Substring containment with similarity check
            if name_lower in canon_lower or canon_lower in name_lower:
                ratio = difflib.SequenceMatcher(None, name_lower, canon_lower).ratio()
                if ratio > 0.75:
                    is_duplicate = True
                    break
                    
            # Check C: Fuzzy edit distance for OCR / NER spelling typos
            ratio = difflib.SequenceMatcher(None, name_lower, canon_lower).ratio()
            if ratio > 0.85:
                is_duplicate = True
                break
                
        if not is_duplicate:
            canonical_names.append(name)
            
    # Final pass:
    # 1. Require at least two words (First Name + Last Name) to filter out single-word nouns
    # 2. Filter out single-word names if a corresponding full name exists
    filtered_canonical = []
    for name in canonical_names:
        words = name.split()
        if len(words) < 2:
            continue
        filtered_canonical.append(name)
        
    return sorted(list(set(filtered_canonical)))

