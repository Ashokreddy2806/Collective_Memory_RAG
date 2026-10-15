import os
import json
import requests
from typing import Optional, Dict, Any
from src import config

def query_nvidia_api(
    prompt: str,
    model: str = "meta/llama-3.1-8b-instruct",
    temperature: float = 0.1,
    format_json: bool = False,
    max_tokens: int = 1024
) -> str:
    """
    Directly queries NVIDIA AI Foundation Endpoints / NIM (https://integrate.api.nvidia.com/v1).
    """
    api_key = config.NVIDIA_API_KEY or os.environ.get("NVIDIA_API_KEY")
    if not api_key:
        raise ValueError("NVIDIA_API_KEY environment variable is missing.")
        
    url = "https://integrate.api.nvidia.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    
    payload: Dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    
    if format_json:
        payload["response_format"] = {"type": "json_object"}
        
    response = requests.post(url, headers=headers, json=payload, timeout=60)
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]

def query_groq_api(
    prompt: str,
    model: str = "llama-3.1-8b-instant",
    temperature: float = 0.1,
    format_json: bool = False
) -> str:
    """
    Queries Groq Cloud API.
    """
    from src.evaluation.groq_client import get_groq_client
    client = get_groq_client()
    
    response_format = {"type": "json_object"} if format_json else None
    chat_completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=model,
        response_format=response_format,
        temperature=temperature
    )
    return chat_completion.choices[0].message.content

def query_llm(
    prompt: str,
    role: str = "extractor",  # "extractor" or "judge" or "rag"
    temperature: float = 0.1,
    format_json: bool = False
) -> str:
    """
    Universal LLM query function:
    1. Checks if NVIDIA_API_KEY is present -> Uses NVIDIA NIM (meta/llama-3.1-8b-instruct or meta/llama-3.3-70b-instruct).
    2. Else if GROQ_API_KEY is present -> Uses Groq (llama-3.1-8b-instant or llama-3.3-70b-versatile).
    """
    nvidia_key = config.NVIDIA_API_KEY or os.environ.get("NVIDIA_API_KEY")
    groq_key = config.GROQ_API_KEY or os.environ.get("GROQ_API_KEY")
    
    # 1. Try NVIDIA API if configured
    if nvidia_key:
        model = "meta/llama-3.3-70b-instruct" if role == "judge" else "meta/llama-3.1-8b-instruct"
        try:
            return query_nvidia_api(prompt, model=model, temperature=temperature, format_json=format_json)
        except Exception as e:
            print(f"⚠️ NVIDIA API call failed: {e}")
            if groq_key:
                print("🔄 Falling back to Groq Cloud API...")
            else:
                raise e

    # 2. Try Groq API
    if groq_key:
        model = "llama-3.3-70b-versatile" if role == "judge" else "llama-3.1-8b-instant"
        return query_groq_api(prompt, model=model, temperature=temperature, format_json=format_json)
        
    raise ValueError("No API key configured. Please set NVIDIA_API_KEY or GROQ_API_KEY in your .env file.")
