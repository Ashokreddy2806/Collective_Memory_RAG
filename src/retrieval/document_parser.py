import fitz  # PyMuPDF
from bs4 import BeautifulSoup
from pathlib import Path
from typing import Dict, Optional

def parse_html_content(html_content: str) -> str:
    """
    Cleans raw HTML content by removing scripts, styling, headers,
    footers, and other boilerplate elements, returning clean plain text.
    """
    if not html_content:
        return ""
        
    soup = BeautifulSoup(html_content, "html.parser")
    
    # Remove script and style elements
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()
        
    # Remove common boilerplate selectors
    boilerplate_selectors = [
        "#navbar", ".navbar", "#footer", ".footer",
        "#sidebar", ".sidebar", "#menu", ".menu",
        ".pagination", ".breadcrumbs", ".ads", ".ad"
    ]
    for selector in boilerplate_selectors:
        for el in soup.select(selector):
            el.decompose()
            
    # Extract text from primary structural tags
    content_tags = soup.find_all(["p", "h1", "h2", "h3", "li", "blockquote"])
    return "\n\n".join(
        tag.get_text(" ", strip=True)
        for tag in content_tags
        if tag.get_text(strip=True)
    )

def parse_html_file(file_path: Path) -> str:
    """
    Reads an HTML file from disk and parses its text content.
    """
    if not file_path.exists():
        print(f"⚠️ HTML file not found: {file_path}")
        return ""
        
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            html = f.read()
        return parse_html_content(html)
    except Exception as e:
        print(f"Error reading HTML file {file_path.name}: {e}")
        return ""

def parse_pdf_file(file_path: Path) -> str:
    """
    Reads a PDF file using PyMuPDF (fitz) and extracts its text.
    """
    if not file_path.exists():
        print(f"⚠️ PDF file not found: {file_path}")
        return ""
        
    text = []
    try:
        with fitz.open(file_path) as pdf:
            for page in pdf:
                text.append(page.get_text() + "\n")
        return "".join(text)
    except Exception as e:
        print(f"Error reading PDF file {file_path.name}: {e}")
        return ""

def load_historical_corpus(corpus_dir: Path) -> Dict[str, str]:
    """
    Scans the corpus directory and extracts text from all HTML files.
    Returns a dictionary mapping file names to plain text.
    """
    extracted_corpus = {}
    corpus_path = Path(corpus_dir)
    
    if not corpus_path.exists():
        print(f"⚠️ Corpus directory not found: {corpus_path}")
        return {}
        
    # Check for direct files and nested folders
    search_dirs = [corpus_path]
    nested = corpus_path / "historical_corpus"
    if nested.exists() and nested.is_dir():
        search_dirs.append(nested)
        
    for s_dir in search_dirs:
        for file in s_dir.glob("*.html"):
            if file.name.startswith("."):
                continue
            text = parse_html_file(file)
            if text:
                # Store by name as a unique identifier
                extracted_corpus[file.name] = text
                
    return extracted_corpus
