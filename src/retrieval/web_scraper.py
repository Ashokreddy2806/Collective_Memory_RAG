import os
import trafilatura
from typing import List, Dict, Any, Optional
from tavily import TavilyClient
from src import config

def scrape_url(url: str) -> Optional[str]:
    """
    Fetches and extracts clean main text content from a web URL
    using the Trafilatura library.
    """
    if not url:
        return None
        
    try:
        downloaded = trafilatura.fetch_url(url)
        if downloaded is None:
            print(f"⚠️ Trafilatura failed to download: {url}")
            return None
        text = trafilatura.extract(downloaded)
        if text is None:
            print(f"⚠️ Trafilatura failed to extract text from: {url}")
            return None
        return text
    except Exception as e:
        print(f"Error scraping url {url}: {e}")
        return None

def search_tavily(query: str, max_results: int = 10, search_depth: str = "advanced") -> List[Dict[str, Any]]:
    """
    Conducts a web search using the Tavily API and returns structured search results.
    Results typically contain 'title', 'url', 'content', and potentially 'raw_content'.
    """
    api_key = config.TAVILY_API_KEY or os.environ.get("TAVILY_API_KEY")
    if not api_key:
        print("⚠️ TAVILY_API_KEY is not configured. Web search bypassed.")
        return []
        
    try:
        client = TavilyClient(api_key=api_key)
        response = client.search(
            query=query,
            max_results=max_results,
            search_depth=search_depth
        )
        # The response is a list of results under the 'results' key
        return response.get("results", [])
    except Exception as e:
        print(f"Error calling Tavily Search API: {e}")
        return []
